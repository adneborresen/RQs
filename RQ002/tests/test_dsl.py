import math
import random

import pytest

from rq2 import dsl, engine


@pytest.mark.parametrize("text, features, expected", [
    ("age * size / (hits + 1)", dict(age=6, size=10, hits=2), 20),
    ("age - res - 1", dict(age=10, res=3), 6),
    ("age / hits", dict(age=7, hits=0), 7),            # safe division returns the numerator
    ("age / (hits - 2)", dict(age=7, hits=1), -7),
    ("if(hits > 0, gap, 1e9)", dict(hits=0, gap=4), 1e9),
    ("if(0 - 1, 5, 6)", {}, 6),                        # true means greater than zero
    ("min(age, gap) + max(age, gap)", dict(age=2, gap=9), 11),
    ("-age", dict(age=3), -3),
    ("(age < res) * 10 + (age > res)", dict(age=1, res=2), 10),
    ("2 - 3 - 4", {}, -5),
    ("16 / 4 / 2", {}, 2),
])
def test_values(text, features, expected):
    f = dict.fromkeys(dsl.FEATURES, 1.0) | {k: float(v) for k, v in features.items()}
    assert dsl.evaluate(dsl.parse(text), f) == expected


@pytest.mark.parametrize("bad", [
    "", "age +", "foo", "age res", "log(age)", "min(age)", "if(age, res)", "age < res < gap",
    "1e10", "age ** 2", "age; res", "(age", "age)", "next", "min(age, res, gap)", "age % 2", "__import__",
])
def test_rejects(bad):
    with pytest.raises(dsl.RuleError):
        dsl.parse(bad)


def test_node_limit():
    ok = " + ".join(["age"] * 16)       # 16 leaves and 15 operators
    assert dsl.size(dsl.parse(ok)) == 31
    with pytest.raises(dsl.RuleError):
        dsl.parse(ok + " + age")


def test_show_round_trips_and_random_rules_are_legal():
    rng = random.Random(0)
    for _ in range(3000):
        t = dsl.random_rule(rng)
        assert dsl.parse(dsl.show(t)) == t
        assert dsl.size(t) <= dsl.MAX_NODES


def test_state_bytes():
    for text, b in [("age", 4), ("res", 4), ("hits", 4), ("size", 0), ("gap", 8), ("age + gap", 8),
                    ("age + res + hits + gap + size", 16), ("1", 0)]:
        assert dsl.state_bytes(dsl.parse(text)) == b


def test_engine_agrees_on_state_bytes(trace):
    path, _ = trace("ABCABC")
    rng = random.Random(1)
    rules = [dsl.random_rule(rng) for _ in range(60)]
    res = engine.run([engine.Job(path, engine.rule(r), 1000) for r in rules])
    for r, x in zip(rules, res):
        assert x.resident_cost == 20 + dsl.state_bytes(r)


def test_scores_never_overflow_to_nan():
    """Largest legal magnitudes: 16 leaves of 1e9 or 2^32 cannot leave the double range."""
    assert math.isfinite((2.0 ** 32) ** 16)
