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


def test_drawing_families():
    rng = np.random.default_rng(3)
    b = {"x": rng.uniform(0.3, 0.9, 12), "y": rng.uniform(0.3, 0.9, 7)}
    a = {s: v * rng.uniform(0.85, 1.05, len(v)) for s, v in b.items()}
    single = {s: [str(i) for i in range(len(v))] for s, v in b.items()}
    same = lambda p, q: np.allclose((p.value, p.low, p.high), (q.value, q.low, q.high), rtol=0, atol=1e-12)  # noqa: E731
    assert same(stats.by_family(a, b, single), stats.improvement(a, b))
    double = lambda d: {s: np.concatenate([v, v]) for s, v in d.items()}  # noqa: E731
    twins = stats.by_family(double(a), double(b), {s: v + v for s, v in single.items()})
    assert same(twins, stats.improvement(a, b))  # a copy of every trace adds nothing
    apart = stats.improvement(double(a), double(b))
    assert apart.high - apart.low < 0.8 * (twins.high - twins.low)  # but it seems to


def test_studentised_interval_is_the_t_interval_when_the_baseline_is_fixed():
    x = np.random.default_rng(8).normal(0.4, 0.05, 40)
    r = stats.studentised({"s": x}, {"s": np.full(40, 0.5)})
    want = sp.t.interval(0.95, 39, 1 - x.mean() / 0.5, sp.sem(x) / 0.5)
    assert (r.low, r.high) == pytest.approx(want, rel=0.05)
    assert r.value == stats.improvement({"s": x}, {"s": np.full(40, 0.5)}).value


def test_studentised_interval_handles_several_sources():
    """The error of the ratio, checked against redrawing whole data sets."""
    rng = np.random.default_rng(9)

    def draw():
        b = {"p": rng.uniform(0.1, 0.9, 25), "q": rng.uniform(0.3, 0.5, 40)}
        return {s: v * rng.normal(0.9, 0.05, len(v)) for s, v in b.items()}, b
    values = [stats.improvement(*draw(), samples=2).value for _ in range(2000)]
    widths = [(lambda r: r.high - r.low)(stats.studentised(*draw(), samples=2000)) for _ in range(40)]
    assert np.mean(widths) == pytest.approx(2 * 1.96 * np.std(values), rel=0.1)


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


def test_sign_flip_counts_all_flips():
    """Three traces: the exact two-sided p-value is the share of the eight sign patterns at least as extreme."""
    base, cand = np.array([0.5, 0.4, 0.3]), np.array([0.4, 0.35, 0.28])
    assert stats.sign_flip({"a": cand}, {"a": base}) == pytest.approx(2 / 8, abs=0.01)
    d = base - cand - np.array([0.0, 0.0, 0.1])  # +0.10, +0.05, -0.08: the sum is 0.07
    sums = [abs(i * 0.10 + j * 0.05 + k * 0.08) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    assert stats.sign_flip({"a": base - d}, {"a": base}) == pytest.approx(np.mean([s >= 0.07 - 1e-9 for s in sums]), abs=0.01)


def test_equal_differences_share_a_rank():
    """0.7 - 0.5 and 0.5 - 0.3 are equal on paper and not in floating point."""
    a, b = np.array([0.7, 0.3, 0.4]), np.array([0.5, 0.5, 0.9])
    assert abs(a[0] - b[0]) != abs(a[1] - b[1])
    d = stats.differences(a, b)
    assert abs(d[0]) == abs(d[1])
    assert stats.signed_rank(d) == 0.75  # ranks 1.5, -1.5, -3: 3 of 8 sign patterns have a positive sum of 1.5 or less
    assert stats.signed_rank(a - b) == 0.5  # with the tie broken: ranks 1, -2, -3


def test_verdict_uses_the_words_of_the_plan():
    from rq2 import report
    i = lambda low, high: stats.Interval(0.0, low, high)
    assert report.verdict(-0.05, 0.001, i(-0.07, -0.03), 20, -1) == "fewer misses"
    assert report.verdict(-0.005, 0.001, i(-0.012, -0.001), 20, -1) == "fewer misses, negligible"
    assert report.verdict(-0.005, 0.001, i(-0.009, -0.001), 20, -1) == "fewer misses, negligible; equivalent"
    assert report.verdict(-0.005, 0.3, i(-0.012, 0.001), 20, -1) == "no clear difference, negligible"
    assert report.verdict(0.02, 0.2, i(-0.01, 0.05), 20, 1) == "no clear difference"
    assert report.verdict(-0.1, 0.12, None, 4, -1) == "too few pairs for the test"
    lopsided = [0.0001 * i for i in range(1, 19)] + [-0.01, -0.02]  # 18 runs slightly worse, two much better
    assert np.mean(lopsided) < 0 and stats.leaning(lopsided) == 1 and stats.signed_rank(lopsided) < 0.05
    assert report.verdict(-0.001, 0.001, i(-0.009, 0.001), 20, 1) == "test and mean point in opposite directions"


def test_sensitivity_compares_the_same_traces():
    from rq2 import sensitivity
    registered = {"candidate": {"twitter": {"01": 0.4, "02": 0.2}, "cloudphysics": {"5": 0.9}},
                  "GDSF": {"twitter": {"01": 0.5, "02": 0.2}, "cloudphysics": {"5": 0.6}}}
    binary = {"candidate": {"twitterbin": {"01": 0.4}}, "GDSF": {"twitterbin": {"01": 0.5}}}  # cluster 02 was excluded here
    r = sensitivity.line("published", ("twitterbin",), binary, registered, "candidate", "GDSF")
    assert r["traces"] == {"twitterbin": 1}
    assert r["improvement"][0] == pytest.approx(0.2) and r["registered_improvement"] == pytest.approx(0.2)
