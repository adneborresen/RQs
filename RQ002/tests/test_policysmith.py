"""The rule printed in the PolicySmith paper (docs/RELATIVES.md) against tests/reference_policysmith.py,
which was written from the text alone."""
import random

import pytest

import reference_policysmith
from rq2 import engine, suite as suites, traces
from test_relatives import workload


def replay(tmp_path, requests, args, budget, metadata):
    label = {k: i for i, k in enumerate(dict.fromkeys(k for k, _ in requests))}
    path = traces.write(tmp_path / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
    counters, log = engine.decision_log(str(path), engine.Policy("", "policysmith", args), budget, metadata=metadata)
    names = {i: k for k, i in label.items()}
    return [(t, names[i]) for t, i in log], counters["misses"]


@pytest.mark.parametrize("requests, args, budget, last", [
    ([(k, 100) for k in [*range(1, 91), *range(1, 91), 91]], "1|0|1|1", 9000, (181, 27)),  # index 63 for 0.7 * 90; 62 would evict 28
    ([(k, 100) for k in "abcdebaaaeeefgbbh"], "1|0|1|1.5", 300, (17, "a")),  # a replaced entry of the history becomes the newest
    ([("a", 100), ("b", 100), ("z", 201), ("b", 100), ("c", 100)], "0|0|1|1", 200, (5, "b"))])  # a request that is not admitted counts as time
def test_sequences_that_separate_two_readings(tmp_path, requests, args, budget, last):
    got, misses = replay(tmp_path, requests, args, budget, False)
    assert got[-1] == last
    assert (got, misses) == reference_policysmith.simulate(requests, args, budget, False)


def test_same_evictions_as_the_reference(tmp_path):
    different = set()
    for number in range(300):
        rng = random.Random(number)
        requests = workload(rng)
        if rng.random() < 0.5:  # sizes and gaps large enough for the terms divided by 500, 300 and 150
            scale = rng.choice((10, 100))
            requests = [(k, s * scale) for k, s in requests]
        args = f"{rng.randrange(2)}|{rng.randrange(2)}|{rng.randrange(2)}|{rng.choice((0, 0.5, 1, 2, 4))}"
        metadata = rng.random() < 0.7
        budget = 64 + int(rng.choice((2, 6, 20, 60)) * (sum(s for _, s in requests) / len(requests) + 44 * metadata)) + rng.randrange(50)
        got = replay(tmp_path, requests, args, budget, metadata)
        assert got == reference_policysmith.simulate(requests, args, budget, metadata), (number, args)
        different.add(tuple(got[0]))
    assert len(different) > 250


def test_what_it_pays():
    cell = suites.pilot("validation").cells[0]
    for args, resident in (("1|0|1|1", 44), ("1|1|1|1", 44), ("0|0|1|1", 44), ("0|1|1|1", 48)):
        r = engine.run([engine.Job(str(engine.ROOT / cell.path), engine.Policy("", "policysmith", args), cell.budget)])[0]
        assert (r.resident_cost, r.ghost_cost) == (resident, 8)
