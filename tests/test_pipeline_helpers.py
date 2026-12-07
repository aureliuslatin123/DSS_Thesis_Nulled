"""Tests for the helpers added in Phase 2. Run with:  pytest"""

import importlib.util
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from mappings import in_window
from utils import connect, update_report

SRC = Path(__file__).resolve().parents[1] / "src"


def load_script(file_name):
    """Import a script whose name starts with a digit (e.g. 04_labels.py)."""
    spec = importlib.util.spec_from_file_location("script", SRC / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_in_window_is_half_open():
    con = connect()
    condition = in_window("d", date(2015, 2, 1), date(2015, 7, 1))
    inside = con.execute(f"SELECT {condition} FROM (SELECT TIMESTAMP '2015-02-01 00:00:00' AS d)").fetchone()[0]
    last_second = con.execute(f"SELECT {condition} FROM (SELECT TIMESTAMP '2015-06-30 23:59:59' AS d)").fetchone()[0]
    at_end = con.execute(f"SELECT {condition} FROM (SELECT TIMESTAMP '2015-07-01 00:00:00' AS d)").fetchone()[0]
    assert inside and last_second       # the start is part of the window
    assert not at_end                   # the end (the cut-off) is not


def test_update_report_replaces_only_its_own_section(tmp_path):
    path = tmp_path / "report.md"
    update_report(path, ["# Title"], "04 labels", ["labels v1", ""])
    update_report(path, ["# Title"], "03 timelines", ["timelines", ""])
    update_report(path, ["# Title"], "04 labels", ["labels v2", ""])
    text = path.read_text(encoding="utf-8")
    assert "labels v2" in text and "labels v1" not in text
    assert "timelines" in text
    assert text.index("timelines") < text.index("labels v2")    # sorted by step
    assert text.count("# Title") == 1


def test_trajectory_mean_change_slope():
    import trajectories as features
    nan = np.nan
    values = np.array([[1.0, 2.0, 3.0, 4.0, 5.0],     # all months observed, rises by 1 per month
                       [2.0, 0.0, 1.0, 5.0, 2.0],     # all months observed, irregular
                       [nan, nan, 2.0, 4.0, 6.0],     # joined in month 3
                       [nan, nan, nan, nan, 5.0]])    # joined in the last month
    mean, change, slope = features.trajectory(values)
    assert np.allclose(mean, [3.0, 2.0, 4.0, 5.0])
    # change = mean(months 4-5) - mean(months 1-2); missing when months 1-2 are not observed
    assert np.allclose(change[:2], [4.5 - 1.5, 3.5 - 1.0]) and np.isnan(change[2:]).all()
    # with 5 observed months the slope is the slope formula: sum (t-3)(m-mean) / 10
    t = np.arange(1, 6)
    for row in [0, 1]:
        assert np.isclose(slope[row], ((t - 3) * (values[row] - values[row].mean())).sum() / 10)
    assert np.isclose(slope[2], 2.0)       # OLS over the three observed months
    assert np.isnan(slope[3])              # one observed month: no slope


def test_weekly_and_time_to_features_stop_at_the_cutoff():
    features = load_script("05_features.py")
    cutoff = pd.Timestamp("2015-07-01")
    user_ids = np.array([1, 2])
    tenure_start = pd.Series(pd.to_datetime(["2015-06-01", "2015-06-20"]), index=[1, 2])
    # User 1: 30 days before the cut-off = 4 complete weeks. Week 5 is not complete and
    # holds 99 posts that must not be used. User 2: 11 days = 1 complete week.
    panel = pd.DataFrame({"user_id": [1, 1, 1, 1, 1, 2], "week": [1, 2, 3, 4, 5, 1],
                          "n_posts": [0, 1, 2, 3, 99, 4]})
    for column in features.COUNT_COLUMNS:
        if column not in panel:
            panel[column] = 0
    weekly, n_weeks = features.weekly_features(user_ids, panel, tenure_start, cutoff)
    assert list(n_weeks) == [4, 1]
    expected = np.log1p([0, 1, 2, 3])
    assert np.isclose(weekly.loc[0, "beh_wk_posts_mean"], expected.mean())
    assert np.isclose(weekly.loc[0, "beh_wk_posts_slope"], np.polyfit([1, 2, 3, 4], expected, 1)[0])
    assert np.isclose(weekly.loc[1, "beh_wk_posts_mean"], np.log1p(4))
    assert np.isnan(weekly.loc[1, "beh_wk_posts_slope"])        # fewer than 3 observed weeks

    firsts = pd.DataFrame({
        "user_id": [1, 2], "tenure_start": tenure_start.to_numpy(),
        "first_grey_post_date": pd.to_datetime(["2015-06-04", "2015-07-03"]),   # user 2: after the cut-off
        "first_thread_date": pd.to_datetime([None, "2015-06-21"]),               # user 1: never
        "posts_first_days": [5, 7]})
    time_to = features.time_to_features(user_ids, firsts, cutoff)
    assert time_to.loc[0, "beh_tt_days_to_first_grey"] == 3.0
    assert np.isnan(time_to.loc[1, "beh_tt_days_to_first_grey"])     # happened after the cut-off
    assert np.isnan(time_to.loc[0, "beh_tt_days_to_first_thread"]) and time_to.loc[1, "beh_tt_days_to_first_thread"] == 1.0
    column = f"beh_tt_posts_first_{features.FIRST_DAYS}d"
    assert np.isclose(time_to.loc[0, column], np.log1p(5))
    assert np.isnan(time_to.loc[1, column])                          # joined less than 14 days before


def test_prepare_label_text_and_spreadsheet_safe():
    from label_text import prepare_label_text
    from utils import spreadsheet_safe
    text = "selling at http://shop.example/x?id=1 or www.example.org, mail me: some.one@mail.com now"
    assert prepare_label_text(text, 500) == "selling at _URL_ or _URL_ mail me: _EMAIL_ now"
    cut = prepare_label_text("a" * 50, 10)
    assert cut == "a" * 10 + " [...]"
    assert prepare_label_text(None, 10) == ""
    assert spreadsheet_safe("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert spreadsheet_safe("normal text") == "normal text"


def test_label_text_masks_logins_and_chat_contacts():
    from label_text import prepare_label_text

    def masked(text):
        return prepare_label_text(text, 5000)
    # Logins (all made up): a list, one pair with spaces, and the "Username/Password" form.
    assert masked("[hide]anna@mail.com:Secret1 bob77:hunter2 carl:qwerty[/hide]") == "[hide]_CREDENTIAL_ x 3[/hide]"
    assert masked("free account [hide]player_one : dragon99[/hide]") == "free account [hide]_CREDENTIAL_[/hide]"
    assert masked("Username: anna Password: s3cret enjoy") == "_CREDENTIAL_ enjoy"
    assert masked("mail anna@mail.com for it") == "mail _EMAIL_ for it"          # an address alone is no login
    assert masked("anna@msn.com:Secret1 bob77:hunter2:level30") == "_CREDENTIAL_ x 2"
    assert masked("anna@mail.com Secret1 bob@mail.com hunter2") == "_CREDENTIAL_ x 2"
    assert masked("virtual: $3 and plastic: $5") == "virtual: $3 and plastic: $5"
    # Not logins: label words, search operators, times, a word:value without a digit.
    for text in ["Price: 15usd", "Version:1.0.0.8", "inurl:index.php?id=1 intext:shop2015",
                 "meet at 10:30 tomorrow", "note:important"]:
        assert masked(text) == text, text
    # IP addresses: with a port, a proxy with its login, a list, one on its own.
    assert masked("proxies: 1.2.3.4:8080 5.6.7.8:3128 9.9.9.9:80:bob:secret1") == "proxies: _IP_ x 3"
    assert masked("ban 192.168.10.25, 10.20.30.40 please") == "ban _IP_ x 2 please"
    assert masked("my server is 192.168.10.25 now") == "my server is _IP_ now"
    for text in ["Tool v6.12.10.25 released", "update 1.0.0.8 is out", "ratio 3.5 to 1"]:
        assert masked(text) == text, text                                      # version numbers stay
    # An address without a full domain, alone and with a password behind it.
    assert masked("write to anna@mailservice or call") == "write to _EMAIL_ or call"
    assert masked("anna@mailservice:Secret1 bob@mailservice:hunter2") == "_CREDENTIAL_ x 2"
    # Chat contacts.
    assert masked("add me on skype: cool.guy_99 for trades") == "add me on skype: _HANDLE_ for trades"
    assert masked("contact: skype; cool.guy for more") == "contact: skype; _HANDLE_ for more"
    assert masked("ICQ 123456789") == "ICQ _HANDLE_"
    assert masked("my skype id coolguy, add me") == "my skype id _HANDLE_, add me"
    assert masked("on Skype (cool_guy)") == "on Skype (_HANDLE_)"
    assert masked("my discord is gamer#1234") == "my discord is _HANDLE_"
    for text in ["a Skype resolver tool", "how to hack any Skype account. It is easy"]:
        assert masked(text) == text, text
    # Earlier versions of the masking can still be rebuilt, to check the files of a round.
    text = "bob77:hunter2 on skype: cool.guy_99 from 192.168.10.25"
    assert prepare_label_text(text, 5000, version=1) == text
    assert prepare_label_text(text, 5000, version=2) == "_CREDENTIAL_ on skype: _HANDLE_ from 192.168.10.25"
    assert prepare_label_text(text, 5000, version=3) == "_CREDENTIAL_ on skype: _HANDLE_ from _IP_"


def test_annotator_agreement(tmp_path):
    from sklearn.metrics import cohen_kappa_score
    import gold
    agreement = load_script("02c_gold_agreement.py")
    # Worked example with 50 items: 35 with the same label, so p_o = 0.70.
    # A: 25 crime, 25 benign. B: 30 crime, 20 benign. p_e = 0.5*0.6 + 0.5*0.4 = 0.50.
    labels_a = ["crime"] * 25 + ["benign"] * 25
    labels_b = ["crime"] * 20 + ["benign"] * 5 + ["crime"] * 10 + ["benign"] * 15
    assert np.isclose(agreement.cohen_kappa(labels_a, labels_b), (0.70 - 0.50) / (1 - 0.50))
    # Same answer as scikit-learn, also with all four labels in use.
    rng = np.random.default_rng(0)
    four_a = rng.choice(agreement.THREAD_LABELS, size=200)
    four_b = np.where(rng.random(200) < 0.6, four_a, rng.choice(agreement.THREAD_LABELS, size=200))
    assert np.isclose(agreement.cohen_kappa(four_a, four_b), cohen_kappa_score(four_a, four_b))
    assert agreement.cohen_kappa(four_a, four_a) == 1.0
    low, high = agreement.kappa_interval(four_a, four_b)
    assert low < agreement.cohen_kappa(four_a, four_b) < high

    matrix = agreement.confusion_matrix(labels_a, labels_b)
    assert matrix.loc["crime", "crime"] == 20 and matrix.loc["crime", "benign"] == 5
    assert matrix.loc["benign", "crime"] == 10 and matrix.loc["benign", "benign"] == 15
    assert matrix.loc["total B", "total A"] == 50 and matrix.loc["grey", "total A"] == 0

    # A file saved by Excel with ';' between the columns, labels with capitals and spaces.
    path = tmp_path / "annotator.csv"
    path.write_text("item_id;subforum;title;text;label;comment\n"
                    "2;Lounge;hello;\"two\nlines; one cell\"; Grey ;\n"
                    "1;Lounge;hi;text;CRIME;sure\n"
                    "3;Lounge;hey;text;;\n"
                    "4;Lounge;yo;text;criminal;\n", encoding="utf-8-sig")
    sheet = gold.read_annotations(path)
    assert list(sheet["item_id"]) == [1, 2, 3, 4]
    assert list(sheet["label"]) == ["crime", "grey", "", "criminal"]
    problems = gold.label_problems(sheet, "A", expected_ids=[1, 2, 3, 4])
    assert len(problems) == 2                       # item 3 has no label, item 4 a wrong one
    assert "[3]" in problems[0] and "item 4" in problems[1]
    assert gold.label_problems(sheet.iloc[:2], "A", expected_ids=[1, 2]) == []

    # A documented correction replaces an entry that is not a label (item 4: 'criminal').
    corrections = pd.DataFrame({"annotator": ["A", "B"], "item_id": [4, 1],
                                "entered_label": ["criminal", "x"], "corrected_label": ["crime", "grey"]})
    corrected = gold.apply_corrections(sheet, "A", corrections)     # the row for B is not used
    assert list(corrected["label"]) == ["crime", "grey", "", "crime"]
    assert list(sheet["label"]) == ["crime", "grey", "", "criminal"]      # the input is not changed
    # A valid label (item 1: 'crime') can never be changed this way.
    not_allowed = pd.DataFrame({"annotator": ["A"], "item_id": [1],
                                "entered_label": ["crime"], "corrected_label": ["grey"]})
    try:
        gold.apply_corrections(sheet, "A", not_allowed)
        assert False, "changing a valid label must stop the script"
    except SystemExit:
        pass

    # Only a changed subforum, title or text is reported; a rewritten line end is not.
    original = sheet[["item_id", "subforum", "title", "text"]].copy()
    assert gold.content_problems(sheet, "A", original) == []
    original.loc[1, "text"] = "two\r\nlines; one cell"
    assert gold.content_problems(sheet, "A", original) == []
    original.loc[2, "text"] = "another text"
    problems = gold.content_problems(sheet, "A", original)
    assert len(problems) == 1 and "'text'" in problems[0] and "[3]" in problems[0]


def test_gold_rounds_have_their_own_files_and_draw():
    from config import GOLD_SAMPLE_SIZE, SEED, TIERS, gold_paths
    # Round 1 keeps the file names it was created with; round 2 gets its own.
    assert gold_paths(1)["A"].name == "gold_sample_annotator_A.csv"
    assert gold_paths(2)["A"].name == "gold_sample_round2_annotator_A.csv"
    assert set(gold_paths(1).values()).isdisjoint(gold_paths(2).values())

    sampler = load_script("02b_gold_sample.py")
    candidates = pd.DataFrame({"thread_id": np.arange(400), "stratum": np.repeat(TIERS, 100)})
    first = sampler.draw_sample(candidates, SEED)
    assert len(first) == GOLD_SAMPLE_SIZE and list(first["item_id"]) == list(range(1, GOLD_SAMPLE_SIZE + 1))
    assert (first["stratum"].value_counts() == GOLD_SAMPLE_SIZE // len(TIERS)).all()
    assert list(first["thread_id"]) == list(sampler.draw_sample(candidates, SEED)["thread_id"])   # fixed seed
    # A later round draws only from threads that were not used before.
    remaining = candidates[~candidates["thread_id"].isin(first["thread_id"])]
    second = sampler.draw_sample(remaining, SEED + 1)
    assert not second["thread_id"].isin(first["thread_id"]).any()


def test_gold_set_from_agreed_and_resolved_items():
    gold_set = load_script("02d_gold_set.py")
    # Four items: A and B agree on items 1 and 3 and differ on items 2 and 4.
    both = pd.DataFrame({"item_id": [1, 2, 3, 4], "thread_id": [11, 12, 13, 14],
                         "subforum": "Lounge", "title": "title", "text": ["a", "b", "c", "d"],
                         "label_A": ["crime", "grey", "benign", "unclear"],
                         "label_B": ["crime", "crime", "benign", "grey"],
                         "stratum": ["crime", "grey", "benign", "unknown"]})
    both["same"] = both["label_A"] == both["label_B"]
    resolved = pd.DataFrame({"item_id": [2, 4], "subforum": "Lounge", "title": "title", "text": ["b", "d"],
                             "label_A": ["grey", "unclear"], "label_B": ["crime", "grey"],
                             "final_label": ["crime", "benign"], "resolution_note": ["sells a tool", ""]})
    assert gold_set.resolved_problems(both, resolved) == []
    gold = gold_set.build_gold_set(both, resolved)
    assert list(gold["gold_label"]) == ["crime", "crime", "benign", "benign"]
    assert list(gold["source"]) == ["agreed", "resolved", "agreed", "resolved"]
    assert list(gold["resolution_note"]) == ["", "sells a tool", "", ""]

    # A later relabel changes the gold label, keeps the first one, and adds its note.
    relabels = pd.DataFrame({"item_id": [4, 1], "old_label": ["benign", "crime"],
                             "new_label": ["grey", "crime"], "note": ["rule 8", "reason revised"]})
    revised = gold_set.apply_relabels(gold, relabels)
    assert list(revised["gold_label"]) == ["crime", "crime", "benign", "grey"]
    assert list(revised["first_gold_label"]) == ["crime", "crime", "benign", "benign"]
    assert list(revised["relabel_note"]) == ["reason revised", "", "", "rule 8"]
    # It stops when the label before is not the label the item has.
    wrong = pd.DataFrame({"item_id": [3], "old_label": ["grey"], "new_label": ["crime"], "note": ["x"]})
    try:
        gold_set.apply_relabels(gold, wrong)
        assert False, "a relabel from the wrong label must stop the script"
    except SystemExit:
        pass

    # Each of these must be reported: no final label, a wrong one, a changed text,
    # a changed annotator label, a missing row.
    def problems_after(column, row, value):
        broken = resolved.copy()
        broken.loc[row, column] = value
        return gold_set.resolved_problems(both, broken)
    assert len(problems_after("final_label", 0, "")) == 1
    assert len(problems_after("final_label", 1, "archived")) == 1
    assert len(problems_after("text", 0, "other text")) == 1
    assert len(problems_after("label_B", 0, "benign")) == 1
    assert len(gold_set.resolved_problems(both, resolved.iloc[:1])) == 1


def test_llm_labelling_cache_and_resume(tmp_path):
    llm = load_script("02b_llm_label.py")
    # The label in an answer: exactly one of the four labels, else None.
    assert llm.parse_label(" Grey\n") == "grey" and llm.parse_label("'crime'.") == "crime"
    assert llm.parse_label("crime related") == "crime"
    assert llm.parse_label("I think this is crime") is None and llm.parse_label(None) is None

    system, template = "You label posts.", "Sub-forum: {subforum}\nPost Title: {title}\nPost Content: {text}"
    threads = pd.DataFrame({"thread_id": np.arange(1, 26), "subforum": "Lounge", "title": "a title",
                            "text": [f"text {{with braces}} {i}" for i in range(25)]})
    requests = llm.build_requests(threads, system, template, "model-x")
    assert requests["request_hash"].nunique() == 25 and "{with braces}" in requests.loc[0, "user"]

    def work():
        answered, waiting, to_send = llm.split_work(requests, llm.read_cache(tmp_path), llm.read_batches(tmp_path))
        return int(answered.sum()), int(waiting.sum()), int(to_send.sum())
    assert work() == (0, 0, 25)

    # An interruption while sending: the second batch fails. The first batch is on record.
    class FailsOnSecondBatch(llm.OfflineStandIn):
        def submit(self, system, part):
            if len(list(self.folder.glob("*.json"))) == 1:
                raise ConnectionError("made-up interruption")
            return super().submit(system, part)
    try:
        llm.submit(requests, system, FailsOnSecondBatch(tmp_path), tmp_path, batch_size=10)
        assert False, "the made-up interruption must stop the sending"
    except ConnectionError:
        pass
    assert work() == (0, 10, 15)

    # Resume: only the 15 threads that were not sent go out; nothing is sent twice.
    stand_in = llm.OfflineStandIn(tmp_path)
    _, _, to_send = llm.split_work(requests, llm.read_cache(tmp_path), llm.read_batches(tmp_path))
    llm.submit(requests[to_send], system, stand_in, tmp_path, batch_size=10)
    assert work() == (0, 25, 0)
    sent = [thread for batch in llm.read_batches(tmp_path) for thread in batch["thread_ids"]]
    assert sorted(sent) == list(range(1, 26))

    llm.collect(stand_in, tmp_path)           # first fetch: every batch is still running
    assert work() == (0, 25, 0)
    llm.collect(stand_in, tmp_path)           # second fetch: finished
    assert work() == (25, 0, 0)
    llm.collect(stand_in, tmp_path)           # nothing left to collect, nothing stored twice
    assert len((tmp_path / "cache.jsonl").read_text(encoding="utf-8").splitlines()) == 25

    labels = llm.label_table(requests, llm.read_cache(tmp_path))
    assert len(labels) == 25 and set(labels["label"].dropna()) <= set(llm.THREAD_LABELS)
    assert (labels.loc[labels["label"] == "unclear", "tier"] == "unknown").all()      # never crime
    assert (labels.loc[labels["label"] == "crime", "tier"] == "crime").all()
    # A thread without a valid label gets its provisional subforum tier, marked as fallback.
    with_fallback = llm.label_table(requests, llm.read_cache(tmp_path), {t: "grey" for t in range(1, 26)})
    no_label = with_fallback["label"].isna()
    assert (with_fallback.loc[no_label, "tier"] == "grey").all()
    assert (with_fallback.loc[no_label, "tier_source"] == "provisional fallback").all()
    assert (with_fallback.loc[~no_label, "tier_source"] == "llm").all()
    # Answers without a label are kept and not sent again, unless asked for.
    n_failed = int(labels["label"].isna().sum())
    _, _, again = llm.split_work(requests, llm.read_cache(tmp_path), llm.read_batches(tmp_path), retry_failed=True)
    assert int(again.sum()) == n_failed

    # Another prompt (or text, or model) is another request: the stored answers do not count.
    changed = llm.build_requests(threads, system + " Be strict.", template, "model-x")
    answered, _, to_send = llm.split_work(changed, llm.read_cache(tmp_path), llm.read_batches(tmp_path))
    assert int(answered.sum()) == 0 and int(to_send.sum()) == 25

    # Cost: 1,000 threads with 1M input tokens in total.
    model = pd.Series({"assumed_output_tokens": 10, "input_usd_per_mtok": 2.0, "output_usd_per_mtok": 8.0,
                       "batch_price_factor": 0.5})
    tokens_in, tokens_out, standard, batch = llm.estimate_cost(1000, 1_000_000, model)
    assert (tokens_in, tokens_out) == (1_000_000, 10_000)
    assert np.isclose(standard, 2.0 + 0.08) and np.isclose(batch, 1.04)


def test_label_variants():
    labels = load_script("04_labels.py")
    # Five crime-active users: posts, threads started, replies, repliers, PM in-degree.
    crime_active = pd.DataFrame({
        "user_id":        [1, 2, 3, 4, 5],
        "crime_posts":    [1, 3, 5, 9, 40],
        "crime_threads":  [0, 0, 1, 2, 6],
        "crime_replies":  [0, 0, 2, 30, 400],
        "crime_repliers": [0, 0, 2, 4, 90],
        "pm_in_crime":    [0, 0, 0, 1, 12]})
    limits = labels.percentile_limits(crime_active)
    cohort = labels.add_label_variants(crime_active.copy(), limits)
    by_user = cohort.set_index("user_id")
    assert list(by_user["y_entry"]) == [False, True, True, True, True]         # 3 or more crime posts
    assert list(by_user["y_provider"]) == [False, False, True, True, True]     # entrant with a thread
    assert list(by_user["y_provider_r3"]) == [False, False, False, True, True]
    assert list(by_user["y_provider_r5"]) == [False, False, False, False, True]
    # Every key actor and every provider is an entrant.
    for column in [c for c in cohort.columns if c.startswith("y_")]:
        assert (cohort[column] <= cohort["y_entry"]).all(), column
    # One PM from a crime-active peer is not enough on its own (user 4 has exactly one).
    assert not by_user.loc[2, "y_provider_or_pm_hub"]
    assert by_user.loc[5, "y_provider_or_pm_hub"]


def test_phase4_helpers():
    models = load_script("06c_tuned_models.py")
    # The F1 threshold is the score at which F1 is highest.
    y = np.array([0, 0, 0, 1, 1, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.4, 0.6, 0.65, 0.7, 0.9])
    assert models.best_f1_threshold(y, scores) == 0.4      # F1 = 0.8 from here on up
    # The MLP learns a simple rule and keeps the scikit-learn interface.
    from mlp import TorchMLP
    rng = np.random.default_rng(0)
    X = rng.normal(size=(3000, 3)).astype(np.float32)
    target = (X[:, 0] > 0.8).astype(int)
    mlp = TorchMLP(hidden_units=16, max_epochs=30, random_state=0).fit(X, target)
    probabilities = mlp.predict_proba(X)
    assert probabilities.shape == (3000, 2) and np.allclose(probabilities.sum(axis=1), 1)
    # Judged on ranking (AUPRC), as the models are; chance would be the prevalence (about 0.2).
    from sklearn.metrics import average_precision_score
    assert average_precision_score(target, probabilities[:, 1]) > 0.9
    # Percentile ranks: a value of 0 and users outside the network stay 0.
    sna = load_script("05c_features_sna.py")
    ranks = sna.percentile_rank({1: 0.0, 2: 0.5, 3: 1.0}, np.array([1, 2, 3, 4]))
    assert list(ranks) == [0.0, 0.5, 1.0, 0.0]
