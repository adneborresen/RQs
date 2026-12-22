"""The statistics agree with textbook values and with scipy where both apply."""
import itertools

import numpy as np
import pytest
from scipy import stats as sp

from rq2 import stats


def brute_force(d):
    ranks = sp.rankdata(np.abs(d))
    w = ranks[np.asarray(d) > 0].sum()
    all_w = np.array([sum(r for r, s in zip(ranks, signs) if s) for signs in itertools.product((0, 1), repeat=len(d))])
    return min(1.0, 2 * min((all_w <= w + 1e-9).mean(), (all_w >= w - 1e-9).mean()))


def test_signed_rank_matches_enumeration_with_and_without_ties():
    rng = np.random.default_rng(3)
    for n in (1, 5, 9, 12):
        for d in (rng.normal(0.3, 1, n), rng.integers(1, 4, n) * rng.choice((-1, 1), n)):
            assert stats.signed_rank(d) == pytest.approx(brute_force(d))


def test_signed_rank_matches_scipy_and_known_minimum():
    d = np.random.default_rng(4).normal(0.4, 1, 20)
    assert stats.signed_rank(d) == pytest.approx(sp.wilcoxon(d, mode="exact").pvalue)
    assert stats.signed_rank([1, 2, 3, 4, 5]) == pytest.approx(0.0625)  # five runs can never reach 0.05
    assert stats.signed_rank([0.0, 0.0]) == 1.0


def test_holm_by_hand():
    assert stats.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.5}) == pytest.approx({"a": 0.04, "b": 0.09, "c": 0.09, "d": 0.5})


def test_superiority():
    assert stats.superiority([1, 2], [3, 4]) == 1.0
    assert stats.superiority([1, 1], [1, 1]) == 0.5
    assert stats.superiority([1, 3], [2, 2]) == 0.5


def test_improvement_uses_equal_source_weights():
    c = {"x": np.array([0.1, 0.1, 0.1]), "y": np.array([0.4])}
    b = {"x": np.array([0.2, 0.2, 0.2]), "y": np.array([0.4])}
    r = stats.improvement(c, b, samples=500)
    assert r.value == pytest.approx(1 - 0.5 / 0.6)
    assert r.low == pytest.approx(r.value) and r.high == pytest.approx(r.value)  # nothing varies between traces


def test_improvement_interval_covers_the_truth():
    rng, hits, n = np.random.default_rng(5), 0, 200
    for i in range(n):  # true improvement 10%, 30 traces of very different difficulty
        base = rng.uniform(0.05, 0.9, 30)
        cand = base * rng.normal(0.9, 0.05, 30)
        r = stats.improvement({"s": cand}, {"s": base}, samples=1000, seed=i)
        hits += r.low <= 0.1 <= r.high
    assert 0.89 <= hits / n <= 0.985


def test_method_difference_separates_the_two_kinds_of_variation():
    rng = np.random.default_rng(6)
    trace = rng.uniform(0.2, 0.8, 22)
    sources = ["s"] * 22
    same_runs = np.tile(trace, (20, 1))
    r = stats.method_difference(same_runs * 0.95, same_runs, sources, samples=2000)
    assert r["runs"].low == pytest.approx(-0.05) and r["runs"].high == pytest.approx(-0.05)
    noisy = trace * rng.normal(1, 0.05, (20, 1))
    r = stats.method_difference(noisy, same_runs, sources, samples=2000)
    assert r["runs"].high - r["runs"].low > 0.02  # runs differ
    assert r["traffic"].high - r["traffic"].low < 1e-9  # every trace shifts by the same factor
    assert r["both"].low < r["both"].value < r["both"].high
