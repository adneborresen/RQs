"""How far does plain tuning of published policies get with the budget of one search run?

    python -m rq2.tuned

Three families with two or three parameters, 40 configurations each, scored on the same
development replays as the searches (sampling seed 1). As in a search run, the three best
go to validation. The winners are written to frozen/tuned.json.
"""
from __future__ import annotations

import itertools
import json

from . import engine, search, select

ROOT = engine.ROOT


def families() -> dict[str, list[engine.Policy]]:
    grid = itertools.product
    return {
        "S3-FIFO": [engine.Policy(f"S3-FIFO, small {s:g}, ghost {g:g}, promote at {t}", "s3fifo", f"{s},{g},{t},0")
                    for s, g, t in grid((0.01, 0.03, 0.05, 0.1, 0.2), (0.25, 0.9, 2.0, 4.0), (1, 2))],
        "LRU-SP": [engine.rule(f"age * (size + {a}) / (hits + {b})")
                   for a, b in grid((0, 10, 32, 100, 200, 400, 1000, 3000), (0.1, 0.2, 0.5, 1, 2))],
        "GreedyDual without a clock": [engine.rule(f"age - {k} * (hits + 1) / (size + {a})")
                                       for k, a in grid((100000, 300000, 1000000, 3000000, 10000000, 30000000, 100000000, 300000000),
                                                        (0, 20, 40, 100, 300))],
    }


def main() -> None:
    dev, val = search.SUITES["development"](1), select.STUDIES["development"].validation()
    out = {"note": "Winners of three grids of 40 configurations. See rq2/tuned.py.", "families": {}}
    for name, policies in families().items():
        assert len(policies) == 40
        scored = sorted(zip(dev.evaluate(policies), policies), key=lambda x: x[0].omr)
        top = [p for _, p in scored[:select.TOP]]
        validated = sorted(zip(val.evaluate(top), top), key=lambda x: x[0].omr)
        score, best = validated[0]
        out["families"][name] = {
            "winner": {"name": best.name, "kind": best.kind, "args": best.args, "validation": score.omr, "validation_bmr": score.bmr},
            "development": [{"name": p.name, "omr": s.omr} for s, p in scored]}
        print(f"{name:28} development {scored[0][0].omr:.5f} (median {scored[20][0].omr:.5f})  validation {score.omr:.5f}  {best.name}", flush=True)
    path = ROOT / "frozen" / "tuned.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
