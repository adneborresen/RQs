"""What the language model is told, and what it is not."""
import re

import pytest

from rq2 import dsl, hidden, llm, search


@pytest.fixture(scope="module")
def run():
    r = search.Run("llm-hidden", 1, search.SUITES["pilot"](1))
    r.spend([{"rule": x, "how": "mutation", "parents": [2, 99], "reason": "", "improves": ["hot"], "expected": 0.31}
             for x in ("age * size / (hits + 1)", "age + gap", "res / 0", "max(", "age * 2", "gap / size", "res - age", "hits")])
    return r


def test_hidden_prompt_names_nothing(run):
    text = hidden.prompt(run)
    assert not hidden.TELLING.search(text)
    assert "u * x / (w + 1)" in text
    assert not re.search(r"\b(age|res|hits|size|gap)\b", text)
    hidden.schema()


def test_names_are_translated_back():
    rule = "if(hits > 2, age * (size + 32), min(res, gap))"
    assert hidden.reveal(hidden.hide(rule)) == rule
    with pytest.raises(dsl.RuleError):  # the real names are not known to this arm
        dsl.parse(hidden.reveal("age + u"))


def test_no_feedback_prompt_shows_no_result(run):
    run.method, before = llm.BLIND, run.method
    try:
        text = llm.prompt(run)
    finally:
        run.method = before
    for a in run.attempts:
        if a["status"] == "ok":
            assert f"{100 * a['omr']:.2f}" not in text
    assert "duplicate" not in text and "wasted:" not in text and "invalid:" not in text


def test_failed_attempts_are_counted(run):
    status = [a["status"] for a in run.attempts[8:]]
    assert status == ["ok", "ok", "duplicate", "invalid", "duplicate", "ok", "ok", "ok"]
    assert len(run.attempts) == 16
