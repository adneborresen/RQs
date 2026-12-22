"""What does the low share of crossover cost genetic programming? Pilot development traffic only.

    python scripts/pilot_crossover.py

GP draws the operator again whenever a child is no use, and crossover fails more often than
mutation. So fewer than half of the children come from crossover, although the plan says half. Here
a slot keeps its operator until it has a new child (after 300 failures a mutation fills it). Both
variants run with the same 100 seeds. Writes results/pilot/crossover.md.
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import dsl, engine, report, search, stats, suite as suites  # noqa: E402

SEEDS, TRIES = range(1, 101), 300


def children(run: search.Run, rng: random.Random) -> list[dict]:
    seen, parents, out = {a.get("rpn") for a in run.attempts}, run.parents(), []
    while len(out) < search.CHILDREN:
        cross, tries = rng.random() < 0.5, 0
        while True:
            cross = cross and tries < TRIES
            chosen = rng.sample(parents, 2) if cross else [rng.choice(parents)]
            node = (search.crossover if cross else search.subtree_mutation)(rng, *(dsl.parse(p["rule"]) for p in chosen))
            tries += 1
            constants = [n[0] for n in dsl.walk(node) if len(n) == 1 and isinstance(n[0], float)]
            if (dsl.size(node) <= dsl.MAX_NODES and dsl.features(node) and dsl.rpn(node) not in seen
                    and all(abs(c) <= dsl.MAX_CONST for c in constants)):
                break
        seen.add(dsl.rpn(node))
        out.append({"rule": dsl.show(node), "how": "crossover" if cross else "subtree mutation", "parents": [p["id"] for p in chosen]})
    return out


def main() -> None:
    engine.build()
    s, rows, best = suites.pilot("development"), [], {}
    for name, make in (("as in the study", search.GENERATORS["gp-textbook"]), ("half of the slots", children)):
        share, best[name] = [], []
        for seed in SEEDS:
            run, rng = search.Run("gp-textbook", seed, s), random.Random(f"gp-textbook-{seed}")
            for _ in range(search.ROUNDS):
                run.spend(make(run, rng))
            share += [a["how"] == "crossover" for a in run.attempts if a["round"]]
            best[name].append(run.distinct()[0]["omr"])
        rows.append([name, f"{100 * np.mean(share):.0f}%", report.pct(np.median(best[name])), report.pct(np.mean(best[name]))])
    gain = stats.improvement({"seeds": np.array(best["half of the slots"])}, {"seeds": np.array(best["as in the study"])})
    p = stats.mann_whitney(best["half of the slots"], best["as in the study"])
    text = ["# What the low share of crossover costs", "", "Written by `python scripts/pilot_crossover.py`. Textbook GP on the pilot's development traffic, 32 attempts,",
            f"{len(SEEDS)} seeds. Best development OMR of a run in percent.", "",
            report.table(["crossover", "share of the children", "median run", "mean run"], rows), "",
            f"Half of the slots against the study's version: {100 * gain.value:+.2f}% fewer misses [{100 * gain.low:+.2f}, {100 * gain.high:+.2f}], Mann-Whitney p = {p:.2g}.", ""]
    (engine.ROOT / "results" / "pilot" / "crossover.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
