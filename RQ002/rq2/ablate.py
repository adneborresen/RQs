"""What is each part of a finalist worth? Hand-written variants, development and validation traffic only.

    python -m rq2.ablate development|extension

`data/variants.json` lists the variants of each study with a sentence on what was changed. The
first one must be the frozen candidate. Every variant is replayed on the full development and
validation windows. The table shows how many more misses it has than the candidate, with a
bootstrap interval over the clusters of both splits. No test trace is touched. Because the
candidate was chosen on this traffic, small differences in its favour prove little.
Writes results/<study>/ablation.json and ablation.md.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import engine, programs, report, select, stats, suite as suites

ROOT = engine.ROOT
VARIANTS = ROOT / "data" / "variants.json"
SEEDS = (301, 302, 303)


def policy(study: str, text: str) -> engine.Policy:
    known = engine.BASELINES | engine.PUBLISHED_SCORES | {engine.GDSF_FOOTPRINT.name: engine.GDSF_FOOTPRINT}
    return known.get(text) or (programs.charged(text) if study == "extension" and "priority:" in text else engine.rule(text))


def by_cluster(ps: list[engine.Policy], suite: suites.Suite) -> list[dict[str, dict[str, float]]]:
    """Mean over sampling seeds: per policy the object and byte miss ratio of every trace."""
    seeds = SEEDS if any(p.randomised for p in ps) else SEEDS[:1]
    runs = [suite.measure(ps, s) for s in seeds]
    return [{what: {t: float(np.mean([r[i].by_trace(what)[t] for r in runs])) for t in runs[0][i].by_trace(what)}
             for what in ("omr", "bmr")} for i in range(len(ps))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=("development", "extension"))
    a = ap.parse_args()
    listed = json.loads(VARIANTS.read_text())[a.study]
    frozen = json.loads(select.frozen_path(a.study).read_text())["candidate"]["rule"]
    if listed[0]["rule"] != frozen:
        raise SystemExit(f"the first variant is not the frozen candidate:\n  {listed[0]['rule']}\n  {frozen}")
    ps = [policy(a.study, v["rule"]) for v in listed]
    dev, val = by_cluster(ps, suites.twitter("development")), by_cluster(ps, suites.twitter("validation"))
    rows, out = [], []
    for v, d, w in zip(listed, dev, val):
        both = {x: np.array([*d[x].values(), *w[x].values()]) for x in ("omr", "bmr")}
        base = {x: np.array([*dev[0][x].values(), *val[0][x].values()]) for x in ("omr", "bmr")}
        change = stats.improvement({"clusters": base["omr"]}, {"clusters": both["omr"]})  # 1 - candidate / variant
        worse = int((both["omr"] > base["omr"] * 1.001).sum()), int((both["omr"] < base["omr"] * 0.999).sum())
        out.append({**v, "development": float(np.mean(list(d["omr"].values()))), "validation": float(np.mean(list(w["omr"].values()))),
                    "bmr": float(both["bmr"].mean()), "candidate_saves": [change.value, change.low, change.high],
                    "clusters_worse_better": worse, "omr_by_cluster": d["omr"] | w["omr"]})
        rows.append([v["what"], f"`{v['rule']}`", report.pct(out[-1]["development"]), report.pct(out[-1]["validation"]),
                     "" if v is listed[0] else f"{100 * change.value:+.2f} [{100 * change.low:+.2f}, {100 * change.high:+.2f}]",
                     "" if v is listed[0] else f"{worse[0]} / {worse[1]}", report.pct(both["bmr"].mean())])
    folder = ROOT / "results" / a.study
    (folder / "ablation.json").write_text(json.dumps(out, indent=1) + "\n")
    text = [f"# What each part is worth: {a.study}", "", f"Written by `python -m rq2.ablate {a.study}` on the full windows of the {len(dev[0]['omr'])} development and",
            f"{len(val[0]['omr'])} validation clusters. Object miss ratios in percent. Test traffic was not used. The candidate was chosen on",
            "this traffic, so small differences in its favour prove little.", "",
            report.table(["variant", "rule", "development", "validation", "misses the candidate saves, % [95%]", "clusters worse / better", "BMR"], rows, "llrrrrr"), ""]
    (folder / "ablation.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
