"""The runs with the smaller model: how LRU-SP is recognised, that both models got the same first prompts, and that the report fits the counts."""
import json
import types

import numpy as np
import pytest

from rq2 import engine, search, smaller


@pytest.mark.parametrize("rule, constants", [
    ("age * size / (hits + 1)", (0, 1)), ("size * age / (hits + 0.2)", (0, 0.2)), ("age * (size + 28) / (hits + 1)", (28, 1)),
    ("age * (1 + size / 128) / (1 + hits)", (128, 1)), ("7 * age * (size + 100) / (2 * hits + 1)", (100, 0.5)),
    ("age * size", None), ("res * size / (hits + 1)", None), ("size / (hits + 1)", None), ("age * size / hits", None),
    ("age * age * size / (res * (hits + 1))", None), ("if(hits, age * size / (hits + 1), 8 * age * size)", None), ("age * size / (hits + res / age)", None),
    ("age * size / (min(hits, 20) + 1)", None), ("age * max(size, 50) / (hits + 1)", None), ("age * size +", None)])
def test_lru_sp(rule, constants):
    found = smaller.lru_sp(rule)
    assert found is None if constants is None else found == pytest.approx(constants, abs=1e-3)


@pytest.mark.parametrize("rules, refined", [(["age * size / (hits + 1)", "size"], False), (["age * (size + 30) / (hits + 1)"], True), (["age * size / (hits + 0.2)"], True), (["age"], False)])
def test_refined_at_once(rules, refined):
    assert smaller.refined_at_once({"attempts": [{"round": 0, "rule": "age * (size + 5) / (hits + 1)"}, *({"round": 1, "rule": r} for r in rules)]}) is refined


@pytest.mark.parametrize("rule, evened, less, spared", [
    ("age * size / (hits + 1)", 0, 0, 0), ("age * (size + 100) / (hits + 1)", 1, 0, 0), ("age * size / (hits + 0.3)", 0, 1, 0),
    ("age * size * (1 + 8 * (hits < 1)) / (hits + 1)", 0, 1, 0), ("age * (size + 64) / (1 + 8 * hits)", 1, 1, 0),
    ("if(hits, size * age / (hits + 1), 1000000000 + size)", 0, 1, 0), ("age * res * size / (gap * (hits + 1))", 0, 0, 0),
    ("if((hits < 1) * (age < 2000), 1, age * size / (hits + 1))", 0, 0, 1)])
def test_with_property(rule, evened, less, spared):
    first, second = smaller.REFINED.values()
    count = lambda *t: smaller.with_property([rule], *t)  # noqa: E731
    assert (count(first), count(second), count(first, second), count(smaller.SPARED)) == (evened, less, max(evened, less), spared)


@pytest.mark.parametrize("rule, factor", [
    ("age * size / (hits + 1)", None), ("age * size / (hits + 0.25)", 5), ("age * size * (1 + 8 * (hits < 1)) / (hits + 1)", 18), ("if(hits, age, 1e9 + age)", 9e3), ("age * size / (hits * hits + 1)", None)])
def test_discount(rule, factor):
    """2 in LRU-SP. A higher factor means that an object without a hit leaves earlier than there."""
    found = smaller.discount(rule)
    assert found is None if factor is None else found == pytest.approx(factor, rel=0.02) if factor < 1000 else found > smaller.ALWAYS_FIRST


def test_discounted():
    """Counted against LRU-SP with the same sampling seed; starting rules, wasted attempts and other ideas are left out."""
    attempt = lambda round_, rule, omr, status="ok": {"round": round_, "rule": rule, "omr": omr, "status": status}  # noqa: E731
    plain, mild, extreme = "age * size / (hits + 1)", "age * size / (hits + 0.25)", "if(hits, age, 1e9 + age)"
    first = {"seed": 1, "attempts": [attempt(0, mild, 0.1), attempt(1, plain, 0.4), attempt(1, extreme, 0.41), attempt(2, mild, 0.39), attempt(3, mild, 0.4), attempt(4, mild, 0.1, "duplicate")]}
    second = {"seed": 2, "attempts": [attempt(1, plain, 0.5), attempt(1, "size * age / (hits + 1)", 0.5), attempt(1, "size / (hits + 1) * age", 0.501), attempt(2, extreme, 0.45)]}
    published = smaller.formula({"a": [first], "b": [second]})
    assert published == {1: 0.4, 2: 0.5}
    assert smaller.discounted([first, second], published) == [(True, True, False), (False, False, True), (False, False, False), (False, True, True)]


def test_extra_from_feedback():
    """Known effects: feedback saves 10% of the smaller model's misses, 4% of the first one's."""
    rng = np.random.default_rng(5)
    base = rng.uniform(0.2, 0.6, 12)
    factor = {smaller.SMALL("llm-guided"): 0.9, smaller.SMALL("llm-no-feedback"): 1.0, "llm-guided": 0.96, "llm-no-feedback": 1.0}
    s = types.SimpleNamespace(source=np.array(["twitter"] * 12), matrix=lambda m, runs: factor[m] * np.tile(base, (len(runs), 1)))
    x = smaller.extra_from_feedback(s, samples=200)
    assert (x.value, x.low, x.high) == pytest.approx((-0.06, -0.06, -0.06))
    noise = {m: rng.normal(1, 0.05, (20, 12)) for m in factor}
    s.matrix = lambda m, runs: factor[m] * base * noise[m]
    x = smaller.extra_from_feedback(s, samples=2000)
    assert x.low < x.value < x.high and x.high - x.low > 0.01


def test_same_first_prompts():
    """Run i got the same first prompt from both models, and every later prompt shows the run's own results."""
    for arm in smaller.ARMS:
        for i in range(1, 21):
            old, new = (engine.ROOT / "results" / study / arm / f"run-{i:03d}" for study in ("development", "smaller"))
            assert (old / "round-1.prompt.md").read_text() == (new / "round-1.prompt.md").read_text()
            assert len(list(new.glob("round-*.prompt.md"))) == search.ROUNDS


def test_calls():
    """Four answers per run, each from one call that used nothing but the answer form."""
    for arm in smaller.ARMS:
        for d in smaller.archives()[smaller.SMALL(arm)]:
            calls = [a["call"] for a in d["attempts"] if a.get("call")]
            assert len(calls) == search.ROUNDS and all(c["tools"] == ["StructuredOutput"] and c["other_user_characters"] == 0 for c in calls)
    counted = json.loads((engine.ROOT / "data" / "model_calls.json").read_text())["smaller"]
    assert counted == {arm: {"started": 80, "answered": 80} for arm in smaller.ARMS}


def test_report():
    assert (smaller.OUT / "report.md").read_text() == smaller.write_up()
