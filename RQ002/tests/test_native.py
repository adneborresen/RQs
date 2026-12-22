"""The native caches make the same decisions as the simulator and use the bytes they are charged."""
import random

import pytest

from rq2 import dsl, engine, native, suite as suites, traces

RULES = {
    "Sampled LRU": "age",
    "size only": "size",
    "all five": "if(age > 50 * gap, 2, 1) * age * (size + 32) / (min(hits, 15) * (res - age) / res + 0.1)",
    "gap without hits": "max(gap, age) - 0.5 * gap",
    "constants and max": "max(3, min(hits, 7)) - age / (gap - gap)",
}
EXACT = {"FIFO", "CLOCK", "LRU", "SIEVE", *RULES}


def varied_sizes(path):
    """Zipf popularity with random sizes, so that GDSF priorities rarely tie."""
    rng = random.Random(5)
    size = [rng.randint(20, 4000) for _ in range(5000)]
    keys = rng.choices(range(5000), weights=[1 / (r + 1) ** 0.8 for r in range(5000)], k=60_000)
    return traces.write(path, keys, [size[k] for k in keys])


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    f = varied_sizes(tmp_path_factory.mktemp("trace") / "varied.rqt")
    cells = [c for c in suites.pilot("validation").cells if c.trace.endswith("-201")]
    cells.append(suites.Cell("varied", "varied", str(f), traces.sha256(f), 1_000_000, 10_000))
    named = engine.BASELINES | {engine.GDSF_FOOTPRINT.name: engine.GDSF_FOOTPRINT}
    policies = {n: named[n] for n in native.COMPILED} | {n: engine.rule(r) for n, r in RULES.items()}
    out = native.measure(cells, policies, limit=0, repeats=1, core=0, directory=tmp_path_factory.mktemp("native"))
    assert len(out[0]) == len(cells) * len(policies)
    return out


def test_same_misses_as_the_simulator(measured):
    timings, expected = measured
    for t in timings:
        want = expected[t.trace, t.budget, t.policy]
        if t.policy in EXACT:
            assert t.misses == want, t
        elif t.trace.endswith("varied.rqt"):
            # S3-FIFO has an approximate ghost table and GDSF another order among equal
            # priorities. With equal sizes that order decides a lot, so the pilot is no test.
            assert abs(t.misses - want) <= 0.01 * want, t


def test_tables_have_the_charged_size(measured):
    links = {"FIFO": 24, "CLOCK": 24, "LRU": 28, "SIEVE": 28, "GDSF": 40, "GDSF-footprint": 40}
    for t in measured[0]:
        if t.policy == "S3-FIFO":  # 24 per entry and room for as many ghosts
            assert t.table_bytes <= 32 * t.objects + 64
            continue
        per_object = links.get(t.policy) or 20 + dsl.state_bytes(dsl.parse(RULES[t.policy]))
        assert t.table_bytes == per_object * t.objects, t


def test_rpn_round_trip():
    for r in RULES.values():
        assert native.node_of(engine.rule(r)) == dsl.parse(r)
