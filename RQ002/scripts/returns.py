"""Do objects that come back soon, measured on the cache's own clock, come back soon again?

    python scripts/returns.py

Several programs of the extension give a returning object more credit the less the clock L has moved
since its eviction. This checks the assumption behind that without any evolved program: it replays GDSF
(metadata counted as size) on the development clusters and looks at every object that enters the cache.

* x: how far L moved while the object was away, in units of what one hit is worth for an object of its
  size, 1000000 / (size + 40). At x = 1 one more hit would have kept it in the cache until its return.
* In time: the next request comes before L has moved by another four such units.

Development traffic only, middle budget. Writes results/extension/returns.md.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, report, search, suite as suites, traces  # noqa: E402

LIMIT, WORTH, OFFSET, IN_TIME, FEWEST = search.DEVELOPMENT_READS, 1e6, 40, 4, 200
BINS = (("at most 1", 0, 1), ("1 to 8", 1, 8), ("more than 8", 8, np.inf))


def entries(c: suites.Cell) -> dict[str, np.ndarray]:
    """Every insertion after the warm-up: x, x as a program computes it, and the move of L until the next request."""
    ids, size = traces.read(engine.ROOT / c.path, LIMIT)
    n, size = len(ids), size.astype(float)
    counters, log = engine.decision_log(str(engine.ROOT / c.path), engine.GDSF_FOOTPRINT, c.budget, limit=LIMIT)
    log = np.array(log, dtype=np.int64)
    evicted_at, victim = log[:, 0] - 1, log[:, 1]
    # All requests and evictions, sorted by object and time. An eviction never falls on a request of its own object.
    key, when = np.concatenate([ids.astype(np.int64), victim]), np.concatenate([np.arange(n), evicted_at])
    order = np.lexsort((when, key))
    key, when, leaves = key[order], when[order], order >= n
    begins = np.r_[True, key[1:] != key[:-1]]
    returns = np.r_[False, leaves[:-1]] & ~begins
    enters = ~leaves & (begins | returns)
    assert enters.sum() == counters["misses"]

    # L after every eviction: the victim's priority, set at its last request.
    place, number = np.flatnonzero(leaves), order[leaves] - n
    entered = np.maximum.accumulate(np.where(enters, np.arange(len(key)), 0))[place]
    last, hits = np.empty((2, len(log)), dtype=np.int64)
    last[number], hits[number] = when[place - 1], place - entered - 1
    before = np.searchsorted(evicted_at, last, side="right")
    clock = [0.0]
    for b, credit in zip(before.tolist(), ((hits + 1) * WORTH / (size[last] + OFFSET)).tolist()):
        clock.append(clock[b] + credit)
    clock = np.array(clock)
    assert (np.diff(clock) >= -1e-9 * clock[-1]).all()  # L never falls, so the reconstruction is consistent

    def at(t, side="right"):  # after the evictions that request t caused, or before them
        return clock[np.searchsorted(evicted_at, t, side=side)]

    i = np.flatnonzero(enters)
    i = i[when[i] >= c.warmup]
    t, back = when[i], returns[i]
    unit = WORTH / (size[t] + OFFSET)
    x, formula, following = np.full((3, len(i)), np.nan)
    gone = order[i[back] - 1] - n
    x[back] = (at(t[back]) - clock[gone + 1]) / unit[back]
    formula[back] = (t[back] - evicted_at[gone]) * at(t[back]) / (t[back] + 1) / unit[back]
    # The next request of the same object, if there is one in the window.
    asked = np.flatnonzero(~leaves)
    after = np.full(len(key), -1)
    same = key[asked[1:]] == key[asked[:-1]]
    after[asked[:-1][same]] = when[asked[1:][same]]
    has = after[i] >= 0
    following[:] = np.inf
    following[has] = (at(after[i][has], "left") - at(t[has])) / unit[has]
    known = (following <= IN_TIME) | ((clock[-1] - at(t)) / unit >= IN_TIME)  # the window is long enough to tell
    return {"x": x[known], "formula": formula[known], "in time": following[known] <= IN_TIME}


def main() -> None:
    engine.build()
    cells: dict[str, list] = {}
    for c in suites.twitter("development", limit=LIMIT).cells:
        cells.setdefault(c.trace, []).append(c)
    rows, shares = [], []
    for name, budgets in cells.items():
        d = entries(sorted(budgets, key=lambda c: c.budget)[1])
        new, x = np.isnan(d["x"]), d["x"]
        groups = [new, *((x > low) & (x <= high) for _, low, high in BINS)]
        share = [d["in time"][g].mean() if g.sum() >= FEWEST else np.nan for g in groups]
        shares.append(share)
        ratio = d["formula"][~new & (x > 0)] / x[~new & (x > 0)]
        rows.append([name, f"{100 * (~new).mean():.0f}", *("-" if np.isnan(s) else f"{100 * s:.0f}" for s in share),
                     f"{np.median(ratio):.2f} [{np.quantile(ratio, 0.25):.2f}, {np.quantile(ratio, 0.75):.2f}]"])
    shares = np.array(shares)
    rows.append(["**mean of the clusters**", "", *(f"{100 * np.nanmean(s):.0f}" for s in shares.T), ""])
    both = ~np.isnan(shares[:, [1, 3]]).any(axis=1)
    text = ["# Do objects that came back soon come back soon again?", "", "Written by `python scripts/returns.py`: GDSF (metadata counted as size) on the first "
            f"{LIMIT:,} requests of the development clusters,", "middle budget. `x` says how far the clock L moved while an object was away, in units of what one hit is worth for its size.",
            f"Shares of the entering objects that are requested again before L has moved by {IN_TIME} more units, in percent.", "",
            report.table(["cluster", "entries that are returns, %", "never seen before", *(f"x {n}" for n, *_ in BINS), "`away * clock / now` over the true move, median [quartiles]"], rows), "",
            f"The share is higher after a short absence (x at most 1) than after a long one (x more than 8) in {int((shares[both, 1] > shares[both, 3]).sum())} of {both.sum()} clusters. The last",
            "column: programs cannot store L with an evicted key, so they estimate its move from the time away and the mean speed of L.", ""]
    (engine.ROOT / "results" / "extension" / "returns.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
