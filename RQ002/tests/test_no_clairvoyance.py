"""Every online policy must decide from the past alone: same prefix, same seed, same decisions."""
import json
import random

import pytest

from rq2 import dsl, engine, followup, select

RULES = [
    "age", "res", "0 - hits", "size", "gap", "0 - age", "0",
    "res * size / (hits + 1)",
    "if(hits > 0, age + gap, 2 * age) * size",
    "min(age, res / (hits + 1)) - max(gap, 3) * (size < 200)",
]
rng = random.Random(7)
RULES += [dsl.show(dsl.random_rule(rng)) for _ in range(20)]
POLICIES = list(engine.BASELINES.values()) + [
    engine.Policy("GDSF footprint", "gdsf", "footprint"),
    engine.Policy("GDSF insert-first", "gdsf", "insert_first"),
    engine.Policy("S3-FIFO paper", "s3fifo", "0.1,0.9,2,1"),
    engine.Policy("ARC unscaled", "arc", "unscaled"),
    engine.Policy("ARC as in libCacheSim", "arc", "libcachesim"),
] + [engine.rule(r) for r in RULES]
# The frozen policies of both studies, every tuned relative of the extension and the rule of the PolicySmith paper
FROZEN = {n: json.loads(select.frozen_path(n).read_text()) for n in ("development", "extension", "tuned-extension")}
POLICIES += [select.STUDIES[n].policy(FROZEN[n]["candidate"]["rule"]) for n in ("development", "extension")]
POLICIES += [engine.Policy(*(f["winner"][k] for k in ("name", "kind", "args"))) for f in FROZEN["tuned-extension"]["families"].values()]
POLICIES += [*followup.published().values(), engine.Policy("PolicySmith, Heuristic A", "policysmith", "1|0|1|2")]


def workload(rng, n, keys):
    w = [1 / (i + 1) for i in range(keys)]
    size = {k: rng.choice((40, 100, 250, 600)) for k in range(keys)}
    return [(k, size[k]) for k in rng.choices(range(keys), w, k=n)], size


@pytest.mark.parametrize("policy", POLICIES, ids=lambda p: p.name[:40])
def test_decisions_do_not_depend_on_the_ending(trace, policy):
    rng = random.Random(11)
    prefix, size = workload(rng, 1500, 200)
    reference = None
    for ending in range(8):
        tail_rng = random.Random(1000 + ending)
        kind = ending % 4
        if kind == 0:
            tail = [(k, size[k]) for k in tail_rng.choices(range(200), k=400)]
        elif kind == 1:  # only new objects
            tail = [(10_000 + ending * 1000 + i, tail_rng.choice((40, 600))) for i in range(400)]
        elif kind == 2:  # the prefix backwards
            tail = prefix[::-1][:400]
        else:  # one object over and over
            tail = [prefix[ending]] * 400
        path, names = trace(prefix + tail)
        _, log = engine.decision_log(path, policy, 9_000, seed=5)
        seen = [(t, names[k]) for t, k in log if t <= len(prefix)]
        assert seen, "the prefix must force evictions"
        if reference is None:
            reference = seen
        assert seen == reference


def test_the_hand_sequence_with_many_endings(trace):
    for policy in POLICIES:
        first = set()
        for seed in range(30):
            r = random.Random(seed)
            path, names = trace("ABAC" + "".join(r.choice("ABCDE") for _ in range(r.randrange(0, 12))))
            _, log = engine.decision_log(path, policy, 2, metadata=False, seed=3)
            first.add(tuple((t, names[k]) for t, k in log if t <= 4))
        assert len(first) == 1, policy.name


def test_the_oracle_does_fail_this_test(trace):
    """The check has teeth: a policy that reads the future is caught."""
    oracle = engine.Policy("oracle", "oracle", "8|dist")
    seen = set()
    for ending in ("AB", "BA", "AAAA", "BBBB"):
        path, names = trace("ABAC" + ending)
        _, log = engine.decision_log(path, oracle, 2, metadata=False)
        seen.add(tuple((t, names[k]) for t, k in log if t <= 4))
    assert len(seen) > 1
