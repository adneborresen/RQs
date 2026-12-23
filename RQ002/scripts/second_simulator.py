"""Replays the systems of all four tests with a second simulator and tries two things that the first cannot do.

    python scripts/second_simulator.py
    python scripts/second_simulator.py readings      the disk logs in the other readings of the fourth test (parts B and D); writes nothing

tests/second_simulator.cpp replays LRU, GDSF, GDSP, the frozen program of the extension and its control. An AI reviewer wrote it from
the documents alone; the control was added last. This script

* compares misses, missed bytes, requests and bytes with the stored counts, for every log and cache size of the four tests, and for
  the Meta CDN logs without the requests of unknown size (scripts/unknown_sizes.py),
* charges the program, the control and GDSP 20 instead of 8 bytes for every evicted object that they remember: the whole key, time, count
  and a link, where our native cache keeps the time, the count and three bytes of a fingerprint,
* counts a request to a disk that is longer than the cached copy as a miss that replaces the copy. In the third test it was a hit.
  Needs the files that scripts/block_sizes.py makes. Only Alibaba and Tencent have such requests among the sources that decide.

Expected, written before the first complete run: no difference in the first part (the reviewer had already found none in the third
test); with 20 bytes the program loses up to half a percent of its lead where objects are small, on Twitter, and next to nothing on
disks; in the last part it keeps more than 3% (the reviewer had seen 3.4%). The dearer GDSP, the control and the fourth test were added
after that run.

Written after the tests. It decides nothing. Writes results/second-simulator.json and results/second-simulator.md.
"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, fourth, prepare, report, select, suite as suites, third  # noqa: E402

PROGRAM, BASE, PAPER, CONTROL = third.PROGRAM, third.BASE, third.PAPER, third.CONTROL
NAMES = {"GDSF": BASE, "program": PROGRAM, "GDSP": PAPER, "LRU": "LRU", "control": CONTROL}
OUT = engine.ROOT / "results" / "second-simulator"
LONGER = ("alibaba", "tencentblock")
REPAIRED = "first, Meta CDN logs corrected"
DEAR, DEAR_PAPER, DEAR_CONTROL = "the program, 20 bytes", "GDSP, 20 bytes", "the control, 20 bytes"
FOLDER = {REPAIRED: "readings/known-sizes", "fourth": "readings/reads"}  # where the logs are, if not with their source
DECIDE = {"first": followup.CONFIRMATORY, "second": followup.CONFIRMATORY, "third": third.DECIDE, "fourth": fourth.NEW}
GROUPS = {"first": ("first",), "second": ("second",), "first and second": ("first", "second"), "third": ("third",), "fourth": ("fourth",)}


def build() -> Path:
    path = engine.BUILD / "second_simulator"
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++20", "-O2", "-Wall", "-Wextra", "-o", str(path), str(engine.ROOT / "tests" / "second_simulator.cpp")], check=True)
    return path


def replay(program: Path, trace: Path, budgets: list[int], warmup: int, policies: str = "GPSLC", per_ghost: int = 8, lengths: Path | None = None,
           operations: Path | None = None) -> dict[str, np.ndarray]:
    """label -> budgets x (misses, missed bytes, requests, bytes), and with a file of operations the same four for the reads alone"""
    lines = subprocess.run([str(program), str(trace), str(lengths or "-"), str(operations or "-"), str(warmup), str(per_ghost), policies, *map(str, budgets)],
                           capture_output=True, text=True, check=True).stdout
    rows = [line.split("\t") for line in lines.splitlines()]
    return {NAMES[n]: np.array([[int(x) for x in r[2:]] for r in rows if r[0] == n]) for n in dict.fromkeys(r[0] for r in rows)}


def tests() -> dict[str, list[dict]]:
    read = lambda f: json.loads((engine.ROOT / "results" / f).read_text())  # noqa: E731
    first = read("extension/test/reserve.json")
    first["policies"] |= read("followup/raw/reserve-gdsp.json")["policies"]
    return {"first": [first], REPAIRED: [read("extension/raw/known-sizes.json")], "second": [read("followup/raw/twitter.json"), read("followup/raw/transfer.json")], "third": [read("third/raw/counts.json")],
            "fourth": [read("fourth/raw/new-volumes.json")]}


def replay_all(block: dict, sources=None, test: str = "", **kw) -> dict:
    """Raw counts of one block of stored results, replayed anew, in the format of rq2.final."""
    cells, logs = block["suite"]["cells"], {}
    for c in cells:
        if sources is None or c["source"] in sources:
            logs.setdefault((c["trace"], c["source"], c["warmup"]), []).append(c)
    file = lambda source, trace: prepare.TRACES / FOLDER.get(test, source) / f"{trace}.rqt"  # noqa: E731
    lengths = kw.pop("lengths", False)

    def one(log):
        (trace, source, warmup), its = log
        other = prepare.TRACES / "readings" / "length" / f"{trace}.rqt" if lengths else None
        if other and not other.exists():
            raise SystemExit("run scripts/block_sizes.py first")
        return replay(PROGRAM_FILE, file(source, trace), [c["budget"] for c in its], warmup, lengths=other, **kw)
    with cf.ThreadPoolExecutor(os.cpu_count()) as ex:
        found = list(ex.map(one, logs.items()))
    column = lambda n, i: [int(x) for f in found for x in f[n][:, i]]  # noqa: E731
    names = list(found[0])
    return {"suite": {"cells": [c for its in logs.values() for c in its]}, "requests": column(names[0], 2), "bytes": column(names[0], 3), "runs": {},
            "policies": {n: {"kind": "second", "args": "", "misses": {"1": column(n, 0)}, "missed_bytes": {"1": column(n, 1)}} for n in names}}


def differences(block: dict, again: dict) -> tuple[int, list[str]]:
    assert again["suite"]["cells"] == block["suite"]["cells"]
    bad = [k for k in ("requests", "bytes") if block[k] != again[k]]
    for name, row in again["policies"].items():
        for what in ("misses", "missed_bytes"):
            bad += [f"{name}, {what}, {c['trace']}, {c['budget']}" for c, a, b in zip(block["suite"]["cells"], next(iter(block["policies"][name][what].values())), row[what]["1"]) if a != b]
    return len(again["policies"]) * len(block["suite"]["cells"]), bad


def readings() -> None:
    total = 0
    for r in ("reads", "lengths", "blocks", "read-lengths", "read-blocks"):
        FOLDER[r] = f"readings/{r}"
        block = json.loads((fourth.OUT / "raw" / f"{r}.json").read_text())
        n, wrong = differences(block, replay_all(block, test=r))
        print(f"{r}: {len({c['trace'] for c in block['suite']['cells']})} logs, {n} results, {len(wrong)} different", wrong[:3], flush=True)
        if wrong:
            raise SystemExit("the two simulators DISAGREE")
        total += n
    print(f"all {total:,} results agree")


def next_to(block: dict, dear: dict) -> dict:
    """The stored policies and the dearer ones."""
    return dear | {"policies": {n: block["policies"][n] for n in (PROGRAM, BASE, PAPER, CONTROL)}
                   | {new: dear["policies"][n] for new, n in ((DEAR, PROGRAM), (DEAR_PAPER, PAPER), (DEAR_CONTROL, CONTROL))}}


def main() -> None:
    global PROGRAM_FILE
    PROGRAM_FILE = build()
    if sys.argv[1:] == ["readings"]:
        return readings()
    known, count, saved, dear = tests(), [], {}, {}
    for test, blocks in known.items():
        compared, bad, logs = 0, [], 0
        for b in blocks:
            n, wrong = differences(b, replay_all(b, test=test))
            compared, bad, logs = compared + n, bad + wrong, logs + len({c["trace"] for c in b["suite"]["cells"]})
        print(f"{test} test: {logs} logs, {compared} results, {len(bad)} different", bad[:3], flush=True)
        if bad:
            raise SystemExit("the two simulators DISAGREE")
        count.append([test, logs, compared, len(bad)])
        if test not in DECIDE:
            continue
        dear[test] = [replay_all(b, test=test, policies="PSC", per_ghost=20) for b in blocks]
        saved[f"20 bytes per remembered object, {test} test"] = [{"traces": [c["trace"] for c in x["suite"]["cells"]]} | {n: r["misses"]["1"] for n, r in x["policies"].items()} for x in dear[test]]

    rows, lost = [], {}
    for test, members in GROUPS.items():
        s, sources = report.Scores([next_to(b, x) for m in members for b, x in zip(known[m], dear[m])]), DECIDE[members[0]]
        for where in (sources, *((n,) for n in sources)):
            less = [followup.fewer(s, a, b, sources=where) for a, b in ((PROGRAM, BASE), (DEAR, BASE), (CONTROL, BASE), (DEAR_CONTROL, BASE), (DEAR_PAPER, BASE), (DEAR, DEAR_PAPER), (DEAR, DEAR_CONTROL))]
            lost[test, where] = 100 * (less[0].value - less[1].value)
            rows.append([f"**{test}**" if where == sources else f"... {report.SOURCE[where[0]]}", *map(followup.span, less)])

    block = known["third"][0]
    longer = replay_all(block, LONGER, lengths=True)
    saved["a longer request is a miss, third test"] = {"traces": [c["trace"] for c in longer["suite"]["cells"]]} | {n: r["misses"]["1"] for n, r in longer["policies"].items()}
    keep = [i for i, c in enumerate(block["suite"]["cells"]) if c["source"] == "cloudphysics"]  # one length per address, so nothing changes
    pick = lambda xs: [xs[i] for i in keep]  # noqa: E731
    disks = {"suite": {"cells": pick(block["suite"]["cells"])}, "requests": pick(block["requests"]), "bytes": pick(block["bytes"]), "runs": {},
             "policies": {n: block["policies"][n] | {k: {"1": pick(next(iter(block["policies"][n][k].values())))} for k in ("misses", "missed_bytes")} for n in NAMES.values()}}
    s = report.Scores([disks, longer])
    keeps = followup.fewer(s, PROGRAM, BASE, sources=third.DECIDE)
    twitter = [lost[t, ("twitter",)] for t in ("first", "second")]
    disk = [x for (_, where), x in lost.items() if len(where) == 1 and where != ("twitter",)]
    yes = {True: "yes", False: "**no**"}
    held = [("both simulators agree everywhere", f"36 results differed in the first run; now {sum(r[3] for r in count)} of {sum(r[2] for r in count):,} do", "only after a repair of the second"),
            ("20 bytes cost the program at most half a point on Twitter", " and ".join(f"{x:.1f}" for x in twitter) + " points", yes[max(twitter) <= 0.5]),
            ("... and next to nothing on disks", f"at most {max(disk):.2f} points", yes[max(disk) < 0.1]),
            ("with a longer request as a miss it keeps more than 3%", followup.span(keeps), yes[keeps.value > 0.03])]
    names = {PROGRAM: "**the program**", CONTROL: "control, best of 40 settings", PAPER: "GDSP, first request as in the paper", BASE: "GDSF", "LRU": "LRU"}
    text = ["# A second simulator on the systems of all four tests", "",
            "Written by `python scripts/second_simulator.py` after the tests. It decides nothing. The simulator, tests/second_simulator.cpp, was written by an AI reviewer",
            "from the documents alone. The control was added last.", "",
            "## The stored results, replayed anew", "", "Five policies (the program, its control, GDSF, GDSP with the first request as in the paper, LRU), three cache sizes; compared are misses and missed bytes.", "",
            report.table(["test", "logs", "results compared", "different"], count, "lrrr"), "",
            "In the first run 36 results of the first test differed, all on the Meta CDN logs: the second simulator added up bytes in 32 bits, and the published files give",
            "objects of unknown size 4,294,967,295 bytes. That was repaired. What the logs without these objects say: results/extension/known-sizes.md.", "",
            "## Dearer memory of evicted objects", "",
            "In the tests every remembered object costs 8 bytes; our native cache keeps the time, the count and a fingerprint of three bytes in them. The whole key and a link would take",
            "20. Fewer misses in percent [95% interval].", "",
            report.table(["test", "program against GDSF, 8 bytes", "20 bytes", "control against GDSF, 8 bytes", "20 bytes", "GDSP against GDSF, 20 bytes", "program against GDSP, both 20 bytes", "program against control, both 20 bytes"], rows, "lrrrrrrr"), "",
            "## A request that is longer than the cached copy is a miss", "",
            "Third test. An object is an address, as in the test, but a longer request replaces the copy, and a shorter one leaves it as it is. On CloudPhysics every address", "has one length, so nothing changes there. Object miss ratios in percent.", "",
            followup.comparison(s, names, BASE, sources=third.DECIDE), "",
            "## What we had expected", "", "Written in the script before its first complete run.", "",
            report.table(["expected", "result", "held"], [list(h) for h in held], "lll"), ""]
    path = OUT.with_suffix(".json")
    if path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(saved)):
        raise SystemExit(f"DIFFERENT from {path.relative_to(engine.ROOT)}")
    path.write_text(select.dump(saved))
    OUT.with_suffix(".md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
