"""Do the searches see the same order of rules on the first 2,000,000 requests as on all 5,000,000?

    python scripts/window_check.py        # results/window-check.md, about 20 minutes on four cores

Draws rules at random from all attempts of the main study, and programs from those of the extension, and scores them on the
search clusters twice: on the shortened traces that the searches used, and on the full ones. Budgets and warm-up are the same.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rq2 import engine, report, search, select, suite as suites  # noqa: E402

DRAWN = {"development": 48, "extension": 24}


def drawn(study: str, n: int) -> list[engine.Policy]:
    """n policies from all searches of a study, no two with the same decisions."""
    rules = {}
    for path in sorted((engine.ROOT / "results" / study).glob("*/run-*.json")):
        for x in json.loads(path.read_text())["attempts"]:
            if x.get("signature") and x.get("omr") is not None:
                rules.setdefault(x["signature"], x["rule"])
    return [select.STUDIES[study].policy(r) for r in random.Random(48).sample(sorted(rules.values()), n)]


def main() -> None:
    rows = []
    for study, n in DRAWN.items():
        ps = drawn(study, n)
        short, full = (np.array([x.omr for x in s.measure(ps)]) for s in (search.SUITES["development"](1), suites.twitter("development")))
        best = int(np.argmin(short))
        rows.append([{"development": "main study, rules", "extension": "extension, programs"}[study], n, f"{spearmanr(short, full).statistic:.3f}",
                     f"{int((full < full[best]).sum()) + 1} of {n}", f"{100 * (full[best] / full.min() - 1):.2f}", f"{report.pct(short.min())} to {report.pct(short.max())}"])
        print(rows[-1], flush=True)
    text = ["# Shortened traces in the searches", "", "Written by `python scripts/window_check.py`.", "", __doc__.split("\n\n")[2].strip(), "",
            report.table(["policies", "drawn", "rank correlation (Spearman)", "place of the best short-trace policy on the full traces", "its additional misses against the best there, %",
                          "miss ratios on the shortened traces, %"], rows), ""]
    path = engine.ROOT / "results" / "window-check.md"
    path.write_text("\n".join(text))
    print(path.read_text())


if __name__ == "__main__":
    main()
