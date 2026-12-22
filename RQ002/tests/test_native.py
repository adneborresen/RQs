"""The native caches make the same decisions as the simulator and use the bytes they are charged."""
import random

import pytest

from rq2 import dsl, engine, native, programs, suite as suites, traces

RULES = {
    "Sampled LRU": "age",
    "size only": "size",
    "all five": "if(age > 50 * gap, 2, 1) * age * (size + 32) / (min(hits, 15) * (res - age) / res + 0.1)",
    "gap without hits": "max(gap, age) - 0.5 * gap",
    "constants and max": "max(3, min(hits, 7)) - age / (gap - gap)",
}
PROGRAMS = {
    "program: LRU": "priority: now",
    "program: GDSF": "priority: clock + (hits + 1) * 1000000 / size",
    "program: CLOCK": "priority: if(hit, prev, now); renew: 0",
    "program: CLOCK by size": "priority: clock + 1000000 / (size + 40); renew: hits / 2",
    "program: ghosts": "priority: clock + if(hits, min(hits, 9) + 1, 0.6) * 1000000 / (size + 40); "
                       "start: past / 2 + (away > 0) * 5 / (1 + away * clock / now * size / 1000000); ghosts: 1",
    "program: all fields": "priority: now - min(gap, res) + 1000 * hits; renew: hits / 2 - (gap > 9000); start: past; ghosts: 2",
}
MORE = {"all five, 16 residents": ("all five", 16), "size only, 32 residents": ("size only", 32)}  # name -> rule, residents per eviction
EXACT = {"FIFO", "CLOCK", "LRU", "SIEVE", "program: LRU", *RULES, *MORE}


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
    policies |= {n: programs.policy(p) for n, p in PROGRAMS.items()} | {n: engine.rule(RULES[r], k=k) for n, (r, k) in MORE.items()}
    out = native.measure(cells, policies, limit=0, repeats=1, core=0, directory=tmp_path_factory.mktemp("native"), fixed=tuple(policies))
    assert len(out[0]) == 2 * len(cells) * len(policies)
    return out


def test_same_misses_as_the_simulator(measured):
    timings, expected = measured
    for t in timings:
        if t.fixed:
            continue
        want = expected[t.trace, t.budget, t.policy]
        if t.policy in EXACT:
            assert t.misses == want, t
        elif t.trace.endswith("varied.rqt"):
            # S3-FIFO and programs with ghosts have an approximate ghost table; GDSF and programs
            # another order among equal priorities. With equal sizes that order decides a lot,
            # so the pilot is no test for them.
            assert abs(t.misses - want) <= 0.01 * want, t


def test_an_object_that_needs_the_room_of_all_ghosts(tmp_path):
    """The table of evicted keys alone keeps the last object out, although no resident is left."""
    f = traces.write(tmp_path / "ghosts.rqt", [*range(100), 100, *range(100, 110)], [100] * 100 + [8000] + [8000] + [100] * 9)
    cell = suites.Cell("ghosts", "ghosts", str(f), traces.sha256(f), 8192, 0)
    policies = {"S3-FIFO": engine.BASELINES["S3-FIFO"], "ghosts": programs.policy(PROGRAMS["program: ghosts"])}
    timings, expected = native.measure([cell], policies, limit=0, repeats=1, core=0, directory=tmp_path / "native")
    assert {t.policy: t.misses for t in timings} == {n: expected[str(f), 8192, n] for n in policies}


def test_fixed_tables_never_exceed_the_budget(measured):
    timings, expected = measured
    for t in timings:
        if t.fixed:
            assert t.peak_bytes <= t.budget and t.mean_objects <= t.objects, t
            if t.trace.endswith("varied.rqt"):
                assert abs(t.misses / expected[t.trace, t.budget, t.policy] - 1) < 0.05, t


def test_tables_have_the_charged_size(measured):
    links = {"FIFO": 24, "CLOCK": 24, "LRU": 28, "SIEVE": 28, "GDSF": 40, "GDSF-footprint": 40}
    for t in measured[0]:
        if t.policy == "S3-FIFO":  # 24 per entry and room for as many ghosts
            assert t.table_bytes <= 32 * t.objects + 64
            continue
        if t.policy in PROGRAMS:
            p, fields = programs.parse(PROGRAMS[t.policy]), {"program: LRU": 0, "program: all fields": 3}.get(t.policy, 1)
            assert 0 <= t.table_bytes - (36 + 4 * fields + 8 * p.ghosts) * t.objects <= 64, t
            continue
        per_object = links.get(t.policy) or 20 + dsl.state_bytes(dsl.parse(RULES[MORE.get(t.policy, (t.policy,))[0]]))
        assert t.table_bytes == per_object * t.objects, t


def test_rpn_round_trip():
    for r in RULES.values():
        assert native.node_of(engine.rule(r)) == dsl.parse(r)
    for p in PROGRAMS.values():
        assert native.node_of(programs.policy(p)).args() == programs.parse(p).args()
