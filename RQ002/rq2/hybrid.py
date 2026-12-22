"""What does the model add after its first batch? Here genetic programming takes over from it.

    python -m rq2.hybrid gp-mixed 1 20

Run i begins with the same eight proposals as run i of the LLM-guided arm and spends its other
24 attempts with the operators of a GP variant. The two runs share the model's first batch.
Afterwards only the guided run goes on using what the model knows. Exploratory, see the changes at
the end of docs/PREREGISTRATION.md. Archives: results/development/gp-after-llm/.
"""
from __future__ import annotations

import argparse
import json
import random
import time

from . import engine, search

ARM = "gp-after-llm"
FOLDER = engine.ROOT / "results" / "development"


def run(variant: str, n: int) -> search.Run:
    source = json.loads((FOLDER / "llm-guided" / f"run-{n:03d}.json").read_text())
    first = [{k: a[k] for k in ("rule", "how", "parents", "reason") if k in a} for a in source["attempts"] if a["round"] == 1]
    r, rng = search.Run(ARM, n, search.SUITES["development"](n), FOLDER / ARM / f"run-{n:03d}.json"), random.Random(f"{ARM}-{variant}-{n}")
    r.spend(first)
    for _ in range(search.ROUNDS - 1):
        r.spend(search.GENERATORS[variant](r, rng))
    return r


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("variant", choices=("gp-textbook", "gp-mixed"))
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    a = ap.parse_args()
    for n in range(a.first, a.last + 1):
        t = time.time()
        best = run(a.variant, n).distinct()[0]
        print(f"{ARM} {n}: {best['omr']:.5f}  {best['rule']}  ({time.time() - t:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
