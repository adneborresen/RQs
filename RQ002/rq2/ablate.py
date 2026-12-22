"""What is each part of a finalist worth? Hand-written variants on development and validation traffic.

    python -m rq2.ablate development|extension [--test]

`data/variants.json` lists the variants of each study with a sentence on what was changed. The
first one must be the frozen candidate, and those written after a test result was known are marked
"later". Every variant is replayed on the full development and
validation windows. The table shows how many more misses it has than the candidate, with a
bootstrap interval over the clusters of both splits. Because the candidate was chosen on this
traffic, small differences in its favour prove little. Writes results/<study>/ablation.json and
ablation.md.

`--test` repeats this once on the two confirmatory sources of the test, after the test had been
opened, with one sampling seed. Unmarked variants were committed before the first replay of that
traffic. It describes the frozen candidate and decides nothing. Writes ablation-test.json and
ablation-test.md.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import engine, final, programs, report, select, stats, suite as suites

ROOT = engine.ROOT
VARIANTS = ROOT / "data" / "variants.json"
SEEDS = (301, 302, 303)


def label(v: dict) -> str:
    return v["what"] + (" (added after the test)" if v.get("later") else "")


def policy(study: str, text: str) -> engine.Policy:
    known = engine.BASELINES | engine.PUBLISHED_SCORES | {engine.GDSF_FOOTPRINT.name: engine.GDSF_FOOTPRINT}
    return known.get(text) or (programs.charged(text) if study == "extension" and "priority:" in text else engine.rule(text))


def by_cluster(ps: list[engine.Policy], suite: suites.Suite) -> list[dict[str, dict[str, float]]]:
    """Mean over sampling seeds: per policy the object and byte miss ratio of every trace."""
    seeds = SEEDS if any(p.randomised for p in ps) else SEEDS[:1]
    runs = [suite.measure(ps, s) for s in seeds]
    return [{what: {t: float(np.mean([r[i].by_trace(what)[t] for r in runs])) for t in runs[0][i].by_trace(what)}
             for what in ("omr", "bmr")} for i in range(len(ps))]


def on_test(study: str, listed: list[dict], ps: list[engine.Policy]) -> None:
    sources = report.LAYOUT[study].confirmatory
    cells = suites.split("reserve", sources).cells if study == "extension" else \
        suites.twitter("test").cells + suites.split("transfer", [s for s in sources if s != "twitter"]).cells
    s = suites.Suite("ablation", cells)
    source = {c.trace: c.source for c in s.cells}
    scores = s.measure(ps, final.SEEDS[0])
    split = lambda x, what: {q: np.array([v for t, v in x.by_trace(what).items() if source[t] == q]) for q in sources}  # noqa: E731
    base, rows, out = split(scores[0], "omr"), [], []
    for v, x in zip(listed, scores):
        omr, bmr = split(x, "omr"), split(x, "bmr")
        change = stats.improvement(base, omr)
        apart = {q: stats.improvement({q: base[q]}, {q: omr[q]}).value for q in sources}
        worse = sum(int((omr[q] > base[q] * 1.001).sum()) for q in sources), sum(int((omr[q] < base[q] * 0.999).sum()) for q in sources)
        out.append({**v, "omr": {q: float(omr[q].mean()) for q in sources}, "bmr": {q: float(bmr[q].mean()) for q in sources},
                    "candidate_saves": [change.value, change.low, change.high], "candidate_saves_by_source": apart,
                    "traces_worse_better": worse, "omr_by_trace": x.by_trace()})
        first = v is listed[0]
        rows.append([label(v), *(report.pct(omr[q].mean()) for q in sources), "" if first else f"{100 * change.value:+.2f} [{100 * change.low:+.2f}, {100 * change.high:+.2f}]",
                     *("" if first else f"{100 * apart[q]:+.2f}" for q in sources), "" if first else f"{worse[0]} / {worse[1]}",
                     report.pct(np.mean([bmr[q].mean() for q in sources]))])
    folder, names = ROOT / "results" / study, [report.SOURCE[q] for q in sources]
    (folder / "ablation-test.json").write_text(json.dumps(out, indent=1) + "\n")
    text = [f"# What each part is worth on unseen traffic: {study}", "",
            f"Written by `python -m rq2.ablate {study} --test` after the test had been opened. It describes the frozen candidate and decides",
            f"nothing. {', '.join(f'{len(base[q])} {n} traces' for q, n in zip(sources, names))}, sampling seed {final.SEEDS[0]}. Object miss ratios in percent. The rules are in ablation.md.",
            "Unmarked variants were committed before the first replay of this traffic.", "",
            report.table(["variant", *names, "misses the candidate saves, % [95%]", *(f"... {n}" for n in names), "traces worse / better", "BMR"], rows, "l" + "r" * 7), ""]
    (folder / "ablation-test.md").write_text("\n".join(text))
    print("\n".join(text))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=("development", "extension"))
    ap.add_argument("--test", action="store_true", help="on the confirmatory test traffic, after the test")
    a = ap.parse_args()
    listed = json.loads(VARIANTS.read_text())[a.study]
    frozen = json.loads(select.frozen_path(a.study).read_text())["candidate"]["rule"]
    if listed[0]["rule"] != frozen:
        raise SystemExit(f"the first variant is not the frozen candidate:\n  {listed[0]['rule']}\n  {frozen}")
    ps = [policy(a.study, v["rule"]) for v in listed]
    if a.test:
        final.frozen_commits(a.study)
        return on_test(a.study, listed, ps)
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
        rows.append([label(v), f"`{v['rule']}`", report.pct(out[-1]["development"]), report.pct(out[-1]["validation"]),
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
