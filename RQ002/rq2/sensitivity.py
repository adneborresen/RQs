"""Do the conclusions survive other assumptions? Exploratory; run it after the test.

    python -m rq2.prepare sensitivity
    python -m rq2.sensitivity development|extension

Repeats candidate against comparator, one sampling seed, when

* metadata costs nothing (every policy may fill the whole budget with payload),
* sampled policies look at 16, 32 or 64 residents instead of 8,
* the Twitter test clusters come from the published binary files, phantom sizes included,
* all operations of the raw Twitter logs count as requests, not only the reads.

Writes results/<study>/sensitivity.json and sensitivity.md.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import engine, final, report, select, stats, suite as suites
from .prepare import load_splits

ROOT = engine.ROOT
SEED = final.SEEDS[0]
SAMPLES = (16, 32, 64)


def traffic(study: str) -> dict[str, dict]:
    """name of the variant -> sources, suite"""
    names = lambda s: [suites.trace_name(s, w) for w in load_splits()[s]["sensitivity"]]  # noqa: E731
    split = "test+transfer" if study == "development" else "reserve"
    confirmatory = report.LAYOUT[study].confirmatory

    def main_suite(**kw):
        if study == "extension":
            return suites.split("reserve", **kw)
        both = suites.twitter("test").cells + suites.split("transfer").cells
        return suites.Suite(split, both, **kw)
    return {"as registered": (confirmatory, main_suite()),
            "metadata free of charge": (confirmatory, main_suite(metadata=False)),
            "published binary Twitter files": (("twitterbin",), suites.real("published", names("twitterbin"))),
            "all operations, Twitter": (("twitterall",), suites.real("all operations", names("twitterall")))}


def by_source(score: suites.Score) -> dict[str, np.ndarray]:
    source = {c.trace: c.source for c in score.cells}
    out: dict[str, list] = {}
    for t, v in score.by_trace().items():
        out.setdefault(source[t], []).append(v)
    return {k: np.array(v) for k, v in out.items()}


def line(name: str, sources, scores: dict[str, dict], candidate: str, comparator: str) -> dict:
    pick = lambda p: {s: scores[p][s] for s in sources}  # noqa: E731
    mean = lambda p: float(np.mean([v.mean() for v in pick(p).values()]))  # noqa: E731
    r = stats.improvement(pick(candidate), pick(comparator))
    best = min((p for p in scores if p != candidate), key=mean)
    return {"variant": name, "sources": list(sources), "candidate": mean(candidate), "comparator": mean(comparator),
            "improvement": [r.value, r.low, r.high], "best_baseline": best, "best_baseline_omr": mean(best)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=("development", "extension"))
    study = ap.parse_args().study
    final.frozen_commits(study)
    frozen, base = final.load(study), final.load(study)["comparator"]["name"]
    policies = {"candidate": select.STUDIES[study].policy(frozen["candidate"]["rule"])} | {p.name: p for p in select.ESTABLISHED}
    rows, raw = [], {}
    for name, (sources, s) in traffic(study).items():
        scores = {p: by_source(x) for p, x in zip(policies, s.evaluate(list(policies.values()), SEED))}
        raw[name] = {p: {k: v.tolist() for k, v in by.items()} for p, by in scores.items()}
        rows.append(line(name, sources, scores, "candidate", base))
        print(rows[-1], flush=True)
        if name == "as registered":
            for k in SAMPLES:  # everything that samples looks at k residents; the other policies stay as they are
                more = {p: engine.Policy(p, "rule", f"{k}|{q.args.split('|')[1]}") for p, q in policies.items() if q.kind == "rule"}
                if study == "extension":
                    continue  # nothing sampled takes part in the comparison
                wide = scores | {p: by_source(x) for p, x in zip(more, s.evaluate(list(more.values()), SEED))}
                raw[f"{k} samples"] = {p: {q: v.tolist() for q, v in wide[p].items()} for p in more}
                rows.append(line(f"{k} samples", sources, wide, "candidate", base))
                print(rows[-1], flush=True)
    out = ROOT / "results" / study
    (out / "sensitivity.json").write_text(json.dumps({"rows": rows, "omr_by_trace": raw}, indent=None, separators=(",", ":")) + "\n")
    table = [[r["variant"], report.pct(r["candidate"]), report.pct(r["comparator"]),
              "{:+.1f} [{:+.1f}, {:+.1f}]".format(*(100 * x for x in r["improvement"])),
              f"{r['best_baseline']} {report.pct(r['best_baseline_omr'])}"] for r in rows]
    (out / "sensitivity.md").write_text("\n".join([
        f"# Sensitivity: {study}", "", f"Written by `python -m rq2.sensitivity {study}`. Object miss ratio in percent, comparator {base}, one sampling",
        "seed. Exploratory: these runs decide nothing.", "",
        report.table(["variant", "candidate", "comparator", "fewer misses, % [95% interval]", "best baseline here"], table), ""]))
    print("wrote", (out / "sensitivity.md").relative_to(ROOT))


if __name__ == "__main__":
    main()
