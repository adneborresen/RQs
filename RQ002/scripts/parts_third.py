"""What is each part of the program worth on the systems of the third test?

    python scripts/parts_third.py

Repeats the table "part of the program" of the README, which was made on the 40 systems of the first test, on the 104 systems of the third.
In the third test the simpler program is 0.4% worse than the full one. It differs in two parts, and this shows which of them matters.

Expected, written before the replays: (1) every part whose interval excluded zero on the 40 systems saves misses here as well, with an
interval above zero; (2) the grading of the bonus, the only part that we found nowhere else, is worth less than 0.2%; so (3) most of the 0.4%
comes from the limited credit; (4) a hard limit of the credit is at least as good as the smooth one.

It explains and decides nothing. Writes results/third/raw/parts.json and results/third/parts.md.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import ablate, engine, followup, report, suite as suites, third  # noqa: E402

PARTS = {"without the clock L": "the clock `L`", "without the size": "the size",
         "without the count of hits and the memory of evicted objects, which feeds it": "hits and the memory of evicted objects",
         "no memory of evicted objects": "memory of evicted objects alone", "an object never hit gets 1 credit instead of 0.5": "first request counts half, not in full",
         "credit without limit": "limited credit", "credit with a hard limit of 17": "smooth limit instead of a hard one at 17",
         "constant bonus of 2": "bonus only if the object was evicted just too early, instead of one for everyone",
         "bonus of 6 only if one more hit would have kept the object": "the same graded by `x`, instead of yes or no"}


def main() -> None:
    engine.build()
    rules = {v["what"]: v["rule"] for v in json.loads(ablate.VARIANTS.read_text())["extension"]}
    ps = {third.PROGRAM: ablate.policy("extension", rules["the candidate"])} | {w: ablate.policy("extension", rules[w]) for w in PARTS}
    d = followup.save("parts", third.measure(suites.split("third"), ps, {}), third.OUT)
    stored = json.loads((third.OUT / "raw" / "counts.json").read_text())
    assert d["policies"][third.PROGRAM] == stored["policies"][third.PROGRAM]
    s, rows = report.Scores([d]), []
    earlier = {v["what"]: v["candidate_saves"] for v in json.loads((engine.ROOT / "results/extension/ablation-test.json").read_text())}
    keep = np.isin(s.source, third.DECIDE)
    for what, part in PARTS.items():
        x = s.per_trace(what)[keep] / s.per_trace(third.PROGRAM)[keep]
        rows.append([part, "{:+.2f} [{:+.2f}, {:+.2f}]".format(*(100 * v for v in earlier[what])), followup.span(followup.fewer(s, third.PROGRAM, what, sources=third.DECIDE), 2),
                     *(f"{100 * followup.fewer(s, third.PROGRAM, what, sources=(n,)).value:+.2f}" for n in s.names()), f"{int((x > 1.001).sum())} / {int((x < 0.999).sum())}"])
    text = ["# What each part of the program is worth on the systems of the third test", "",
            "Written by `python scripts/parts_third.py` after the third test. It explains and decides nothing. Misses that the full program saves against the program",
            "without this part, in percent. Third test: average of CloudPhysics, Alibaba and Tencent, 104 systems. The changed programs are in results/extension/ablation.md.", "",
            report.table(["part", "first test, 40 systems", "third test, 104 systems", *(f"... {report.SOURCE[n]}" for n in s.names()), "systems worse / better without it, by more than 0.1%"], rows, "l" + "r" * 8), ""]
    (third.OUT / "parts.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
