"""Third test: the frozen policies on disk logs that no search, no test and no look had touched.

    python -m rq2.prepare third
    python -m rq2.third

Plan and predictions: docs/THIRD_TEST.md, committed before the logs were downloaded. Saves raw counts in results/third/raw/ and
tables in results/third/report.md. Counts that are already stored are compared and never overwritten.
"""
from __future__ import annotations

import json

import numpy as np

from . import engine, final, followup, plots, report, select, stats, suite as suites
from .followup import BASE, CONTROL, PAPER, PROGRAM, span
from .report import SOURCE, pct, table

ROOT = engine.ROOT
OUT = ROOT / "results" / "third"
PLAN = ROOT / "docs" / "THIRD_TEST.md"
DECIDE = ("cloudphysics", "alibaba", "tencentblock")  # the other two sources have too few independent systems
SEED = final.SEEDS[0]
RULE = "rule of the main study, {} objects"
SMITH = "PolicySmith's printed rule"
METHODS = ("llm-guided", "gp")


def policies() -> dict[str, engine.Policy]:
    every = final.policies("extension")
    rule = final.load("development")["candidate"]["rule"]
    return ({PROGRAM: every[PROGRAM], CONTROL: every[CONTROL]} | followup.published() | dict([next(iter(followup.simpler().items()))])
            | {RULE.format(k): engine.rule(rule, k=k) for k in (8, 32, 64)} | {SMITH: engine.Policy(SMITH, "policysmith", "1|0|1|2")}
            | {p.name: p for p in select.ESTABLISHED})


def finalists() -> dict[tuple[str, str], engine.Policy]:
    runs, policy = final.load("extension")["runs"], select.STUDIES["extension"].policy
    return {(m, r): policy(e["rule"]) for m in METHODS for r, e in runs[m].items()}


def measure(s: suites.Suite, ps: dict, runs: dict) -> dict:
    """Raw counts with one sampling seed, in the format of rq2.final."""
    scores, single = s.measure(list(ps.values()), seed=SEED), s.measure(list(runs.values()), seed=SEED)
    out = {"suite": s.describe(), "seeds": [SEED], "requests": list(scores[0].requests), "bytes": list(scores[0].bytes), "runs": {m: {} for m in METHODS},
           "policies": {n: final.row(p, {SEED: x}) for (n, p), x in zip(ps.items(), scores)}}
    for ((m, r), p), x in zip(runs.items(), single):
        out["runs"][m][r] = final.row(p, {SEED: x})
    return out


def all_tests(third: dict) -> report.Scores:
    """The program and GDSF on the traffic of all three tests, the Meta CDN logs without the requests of unknown size."""
    read = lambda f: json.loads((ROOT / "results" / f).read_text())  # noqa: E731
    blocks = [*followup.repaired(), read("followup/raw/twitter.json"), read("followup/raw/transfer.json"), third]
    return report.Scores([b | {"runs": {}, "policies": {n: b["policies"][n] for n in (PROGRAM, BASE)}} for b in blocks])


def draw(d: dict) -> None:
    rows = report.by_source_rows(report.Scores([d]), BASE, DECIDE)
    plots.by_source(rows[:-1] + [("Average of the first three", *rows[-1][1:])], "Fewer misses than GDSF on disk logs that nobody here had opened", "Frozen program of the extension; one dot per system",
                    OUT / "by-source.png")
    every = all_tests(d)
    rows = {n: r for n, r in zip(every.names(), report.by_source_rows(every, BASE, every.names()))}
    order = ("twitter", "cloudphysics", "alibaba", "tencentblock", "msr", "metastorage", "metakv", "wikimedia", "metacdn", "tencentphoto")
    rows["metacdn"] = (rows["metacdn"][0].replace("Meta CDN", "Meta CDN, corrected"), *rows["metacdn"][1:])
    plots.by_source([rows[n] for n in order], "Fewer misses than GDSF in all three tests", f"Frozen program of the extension; one dot for each of the {len(every.traces)} systems and logs",
                    OUT / "all-tests.png")


def best_established(s: report.Scores, sources: tuple[str, ...]) -> str:
    return min((p.name for p in select.ESTABLISHED), key=lambda n: s.mean(n, sources))


def write_up(d: dict) -> str:
    s = report.Scores([d])
    keep, wins = np.isin(s.source, DECIDE), s.per_trace(PROGRAM) < s.per_trace(BASE)
    less = lambda a, b, sources=DECIDE: followup.fewer(s, a, b, sources=sources)  # noqa: E731
    lead, points = less(PROGRAM, BASE), {n: 100 * (s.by_source(PROGRAM)[n].mean() - s.by_source(BASE)[n].mean()) for n in s.names()}
    bmr = 100 * (s.mean(PROGRAM, None, "bmr") - s.mean(BASE, None, "bmr"))
    single = {n: less(PROGRAM, BASE, (n,)) for n in s.names()}
    paper, control = less(PROGRAM, PAPER), less(PROGRAM, CONTROL)
    c = report.compare(s, ("gp",), DECIDE)["gp"]
    eight, many = (less(RULE.format(k), BASE) for k in (8, 64))
    best = {n: best_established(s, (n,)) for n in s.names()}
    ahead = {n: 100 * less(best[n], BASE, (n,)).value for n in ("alibaba", "tencentblock")}
    yes = lambda ok: "yes" if ok else "**no**"  # noqa: E731
    gain, worst = -c.difference["runs"].value, max(points, key=points.get)
    names = {PROGRAM: "**the program**", CONTROL: "control, best of 40 settings", PAPER: "GDSP, first request as in the paper", BASE: "GDSF",
             next(iter(followup.simpler())): "simpler program 1", RULE.format(32): RULE.format(32), RULE.format(64): RULE.format(64), RULE.format(8): RULE.format(8), SMITH: SMITH}
    names |= {p.name: p.name for p in select.ESTABLISHED if p.name not in names}
    names = dict(sorted(names.items(), key=lambda kv: s.mean(kv[0], DECIDE)))
    held = [
        ("1 to 6% fewer misses than GDSF, interval above zero", span(lead), lead.low > 0 and 0.01 <= lead.value <= 0.06),
        ("fewer misses than GDSF on each of the three sources", ", ".join(f"{SOURCE[n]} {100 * single[n].value:+.1f}" for n in DECIDE), all(single[n].value > 0 for n in DECIDE)),
        ("wins on at least 80% of the systems", f"{wins[keep].sum()} of {keep.sum()}", wins[keep].mean() >= 0.8),
        ("byte miss ratio at most 1 point above GDSF", f"{bmr:+.2f} points", bmr <= 1),
        ("no source more than 2 points above GDSF", f"worst: {SOURCE[worst]} {points[worst]:+.2f} points", points[worst] <= 2),
        ("0.3 to 3% fewer misses than GDSP, interval above zero", span(paper), paper.low > 0 and 0.003 <= paper.value <= 0.03),
        ("less than 1.5% from the control, and ahead", span(control), 0 < control.value < 0.015),
        ("guided finalists 0.5 to 3% fewer misses than genetic programming", f"{100 * gain:+.2f}", 0.005 <= gain <= 0.03),
        ("... in at least 18 of 20 pairs", f"{int((c.d < 0).sum())} of {len(c.d)}", (c.d < 0).sum() >= 18),
        ("... interval over runs and systems excludes zero", f"{-100 * c.difference['both'].high:+.2f} to {-100 * c.difference['both'].low:+.2f}", c.difference["both"].high < 0),
        ("the main study's rule has more misses than GDSF with 8 objects", span(eight), eight.value < 0),
        ("... and is within 2% of it with 64", span(many), abs(many.value) <= 0.02),
        ("on Alibaba or Tencent an established policy beats GDSF by more than 1%", ", ".join(f"{SOURCE[n]}: {best[n]} {x:+.1f}" for n, x in ahead.items()), max(ahead.values()) > 1)]
    of_source = [[SOURCE[n], int((s.source == n).sum()), pct(s.by_source(PROGRAM)[n].mean()), pct(s.by_source(BASE)[n].mean()),
                  span(single[n]) if n in DECIDE else f"{100 * single[n].value:+.1f}", f"{int(wins[s.source == n].sum())} of {int((s.source == n).sum())}",
                  best[n], f"{100 * less(PROGRAM, best[n], (n,)).value:+.1f}"] for n in s.names()]
    manifest, split = json.loads(suites.MANIFEST.read_text()), json.loads(suites.SPLITS.read_text())
    out = [[t, e["excluded"]] for n in s.names() for w in split[n]["third"] if "excluded" in (e := manifest[t := suites.trace_name(n, w)])]
    text = ["# Third test: disk logs that nobody here had opened", "",
            "Written by `python -m rq2.third`. Plan and predictions: docs/THIRD_TEST.md, committed before the logs were downloaded. Object miss ratios in percent.",
            "Average, interval and wins refer to CloudPhysics, Alibaba and Tencent, each with the same weight.", "",
            "## Verdict", "", table(["condition", "result", "met"], [
                ["fewer misses than GDSF, interval above zero", span(lead) + " %", yes(lead.low > 0)],
                ["byte miss ratio, average of all five sources, at most 1 point above GDSF", f"{bmr:+.2f} points", yes(bmr <= 1)],
                ["miss ratio of no source more than 2 points above GDSF", f"worst: {SOURCE[worst]} {points[worst]:+.2f} points", yes(points[worst] <= 2)]], "lrl"), "",
            table(["source", "systems", "program", "GDSF", "fewer misses, %", "systems won", "best established policy here", "fewer misses of the program than that, %"], of_source, "lrrrrrlr"), "",
            f"On the three deciding sources together the best established policy is {best_established(s, DECIDE)}; the program has {span(less(PROGRAM, best_established(s, DECIDE)))} % fewer misses than it.", "",
            f"Largest loss of the program on one system: {100 * (s.per_trace(PROGRAM) / s.per_trace(BASE) - 1).max():.1f}% more misses, "
            f"{s.traces[int(np.argmax(s.per_trace(PROGRAM) / s.per_trace(BASE)))]}.", "",
            "![By source](by-source.png)", "",
            "## All policies", "", followup.comparison(s, names, BASE, sources=DECIDE), "",
            "Byte miss ratio, average of the three: " + ", ".join(f"{names[n]} {pct(s.mean(n, DECIDE, 'bmr'))}" for n in (PROGRAM, CONTROL, PAPER, BASE, "S3-FIFO", "ARC", "LRU")) + ".", "",
            "## LLM-guided search against genetic programming, finalists of single runs", "", "The three sources together:", "", report.question2(s, ("gp",), DECIDE), "",
            *(x for n in DECIDE for x in (f"{SOURCE[n]}:", "", report.question2(s, ("gp",), (n,)), "")),
            "## Predictions", "", table(["prediction", "result", "held"], [[p, r, yes(ok)] for p, r, ok in held], "lrl"), "",
            "## Logs left out", "", table(["log", "reason"], out, "ll") if out else "None.", ""]
    return "\n".join(text)


def main() -> None:
    engine.build()
    followup.committed(PLAN)
    final.frozen_commits("extension")
    OUT.mkdir(parents=True, exist_ok=True)
    d = followup.save("counts", measure(suites.split("third"), policies(), finalists()), OUT)
    text = write_up(d)
    draw(d)
    (OUT / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
