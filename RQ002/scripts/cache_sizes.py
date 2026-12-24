"""Is the program also ahead in larger caches?

    python scripts/cache_sizes.py

In the tests a cache gets 1, 5 or 10% of the bytes of all objects that occur in the first tenth of a log. Publications usually take a share of
the objects of the whole log. By that measure our caches are small: 0.2, 1 and 2% in the middle log of every source. A reviewer of the fourth
test replayed its logs with 1 to 50% of the whole log and saw the lead of the program over GDSF shrink to nothing. This script does so for all
systems that count in the four tests, and for the nine policies of docs/FOURTH_TEST.md, part B. Everything else is as in the tests: the first
tenth only fills the cache, and all bookkeeping is paid from the budget. One sampling seed.

Expected, written on 2026-12-23 before the first run. Known were the reviewer's numbers for the program and GDSF on the fourth test.

1. The fourth test gives the reviewer's numbers: 4.7, 7.4, 6.3, 3.6, 2.2 and 0.4% fewer misses than GDSF with 1, 3, 10, 20, 30 and 50%.
2. In the other tests the program has fewer misses than GDSF with 1, 3 and 10%, with intervals above zero.
3. With 50% its lead is below 1.5% in every test.
4. S3-FIFO stays behind the program in every test and with every size, but with 50% by less than 3%.
5. The rule of the main study with eight objects has fewer misses than GDSF nowhere.

It decides nothing. Needs the traces of all four tests. Writes results/cache-sizes/.
"""
import dataclasses
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, fourth, plots, report, suite as suites, third  # noqa: E402
from rq2.followup import fewer, span  # noqa: E402
from rq2.report import SOURCE, pct, table  # noqa: E402

OUT = engine.ROOT / "results" / "cache-sizes"
SHARES = (1, 3, 10, 20, 30, 50)  # percent of the bytes of all objects in a log
REVIEWER = (4.7, 7.4, 6.3, 3.6, 2.2, 0.4)
GROUPS = {"first and second test": followup.CONFIRMATORY, "third test": third.DECIDE, "fourth test": fourth.NEW}
SHOWN = {third.PROGRAM: "**the program**", third.CONTROL: "control, best of 40 settings", third.PAPER: "GDSP, first request as in the paper", third.BASE: "GDSF",
         "S3-FIFO": "S3-FIFO", "ARC": "ARC", "SIEVE": "SIEVE", "LRU": "LRU", fourth.RULE: "rule of the main study, 8 objects"}


def logs() -> tuple[dict[str, list[suites.Cell]], dict[str, dict]]:
    """One cell per log of each group of tests, and the facts about all logs."""
    drawn = json.loads(fourth.CHOICE.read_text())["new"]
    found = {"first and second test": [c for n in ("reserve", "test", "transfer") for c in suites.split(n, followup.CONFIRMATORY).cells],
             "third test": suites.split("third", third.DECIDE).cells,
             "fourth test": fourth.suite("reads", [(s, w) for s in fourth.NEW for w in drawn[s]]).cells}
    old, new = (json.loads(f.read_text()) for f in (suites.MANIFEST, fourth.MANIFEST))
    facts = {c.trace: new[c.trace]["reads"] if g == "fourth test" else old[c.trace] for g, cells in found.items() for c in cells}
    found = {g: list({c.trace: c for c in cells}.values()) for g, cells in found.items()}
    assert [len(cells) for cells in found.values()] == [89, 104, 74]
    return found, facts


def of_size(d: dict, k: int) -> dict:
    """The part of the raw counts with the k-th cache size."""
    pick = lambda xs: xs[k::len(SHARES)]  # noqa: E731
    return {"suite": {"cells": pick(d["suite"]["cells"])}, "requests": pick(d["requests"]), "bytes": pick(d["bytes"]), "runs": {},
            "policies": {n: p | {q: {seed: pick(v) for seed, v in p[q].items()} for q in ("misses", "missed_bytes")} for n, p in d["policies"].items()}}


def agrees(d: dict, his: dict) -> tuple[int, int]:
    """Misses counted by the reviewer, with a converter and a simulator of its own, and how many of them differ from ours."""
    at, label = {(c["trace"], c["budget"]): i for i, c in enumerate(d["suite"]["cells"])}, {"program": third.PROGRAM, "GDSF": third.BASE, "S3-FIFO": "S3-FIFO"}
    both = [(m, next(iter(d["policies"][label[p]]["misses"].values()))[at[t, x["object bytes"] * int(k) // 100]]) for t, x in his.items() for p, row in x["misses"].items() for k, m in row.items()]
    return len(both), sum(a != b for a, b in both)


def lead(s: report.Scores, sources: tuple[str, ...]) -> list[str]:
    """The program against GDSF: interval, systems won, and the middle system."""
    a, b = s.per_trace(third.PROGRAM), s.per_trace(third.BASE)
    return [span(fewer(s, third.PROGRAM, third.BASE, sources=sources)), f"{int((a < b).sum())} of {len(a)}", f"{100 * np.median(1 - a / b):+.1f}"]


def write_up(raw: dict[str, dict], found: dict[str, list[suites.Cell]], facts: dict[str, dict]) -> str:
    s = {g: [report.Scores([of_size(d, k)]) for k in range(len(SHARES))] for g, d in raw.items()}
    where = [(g, n) for g, sources in GROUPS.items() for n in sources]
    rows = []
    for g, n in where:
        x = np.array([[100 * b / facts[c.trace]["stats"]["object_bytes"] for b in facts[c.trace]["budgets"]] for c in found[g] if c.source == n])
        rows.append([f"{SOURCE[n]}, {g}", len(x), *(f"{v:.2f}" for v in np.median(x, axis=0)), f"{x[:, 2].min():.2f} to {x[:, 2].max():.1f}"])
    text = ["# Caches of other sizes", "", "Written by `python scripts/cache_sizes.py` after all tests, because a reviewer had seen the lead shrink in larger caches. It decides nothing.", "",
            "## How large the caches of the tests are", "", "In percent of the bytes of all objects in the whole log, middle log of a source.", "",
            table(["source", "logs", "smallest cache of the test", "middle", "largest", "largest, range over the logs"], rows), "",
            "## The program against GDSF", "", "A cache of x% holds x% of the bytes of all objects in the log. Fewer misses in percent [95% interval], systems on which the program has fewer, and the lead on the", "middle system.", "",
            table(["cache size", *(h for g in GROUPS for h in (g, "won", "middle system"))], [[f"{p}%", *(x for g, sources in GROUPS.items() for x in lead(s[g][k], sources))] for k, p in enumerate(SHARES)]), "",
            table(["cache size", *(f"{SOURCE[n]}, {g} ({sum(c.source == n for c in found[g])})" for g, n in where)], [[f"{p}%", *(span(fewer(s[g][k], third.PROGRAM, third.BASE, sources=(n,))) for g, n in where)] for k, p in enumerate(SHARES)]), "",
            "![Lead over GDSF by cache size](by-size.png)", "", "## All policies", "",
            "Fewer misses than GDSF in percent, the best of each column in bold. A first request to an object after the warm-up misses in every cache; the larger the cache, the less there is left to win."]
    for g, sources in GROUPS.items():
        value = {p: [100 * (1 - x.mean(p, sources) / x.mean(third.BASE, sources)) for x in s[g]] for p in SHOWN}
        best = [max(v[k] for v in value.values()) for k in range(len(SHARES))]
        order = sorted(SHOWN, key=lambda p: -sum(value[p]))
        first = np.mean([np.mean([(e := facts[c.trace]["stats"])["first_requests_after_prefix"] / (e["requests"] - e["prefix_requests"]) for c in found[g] if c.source == n]) for n in sources])
        text += ["", f"### {g.capitalize()}", "",
                 table(["policy", *(f"{p}%" for p in SHARES)], [[SHOWN[p], *(f"**{v:+.1f}**" if v == b else "" if p == third.BASE else f"{v:+.1f}" for v, b in zip(value[p], best))] for p in order]
                       + [["*misses of GDSF, % of the requests*", *(pct(x.mean(third.BASE, sources), 1) for x in s[g])], ["*first requests, which miss in every cache, %*", *[pct(first, 1)] * len(SHARES)]]), "",
                 "The program against S3-FIFO, fewer misses in percent: " + ", ".join(f"{p}% {span(fewer(x, third.PROGRAM, 'S3-FIFO', sources=sources))}" for p, x in zip(SHARES, s[g])) + "."]
    val = lambda g, k, a, b: fewer(s[g][k], a, b, sources=GROUPS[g])  # noqa: E731
    fourth_ = [100 * val("fourth test", k, third.PROGRAM, third.BASE).value for k in range(len(SHARES))]
    low = {(g, p): val(g, SHARES.index(p), third.PROGRAM, third.BASE).low for g in ("first and second test", "third test") for p in (1, 3, 10)}
    half = [100 * val(g, -1, third.PROGRAM, third.BASE).value for g in GROUPS]
    s3 = {(g, p): 100 * val(g, k, third.PROGRAM, "S3-FIFO").value for g in GROUPS for k, p in enumerate(SHARES)}
    rule = {(g, p): 100 * val(g, k, fourth.RULE, third.BASE).value for g in GROUPS for k, p in enumerate(SHARES)}
    yes = {True: "yes", False: "**no**"}
    count, wrong = agrees(raw["fourth test"], json.loads((OUT / "raw" / "reviewer.json").read_text()))
    text += ["", "## What we had expected", "", "Written in the script before its first run.", "",
             table(["expected", "result", "held"], [
                 ["1. the fourth test gives the reviewer's numbers", ", ".join(f"{x:.1f}" for x in fourth_), yes[all(abs(a - b) < 0.0501 for a, b in zip(fourth_, REVIEWER))]],
                 ["2. in the other tests the program is ahead of GDSF with 1, 3 and 10%, intervals above zero", f"lowest end of the six intervals {100 * min(low.values()):+.1f}", yes[min(low.values()) > 0]],
                 ["3. with 50% the lead is below 1.5% in every test", ", ".join(f"{x:+.1f}" for x in half), yes[max(half) < 1.5]],
                 ["4. S3-FIFO stays behind the program everywhere", f"smallest lead {min(s3.values()):+.1f} ({', '.join(map(str, min(s3, key=s3.get)))}%)", yes[min(s3.values()) > 0]],
                 ["... with 50% by less than 3%", ", ".join(f"{s3[g, 50]:+.1f}" for g in GROUPS), yes[max(s3[g, 50] for g in GROUPS) < 3]],
                 ["5. the rule of the main study has fewer misses than GDSF nowhere", f"best {max(rule.values()):+.1f} ({', '.join(map(str, max(rule, key=rule.get)))}%)", yes[max(rule.values()) <= 0]]], "lll"), "",
             f"The reviewer's counts for the fourth test are in raw/reviewer.json: {count - wrong} of {count} come out again. With 3% both give {fourth_[1]:.2f}% fewer misses than GDSF; it had reported 7.4, rounded twice.", ""]
    panels = {}
    for n, reads in dict.fromkeys((n, g == "fourth test") for g, n in where):  # a source of several tests gets one panel, but reads only stay apart
        groups = [g for g, m in where if m == n and (g == "fourth test") == reads]
        joined = [report.Scores([of_size(raw[g], k) for g in groups]) for k in range(len(SHARES))]
        panels[f"{SOURCE[n]}{', only reads' * reads} ({int((joined[0].source == n).sum())})"] = [fewer(x, third.PROGRAM, third.BASE, sources=(n,)) for x in joined]
    plots.lead_by_size(panels, SHARES, "Above zero: fewer misses than GDSF. Bands: 95% intervals. Number of systems in brackets. On this scale the caches of the tests are about 0.2 to 2%.", OUT / "by-size.png")
    return "\n".join(text)


def main() -> None:
    engine.build()
    OUT.mkdir(parents=True, exist_ok=True)
    found, facts = logs()
    ps = {n: p for n, p in third.policies().items() if n in SHOWN}
    assert len(ps) == len(SHOWN)
    raw = {}
    for g, cells in found.items():
        s = suites.Suite(g, [dataclasses.replace(c, budget=facts[c.trace]["stats"]["object_bytes"] * p // 100) for c in cells for p in SHARES])
        for n, p in ps.items():  # one after another, so that a finished policy is remembered
            s.measure([p], seed=third.SEED)
            print(g, n, flush=True)
        raw[g] = followup.save(g.replace(" ", "-"), third.measure(s, ps, {}), OUT)
    text = write_up(raw, found, facts)
    (OUT / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
