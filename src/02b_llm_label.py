"""Step 2 - Thread labels from a language model (Hoheisel et al. 2026 scheme).

Each thread gets one request: the fixed prompt (config/prompts) with the subforum, the
title and the initial post, prepared and masked by label_text.prepare_label_text. The
model answers with one label: benign, grey, crime or unclear.

Nothing is sent to an API unless the script is started with --submit AND --confirm.

    --dry-run        no API call: estimated tokens and cost per candidate model, for the
                     100 items of gold round 2 and for all threads
    (no action)      status: how many threads have an answer, wait in a batch, are still to send
    --submit         preview what would be sent and what it costs; with --confirm: send it
    --collect        fetch the answers of finished batches and store them
    --offline-test   use a stand-in instead of the API (random answers, own folder), to
                     test sending, collecting and resuming without any API call

How the work survives an interruption:
  - Batches. Threads are sent in batches (provider side: asynchronous, half the price).
    The id of every batch is written to batches.json right after it is sent.
  - Cache. Every answer is appended to cache.jsonl with a fingerprint (hash) of the exact
    request: model, prompt and text. A thread whose fingerprint is in the cache is never
    sent again, so nothing is billed twice. If the prompt or the text changes, the
    fingerprint changes and the thread counts as not yet labelled.
  - Resume. Run the script again: it sends only what has no answer and is not waiting in
    a batch, and collects only batches that were not collected yet.

Prompt caching: the fixed system text is marked for the provider's prompt cache (5-minute
entries). A request that finds it in the cache pays a tenth of the input price for it.
Inside a batch this is not guaranteed; the counts are stored per answer
(cache_read_tokens, cache_write_tokens), so the hit rate can be measured.

Both files are in data/interim/llm_labels/<model>__<prompt version>/ (inside data/: the
requests hold post text).

Usage (from the project folder):
    python src/02b_llm_label.py --dry-run
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round2
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round2 --submit            # preview
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round2 --submit --confirm  # REAL calls
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round2 --collect
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round2 --offline-test --submit --confirm
    python src/02b_llm_label.py --model claude-haiku-5-5 --scope round1 --prompt v1   # an earlier prompt
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import pandas as pd

from config import (DATA_END, FORUM_START, GOLD_ROUNDS, LABEL_TEXT_MAX_CHARS, LABEL_TEXT_VERSION, LLM_BATCH_SIZE,
                    LLM_CHARS_PER_TOKEN, LLM_CHARS_PER_TOKEN_CAUTIOUS, LLM_SYSTEM_CHARS_PER_TOKEN, LLM_DIR, LLM_EFFORT, LLM_MODELS_CSV,
                    LLM_CACHE_SYSTEM_PROMPT, LLM_PROMPT_VERSION, POSTS_PARQUET, PROMPT_DIR, RESULTS_DIR, ROOT,
                    THREAD_LABELS, gold_paths, interim_dir)
from label_text import EMAIL_PATTERN, URL_PATTERN, prepare_label_text
from mappings import in_window
from utils import connect, df_to_markdown, table

SCOPES = [f"round{number}" for number in GOLD_ROUNDS] + ["all"]


# ---------------------------------------------------------------------------
# Threads, prompt and fingerprint
# ---------------------------------------------------------------------------
def load_prompt(version=LLM_PROMPT_VERSION):
    """The fixed prompt: the system text and the template of the user text."""
    system = (PROMPT_DIR / f"thread_label_{version}_system.txt").read_text(encoding="utf-8")
    template = (PROMPT_DIR / f"thread_label_{version}_user.txt").read_text(encoding="utf-8")
    return system, template


def load_threads(scope, limit=None):
    """One row per thread of the scope: thread_id, subforum, title and text of the initial
    post. Title and text are masked with the latest version of the masking and cut."""
    con = connect()
    only_these = ""
    if scope != "all":
        round_number = int(scope.removeprefix("round"))
        con.register("wanted", pd.read_csv(gold_paths(round_number)["key"])[["thread_id"]])
        only_these = "AND p.topic_id IN (SELECT thread_id FROM wanted)"
    threads = table(con, f"""
        SELECT p.topic_id AS thread_id, trim(p.subforum_name) AS subforum, p.title, p.text
        FROM read_parquet('{POSTS_PARQUET.as_posix()}') p
        WHERE p.is_first_post AND {in_window('p.post_date', FORUM_START, DATA_END)} {only_these}
        ORDER BY p.topic_id""")
    if limit:
        threads = threads.head(limit)
    for column in ["title", "text"]:
        threads[column] = [prepare_label_text(value, LABEL_TEXT_MAX_CHARS) for value in threads[column]]
    return threads


def build_requests(threads, system, template, model_id):
    """One request per thread: the user text, and the fingerprint of the whole request."""
    requests = threads[["thread_id"]].copy()
    requests["user"] = [template.format(subforum=row.subforum, title=row.title, text=row.text)
                        for row in threads.itertuples()]
    requests["request_hash"] = [request_hash(model_id, system, user) for user in requests["user"]]
    return requests


def request_hash(model_id, system, user):
    """Fingerprint of one request. The same model, prompt and text give the same hash."""
    content = json.dumps([model_id, LLM_EFFORT, system, user], ensure_ascii=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def check_nothing_private_left(requests):
    """Stop when a request still holds a link or an e-mail address (the masking failed)."""
    left = requests["user"].map(lambda text: bool(URL_PATTERN.search(text) or EMAIL_PATTERN.search(text)))
    if left.any():
        sys.exit(f"{int(left.sum())} request(s) still contain a link or an e-mail address after the masking. "
                 f"Nothing was sent. Thread ids: {requests.loc[left, 'thread_id'].tolist()[:20]}")


def parse_label(answer):
    """The label in a model answer, or None when the answer is not exactly one label."""
    cleaned = (answer or "").strip().strip("'\"`*.").lower()
    if cleaned == "crime related":      # the name of the label in Hoheisel et al. (2026)
        cleaned = "crime"
    return cleaned if cleaned in THREAD_LABELS else None


# ---------------------------------------------------------------------------
# Cache and batch list (the two files that make resuming possible)
# ---------------------------------------------------------------------------
def read_cache(run_dir):
    """All stored answers: {thread_id: entry}. A later line for a thread replaces an earlier one."""
    entries = {}
    path = run_dir / "cache.jsonl"
    if path.exists():
        with open(path, encoding="utf-8") as file:
            for line in file:
                entry = json.loads(line)
                entries[entry["thread_id"]] = entry
    return entries


def append_to_cache(run_dir, entries):
    with open(run_dir / "cache.jsonl", "a", encoding="utf-8") as file:
        for entry in entries:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_batches(run_dir):
    path = run_dir / "batches.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_batches(run_dir, batches):
    """Write the list to a new file first and then swap it in, so an interruption while
    writing cannot leave half a file."""
    temporary = run_dir / "batches.json.tmp"
    temporary.write_text(json.dumps(batches, indent=1), encoding="utf-8")
    temporary.replace(run_dir / "batches.json")


def split_work(requests, cache, batches, retry_failed=False):
    """Divide the requests into: answered (in the cache), waiting (in a batch that was not
    collected yet) and to send. With retry_failed, stored answers without a label (refused,
    error, not one of the four labels) are sent again."""
    def is_answered(thread_id, wanted_hash):
        entry = cache.get(thread_id)
        if entry is None or entry["request_hash"] != wanted_hash:
            return False
        return not (retry_failed and entry["label"] is None)

    answered = pd.Series([is_answered(t, h) for t, h in zip(requests["thread_id"], requests["request_hash"])],
                         index=requests.index)
    in_open_batch = {request_hash for batch in batches if batch["collected_at"] is None
                     for request_hash in batch["request_hashes"]}
    waiting = ~answered & requests["request_hash"].isin(in_open_batch)
    return answered, waiting, ~answered & ~waiting


# ---------------------------------------------------------------------------
# Sending and collecting
# ---------------------------------------------------------------------------
def submit(requests, system, provider, run_dir, batch_size):
    """Send the requests in batches. The batch list is saved after EVERY batch, so an
    interruption loses at most the batch that was being sent at that moment."""
    batches = read_batches(run_dir)
    for start in range(0, len(requests), batch_size):
        part = requests.iloc[start:start + batch_size]
        batch_id = provider.submit(system, part)
        batches.append({"batch_id": batch_id, "submitted_at": now(), "collected_at": None,
                        "thread_ids": part["thread_id"].tolist(), "request_hashes": part["request_hash"].tolist()})
        write_batches(run_dir, batches)
        print(f"  sent batch {batch_id} with {len(part):,} threads")


def collect(provider, run_dir):
    """Fetch the answers of every batch that is finished and not collected yet. The
    answers go to the cache first; only then is the batch marked as collected. If the
    script stops in between, the next run fetches the batch again and stores the same
    answers once more, which does no harm."""
    batches = read_batches(run_dir)
    for batch in batches:
        if batch["collected_at"] is not None:
            continue
        answers = provider.fetch(batch["batch_id"])
        if answers is None:
            print(f"  batch {batch['batch_id']} is still running")
            continue
        hash_of_thread = dict(zip(batch["thread_ids"], batch["request_hashes"]))
        for answer in answers:
            answer["request_hash"] = hash_of_thread[answer["thread_id"]]
            answer["label"] = parse_label(answer["answer"]) if answer["status"] == "answered" else None
            answer["batch_id"], answer["collected_at"] = batch["batch_id"], now()
        append_to_cache(run_dir, answers)
        batch["collected_at"] = now()
        write_batches(run_dir, batches)
        print(f"  collected batch {batch['batch_id']}: {len(answers):,} answers")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_env_file():
    """Read KEY=value lines from the file .env in the project folder into the environment
    (only keys that are not set yet). The file is git-ignored; its values are never printed."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


class AnthropicBatches:
    """The Message Batches API of Anthropic (asynchronous, half the standard price).
    Needs the package `anthropic` and credentials in the environment (ANTHROPIC_API_KEY);
    the key is never written in this project. NOT RUN YET: no real call has been made."""

    def __init__(self, model):
        import anthropic      # imported here, so the rest of the script works without the package
        self.anthropic = anthropic
        load_env_file()
        self.client = anthropic.Anthropic()
        self.model = model

    def parameters(self, system, user):
        """The request for one thread. No temperature: the current Claude models do not
        accept one. A stored answer is never asked again, so the labels stay the same."""
        system_block = {"type": "text", "text": system}
        if LLM_CACHE_SYSTEM_PROMPT:     # the same text for every thread: store it in the prompt cache
            system_block["cache_control"] = {"type": "ephemeral"}       # 5-minute entries
        parameters = {"model": self.model["model_id"], "max_tokens": int(self.model["max_tokens"]),
                      "system": [system_block], "messages": [{"role": "user", "content": user}],
                      "output_config": {"effort": LLM_EFFORT}}
        if self.model["thinking"] in ["disabled", "between_tools"]:     # the two ways to switch thinking off
            parameters["thinking"] = {"type": self.model["thinking"]}
        return parameters

    def submit(self, system, requests):
        from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
        from anthropic.types.messages.batch_create_params import Request
        batch = self.call(lambda: self.client.messages.batches.create(requests=[
            Request(custom_id=f"thread-{row.thread_id}",
                    params=MessageCreateParamsNonStreaming(**self.parameters(system, row.user)))
            for row in requests.itertuples()]))
        return batch.id

    def fetch(self, batch_id):
        if self.call(lambda: self.client.messages.batches.retrieve(batch_id)).processing_status != "ended":
            return None
        answers = []
        for result in self.call(lambda: list(self.client.messages.batches.results(batch_id))):
            answer = {"thread_id": int(result.custom_id.removeprefix("thread-")), "status": result.result.type,
                      "answer": None, "model": None, "input_tokens": None, "output_tokens": None,
                      "cache_read_tokens": None, "cache_write_tokens": None, "detail": None}
            if result.result.type == "succeeded":
                message = result.result.message
                answer["model"] = message.model
                answer["input_tokens"] = message.usage.input_tokens
                answer["output_tokens"] = message.usage.output_tokens
                # input_tokens counts only the tokens that were neither read from nor written to the cache
                answer["cache_read_tokens"] = message.usage.cache_read_input_tokens or 0
                answer["cache_write_tokens"] = message.usage.cache_creation_input_tokens or 0
                if message.stop_reason == "refusal":       # the model declined to answer
                    answer["status"] = "refused"
                    answer["detail"] = message.stop_details.category if message.stop_details else None
                else:
                    answer["status"] = "answered"
                    answer["answer"] = next((block.text for block in message.content if block.type == "text"), "")
                    answer["detail"] = message.stop_reason
            elif result.result.type == "errored":
                answer["status"], answer["detail"] = "error", result.result.error.type
            else:                                           # canceled or expired
                answer["status"] = "error"
                answer["detail"] = result.result.type
            answers.append(answer)
        return answers

    def call(self, function):
        """Run one API call and stop with a clear message when it fails. What was sent
        before is already saved, so the script can simply be started again."""
        try:
            return function()
        except self.anthropic.AuthenticationError:
            sys.exit("The API key was not accepted. Check ANTHROPIC_API_KEY.")
        except self.anthropic.RateLimitError:
            sys.exit("Rate limit reached. Wait and run the script again; it continues where it stopped.")
        except self.anthropic.APIStatusError as error:
            sys.exit(f"The API returned an error ({error.status_code}): {error.message}")
        except self.anthropic.APIConnectionError:
            sys.exit("No connection to the API. Run the script again; it continues where it stopped.")


class OfflineStandIn:
    """Takes the place of the API in tests: no network, no cost. A batch is 'still
    running' at the first fetch and finished at the second. The answers are made up from
    the thread id: mostly labels, sometimes a refusal or a sentence that is not a label."""

    def __init__(self, run_dir):
        self.folder = run_dir / "offline_batches"
        self.folder.mkdir(parents=True, exist_ok=True)

    def submit(self, system, requests):
        batch_id = f"offline-{len(list(self.folder.glob('*.json'))) + 1}"
        (self.folder / f"{batch_id}.json").write_text(
            json.dumps({"thread_ids": requests["thread_id"].tolist(), "fetches": 0}), encoding="utf-8")
        return batch_id

    def fetch(self, batch_id):
        path = self.folder / f"{batch_id}.json"
        batch = json.loads(path.read_text(encoding="utf-8"))
        batch["fetches"] += 1
        path.write_text(json.dumps(batch), encoding="utf-8")
        if batch["fetches"] < 2:
            return None
        answers = []
        for thread_id in batch["thread_ids"]:
            number = int(hashlib.sha256(str(thread_id).encode()).hexdigest(), 16) % 20
            answer = {"thread_id": thread_id, "status": "answered", "answer": THREAD_LABELS[number % 4],
                      "model": "offline-stand-in", "input_tokens": 0, "output_tokens": 0,
                      "cache_read_tokens": 0, "cache_write_tokens": 0, "detail": None}
            if number == 0:
                answer.update(status="refused", answer=None, detail="made up")
            elif number == 1:
                answer["answer"] = "I think this post is about crime."
            answers.append(answer)
        return answers


# ---------------------------------------------------------------------------
# Tables: labels and cost
# ---------------------------------------------------------------------------
# Prompt-cache prices as a share of the normal input price (Anthropic, 5-minute entries).
CACHE_READ_FACTOR, CACHE_WRITE_FACTOR = 0.1, 1.25


def batch_costs(cache, model):
    """Per batch: answers, cache hits, tokens and cost at the batch price, from the token
    counts the API returned. One row per batch, plus a total row."""
    entries = pd.DataFrame([entry for entry in cache.values() if entry.get("batch_id")])
    for column in ["cache_read_tokens", "cache_write_tokens"]:
        entries[column] = entries.get(column, 0)
    entries = entries.fillna({"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0})
    rows = []
    for batch_id, part in list(entries.groupby("batch_id", sort=False)) + [("total", entries)]:
        tokens = {name: int(part[name].sum()) for name in
                  ["input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens"]}
        dollars_standard = (model["input_usd_per_mtok"] * (tokens["input_tokens"]
                                                          + CACHE_READ_FACTOR * tokens["cache_read_tokens"]
                                                          + CACHE_WRITE_FACTOR * tokens["cache_write_tokens"])
                            + model["output_usd_per_mtok"] * tokens["output_tokens"]) / 1e6
        rows.append({"batch": batch_id, "answers": len(part),
                     "cache hits %": f"{100 * (part['cache_read_tokens'] > 0).mean():.1f}",
                     **{name.replace("_", " "): f"{value:,}" for name, value in tokens.items()},
                     "cost $ (batch price)": f"{dollars_standard * model['batch_price_factor']:.4f}"})
    return pd.DataFrame(rows)


def label_table(requests, cache, fallback_tiers=None):
    """thread_id, label and tier for the requests that have a stored answer:
      - a thread labelled 'unclear' gets tier 'unknown', never crime;
      - a thread without a valid label (refused, error, not one of the four labels) gets
        its provisional subforum tier from `fallback_tiers` ({thread_id: tier}).
    The column `tier_source` says where each tier comes from: 'llm' or 'provisional fallback'."""
    rows = []
    for thread_id, wanted_hash in zip(requests["thread_id"], requests["request_hash"]):
        entry = cache.get(thread_id)
        if entry is not None and entry["request_hash"] == wanted_hash:
            rows.append({"thread_id": thread_id, "status": entry["status"], "label": entry["label"],
                         "input_tokens": entry["input_tokens"], "output_tokens": entry["output_tokens"],
                         # answers stored before caching was added have no cache counts: 0
                         "cache_read_tokens": entry.get("cache_read_tokens") or 0,
                         "cache_write_tokens": entry.get("cache_write_tokens") or 0})
    labels = pd.DataFrame(rows, columns=["thread_id", "status", "label", "input_tokens", "output_tokens",
                                         "cache_read_tokens", "cache_write_tokens"])
    labels["tier"] = labels["label"].replace("unclear", "unknown")
    labels["tier_source"] = "llm"
    no_label = labels["label"].isna()
    if fallback_tiers is not None:
        labels.loc[no_label, "tier"] = labels.loc[no_label, "thread_id"].map(fallback_tiers)
        labels.loc[no_label, "tier_source"] = "provisional fallback"
    return labels


def provisional_tiers():
    """{thread_id: tier} from the provisional subforum tiers (Step 2a), the fallback for
    threads the LLM does not label."""
    tiers = pd.read_parquet(interim_dir("provisional") / "thread_tiers.parquet")
    return dict(zip(tiers["topic_id"], tiers["tier"]))


def input_tokens_of(requests, system, characters_per_token):
    """Estimated input tokens of a set of requests, without prompt caching: the user part
    (forum text) at `characters_per_token`, the system text at LLM_SYSTEM_CHARS_PER_TOKEN."""
    return (requests["user"].str.len().sum() / characters_per_token
            + len(requests) * len(system) / LLM_SYSTEM_CHARS_PER_TOKEN)


def estimate_cost(n_threads, input_tokens, model):
    """Estimated output tokens and cost in US dollars (standard and batch price) of
    labelling n_threads threads with input_tokens input tokens in total."""
    output_tokens = n_threads * model["assumed_output_tokens"]
    standard = (input_tokens * model["input_usd_per_mtok"] + output_tokens * model["output_usd_per_mtok"]) / 1e6
    return input_tokens, output_tokens, standard, standard * model["batch_price_factor"]


def dollars(amount):
    """Amount in US dollars as text; amounts under one dollar get four decimals."""
    return f"{amount:,.2f}" if amount >= 1 else f"{amount:.4f}"


def dry_run(models, system, template):
    """Tokens and cost per candidate model, for gold round 2 and for all threads. No API call."""
    rows = []
    for scope, name in [("round2", "gold round 2"), ("all", "all threads")]:
        threads = load_threads(scope)
        requests = build_requests(threads, system, template, "dry-run")
        n_threads = len(requests)
        tokens_in = input_tokens_of(requests, system, LLM_CHARS_PER_TOKEN)
        print(f"{name}: {n_threads:,} threads, about {tokens_in:,.0f} input tokens without caching")
        for key, model in models.iterrows():
            tokens_in, tokens_out, standard, batch = estimate_cost(
                n_threads, input_tokens_of(requests, system, LLM_CHARS_PER_TOKEN), model)
            _, _, _, batch_cautious = estimate_cost(
                n_threads, input_tokens_of(requests, system, LLM_CHARS_PER_TOKEN_CAUTIOUS), model)
            rows.append({"threads": name, "model": key, "input tokens": f"{tokens_in:,.0f}",
                         "output tokens": f"{tokens_out:,.0f}", "batch $": dollars(batch),
                         "batch $, cautious": dollars(batch_cautious), "no batch $": dollars(standard)})
    estimate = pd.DataFrame(rows)
    prices = models.reset_index()[["key", "provider", "input_usd_per_mtok", "output_usd_per_mtok",
                                   "assumed_output_tokens", "temperature_0", "price_checked", "note"]]
    lines = ["# Estimated cost of the LLM thread labels (Step 2)", "",
             "Written by `src/02b_llm_label.py --dry-run`. No API call was made. Prompt "
             f"`thread_label_{LLM_PROMPT_VERSION}`, texts cut at {LABEL_TEXT_MAX_CHARS:,} characters, masking "
             f"version {LABEL_TEXT_VERSION}.", "",
             df_to_markdown(estimate), "",
             f"- Tokens are estimated, not counted, without prompt caching: forum text at "
             f"{LLM_CHARS_PER_TOKEN:g} characters per token (cautious column: {LLM_CHARS_PER_TOKEN_CAUTIOUS:g}), "
             f"the system prompt at {LLM_SYSTEM_CHARS_PER_TOKEN:g}; both measured on claude-haiku-5-5 runs. "
             f"With caching, see `02f_llm_eval.py --project-full-run`.",
             "- Output tokens are an assumption per model (`assumed_output_tokens`): about 10 for a "
             "one-word answer, more for a model whose reasoning cannot be switched off. Replace it by the "
             "measured number after the round-2 run.",
             "- 'batch' is the price through the provider's batch service (half the standard price).",
             "- Prices in US dollars per million tokens, from `config/llm_models.csv`. Check them on the "
             "provider's price page before a run.", "",
             df_to_markdown(prices), ""]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "llm_cost_estimate.md").write_text("\n".join(lines), encoding="utf-8")
    print(estimate.to_string(index=False))
    print("Done. No API call was made. Report: results/llm_cost_estimate.md")


# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Step 2: thread labels from a language model")
    parser.add_argument("--dry-run", action="store_true", help="estimate tokens and cost; no API call")
    parser.add_argument("--model", help="key of a model in config/llm_models.csv")
    parser.add_argument("--scope", choices=SCOPES, default="round2", help="which threads (default: round2)")
    parser.add_argument("--limit", type=int, help="only the first N threads of the scope (for a trial)")
    parser.add_argument("--submit", action="store_true", help="send what has no answer yet (preview without --confirm)")
    parser.add_argument("--confirm", action="store_true", help="with --submit: really send")
    parser.add_argument("--collect", action="store_true", help="fetch the answers of finished batches")
    parser.add_argument("--retry-failed", action="store_true", help="send threads again whose answer was no label")
    parser.add_argument("--offline-test", action="store_true", help="use a stand-in instead of the API")
    parser.add_argument("--batch-size", type=int, default=LLM_BATCH_SIZE)
    parser.add_argument("--max-batches", type=int,
                        help="send at most this many batches now (the rest stays 'to send')")
    parser.add_argument("--prompt", default=LLM_PROMPT_VERSION,
                        help=f"prompt version in config/prompts (default {LLM_PROMPT_VERSION})")
    args = parser.parse_args()

    models = pd.read_csv(LLM_MODELS_CSV).set_index("key")
    system, template = load_prompt(args.prompt)
    if args.dry_run:
        dry_run(models, system, template)
        return
    if args.model not in models.index:
        sys.exit(f"--model must be one of {list(models.index)} (config/llm_models.csv)")
    model = models.loc[args.model]

    # Offline tests get their own folder, so made-up answers can never mix with real ones.
    run_name = "offline-test" if args.offline_test else args.model
    run_dir = LLM_DIR / f"{run_name}__{args.prompt}"
    if args.submit and args.confirm:
        run_dir.mkdir(parents=True, exist_ok=True)      # only a run that sends something needs the folder

    threads = load_threads(args.scope, args.limit)
    requests = build_requests(threads, system, template, model["model_id"])
    check_nothing_private_left(requests)

    def provider():
        if args.offline_test:
            return OfflineStandIn(run_dir)
        if model["provider"] != "anthropic":
            sys.exit(f"Sending to provider '{model['provider']}' is not written yet. The dry run covers it.")
        return AnthropicBatches(model)

    if args.collect:
        collect(provider(), run_dir)
    answered, waiting, to_send = split_work(requests, read_cache(run_dir), read_batches(run_dir), args.retry_failed)

    if args.submit:
        part = requests[to_send]
        if args.max_batches is not None:          # send only the first batch(es) now
            part = part.head(args.max_batches * args.batch_size)
        _, _, _, cost = estimate_cost(len(part), input_tokens_of(part, system, LLM_CHARS_PER_TOKEN), model)
        print(f"To send: {len(part):,} threads to {run_name} in {-(-len(part) // args.batch_size)} batch(es), "
              f"estimated ${dollars(cost)} through the batch service without prompt caching "
              f"(02f_llm_eval.py --project-full-run gives the estimate with the measured cache hit rate).")
        if len(part) > 0 and not args.confirm:
            print("Nothing was sent. Add --confirm to send.")
        elif len(part) > 0:
            submit(part, system, provider(), run_dir, args.batch_size)
        answered, waiting, to_send = split_work(requests, read_cache(run_dir), read_batches(run_dir),
                                                args.retry_failed)

    # ---- Status and labels -----------------------------------------------------------------
    labels = label_table(requests, read_cache(run_dir), provisional_tiers())
    print(f"{args.scope}, {run_name}: {len(requests):,} threads | answered {int(answered.sum()):,} | "
          f"waiting in a batch {int(waiting.sum()):,} | still to send {int(to_send.sum()):,}")
    if len(labels) > 0:
        labels.to_parquet(run_dir / f"thread_labels_{args.scope}.parquet", index=False)
        counts = labels["label"].fillna("no label: " + labels["status"]).value_counts()
        print("Stored answers: " + ", ".join(f"{name} {count:,}" for name, count in counts.items()))
        print(f"Threads labelled unclear (tier unknown): {int((labels['label'] == 'unclear').sum()):,}")
        fallback = labels[labels["tier_source"] == "provisional fallback"]
        print(f"Threads without a valid label, given their provisional subforum tier: {len(fallback):,}"
              + (" (" + ", ".join(f"{tier} {n}" for tier, n in fallback["tier"].value_counts().items()) + ")"
                 if len(fallback) else ""))
        if args.scope == "all" and not args.offline_test:
            write_run_report(labels, read_cache(run_dir), model, args, answered, waiting, to_send)


def write_run_report(labels, cache, model, args, answered, waiting, to_send):
    """results/llm_run_all_<model>.md: progress, cost and cache hits per batch, label and
    tier counts, refusals with their fallback tiers (counts only, no post text)."""
    costs = batch_costs(cache, model)
    label_counts = labels["label"].fillna("no label").value_counts().rename_axis("label").reset_index(name="threads")
    tier_counts = (labels.groupby(["tier_source", "tier"]).size().reset_index(name="threads"))
    no_label = labels[labels["tier_source"] == "provisional fallback"]
    lines = [f"# LLM thread labels, all threads: {args.model}, prompt {args.prompt} (Step 2)", "",
             f"Written by `src/02b_llm_label.py --scope all`. Threads: answered {int(answered.sum()):,}, "
             f"waiting in a batch {int(waiting.sum()):,}, still to send {int(to_send.sum()):,}.", "",
             "## Cost and prompt-cache hits per batch", "",
             "From the token counts the API returned; batch price, cache reads at "
             f"{CACHE_READ_FACTOR:g} and cache writes at {CACHE_WRITE_FACTOR:g} times the input price. The gold "
             "rounds (200 threads) are included.", "",
             df_to_markdown(costs), "",
             "## Labels", "", df_to_markdown(label_counts), "",
             f"- Threads labelled unclear (tier unknown): {int((labels['label'] == 'unclear').sum()):,}.",
             f"- Threads without a valid label (refused, error, not a label): {len(no_label):,}; they get their "
             f"provisional subforum tier.", "",
             "## Tiers and where they come from", "", df_to_markdown(tier_counts), ""]
    if len(no_label):
        reasons = no_label.groupby(["status", "tier"]).size().reset_index(name="threads")
        lines += ["## Threads without a valid label, by reason and fallback tier", "", df_to_markdown(reasons), ""]
    (RESULTS_DIR / f"llm_run_all_{args.model}.md").write_text("\n".join(lines), encoding="utf-8")
    print(costs.to_string(index=False))


if __name__ == "__main__":
    main()
