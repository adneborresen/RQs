"""Part C of the fourth test: reads and writes share the cache, but only the misses of reads count.

    python -m rq2.fourth prepare
    python scripts/read_misses.py

Plan and predictions: docs/FOURTH_TEST.md. The first 5 million requests of the new volumes and of the disk logs of the earlier tests, if at least 500,000 of them are
reads. The second simulator replays the five policies that it has. Its counts of all misses are compared with the stored ones where there are any.

Writes results/fourth/raw/read-misses.json and results/fourth/read-misses.md. Decides nothing.
"""
import concurrent.futures as cf
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import second_simulator as second  # noqa: E402
from rq2 import followup, fourth, prepare, report, suite as suites, third  # noqa: E402
from rq2.report import SOURCE, table  # noqa: E402

PROGRAM, BASE = fourth.PROGRAM, fourth.BASE
SHOWN = {PROGRAM: "**the program**", fourth.CONTROL: "control, best of 40 settings", fourth.PAPER: "GDSP, first request as in the paper", BASE: "GDSF", "LRU": "LRU"}
GROUPS = {"new": ("The 80 new volumes", fourth.NEW), "known": ("The disk logs of the earlier tests", third.DECIDE)}


def replay(program: Path, logs, new: bool) -> dict[str, dict]:
    """Raw counts in the format of rq2.final: of all requests, and of the reads among them."""
    manifest = json.loads(fourth.MANIFEST.read_text())
    logs = [(s, n, manifest[n]["mixed"]) for s, w in logs if "excluded" not in manifest[n := suites.trace_name(s, w)]["mixed"]]

    def one(log):
        s, n, e = log
        trace = fourth.READINGS / "mixed" / f"{n}.rqt" if new else prepare.TRACES / s / f"{n}.rqt"
        return second.replay(program, trace, e["budgets"], e["warmup"], operations=fourth.READINGS / "mixed" / f"{n}.operations")
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        found = list(ex.map(one, logs))
    cells = [{"trace": n, "source": s, "budget": b} for s, n, e in logs for b in e["budgets"]]
    column = lambda name, i: [int(x) for f in found for x in f[name][:, i]]  # noqa: E731
    return {what: {"suite": {"cells": cells}, "requests": column(BASE, k + 2), "bytes": column(BASE, k + 3), "runs": {},
                   "policies": {n: {"kind": "second", "args": "", "misses": {"1": column(n, k)}, "missed_bytes": {"1": column(n, k + 1)}} for n in SHOWN}}
            for what, k in (("all requests", 0), ("reads", 4))}


def same_as_stored(known: dict) -> int:
    """Holds the misses of all requests against the counts of the first three tests."""
    stored = {}
    for blocks, *_ in fourth.tests().values():
        for d in blocks:
            for name in set(SHOWN) & set(d["policies"]):
                for i, c in enumerate(d["suite"]["cells"]):
                    stored[c["trace"], c["budget"], name] = {v[i] for v in d["policies"][name]["misses"].values()}
    pairs = [(m, stored[c["trace"], c["budget"], n]) for n, p in known["policies"].items() for c, m in zip(known["suite"]["cells"], p["misses"]["1"]) if (c["trace"], c["budget"], n) in stored]
    if any({m} != s for m, s in pairs):
        raise SystemExit("the second simulator does not give the stored misses")
    return len(pairs)


def main() -> None:
    followup.committed(fourth.PLAN)
    followup.committed(fourth.CHOICE)
    program, drawn = second.build(), json.loads(fourth.CHOICE.read_text())["new"]
    raw = {"new": replay(program, [(s, w) for s in fourth.NEW for w in drawn[s]], True), "known": replay(program, fourth.known(), False)}
    raw = followup.save("read-misses", raw, fourth.OUT)
    compared = same_as_stored(raw["known"]["all requests"])
    text = ["# Reads and writes share the cache, but only the misses of reads count", "",
            "Written by `python scripts/read_misses.py`. Plan and predictions: docs/FOURTH_TEST.md, part C. It decides nothing. The first 5 million requests of each log; object miss ratios in",
            "percent, averages with the same weight for every source. The second simulator replays; its misses of all requests are the stored ones of the first three tests in all",
            f"{compared:,} cases that can be compared.", ""]
    lead = {}
    for group, (title, decide) in GROUPS.items():
        s = {what: report.Scores([d]) for what, d in raw[group].items()}
        for what, x in s.items():
            lead[group, what] = followup.fewer(x, PROGRAM, BASE, sources=decide)
            order = {k: SHOWN[k] for k in sorted(SHOWN, key=lambda k: x.mean(k, decide))}
            text += [f"## {title}: misses of {what}", "", followup.comparison(x, order, BASE, sources=decide), ""]
        share = np.array(raw[group]["reads"]["requests"]) / np.array(raw[group]["all requests"]["requests"])
        out = fourth.left_out("mixed", [(n, w) for n in fourth.NEW for w in drawn[n]] if group == "new" else fourth.known())
        text += [f"Reads are {100 * np.median(share):.0f}% of the requests in the middle log. Left out for want of reads: {len(out)} logs. Average, interval and wins: {', '.join(SOURCE[n] for n in decide)}.", ""]
    r = lead["new", "reads"], lead["known", "reads"]
    held = [("12. on the new volumes the program has fewer read misses than GDSF, interval above zero", followup.span(r[0]), r[0].low > 0),
            ("13. the same on the old logs", followup.span(r[1]), r[1].low > 0),
            ("14. the lead is smaller for reads than for all requests of the same logs, in both groups", "; ".join(f"{100 * lead[g, 'reads'].value:+.1f} against {100 * lead[g, 'all requests'].value:+.1f}" for g in GROUPS),
             all(lead[g, "reads"].value < lead[g, "all requests"].value for g in GROUPS))]
    text += ["## Predictions", "", table(["prediction", "result", "held"], [[a, b, fourth.yes(ok)] for a, b, ok in held], "lrl"), ""]
    (fourth.OUT / "read-misses.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
