"""Statistics fixed in docs/PREREGISTRATION.md. Lower miss ratios are better throughout.

Two units of analysis that must not be mixed: the search run when search methods are
compared, and the independent trace (a cluster or a machine) when policies are compared.
"""
from __future__ import annotations

import dataclasses
from typing import Mapping, Sequence

import numpy as np
from scipy import stats as sp

BOOTSTRAPS = 20_000
LEVEL = 0.95


@dataclasses.dataclass(frozen=True)
class Interval:
    value: float
    low: float
    high: float

    def __str__(self) -> str:
        return f"{self.value:+.2%} [{self.low:+.2%}, {self.high:+.2%}]"


def _interval(value: float, samples: np.ndarray) -> Interval:
    tail = (1 - LEVEL) / 2
    low, high = np.quantile(samples, (tail, 1 - tail))
    return Interval(float(value), float(low), float(high))


# ------------------------------------------------------------------ comparing policies
def improvement(candidate: Mapping[str, np.ndarray], baseline: Mapping[str, np.ndarray], *,
                samples: int = BOOTSTRAPS, seed: int = 1) -> Interval:
    """1 - OMR(candidate) / OMR(baseline), with a bootstrap over whole traces within sources.

    Both arguments map a source to one value per trace, in the same order: the mean over the
    trace's memory budgets, so all budgets of a trace stay together. Sources weigh the same.
    """
    rng = np.random.default_rng(seed)
    if candidate.keys() != baseline.keys():
        raise ValueError("different sources")
    top = bottom = 0.0
    top_b, bottom_b = np.zeros(samples), np.zeros(samples)
    for source in candidate:
        c, b = np.asarray(candidate[source], float), np.asarray(baseline[source], float)
        if c.shape != b.shape or c.ndim != 1:
            raise ValueError(f"{source}: traces do not match")
        pick = rng.integers(0, len(c), (samples, len(c)))
        top, bottom = top + c.mean(), bottom + b.mean()
        top_b += c[pick].mean(axis=1)
        bottom_b += b[pick].mean(axis=1)
    return _interval(1 - top / bottom, 1 - top_b / bottom_b)


def by_family(candidate: Mapping[str, np.ndarray], baseline: Mapping[str, np.ndarray], family: Mapping[str, Sequence[str]], *,
              samples: int = BOOTSTRAPS, seed: int = 1) -> Interval:
    """Like `improvement`, but whole families of traces are drawn. `family` has one label per trace. Decides nothing."""
    rng = np.random.default_rng(seed)
    top = bottom = 0.0
    top_b, bottom_b = np.zeros(samples), np.zeros(samples)
    for source in candidate:
        c, b = np.asarray(candidate[source], float), np.asarray(baseline[source], float)
        labels = list(dict.fromkeys(family[source]))
        member = np.array([[x == f for x in family[source]] for f in labels], float)  # families x traces
        size, cs, bs = member.sum(1), member @ c, member @ b
        pick = rng.integers(0, len(labels), (samples, len(labels)))
        top, bottom = top + c.mean(), bottom + b.mean()
        top_b += cs[pick].sum(1) / size[pick].sum(1)
        bottom_b += bs[pick].sum(1) / size[pick].sum(1)
    return _interval(1 - top / bottom, 1 - top_b / bottom_b)


def studentised(candidate: Mapping[str, np.ndarray], baseline: Mapping[str, np.ndarray], *,
                samples: int = BOOTSTRAPS, seed: int = 1) -> Interval:
    """The same quantity and resampling as `improvement`, as a bootstrap-t interval: every resample is scaled by
    its own standard error (delta method). It keeps its level better with few skewed traces. Decides nothing."""
    rng = np.random.default_rng(seed)
    pairs = [(np.asarray(candidate[s], float), np.asarray(baseline[s], float)) for s in candidate]

    def estimate(xs):  # arrays of shape (..., traces), one pair per source
        top, bottom = (sum(x[i].mean(-1) for x in xs) for i in (0, 1))
        slope = np.asarray(top / bottom)[..., None]
        var = sum((slope * b - c).var(-1, ddof=1) / c.shape[-1] for c, b in xs)
        return 1 - top / bottom, np.sqrt(var) / bottom
    value, error = estimate(pairs)
    picks = [rng.integers(0, len(c), (samples, len(c))) for c, _ in pairs]
    v, e = estimate([(c[i], b[i]) for (c, b), i in zip(pairs, picks)])
    t = np.divide(v - value, e, out=np.zeros(samples), where=e > 0)
    tail = (1 - LEVEL) / 2
    low, high = np.quantile(t, (tail, 1 - tail))
    return Interval(float(value), float(value - high * error), float(value - low * error))


def sign_flip(candidate: Mapping[str, np.ndarray], baseline: Mapping[str, np.ndarray], *, samples: int = 100_000, seed: int = 1) -> float:
    """Two-sided p-value for the mean difference over sources of equal weight, when the sign of every trace's
    difference is as likely one way as the other. A check next to the bootstrap; it decides nothing."""
    rng = np.random.default_rng(seed)
    observed, null = 0.0, np.zeros(samples)
    for source in candidate:
        d = np.asarray(baseline[source], float) - np.asarray(candidate[source], float)
        observed += d.mean()
        null += (rng.integers(0, 2, (samples, len(d))) * 2 - 1) @ d / len(d)
    return float((np.sum(np.abs(null) >= abs(observed) * (1 - 1e-12)) + 1) / (samples + 1))


# ------------------------------------------------------------------ comparing search methods
def differences(a: Sequence[float], b: Sequence[float]) -> np.ndarray:
    """a - b, rounded: two pairs of runs can differ by equally many misses, and the last digit of a float must not
    break that tie. One miss in five million requests changes a mean by more than 1e-9. Round only here, and once:
    differences of rounded numbers would break ties again."""
    return np.round(np.asarray(a, float) - np.asarray(b, float), 12)


def signed_rank(d: np.ndarray) -> float:
    """Two-sided p-value of the exact Wilcoxon signed-rank test. Zeros are dropped, ties share ranks.

    Exact for any ties: the null distribution is built by dynamic programming over doubled ranks.
    """
    d = np.asarray(d, float)
    d = d[d != 0]
    if not len(d):
        return 1.0
    ranks = np.rint(2 * sp.rankdata(np.abs(d))).astype(int)
    counts = np.zeros(ranks.sum() + 1)
    counts[0] = 1.0
    for r in ranks:
        shifted = np.zeros_like(counts)
        shifted[r:] = counts[:-r]
        counts = (counts + shifted) / 2
    w = ranks[d > 0].sum()
    return float(min(1.0, 2 * min(counts[: w + 1].sum(), counts[w:].sum())))


def leaning(d: np.ndarray) -> int:
    """The direction in which the signed-rank test sees the differences: -1, 0 or 1."""
    d = np.asarray(d, float)
    d = d[d != 0]
    return int(np.sign(np.rint(2 * np.sum(sp.rankdata(np.abs(d)) * np.sign(d))))) if len(d) else 0


def holm(p: Mapping[str, float]) -> dict[str, float]:
    """Holm's step-down adjustment."""
    out, worst = {}, 0.0
    for i, (k, v) in enumerate(sorted(p.items(), key=lambda kv: kv[1])):
        worst = max(worst, min(1.0, (len(p) - i) * v))
        out[k] = worst
    return {k: out[k] for k in p}


def superiority(a: Sequence[float], b: Sequence[float]) -> float:
    """Probability that a random run of `a` has a lower miss ratio than a random run of `b`; ties count half."""
    a, b = np.asarray(a, float)[:, None], np.asarray(b, float)[None, :]
    return float((a < b).mean() + 0.5 * (a == b).mean())


def mann_whitney(a: Sequence[float], b: Sequence[float]) -> float:
    return float(sp.mannwhitneyu(a, b, alternative="two-sided").pvalue)


def method_difference(a: np.ndarray, b: np.ndarray, sources: Sequence[str], *, paired: bool = True,
                      samples: int = BOOTSTRAPS, seed: int = 1) -> dict[str, Interval]:
    """Relative difference mean(a) / mean(b) - 1 of two methods; negative means that `a` is better.

    a, b: runs x traces, each value the mean over the trace's budgets. Three intervals:
    `runs` redraws search runs with the traffic fixed, `traffic` redraws traces within sources
    with the runs fixed, `both` redraws the two independently.
    """
    rng = np.random.default_rng(seed)
    sources = np.asarray(sources)
    names = list(dict.fromkeys(sources.tolist()))
    weight = np.zeros(len(sources))
    for s in names:
        weight[sources == s] = 1 / (len(names) * (sources == s).sum())
    if paired and len(a) != len(b):
        raise ValueError("paired methods need the same number of runs")

    def run_weights() -> tuple[np.ndarray, np.ndarray]:
        w = rng.multinomial(len(a), np.full(len(a), 1 / len(a)), samples) / len(a)
        v = w if paired else rng.multinomial(len(b), np.full(len(b), 1 / len(b)), samples) / len(b)
        return w, v

    def trace_weights() -> np.ndarray:
        w = np.zeros((samples, len(sources)))
        for s in names:
            at = np.flatnonzero(sources == s)
            w[:, at] = rng.multinomial(len(at), np.full(len(at), 1 / len(at)), samples) / (len(at) * len(names))
        return w

    value = a.mean(0) @ weight / (b.mean(0) @ weight) - 1
    ra, rb = run_weights()
    t = trace_weights()
    out = {"runs": _interval(value, (ra @ a @ weight) / (rb @ b @ weight) - 1),
           "traffic": _interval(value, (t @ a.mean(0)) / (t @ b.mean(0)) - 1)}
    ra, rb = run_weights()
    t = trace_weights()
    out["both"] = _interval(value, ((ra @ a) * t).sum(1) / ((rb @ b) * t).sum(1) - 1)
    return out
