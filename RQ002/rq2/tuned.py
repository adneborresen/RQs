"""How far does plain tuning of published policies get with the budget of one search run?

    python -m rq2.tuned development     # writes frozen/tuned.json
    python -m rq2.tuned extension       # writes frozen/tuned-extension.json

40 configurations per family, scored on the same development replays as the searches (sampling
seed 1). As in a search run, the three best go to validation.

The families of the extension were chosen with hindsight: the first rounds of the LLM runs had
already shown which knobs of GDSF matter. Three of them turn these knobs inside the program
language and ask whether a grid would have been enough. The others are published policies that
the language cannot express (docs/RELATIVES.md); the grids contain settings from the papers.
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
        def gdsf(count, a=40, start="0", g=0):
            return programs.policy(f"priority: clock + {count} * 1000000 / (size + {a}); start: {start}; ghosts: {g}")

        def gd(name, alpha=1, beta=1, first=1, half_life=0, ghosts=0, drop="oldest"):
            return engine.Policy(name, "greedydual", f"{alpha}|{beta}|40|{first}|{half_life}|{ghosts}|{drop}")
        memory = ((0.5, "least"), (1, "least"), (1, "oldest"), (2, "oldest"))
        return {
            "GDSF with a capped count": [
                gdsf(f"min(hits + {b}, {c})" if c else f"(hits + {b})", a)
                for c, b, a in grid((4, 8, 16, 32, 0), (0.3, 1), (0, 20, 40, 80))],
            "GDSF with ghosts": [
                gdsf(f"(hits + {b})", start=f"if(away, past * {f} + {k}, 0)", g=g)
                for (f, k), g, b in grid(((0, 1), (0, 2), (0.5, 1), (1, 0), (1, 1)), (0.5, 1, 2, 4), (0.3, 1))],
            "GDSF with a capped count and ghosts": [
                gdsf(f"min(hits + 0.5, {c})", start=f"if(away, past * {f} + {k}, 0)", g=g)
                for c, (f, k), g in grid((4, 8, 16, 32), ((0, 2), (0.5, 1), (0.5, 2), (1, 0), (1, 1)), (1, 2))],
            "GDSF with exponents": [
                gd(f"GDSF, count^{x}, size^{y}", x, y)
                for x, y in grid((0.25, 0.5, 0.75, 1, 2), (0.5, 0.75, 0.9, 1, 1.1, 1.25, 1.5, 2))],
            "GreedyDual*": [
                gd(f"GreedyDual*, exponent {e}, first request {w}, {f'{g} ghosts, {d} dropped' if g else 'no ghosts'}", e, e, w, 0, g, d)
                for e, w, (g, d) in grid((0.75, 1, 1.25, 1.5, 2), (0.5, 1), ((0, "oldest"),) + memory[1:])],
            "GDSP": [
                gd(f"GDSP, half-life {h or 'endless'}, first request {w}, {g} ghosts, {d} dropped", 1, 1, w, h, g, d)
                for h, w, (g, d) in grid((100000, 300000, 1000000, 3000000, 0), (0.5, 1), memory)],
            "LNC-R-W3": [
                engine.Policy(f"LNC-R-W3, K = {k}, b = {b}, {g} ghosts", "lncr", f"{k}|{b}|40|64|{g}")
                for k, b, g in grid((2, 3), (0, 0.3, 0.6, 1, 1.3), (0.5, 1, 2, 4))]}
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
