"""Tests for the helper functions. Run with:  pytest"""

import numpy as np

import config
from utils import sample_user_ids, strip_html, unescape


def test_strip_html_removes_tags_and_decodes_entities():
    assert strip_html("<p>Hello <strong>world</strong> &amp; all</p>") == "Hello world & all"


def test_strip_html_removes_quoted_text():
    raw = '<blockquote class="ipsBlockquote"><p>someone else said this</p></blockquote><p>my reply</p>'
    assert strip_html(raw) == "my reply"


def test_strip_html_collapses_whitespace_and_handles_missing():
    assert strip_html("line one<br>\n\n   line two") == "line one line two"
    assert strip_html("plain text") == "plain text"
    assert strip_html(None) == ""


def test_unescape():
    assert unescape("J&#097;v&#097;script") == "Javascript"
    assert unescape(None) is None


def test_sample_user_ids_is_reproducible():
    ids = np.arange(1, 1001)
    first = sample_user_ids(ids, 0.1)
    second = sample_user_ids(ids[::-1], 0.1)      # other input order, same result
    assert len(first) == 100
    assert np.array_equal(first, second)
    assert len(set(first)) == 100                 # no user drawn twice


def test_config_windows():
    config.check_config()
    c1, c2 = config.RUNS["c1"], config.RUNS["c2"]
    # Feature windows are half-open and end at the cut-off, so no feature date reaches it (leakage rule).
    assert c1["feature_end"] <= c1["cutoff"] and c2["feature_end"] <= c2["cutoff"]
    # Train labels end before the test label window starts.
    assert c1["label_end"] <= c2["label_start"]
