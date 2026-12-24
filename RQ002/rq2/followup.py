"""Follow-up tests: each study's finding on the other study's test traffic.

    python -m rq2.followup

Plan and predictions: docs/FOLLOWUP.md, committed before the first of these replays. Saves raw counts in
results/followup/raw/ and tables in results/followup/report.md. If raw counts are already stored, every count is
compared with them and nothing is overwritten.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

from . import engine, final, report, select, stats, suite as suites
from .report import METHOD, SOURCE, pct, table

ROOT = engine.ROOT
OUT = ROOT / "results" / "followup"
PLAN = ROOT / "docs" / "FOLLOWUP.md"
CONFIRMATORY = ("twitter", "cloudphysics")
SEEN = ("twitter-02", "twitter-03")  # the program had been replayed on these two before the plan was written
PROGRAM, CONTROL, GDSP = "candidate", "tuned GDSF with a capped count and ghosts", "tuned GDSP"
PAPER = "GDSP, first request as in the paper"
COUNT, RATIO, BASE = "full rule", "without the hit count", "GDSF"


def simpler() -> dict[str, engine.Policy]:
    """The two shorter versions of the program, from the list of ablations."""
    listed = json.loads((ROOT / "data" / "variants.json").read_text())["extension"]
    return {v["what"]: select.STUDIES["extension"].policy(v["rule"]) for v in listed if v["what"].startswith("simplified")}


def published() -> dict[str, engine.Policy]:
    """GDSP with the paper's value for a first request, which the grid had missed. Constants from scripts/gdsp_first_request.py."""
    return {PAPER: engine.Policy(PAPER, "greedydual", f"1|1|40|{1 / 3}|300000|1|oldest")}


def committed(plan: Path = PLAN) -> None:
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    if git("rev-parse", "--git-dir") and (git("status", "--porcelain", "--", str(plan)) or not git("log", "-1", "--format=%H", "--", str(plan))):
        raise SystemExit(f"{plan.relative_to(ROOT)} has to be committed before the replays")


def save(name: str, d: dict, folder: Path = OUT) -> dict:
    d, path = json.loads(json.dumps(d)), folder / "raw" / f"{name}.json"
    if path.exists():
        if json.loads(path.read_text()) != d:
            raise SystemExit(f"DIFFERENT from {path.relative_to(ROOT)}")
        print(f"every count is identical to {path.relative_to(ROOT)}", flush=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(select.dump(d))
        print(f"wrote {path.relative_to(ROOT)}", flush=True)
    return d


def plain(s: suites.Suite, ps: dict[str, engine.Policy]) -> dict:
    """Raw counts of some policies with all five sampling seeds, in the format of rq2.final."""
    by_seed = {k: s.measure(list(ps.values()), seed=k) for k in final.SEEDS}
    first = by_seed[final.SEEDS[0]][0]
    return {"suite": s.describe(), "seeds": list(final.SEEDS), "requests": list(first.requests), "bytes": list(first.bytes), "runs": {},
            "policies": {n: final.row(p, {k: by_seed[k][i] for k in (final.SEEDS if p.randomised else final.SEEDS[:1])}) for i, (n, p) in enumerate(ps.items())}}


def without(tests: list[dict], drop: tuple[str, ...]) -> list[dict]:
    """The same counts without some traces."""
    def cut(d: dict) -> dict:
        keep = [i for i, c in enumerate(d["suite"]["cells"]) if c["trace"] not in drop]
        pick = lambda xs: [xs[i] for i in keep]  # noqa: E731
        thin = lambda row: row | {k: {seed: pick(v) for seed, v in row[k].items()} for k in ("misses", "missed_bytes")}  # noqa: E731
        return d | {"suite": d["suite"] | {"cells": pick(d["suite"]["cells"])}, "requests": pick(d["requests"]), "bytes": pick(d["bytes"]),
                    "policies": {n: thin(r) for n, r in d["policies"].items()},
                    "runs": {m: {r: thin(row) for r, row in by.items()} for m, by in d["runs"].items()}}
    return [cut(d) for d in tests]


def repaired(reading: str = "known-sizes") -> list[dict]:
    """The raw counts of the extension's test, but the Meta CDN logs without the requests whose size is unknown (scripts/unknown_sizes.py) or in
    another reading (scripts/partial_requests.py)."""
    read = lambda f: json.loads((ROOT / "results" / f).read_text())  # noqa: E731
    first, new = read("extension/test/reserve.json"), read(f"extension/raw/{reading}.json")
    for later in ("reserve-gdsp", "reserve-larger-sample"):
        first["policies"] |= read(f"followup/raw/{later}.json")["policies"]
    logs = tuple(c["trace"] for c in new["suite"]["cells"])
    common = [n for n in first["policies"] if n in new["policies"]]
    return [d | {"policies": {n: d["policies"][n] for n in common}} for d in (*without([first], logs), new)]


def fewer(s: report.Scores, a: str, b: str, what: str = "omr", sources: tuple[str, ...] = CONFIRMATORY) -> stats.Interval:
    """How many fewer misses a has than b, or with what="bmr" how many fewer missed bytes."""
    return stats.improvement(s.by_source(a, sources, what), s.by_source(b, sources, what))


def span(r: stats.Interval, digits: int = 1) -> str:
    return f"{100 * r.value:+.{digits}f} [{100 * r.low:+.{digits}f}, {100 * r.high:+.{digits}f}]"


def comparison(s: report.Scores, names: dict[str, str], base: str, digits: int = 1, sources: tuple[str, ...] = CONFIRMATORY) -> str:
    """names: label in the raw counts -> label in the table"""
    keep, rows = np.isin(s.source, sources), []
    b = s.per_trace(base)
    for label, name in names.items():
        x = s.per_trace(label)
        rows.append([name, pct(s.mean(label, sources)), *(["", "", ""] if label == base else [
            span(fewer(s, label, base, sources=sources), digits), f"{int((x < b)[keep].sum())} of {keep.sum()}", f"{100 * (x / b - 1)[keep].max():+.1f}"]),
            *(pct(v.mean()) for v in s.by_source(label).values())])
    return table(["policy", "average", f"fewer misses than {names[base]}, % [95%]", "systems won", "worst system, % more misses",
                  *(f"{SOURCE[n]} ({len(v)})" for n, v in s.by_source(base).items())], rows)


def with_programs(s: suites.Suite) -> dict:
    """Everything that the extension's test replays, the two shorter programs and GDSP as in the paper."""
    d = final.measure(s, "extension")
    d["policies"] |= plain(s, simpler() | published())["policies"]
    return d


def with_and_without_count(s: suites.Suite) -> dict:
    rule, counted, ratio = final.load("development")["candidate"]["rule"], "min(hits, 3 * (res - age) / age)", "3 * (res - age) / age"
    if counted not in rule:
        raise SystemExit("the frozen rule is not the one that the plan describes")
    return plain(s, {COUNT: engine.rule(rule), RATIO: engine.rule(rule.replace(counted, ratio)), BASE: engine.BASELINES[BASE]})


def write_up(tests: list[dict], gdsp: dict, charged_: dict, free_: dict) -> str:
    s, rest, base = report.Scores(tests), report.Scores(without(tests, SEEN)), BASE
    first = json.loads((ROOT / "results" / "extension" / "test" / "reserve.json").read_text())
    first["policies"] |= gdsp["policies"]
    both = report.Scores([first, *tests])  # only for labels that both tests have
    charged, free = report.Scores([charged_]), report.Scores([free_])
    shorter, size = list(simpler()), {n: int((s.source == n).sum()) for n in CONFIRMATORY}
    names = {PROGRAM: "**the program of the extension**", "best of llm-guided": "best LLM-guided run", shorter[0]: "simpler program 1", shorter[1]: "simpler program 2",
             CONTROL: "control, best of 40 settings", PAPER: "GDSP (2000), first request as in the paper", GDSP: "GDSP, best of 40 settings", base: "GDSF", "candidate of the main study": "evolved rule of the main study", "S3-FIFO": "S3-FIFO", "LRU": "LRU"}
    names = {k: v for k, v in names.items() if k in s.cell}
    guided = s.matrix("llm-guided")
    keep, gdsf = np.isin(s.source, CONFIRMATORY), s.by_source(base, CONFIRMATORY)
    of_runs = [stats.improvement({n: m[s.source == n] for n in CONFIRMATORY}, gdsf) for m in guided]
    against = {k: fewer(s, PROGRAM, k) for k in (PAPER, GDSP, CONTROL, *shorter)}
    joint = report.compare(both, ("gp",), ("twitter",))["gp"].difference["both"]
    known = {k: names[k] for k in (PROGRAM, "best of llm-guided", CONTROL, PAPER, GDSP, base)}
    twitter = report.compare(s, ("gp",), ("twitter",))["gp"]
    batch = report.compare(s, ("llm-guided@8",), ("twitter",))["llm-guided@8"]
    a, d, won = fewer(s, PROGRAM, base), fewer(charged, RATIO, COUNT), int((s.per_trace(PROGRAM) < s.per_trace(base))[keep].sum())
    d_free = fewer(free, RATIO, COUNT)
    points = {n: 100 * (s.by_source(PROGRAM)[n].mean() - s.by_source(base)[n].mean()) for n in s.names() if n not in CONFIRMATORY}
    diff = twitter.difference["runs"].value
    held = [
        ("A", "1.5 to 4.5% fewer misses than GDSF, interval above zero", span(a), a.low > 0 and 0.015 <= a.value <= 0.045),
        ("A", "wins on at least 44 of the 49 systems", f"{won} of {keep.sum()}", won >= 44),
        ("A", "Wikimedia and Meta key-value at most 1 point above GDSF", ", ".join(f"{SOURCE[n]} {x:+.2f}" for n, x in points.items()), max(points.values()) <= 1),
        ("B", "the control beats GDSF, interval above zero", span(fewer(s, CONTROL, base)), fewer(s, CONTROL, base).low > 0),
        ("B", "the program has less than 1% fewer misses than the control", span(against[CONTROL]), against[CONTROL].value < 0.01),
        ("B", "simpler program 1 is within 1% of the program", span(against[shorter[0]]), abs(against[shorter[0]].value) <= 0.01),
        ("C", "on Twitter 0.5 to 2% fewer misses than genetic programming, p < 0.05", f"{-100 * diff:+.2f}%, p = {twitter.p:.2g}", 0.005 <= -diff <= 0.02 and twitter.p < 0.05),
        ("C", "all 32 attempts and the first eight differ by less than 0.5%", f"{100 * batch.difference['runs'].value:+.2f}%", abs(batch.difference["runs"].value) < 0.005),
        ("C", "at least 18 of the 20 guided finalists beat GDSF", f"{sum(x.value > 0 for x in of_runs)} of {len(of_runs)}, {sum(x.low > 0 for x in of_runs)} with an interval above zero",
         sum(x.value > 0 for x in of_runs) >= 18),
        ("C", "both tests together: interval over runs and Twitter clusters excludes zero", f"{100 * joint.value:+.2f} [{100 * joint.low:+.2f}, {100 * joint.high:+.2f}] % more misses", joint.high < 0),
        ("E", "0.5 to 2.5% fewer misses than GDSP, interval above zero", span(against[GDSP]), against[GDSP].low > 0 and 0.005 <= against[GDSP].value <= 0.025),
        ("E", "0.3 to 2% fewer misses than GDSP with the paper's first request, interval above zero", span(against[PAPER]), against[PAPER].low > 0 and 0.003 <= against[PAPER].value <= 0.02),
        ("D", "equivalent: interval within 1% on both sides", span(d, 2), -0.01 < d.low and d.high < 0.01),
        ("D", "without the count not worse in the point estimate", span(d, 2), d.value >= 0),
        ("D", "closer to zero with free metadata", span(d_free, 2), abs(d_free.value) < abs(d.value)),
    ]
    held.sort(key=lambda x: x[0])
    text = ["# Follow-up tests", "", "Written by `python -m rq2.followup`. Plan and predictions: docs/FOLLOWUP.md, committed before these replays. Object miss ratios in",
            "percent. Average, interval and wins refer to Twitter and CloudPhysics.", report.CDN_NOTE, "",
            "## A, B and E. The extension's program on the test traffic of the main study", "", comparison(s, names, base), "",
            f"Without the two clusters that had been seen before ({', '.join(SEEN)}): {span(fewer(rest, PROGRAM, base))}. Byte miss ratio of the program, all sources: "
            f"{100 * (s.mean(PROGRAM, None, 'bmr') - s.mean(base, None, 'bmr')):+.2f} points against GDSF.", "",
            "The program against the shorter versions and the control, fewer misses in %: " + ", ".join(f"{names[k]} {span(v)}" for k, v in against.items()) + ".", "",
            "Both tests of the program together:", "", comparison(both, known, base), "",
            f"The program against GDSP with the paper's first request, both tests together: {span(fewer(both, PROGRAM, PAPER))}, against GDSP from the grid {span(fewer(both, PROGRAM, GDSP))}, against the control {span(fewer(both, PROGRAM, CONTROL))}.", "",
            "Missed bytes, both tests together, the program against " + ", ".join(f"{names.get(k, k)} {span(fewer(both, PROGRAM, k, 'bmr'))}" for k in (base, "S3-FIFO", "ARC", PAPER))
            + " (fewer in %).", "",
            "## C. Search methods, finalists of single runs on the test traffic of the main study", "",
            f"{size['twitter']} Twitter clusters:", "", report.question2(s, ("gp",), ("twitter",)), "",
            f"{size['cloudphysics']} CloudPhysics machines:", "", report.question2(s, ("gp",), ("cloudphysics",)), "",
            *(x for n, things in (("twitter", "Twitter clusters"), ("cloudphysics", "CloudPhysics machines"))
              for x in (f"Both tests together, {int((both.source == n).sum())} {things}:", "", report.question2(both, ("gp",), (n,)), "")),
            f"What do rounds two to four add? {size['twitter']} Twitter clusters:", "", report.question2(s, ("llm-guided@8",), ("twitter",)), "",
            "Median miss ratio of the finalists on the Twitter clusters: " + ", ".join(f"{METHOD[m]} {pct(float(np.median(s.run_means(m, ('twitter',)))))}" for m in ("llm-guided", "llm-guided@8", "gp"))
            + f", GDSF {pct(s.mean(base, ('twitter',)))}.", "",
            "## D. The main study's rule without its hit count on the test traffic of the extension", "",
            "Metadata charged:", "", comparison(charged, {COUNT: "full rule", RATIO: "**without the count**", base: "GDSF"}, COUNT, 2), "",
            "Metadata free:", "", comparison(free, {COUNT: "full rule", RATIO: "**without the count**", base: "GDSF"}, COUNT, 2), "",
            "## Predictions", "", table(["test", "prediction", "result", "held"], [[t, p, r, "yes" if ok else "**no**"] for t, p, r, ok in held], "lllr"), ""]
    return "\n".join(text)


def main() -> None:
    engine.build()
    committed()
    final.frozen_commits("extension")
    tests = [save(name, with_programs(s)) for name, s in (("twitter", suites.twitter("test")), ("transfer", suites.split("transfer")))]
    text = write_up(tests, save("reserve-gdsp", plain(suites.split("reserve"), published())),
                    save("reserve", with_and_without_count(suites.split("reserve"))),
                    save("reserve-metadata-free", with_and_without_count(suites.split("reserve", metadata=False))))
    (OUT / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
