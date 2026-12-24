"""Does the main study's rule beat GDSF on unseen systems if it may compare more than eight objects?

    python scripts/larger_sample.py

Plan and predictions: last section of docs/FOLLOWUP.md, committed before the first of these replays. Uses the test traffic of
the extension and, for the CPU time, results/development/native-test-variants.json
(python -m rq2.native development --split test --variants). Writes results/followup/larger-sample.md.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, final, followup, report, stats, suite as suites  # noqa: E402

RULE, NO_COUNT, OLD = "the rule", "the rule without its hit count", "LRU-SP"
SAMPLES = {RULE: (32, 64), OLD: (32, 64), NO_COUNT: (64,)}
SEED = final.SEEDS[0]
TIMES = engine.ROOT / "results/development/native-test-variants.json"


def policies() -> dict[str, engine.Policy]:
    full = final.load("development")["candidate"]["rule"]
    counted, ratio = "min(hits, 3 * (res - age) / age)", "3 * (res - age) / age"
    assert counted in full
    text = {RULE: full, NO_COUNT: full.replace(counted, ratio), OLD: "age * size / (hits + 1)"}
    return {f"{n}, {k} objects": engine.rule(text[n], k=k) for n, ks in SAMPLES.items() for k in ks} | {followup.BASE: engine.BASELINES[followup.BASE]}


def replay(s: suites.Suite, ps: dict[str, engine.Policy] | None = None) -> dict:
    """Raw counts with one sampling seed, in the format of rq2.final."""
    ps = ps or policies()
    scores = s.measure(list(ps.values()), seed=SEED)
    return {"suite": s.describe(), "seeds": [SEED], "requests": list(scores[0].requests), "bytes": list(scores[0].bytes), "runs": {},
            "policies": {n: final.row(p, {SEED: x}) for (n, p), x in zip(ps.items(), scores)}}


def main() -> None:
    engine.build()
    followup.committed()
    stored = json.loads((engine.ROOT / "results/extension/test/reserve.json").read_text())
    seen = {f"{RULE}, 8 objects": "candidate of the main study", f"{OLD}, 8 objects": "LRU-SP", "the program of the extension": followup.PROGRAM}
    new = followup.save("reserve-larger-sample", replay(suites.split("reserve")))
    assert new["policies"][followup.BASE]["misses"] == stored["policies"][followup.BASE]["misses"]
    new["policies"] |= {n: stored["policies"][old] for n, old in seen.items()}
    s, base = report.Scores([new]), followup.BASE
    big, small, old = f"{RULE}, 64 objects", f"{RULE}, 32 objects", f"{OLD}, 64 objects"
    less = {k: followup.fewer(s, a, b) for k, (a, b) in {
        "big": (big, base), "small": (small, base), "old": (old, base), "against old": (big, old), "no count": (f"{NO_COUNT}, 64 objects", big),
        "program": ("the program of the extension", big)}.items()}
    cdn = 100 * (s.by_source(big)["metacdn"].mean() - s.by_source(base)["metacdn"].mean())
    held = [("the rule with 64 objects has 0.3 to 3% fewer misses than GDSF, interval above zero", followup.span(less["big"]), less["big"].low > 0 and 0.003 <= less["big"].value <= 0.03),
            ("with 32 objects the point estimate is above zero", followup.span(less["small"]), less["small"].value > 0),
            ("LRU-SP with 64 does not beat GDSF in the point estimate", followup.span(less["old"]), less["old"].value <= 0),
            ("the rule with 64 has at least 1% fewer misses than LRU-SP with 64, interval above zero", followup.span(less["against old"]), less["against old"].low > 0 and less["against old"].value >= 0.01),
            ("on Meta CDN the rule with 64 stays more than 2 points above GDSF", f"{cdn:+.2f} points", cdn > 2),
            ("without its hit count the rule with 64 is within 1% of the full rule", followup.span(less["no count"], 2), abs(less["no count"].value) <= 0.01),
            ("the program has fewer misses than the rule with 64, interval above zero", followup.span(less["program"]), less["program"].low > 0)]
    if TIMES.exists():
        ratio = report.cpu_ratio(json.loads(TIMES.read_text())["timings"], "candidate on 32 residents", base)
        held.append(("with 32 objects the rule needs more than 1.25 times the CPU time of GDSF", f"{ratio:.2f}", ratio > 1.25))
    true_gap = None
    if (engine.ROOT / "results/extension/raw/known-sizes.json").exists():
        r = report.Scores(followup.repaired())
        true_gap, small_gap = (100 * (r.mean(n, ("metacdn",)) - r.mean(base, ("metacdn",))) for n in (big, small))
    order = [f"{n}, {k} objects" for n in (RULE, OLD) for k in (8, 32, 64)] + [f"{NO_COUNT}, 64 objects", "the program of the extension", base]
    names = {n: "GDSF" if n == base else f"**{n}**" if n in (big, small) else n for n in order}

    checked = json.loads((engine.ROOT / "results/development/sensitivity.json").read_text())["omr_by_trace"]
    points = lambda d: {n: np.array(list(d[n].values())) for n in followup.CONFIRMATORY}  # noqa: E731
    gdsf, rows = points(checked["as registered"][base]), []
    for label, stored_as in ((RULE, "candidate"), (OLD, "LRU-SP")):
        for k in (8, 16, 32, 64):
            x = points(checked["as registered" if k == 8 else f"{k} samples"][stored_as])
            both = stats.improvement({n: np.concatenate([x[n], s.by_source(f"{label}, {k} objects")[n]]) for n in x},
                                     {n: np.concatenate([gdsf[n], s.by_source(base)[n]]) for n in x}) if f"{label}, {k} objects" in s.cell else None
            rows.append([label, k, report.pct(np.mean([v.mean() for v in x.values()])), followup.span(stats.improvement(x, gdsf)), followup.span(both) if both else ""])
    text = ["# The main study's rule with a larger sample", "", "Written by `python scripts/larger_sample.py`. Plan and predictions: last section of docs/FOLLOWUP.md, committed before these replays.",
            "Object miss ratios in percent. Average, interval and wins refer to Twitter and CloudPhysics.", report.CDN_NOTE, "",
            "## New traffic: the 40 systems of the extension's test", "", followup.comparison(s, names, base), "",
            "Byte miss ratio against GDSF, all four sources, in points: " + ", ".join(f"{n} {100 * (s.mean(n, None, 'bmr') - s.mean(base, None, 'bmr')):+.2f}" for n in (small, big)) + ".", "",
            "## Predictions", "", report.table(["prediction", "result", "held"], [[p, r, "**no**" if not ok else "only because of a fault, see below" if "Meta CDN" in p and true_gap is not None and true_gap < 2 else "yes"] for p, r, ok in held], "llr"), "",
            *([f"The prediction on Meta CDN held only because of the objects of unknown size. Without them the gap is {true_gap:+.2f} points, and with 32 objects {small_gap:+.2f}. So the",
               "rule with 32 or 64 objects meets the plan's condition on single sources. It still takes too much CPU time.", ""] if true_gap is not None else []),
            "## The traffic on which this was noticed: the 49 systems of the main study's test", "",
            report.table(["policy", "objects per eviction", "average", "fewer misses than GDSF, % [95%]", "both tests together, 89 systems"], rows, "lrrrr"), ""]
    (followup.OUT / "larger-sample.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
