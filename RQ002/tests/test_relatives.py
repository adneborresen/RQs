"""Published relatives of the evolved programs (docs/RELATIVES.md) against policies that must
decide alike, and against tests/reference_relatives.py, which was written from the text alone."""
import random

import pytest

import reference_relatives
from rq2 import engine, programs, suite as suites, traces

GDSF = "priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; "


@pytest.mark.parametrize("args, twin", [
    ("1|1|0|1|0|0|oldest", engine.BASELINES["GDSF"]),
    ("1|1|40|1|0|0|oldest", engine.GDSF_FOOTPRINT),
    ("1|1|40|1|0|1|oldest", programs.policy(GDSF + "start: past + (away > 0); ghosts: 1"))])
def test_greedydual_contains_known_policies(args, twin):
    cells = suites.pilot("validation").cells
    r = engine.run([engine.Job(str(engine.ROOT / c.path), p, c.budget, 0, 0, True)
                    for p in (engine.Policy("", "greedydual", args), twin) for c in cells])
    assert [x.decisions for x in r[:len(cells)]] == [x.decisions for x in r[len(cells):]]


def workload(rng):
    keys = rng.randrange(10, 200)
    size = [rng.choice((1, 40, 100, 300, rng.randrange(1, 500))) for _ in range(keys)]
    skew = rng.uniform(0.7, 4)
    out = []
    while len(out) < 700:
        out += [int(keys * rng.random() ** skew) for _ in range(rng.randrange(10, 200))]
        out += list(range(rng.randrange(1, keys))) * rng.choice((0, 0, 1, 2))
    return [(k, size[k]) for k in out]


def settings(rng):
    ghosts = rng.choice((0, 0.5, 1, 1, 2, 4))
    if rng.random() < 0.6:
        return "greedydual", "|".join(map(str, (rng.choice((0.25, 1, 1, 2)), rng.choice((0.5, 1, 1, 1.5)), rng.choice((0, 40)), rng.choice((0.5, 1)),
                                                rng.choice((0, 50, 1000)), ghosts, rng.choice(("oldest", "least")))))
    return "lncr", "|".join(map(str, (rng.choice((1, 2, 3, 4)), rng.choice((0, 0.3, 1.3)), rng.choice((0, 40)), rng.choice((1, 8, 64)), ghosts)))


def test_same_evictions_as_the_reference(tmp_path):
    different = set()
    for number in range(240):
        rng = random.Random(number)
        requests, (kind, args) = workload(rng), settings(rng)
        metadata, seed = rng.random() < 0.7, rng.randrange(1, 10**6)
        budget = 64 + int(rng.choice((2, 6, 20, 60)) * (100 + 40 * metadata)) + rng.randrange(50)
        label = {k: i for i, k in enumerate(dict.fromkeys(k for k, _ in requests))}
        path = traces.write(tmp_path / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
        counters, got = engine.decision_log(str(path), engine.Policy("", kind, args), budget, metadata=metadata, seed=seed)
        want, misses = reference_relatives.simulate(requests, kind, args, budget, metadata, seed)
        assert got == [(t, label[k]) for t, k in want], (number, kind, args)
        assert counters["misses"] == misses
        different.add(tuple(got))
    assert len(different) > 200


def test_what_they_pay():
    cell = suites.pilot("validation").cells[0]
    for kind, args, resident, ghost in (("greedydual", "1|1|40|1|0|1|least", 40, 8), ("greedydual", "1|1|40|0.5|1000|1|least", 44, 8),
                                        ("lncr", "2|0|40|64|1", 28, 12), ("lncr", "3|1.3|40|64|1", 32, 16)):
        r = engine.run([engine.Job(str(engine.ROOT / cell.path), engine.Policy("", kind, args), cell.budget)])[0]
        assert (r.resident_cost, r.ghost_cost) == (resident, ghost)
