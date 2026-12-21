"""The decisions worked out by hand in the assignment. Metadata is ignored here only."""
import pytest

from rq2 import engine

LRU, FIFO = engine.BASELINES["LRU"], engine.BASELINES["FIFO"]


def replay(trace, seq, policy, budget, sizes=None):
    path, names = trace(seq, sizes)
    counters, log = engine.decision_log(path, policy, budget, metadata=False)
    return counters, [(t, names[k]) for t, k in log]


@pytest.mark.parametrize("seq, lru_misses, fifo_misses", [("ABACAB", 4, 5), ("ABACBA", 5, 4)])
def test_two_object_cache(trace, seq, lru_misses, fifo_misses):
    lru, lru_log = replay(trace, seq, LRU, 2)
    fifo, fifo_log = replay(trace, seq, FIFO, 2)
    assert lru["misses"] == lru_misses
    assert fifo["misses"] == fifo_misses
    # When C arrives (request 4) LRU evicts B and FIFO evicts A, whatever comes later.
    assert lru_log[0] == (4, "B")
    assert fifo_log[0] == (4, "A")


def test_variable_sizes(trace):
    counters, log = replay(trace, "ABACA", LRU, 4, {"A": 3, "B": 1, "C": 2})
    assert log[:2] == [(4, "B"), (4, "A")], "both B and A must go to make room for C"
    assert (counters["misses"], counters["requests"]) == (4, 5)
    assert (counters["missed_bytes"], counters["bytes"]) == (9, 12)


def test_oversized_object_is_a_miss_and_disturbs_nothing(trace):
    sizes = {"A": 1, "B": 1, "X": 5}
    for policy in engine.BASELINES.values():
        counters, log = replay(trace, "ABXABXAB", policy, 2, sizes)
        assert counters["misses"] == 4, policy.name  # A, B and both X
        assert log == [], policy.name


def test_object_that_exactly_fills_the_cache_is_admitted(trace):
    sizes = {"A": 1, "B": 1, "X": 2}
    for policy in engine.BASELINES.values():
        counters, log = replay(trace, "ABXX", policy, 2, sizes)
        assert counters["misses"] == 3, policy.name
        assert sorted(v for _, v in log) == ["A", "B"], policy.name


def test_metadata_reduces_what_fits(trace):
    """100-byte objects, 400 bytes of room after the header: LRU charges 28 more bytes per object."""
    path, _ = trace("ABCD" * 5, dict.fromkeys("ABCD", 100))
    budget = 400 + 64
    free = engine.run([engine.Job(path, LRU, 400, metadata=False)])[0]
    paid = engine.run([engine.Job(path, LRU, budget, metadata=True)])[0]
    assert free.misses == 4 and free.peak_objects == 4
    assert paid.misses == 20 and paid.peak_objects == 3 and paid.peak_used == 3 * 128
