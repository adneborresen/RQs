"""How often does the 95% interval of question 1 claim an advantage that does not exist?

    python scripts/interval_check.py        # results/interval-check.md, a few minutes on one core

The traces of a test stand for all traffic. The candidate's miss ratios are scaled within every source until it has exactly
as many misses as GDSF, so there is no true advantage any more, while the differences between traces stay as they were. Then
tests of the same size are drawn from these traces with replacement, and `rq2.stats` computes the interval of each, as in
the study but from fewer bootstrap samples. An honest 95% interval lies wholly above zero in 2.5% of them and wholly below in 2.5%.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rq2 import engine, report, stats  # noqa: E402

TESTS, BOOTSTRAPS = 4000, 2000
KINDS = {"the study's interval (bootstrap over traces)": stats.improvement, "bootstrap-t interval": stats.studentised}


def false_claims(study: str, kind) -> tuple[float, float]:
    s, sources = report.stored(study), report.LAYOUT[study].confirmatory
    base = s.by_source("GDSF", sources)
    ours = {n: x * base[n].mean() / x.mean() for n, x in s.by_source("candidate", sources).items()}
    rng, above, below = np.random.default_rng(2026), 0, 0
    for i in range(TESTS):
        pick = {n: rng.integers(0, len(x), len(x)) for n, x in base.items()}
        r = kind({n: ours[n][k] for n, k in pick.items()}, {n: base[n][k] for n, k in pick.items()}, samples=BOOTSTRAPS, seed=i)
        above, below = above + (r.low > 0), below + (r.high < 0)
    return above / TESTS, below / TESTS


def main() -> None:
    rows = []
    for study, name in (("development", "main study, 19 Twitter clusters and 30 CloudPhysics machines"), ("extension", "extension, 10 and 30")):
        for what, kind in KINDS.items():
            above, below = false_claims(study, kind)
            rows.append([name, what, f"{100 * above:.1f}", f"{100 * below:.1f}"])
    text = ["# Does the 95% interval keep its promise?", "", "Written by `python scripts/interval_check.py`.", "", __doc__.split("\n\n")[2].strip(), "",
            report.table(["test", "interval", "claims fewer misses, %", "claims more misses, %"], rows, "llrr"), "",
            f"{TESTS:,} simulated tests per row, {BOOTSTRAPS:,} bootstrap samples each. The standard error of a share is about "
            f"{100 * (0.04 * 0.96 / TESTS) ** 0.5:.1f} points.", ""]
    path = engine.ROOT / "results" / "interval-check.md"
    path.write_text("\n".join(text))
    print(path.read_text())


if __name__ == "__main__":
    main()
