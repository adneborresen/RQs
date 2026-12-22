"""Do the conclusions survive other assumptions? Exploratory; run it after the test.

    python -m rq2.prepare sensitivity
    python -m rq2.sensitivity development|extension

Repeats candidate against comparator, one sampling seed, when

* the memory budget is 0.3% or 30% of the bytes seen in the warm-up, sizes that no search used,
* metadata costs nothing (every policy may fill the whole budget with payload),
* sampled policies look at 16, 32 or 64 residents instead of 8,
* GDSF inserts a new object before it looks for a victim, as in the current libCacheSim, so that it can refuse objects,
* the Twitter test clusters come from the published binary files, phantom sizes included,
* all operations of the raw Twitter logs count as requests, not only the reads.

The last two exist for the 22 Twitter test clusters of the main study only, so the extension
uses these clusters there as well. Every row names its traces and repeats what the registered
settings give on exactly the same traces. Writes results/<study>/sensitivity.json and
sensitivity.md.
"""
from __future__ import annotations

import argparse
import dataclasses
import json

import numpy as np

from . import engine, final, report, select, stats, suite as suites
from .prepare import load_splits

ROOT = engine.ROOT
SEED = final.SEEDS[0]
SAMPLES = (16, 32, 64)
OTHER_BUDGETS = (0.003, 0.3)
REFUSING = engine.Policy("GDSF, inserts first", "gdsf", "insert_first")


def traffic(study: str) -> dict[str, tuple]:
    """name of the variant -> sources, suite, registered suite to compare with"""
    names = lambda s: [suites.trace_name(s, w) for w in load_splits()[s]["sensitivity"]]  # noqa: E731
    split = "test+transfer" if study == "development" else "reserve"
    confirmatory = report.LAYOUT[study].confirmatory

    def main_suite(**kw):
        if study == "extension":
            return suites.split("reserve", **kw)
        both = suites.twitter("test").cells + suites.split("transfer").cells
        return suites.Suite(split, both, **kw)

    def resized(share):
        manifest, one = json.loads(suites.MANIFEST.read_text()), {c.trace: c for c in main_suite().cells if c.source in confirmatory}
        return suites.Suite(f"budget {share:g}", [dataclasses.replace(c, budget=int(manifest[t]["stats"]["prefix_bytes"] * share)) for t, c in one.items()])
    clusters = suites.twitter("test")
    return {"as registered": (confirmatory, main_suite(), None),
            **{f"memory budget {100 * x:g}%": (confirmatory, resized(x), None) for x in OTHER_BUDGETS},
            "metadata free of charge": (confirmatory, main_suite(metadata=False), main_suite()),
            "published binary Twitter files": (("twitterbin",), suites.real("published", names("twitterbin")), clusters),
            "all operations, Twitter": (("twitterall",), suites.real("all operations", names("twitterall")), clusters)}


Traces = dict[str, dict[str, float]]  # source -> cluster or machine -> OMR


def by_source(score: suites.Score) -> Traces:
    source = {c.trace: c.source for c in score.cells}
    out: Traces = {}
    for t, v in score.by_trace().items():
        out.setdefault(source[t], {})[t.rsplit("-", 1)[1]] = v
    return out


def line(name: str, sources, scores: dict[str, Traces], reference: dict[str, Traces] | None, candidate: str, comparator: str) -> dict:
    """`reference`: the registered replays, reduced to the traces that both versions have."""
    twin = lambda s: s if s not in ("twitterbin", "twitterall") else "twitter"  # noqa: E731
    keep = {s: [t for t in scores[candidate][s] if not reference or t in reference[candidate][twin(s)]] for s in sources}
    pick = lambda p: {s: np.array([scores[p][s][t] for t in keep[s]]) for s in sources}  # noqa: E731
    mean = lambda p: float(np.mean([v.mean() for v in pick(p).values()]))  # noqa: E731
    r = stats.improvement(pick(candidate), pick(comparator))
    best = min((p for p in scores if p != candidate), key=mean)
    out = {"variant": name, "traces": {s: len(keep[s]) for s in sources}, "candidate": mean(candidate), "comparator": mean(comparator),
           "improvement": [r.value, r.low, r.high], "best_baseline": best, "best_baseline_omr": mean(best)}
    if reference:
        old = lambda p: {s: np.array([reference[p][twin(s)][t] for t in keep[s]]) for s in sources}  # noqa: E731
        out["registered_improvement"] = stats.improvement(old(candidate), old(comparator)).value
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=("development", "extension"))
    study = ap.parse_args().study
    final.frozen_commits(study)
    frozen, base = final.load(study), final.load(study)["comparator"]["name"]
    policies = {"candidate": select.STUDIES[study].policy(frozen["candidate"]["rule"])} | {p.name: p for p in select.ESTABLISHED}
    rows, raw = [], {}
    replay = lambda s, ps: {p: by_source(x) for p, x in zip(ps, s.measure(list(ps.values()), SEED))}  # noqa: E731
    for name, (sources, s, registered) in traffic(study).items():
        scores = raw[name] = replay(s, policies)
        rows.append(line(name, sources, scores, replay(registered, policies) if registered else None, "candidate", base))
        print(rows[-1], flush=True)
        if name == "as registered":
            raw[REFUSING.name] = replay(s, {REFUSING.name: REFUSING})
            rows.append(line("GDSF inserts before it evicts", sources, scores | raw[REFUSING.name], scores | {REFUSING.name: scores[base]}, "candidate", REFUSING.name))
            print(rows[-1], flush=True)
            for k in SAMPLES:  # everything that samples looks at k residents; the other policies stay as they are
                more = {p: engine.Policy(p, "rule", f"{k}|{q.args.split('|')[1]}") for p, q in policies.items() if q.kind == "rule"}
                if study == "extension":
                    continue  # nothing sampled takes part in the comparison
                raw[f"{k} samples"] = replay(s, more)
                rows.append(line(f"{k} samples", sources, scores | raw[f"{k} samples"], scores, "candidate", base))
                print(rows[-1], flush=True)
    out = ROOT / "results" / study
    (out / "sensitivity.json").write_text(json.dumps({"rows": rows, "omr_by_trace": raw}, indent=None, separators=(",", ":")) + "\n")
    table = [[r["variant"], ", ".join(f"{n} {report.SOURCE.get(s, 'Twitter')}" for s, n in r["traces"].items()), report.pct(r["candidate"]), report.pct(r["comparator"]),
              "{:+.1f} [{:+.1f}, {:+.1f}]".format(*(100 * x for x in r["improvement"])),
              f"{100 * r['registered_improvement']:+.1f}" if "registered_improvement" in r else "",
              f"{r['best_baseline']} {report.pct(r['best_baseline_omr'])}"] for r in rows]
    (out / "sensitivity.md").write_text("\n".join([
        f"# Sensitivity: {study}", "", f"Written by `python -m rq2.sensitivity {study}`. Object miss ratio in percent, comparator {base}, one sampling",
        "seed. Exploratory: these runs decide nothing.", "",
        report.table(["variant", "traces", "candidate", "comparator", "fewer misses, % [95% interval]", "same traces, as registered", "best baseline here"],
                     table, "llrrrrl"), ""]))
    print("wrote", (out / "sensitivity.md").relative_to(ROOT))


if __name__ == "__main__":
    main()
