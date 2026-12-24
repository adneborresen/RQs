"""The tools that explain a rule: simplification ladder, example sequences, prediction table."""
import tempfile
from pathlib import Path

import pytest

from rq2 import dsl, engine, examples, explain, mechanisms, programs, report, suite as suites

PROGRAM = "priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); start: past / 2 + (away > 0); ghosts: 1.5"


def test_edits_are_legal_and_distinct():
    n = dsl.parse("age * (size + 32) / (hits + 0.25)")
    found = {dsl.show(x) for x in explain.tree_edits(n)}
    assert {"age * size / (hits + 0.25)", "age / (hits + 0.25)", "age * (size + 32)", "hits + 0.25", "age * (size + 30) / (hits + 0.25)", "age * (size + 32) / (hits + 0.2)"} <= found
    assert dsl.show(n) not in found
    p = programs.parse(PROGRAM)
    texts = {x.show() for x in explain._program_edits(p)}
    assert any("ghosts: 0" in t for t in texts) and any("start: 0" in t for t in texts)


def test_digits():
    assert [explain.digits(x) for x in (0.0, 1.0, 25.0, 0.25, 100000.0, 133120.0)] == [1, 1, 2, 2, 1, 5]
    assert explain.shorter(133120.0) == 133100.0 and explain.shorter(0.25) in (0.2, 0.3)


def test_ladder_drops_what_does_nothing():
    """`hits * 0` and the double size have no effect, so the first rung must be the plain rule."""
    s = suites.pilot("validation")
    s.cells = tuple(c for c in s.cells if c.trace.endswith("-201"))
    s.id, s._memo, s._memo_file = "test", {}, Path(tempfile.mkdtemp()) / "memo.jsonl"
    rungs = explain.ladder(explain.RULES, "age * (size + size) + hits * 0", s)
    assert rungs[1]["rule"] in ("age * size", "size * age")
    costs = [r["cost"] for r in rungs]
    assert costs == sorted(costs, reverse=True)


RENEWS = ("priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 80); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); "
          "start: if(gap * clock * (size + 48) < now * 1500000, min(past, 3) + 1, 0); ghosts: 2")


@pytest.mark.parametrize("candidate", ["age * (size + 100) / (hits + 0.3)", PROGRAM, RENEWS])
def test_examples_agree_with_the_engine(candidate, tmp_path):
    """replay() asserts on every eviction that the engine's victim has the extreme score shown in the table."""
    p = programs.policy(candidate) if candidate.startswith("priority") else engine.rule(candidate)
    base = engine.GDSF_FOOTPRINT
    for sign in (-1, 1):
        keys, sizes, budget, path = found = examples.find(p, base, sign, tmp_path)
        a, b = (examples.replay(x, keys, sizes, budget, path) for x in (p, base))
        assert sum(not x["hit"] for x in a) - sum(not x["hit"] for x in b) == sign
        for r in (a, b):  # the decisive victim is the only one with its score
            step = r[examples.split(a, b)]
            assert not step["tied"] and [v[-1] for v in step["before"][1].values()].count(step["before"][1][step["evicted"][0]][-1]) == 1
        text = examples.describe("title", ("finalist", "GDSF-footprint"), (p, base), found)
        assert "throws out" in text and "Misses in total" in text


def test_prediction_table():
    """A model that is always right about score and data set, against the same scores without insight."""
    names = [f"twitter-{i}" for i in range(4)]
    start = {"id": 1, "round": 0, "status": "ok", "omr": 0.5, "trace_omr": dict.fromkeys(names, 0.5)}
    def child(i, round_, best):
        t = {n: 0.5 - (0.04 if k == best else 0.01) for k, n in enumerate(names)}
        omr = sum(t.values()) / 4
        return {"id": i, "round": round_, "status": "ok", "omr": omr, "trace_omr": t, "parents": [1], "expected": omr, "improves": ["ABCD"[best]]}
    runs = [{"attempts": [start, child(2, 1, r % 4), child(3, 2, (r + 1) % 4)]} for r in range(4)]
    last = report.predictions(runs).splitlines()[-1].split("|")
    assert [c.strip() for c in last[1:4]] == ["all rounds", "8", "0.00"]
    assert last[7].strip() == "100%" and last[9].strip() == "25%"


def test_mechanisms_are_recognised_by_behaviour():
    def of(study, text):
        parse, points, tests = mechanisms.LANGUAGE[study]
        return [mechanisms.has(parse(text), test, points) for _, test in tests]
    lru_sp = of("development", "age * size / (hits + 1)")
    assert lru_sp == [True, False, True, False, False, False, False]
    assert lru_sp == of("development", "size / (hits + 1) * age * 2 + 0 * gap"), "the same rule in other words"
    assert of("development", "age / (age + 20000) * (size + 250) / (min(hits, 2 * res / age) + 0.5)") == [True, True, True, False, True, True, False]
    assert of("development", "age * size / (min(hits, 8) + if(age < 1300, 8, 0.2))") == [True, False, True, True, False, False, True]
    never_hit_last = of("development", "if(hits, size * age / (hits + 1), 1000000000 + size)")
    assert not never_hit_last[1], "sizes count in full once there is a hit"
    assert of("development", "age * age * size / (res * (hits + 1))")[4], "without a hit the age is the residence, so this protection does fade"
    seen = []
    mechanisms.has(dsl.parse("age"), lambda r, at: seen.extend([at, mechanisms.never_hit(at["age"])]), mechanisms.RULE_POINTS)
    for at in seen:  # only states that can occur
        assert at["age"] == at["res"] == at["gap"] if not at["hits"] else at["age"] + at["hits"] * at["gap"] == pytest.approx(at["res"])
    gdsf = of("extension", "priority: clock + (hits + 1) * 1000000 / size")
    assert gdsf == [True] + [False] * 10
    assert of("extension", PROGRAM) == [True, True, True, False, True, True, True, False, False, False, False]
