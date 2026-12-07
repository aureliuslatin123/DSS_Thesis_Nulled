"""Step 2f - How well do the LLM labels match the gold labels of one annotation round? (no API)

Reads the labels that 02b_llm_label.py stored for the threads of a gold round and the
gold set of that round (02d_gold_set.py). With one prompt version it reports on that
version; with several (--prompt v1 v2) it puts them side by side. Report:
results/llm_eval_round<N>_<model>.md (counts only, no post text):

  - accuracy and macro-F1 over the four labels, with bootstrap confidence intervals,
  - crime vs not crime (the question that decides cohort and target): accuracy, and
    precision, recall and F1 of the crime class, with bootstrap confidence intervals,
  - the confusion matrix gold x LLM,
  - the items the LLM gets wrong (item id, subforum, gold label, LLM label),
  - refusals, answers that are not a label, and the number of 'unclear' answers,
  - the actual cost and the share of requests that read the system text from the cache,
  - with --project-full-run: the cost of all threads at that measured cache hit rate.

An answer without a label (refusal, error, not one of the four labels) counts as wrong.
An LLM "unclear" counts as correct only where the gold label is unclear.

Usage (from the project folder):
    python src/02f_llm_eval.py --round 1 --model claude-haiku-5-5 --prompt v1 v2 --project-full-run
"""

import argparse
import importlib.util
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_recall_fscore_support

from config import (BOOTSTRAP_B, CI_LEVEL, GOLD_ROUNDS, LLM_DIR, LLM_MODELS_CSV, LLM_PROMPT_VERSION, RESULTS_DIR,
                    SEED, SRC_DIR, THREAD_LABELS, gold_paths)
from utils import df_to_markdown

NO_LABEL = "no label"
# Reference: Hoheisel et al. (2026), GPT-4.1 against 100 posts labelled by four researchers
# (benign/grey/crime/unclear, Nulled.io). Reported in percent; the kind of F1 average is
# not stated in the parts of the paper we could retrieve.
HOHEISEL_ACCURACY, HOHEISEL_F1 = 0.830, 0.837
# Prompt-cache prices as a share of the normal input price (Anthropic, 5-minute entries).
CACHE_READ_FACTOR, CACHE_WRITE_FACTOR = 0.1, 1.25


def scores(gold, predicted):
    """Accuracy and macro-F1 over the four labels. An answer without a label is wrong:
    it is in no label's column, so it lowers the recall of its gold label."""
    accuracy = float(np.mean(gold == predicted))
    macro_f1 = f1_score(gold, predicted, labels=THREAD_LABELS, average="macro", zero_division=0)
    return accuracy, macro_f1


def bootstrap_interval(gold, predicted):
    """Bootstrap confidence intervals of accuracy and macro-F1: draw the items again."""
    rng = np.random.default_rng(SEED)
    results = []
    for _ in range(BOOTSTRAP_B):
        drawn = rng.integers(0, len(gold), size=len(gold))
        results.append(scores(gold[drawn], predicted[drawn]))
    tail = 100 * (1 - CI_LEVEL) / 2
    results = np.array(results)
    return [(np.percentile(results[:, i], tail), np.percentile(results[:, i], 100 - tail)) for i in range(2)]


def crime_scores(gold, predicted):
    """Crime vs not crime: accuracy, and precision, recall and F1 of the crime class.
    Benign, grey, unclear and answers without a label all count as 'not crime'."""
    gold_crime, llm_crime = gold == "crime", predicted == "crime"
    precision, recall, f1, _ = precision_recall_fscore_support(gold_crime, llm_crime, average="binary",
                                                               zero_division=0)
    return float(np.mean(gold_crime == llm_crime)), precision, recall, f1


def crime_intervals(gold, predicted):
    """Bootstrap confidence intervals of the four crime-vs-not-crime numbers."""
    rng = np.random.default_rng(SEED)
    results = np.array([crime_scores(gold[drawn], predicted[drawn])
                        for drawn in (rng.integers(0, len(gold), size=len(gold)) for _ in range(BOOTSTRAP_B))])
    tail = 100 * (1 - CI_LEVEL) / 2
    return [(np.percentile(results[:, i], tail), np.percentile(results[:, i], 100 - tail)) for i in range(4)]


def dollars(tokens_in, tokens_read, tokens_write, tokens_out, model):
    """Cost in US dollars at the batch price, with cache reads and writes."""
    input_price = model["input_usd_per_mtok"] / 1e6
    standard = (input_price * (tokens_in + CACHE_READ_FACTOR * tokens_read + CACHE_WRITE_FACTOR * tokens_write)
                + model["output_usd_per_mtok"] / 1e6 * tokens_out)
    return standard * model["batch_price_factor"]


def evaluate(round_number, model_key, model, prompt):
    """All results of one prompt version on one gold round."""
    run_dir = LLM_DIR / f"{model_key}__{prompt}"
    labels_path = run_dir / f"thread_labels_round{round_number}.parquet"
    if not labels_path.exists():
        sys.exit(f"{labels_path} not found. Run 02b_llm_label.py --scope round{round_number} --prompt {prompt} first.")
    llm = pd.read_parquet(labels_path)
    for column in ["cache_read_tokens", "cache_write_tokens"]:      # absent in files written before caching
        if column not in llm:
            llm[column] = 0
    gold = pd.read_csv(gold_paths(round_number)["gold_set"], encoding="utf-8-sig", dtype={"gold_label": str})
    both = gold[["item_id", "thread_id", "subforum", "gold_label"]].merge(llm, on="thread_id", how="left")
    if both["status"].isna().any():
        sys.exit(f"{int(both['status'].isna().sum())} gold items have no {prompt} answer yet. Collect the batch first.")
    both["llm_label"] = both["label"].fillna(NO_LABEL)

    y_gold, y_llm = both["gold_label"].to_numpy(), both["llm_label"].to_numpy()
    accuracy, macro_f1 = scores(y_gold, y_llm)
    intervals = bootstrap_interval(y_gold, y_llm)
    tokens = {name: int(both[name].fillna(0).sum())
              for name in ["input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens"]}
    return {"prompt": prompt, "both": both, "y_gold": y_gold, "y_llm": y_llm,
            "accuracy": accuracy, "macro_f1": macro_f1, "intervals": intervals, "tokens": tokens,
            "weighted_f1": f1_score(y_gold, y_llm, labels=THREAD_LABELS, average="weighted", zero_division=0),
            "crime": crime_scores(y_gold, y_llm), "crime_intervals": crime_intervals(y_gold, y_llm),
            "cost": dollars(tokens["input_tokens"], tokens["cache_read_tokens"], tokens["cache_write_tokens"],
                            tokens["output_tokens"], model),
            "cache_hits": int((both["cache_read_tokens"].fillna(0) > 0).sum()),
            "cache_writes": int((both["cache_write_tokens"].fillna(0) > 0).sum()),
            "refused": int((both["status"] == "refused").sum()),
            "not_a_label": int(((both["status"] == "answered") & both["label"].isna()).sum()),
            "unclear": int((y_llm == "unclear").sum()),
            "crime_found": int(((y_gold == "crime") & (y_llm == "crime")).sum()),
            "false_crime": int(((y_gold != "crime") & (y_llm == "crime")).sum())}


def confusion(result):
    both = result["both"]
    columns = THREAD_LABELS + ([NO_LABEL] if (both["llm_label"] == NO_LABEL).any() else [])
    matrix = pd.crosstab(both["gold_label"], both["llm_label"]).reindex(index=THREAD_LABELS, columns=columns,
                                                                       fill_value=0)
    matrix["total gold"] = matrix.sum(axis=1)
    matrix.loc["total LLM"] = matrix.sum(axis=0)
    return matrix.reset_index().rename(columns={"gold_label": "gold \\ LLM"})


def project_full_run(result, model, prompt):
    """Cost of all threads with this prompt, at the cache hit rate measured on the gold round.

    Per request the tokens are: the system text S (the same for every thread) and the
    user part U (sub-forum, title, post). S is known from any request that read or wrote
    the cache. U per character is taken from the gold round and applied to all threads."""
    both = result["both"].copy()
    cached = both["cache_read_tokens"].fillna(0) + both["cache_write_tokens"].fillna(0)
    if (cached == 0).all():
        return None, "No request read or wrote the cache, so the size of the system text is unknown."
    system_tokens = int(cached[cached > 0].median())
    user_tokens = both["input_tokens"].fillna(0) - np.where(cached > 0, 0, system_tokens)

    spec = importlib.util.spec_from_file_location("llm", SRC_DIR / "02b_llm_label.py")
    llm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(llm)
    gold_threads = llm.load_threads(f"round{result['both'].attrs.get('round', 1)}")
    all_threads = llm.load_threads("all")

    def characters(threads):
        return int((threads["subforum"].str.len() + threads["title"].str.len() + threads["text"].str.len()).sum())
    tokens_per_character = float(user_tokens.sum()) / characters(gold_threads)
    n_all = len(all_threads)
    user_all = characters(all_threads) * tokens_per_character
    output_all = n_all * result["tokens"]["output_tokens"] / len(both)

    rows = []
    hit = result["cache_hits"] / len(both)
    write = result["cache_writes"] / len(both)
    for name, h, w in [("measured on the gold round", hit, write),
                       ("no cache hits (every request writes)", 0.0, 1.0),
                       ("no caching at all", 0.0, 0.0)]:
        plain = n_all * system_tokens * (1 - h - w) + user_all
        cost = dollars(plain, n_all * system_tokens * h, n_all * system_tokens * w, output_all, model)
        rows.append({"cache assumption": name, "requests reading the cache %": f"{100 * h:.0f}",
                     "requests writing the cache %": f"{100 * w:.0f}", "batch $": f"{cost:,.2f}"})
    note = (f"{n_all:,} threads; system text {system_tokens:,} tokens per request; user part "
            f"{1 / tokens_per_character:.2f} characters per token (measured on the gold round); "
            f"{result['tokens']['output_tokens'] / len(both):.1f} output tokens per answer.")
    return pd.DataFrame(rows), note


def main():
    parser = argparse.ArgumentParser(description="Step 2f: LLM labels against a gold round")
    parser.add_argument("--round", type=int, required=True, choices=list(GOLD_ROUNDS))
    parser.add_argument("--model", required=True, help="key of a model in config/llm_models.csv")
    parser.add_argument("--prompt", nargs="+", default=[LLM_PROMPT_VERSION], help="one or more prompt versions")
    parser.add_argument("--project-full-run", action="store_true",
                        help="also project the cost of all threads for the last prompt version (slow)")
    args = parser.parse_args()

    model = pd.read_csv(LLM_MODELS_CSV).set_index("key").loc[args.model]
    results = [evaluate(args.round, args.model, model, prompt) for prompt in args.prompt]
    for result in results:
        result["both"].attrs["round"] = args.round

    def interval(result, i):
        low, high = result["intervals"][i]
        return f"({low:.3f} to {high:.3f})"
    summary = pd.DataFrame([{
        "prompt": r["prompt"],
        "accuracy (95% CI)": f"{r['accuracy']:.3f} {interval(r, 0)}",
        "macro-F1 (95% CI)": f"{r['macro_f1']:.3f} {interval(r, 1)}",
        "crime found": f"{r['crime_found']} of {int((r['y_gold'] == 'crime').sum())}",
        "false crime": r["false_crime"],
        "unclear answers": r["unclear"],
        "errors": int((r["y_gold"] != r["y_llm"]).sum()),
        "refused": r["refused"], "not a label": r["not_a_label"],
        "cache hits": f"{r['cache_hits']} of {len(r['both'])}",
        "cost $": f"{r['cost']:.4f}"} for r in results])
    crime_names = ["accuracy", "precision (crime)", "recall (crime)", "F1 (crime)"]
    crime_block = pd.DataFrame([{"prompt": r["prompt"], **{
        name: f"{value:.3f} ({low:.3f} to {high:.3f})"
        for name, value, (low, high) in zip(crime_names, r["crime"], r["crime_intervals"])}} for r in results])
    per_label = pd.DataFrame({"label": THREAD_LABELS,
                              "gold items": [int((results[0]["y_gold"] == label).sum()) for label in THREAD_LABELS]})
    for r in results:
        per_label[f"{r['prompt']} items"] = [int((r["y_llm"] == label).sum()) for label in THREAD_LABELS]
        per_label[f"{r['prompt']} F1"] = [f"{f:.2f}" for f in f1_score(r["y_gold"], r["y_llm"], labels=THREAD_LABELS,
                                                                      average=None, zero_division=0)]

    # Items wrong under any of the prompt versions, with each version's label.
    errors = results[0]["both"][["item_id", "subforum", "gold_label"]].copy()
    for r in results:
        errors[r["prompt"]] = r["both"]["llm_label"].to_numpy()
    wrong_any = np.zeros(len(errors), dtype=bool)
    for r in results:
        wrong_any |= errors[r["prompt"]].to_numpy() != errors["gold_label"].to_numpy()
    errors = errors[wrong_any].sort_values(["gold_label", "item_id"]).rename(columns={"gold_label": "gold"})

    last = results[-1]
    lines = [f"# LLM labels against gold round {args.round} ({GOLD_ROUNDS[args.round]}): {args.model} (Step 2)", "",
             f"Written by `src/02f_llm_eval.py --round {args.round} --model {args.model} --prompt "
             f"{' '.join(args.prompt)}`. Model `{model['model_id']}`, latest masking version, sent through the "
             f"batch service. {len(last['both'])} items; gold labels after the revision under guide v2. "
             f"Bootstrap: {BOOTSTRAP_B:,} resamples of the items, seed {SEED}.", "",
             df_to_markdown(summary), "",
             "- An answer without a label counts as wrong; an LLM 'unclear' is correct only where gold is unclear.",
             f"- 'Cache hits': requests that read the system text from the prompt cache. Cost at the batch price, "
             f"cache reads at {CACHE_READ_FACTOR:g} and cache writes at {CACHE_WRITE_FACTOR:g} times the input price.",
             f"- Round {args.round} is the {GOLD_ROUNDS[args.round]}." + (
                 " It was used to write guide v2 and prompt v2, so these numbers are for developing the prompt "
                 "and are not the reported LLM accuracy (that comes from round 2)." if args.round == 1 else ""), "",
             "## Next to Hoheisel et al. (2026)", "",
             df_to_markdown(pd.DataFrame(
                 [{"source": f"this thesis, prompt {r['prompt']}, {model['model_id']}, gold round {args.round}",
                   "accuracy": f"{r['accuracy']:.3f} {interval(r, 0)}",
                   "F1": f"{r['macro_f1']:.3f} {interval(r, 1)} (macro); {r['weighted_f1']:.3f} (weighted)"}
                  for r in results]
                 + [{"source": "Hoheisel et al. (2026), GPT-4.1, 100 posts, four researchers",
                     "accuracy": f"{HOHEISEL_ACCURACY:.3f}", "F1": f"{HOHEISEL_F1:.3f} (average not stated)"}])), "",
             "Not directly comparable: different posts, gold set, model and prompt (theirs also receives a "
             "summary of the replies); their F1 may be a weighted average, which is usually higher than macro-F1 "
             "when a label is rare.", "",
             "## Crime vs not crime", "",
             "Benign, grey and unclear together are 'not crime', as are answers without a label. This is the "
             "question that decides the cohort (no crime posts before the cut-off) and the target (entry into "
             "crime threads). 95% bootstrap intervals in brackets.", "",
             df_to_markdown(crime_block), "",
             "## Per label", "", df_to_markdown(per_label), ""]
    for r in results:
        lines += [f"## Confusion matrix, prompt {r['prompt']} (rows: gold, columns: LLM)", "",
                  df_to_markdown(confusion(r)), ""]
    lines += ["## Items wrong under at least one prompt version", "",
              f"{len(errors)} items. Item ids refer to `data/interim/gold/gold_set_round{args.round}.csv`.", "",
              df_to_markdown(errors), ""]
    if args.project_full_run:
        projection, note = project_full_run(last, model, last["prompt"])
        lines += [f"## Projected cost of all threads with prompt {last['prompt']}", "", note, ""]
        if projection is not None:
            lines += [df_to_markdown(projection), "",
                      "The hit rate was measured on a batch of 100 requests; in batches of 10,000 it can be "
                      "different, because hits inside a batch are not guaranteed.", ""]
            print(projection.to_string(index=False))
        print(note)
    out_path = RESULTS_DIR / f"llm_eval_round{args.round}_{args.model}.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(summary.to_string(index=False))
    print("\nCrime vs not crime:\n" + crime_block.to_string(index=False))
    for r in results:
        print(f"\nprompt {r['prompt']}:\n{confusion(r).to_string(index=False)}")
    print(f"Done. Report: {out_path}")


if __name__ == "__main__":
    main()
