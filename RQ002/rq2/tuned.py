"""How far does plain tuning of published policies get with the budget of one search run?

    python -m rq2.tuned development     # writes frozen/tuned.json
    python -m rq2.tuned extension       # writes frozen/tuned-extension.json

Families with two or three parameters, 40 configurations each, scored on the same
development replays as the searches (sampling seed 1). As in a search run, the three best
go to validation. The two families of the extension were chosen with hindsight: the first
rounds of the LLM runs had already shown which knobs of GDSF matter. They ask whether a
grid over these knobs would have been enough.
"""
from __future__ import annotations

import argparse
import itertools
import json

from . import engine, programs, search, select

ROOT = engine.ROOT


def families(study: str) -> dict[str, list[engine.Policy]]:
    grid = itertools.product
    if study == "extension":
        gdsf = "priority: clock + {count} * 1000000 / (size + {a}); start: {start}; ghosts: {g}"
        return {
            "GDSF with a capped count": [
                programs.policy(gdsf.format(count=f"min(hits + {b}, {c})" if c else f"(hits + {b})", a=a, start=0, g=0))
                for c, b, a in grid((4, 8, 16, 32, 0), (0.3, 1), (0, 20, 40, 80))],
            "GDSF with ghosts": [
                programs.policy(gdsf.format(count=f"(hits + {b})", a=40, start=f"if(away, past * {f} + {k}, 0)", g=g))
                for (f, k), g, b in grid(((0, 1), (0, 2), (0.5, 1), (1, 0), (1, 1)), (0.5, 1, 2, 4), (0.3, 1))]}
    return {
        "S3-FIFO": [engine.Policy(f"S3-FIFO, small {s:g}, ghost {g:g}, promote at {t}", "s3fifo", f"{s},{g},{t},0")
                    for s, g, t in grid((0.01, 0.03, 0.05, 0.1, 0.2), (0.25, 0.9, 2.0, 4.0), (1, 2))],
        "LRU-SP": [engine.rule(f"age * (size + {a}) / (hits + {b})")
                   for a, b in grid((0, 10, 32, 100, 200, 400, 1000, 3000), (0.1, 0.2, 0.5, 1, 2))],
        "GreedyDual without a clock": [engine.rule(f"age - {k} * (hits + 1) / (size + {a})")
                                       for k, a in grid((100000, 300000, 1000000, 3000000, 10000000, 30000000, 100000000, 300000000),
                                                        (0, 20, 40, 100, 300))],
    }


def path(study: str):
    return select.frozen_path("tuned" if study == "development" else f"tuned-{study}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=("development", "extension"))
    ap.add_argument("--search-only", action="store_true", help="score the grids on development traffic and stop")
    a = ap.parse_args()
    dev, val = search.SUITES["development"](1), select.STUDIES["development"].validation()
    out = {"note": "Winners of grids of 40 configurations. See rq2/tuned.py.", "families": {}}
    for name, policies in families(a.study).items():
        assert len(policies) == 40
        scored = sorted(zip(dev.measure(policies), policies), key=lambda x: x[0].omr)
        if a.search_only:
            print(f"{name:28} development {scored[0][0].omr:.5f} (median {scored[20][0].omr:.5f})  {scored[0][1].name}", flush=True)
            continue
        top = [p for _, p in scored[:select.TOP]]
        validated = sorted(zip(val.measure(top), top), key=lambda x: x[0].omr)
        score, best = validated[0]
        out["families"][name] = {
            "winner": {"name": best.name, "kind": best.kind, "args": best.args, "validation": score.omr, "validation_bmr": score.bmr},
            "development": [{"name": p.name, "omr": s.omr} for s, p in scored]}
        print(f"{name:28} development {scored[0][0].omr:.5f} (median {scored[20][0].omr:.5f})  validation {score.omr:.5f}  {best.name}", flush=True)
    if not a.search_only:
        path(a.study).write_text(json.dumps(out, indent=1) + "\n")
        print("wrote", path(a.study).relative_to(ROOT))


if __name__ == "__main__":
    main()
