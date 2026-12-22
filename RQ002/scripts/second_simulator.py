"""Replays the systems of all three tests with a second simulator and tries two things that the first cannot do.

    python scripts/second_simulator.py

tests/second_simulator.cpp replays LRU, GDSF, GDSP and the frozen program of the extension. An AI reviewer wrote it from the
documents alone. This script

* compares misses, missed bytes, requests and bytes with the stored counts, for every log and cache size of the three tests,
* charges the program 20 instead of 8 bytes for every evicted object that it remembers,
* counts a request to a disk that is longer than the cached copy as a miss that replaces the copy. In the third test it was a hit.
  Needs the files that scripts/block_sizes.py makes. Only Alibaba and Tencent have such requests among the sources that decide.

Expected, written before the first complete run: no difference in the first part (the reviewer had already found none in the third
test); with 20 bytes the program loses up to half a percent of its lead where objects are small, on Twitter, and next to nothing on
disks; in the last part it keeps more than 3% (the reviewer had seen 3.4%).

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
from rq2 import engine, followup, prepare, report, select, suite as suites, third  # noqa: E402

PROGRAM, BASE, PAPER = third.PROGRAM, third.BASE, third.PAPER
NAMES = {"GDSF": BASE, "program": PROGRAM, "GDSP": PAPER, "LRU": "LRU"}
OUT = engine.ROOT / "results" / "second-simulator"
LONGER = ("alibaba", "tencentblock")


def build() -> Path:
    path = engine.BUILD / "second_simulator"
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++20", "-O2", "-Wall", "-Wextra", "-o", str(path), str(engine.ROOT / "tests" / "second_simulator.cpp")], check=True)
    return path


def replay(program: Path, trace: Path, budgets: list[int], warmup: int, policies: str = "GPSL", per_ghost: int = 8, lengths: Path | None = None) -> dict[str, np.ndarray]:
    """label -> budgets x (misses, missed bytes, requests, bytes)"""
    lines = subprocess.run([str(program), str(trace), str(lengths or "-"), str(warmup), str(per_ghost), policies, *map(str, budgets)], capture_output=True, text=True, check=True).stdout
    rows = [line.split("\t") for line in lines.splitlines()]
    return {NAMES[n]: np.array([[int(x) for x in r[2:]] for r in rows if r[0] == n]) for n in dict.fromkeys(r[0] for r in rows)}


def tests() -> dict[str, list[dict]]:
    read = lambda f: json.loads((engine.ROOT / "results" / f).read_text())  # noqa: E731
    first = read("extension/test/reserve.json")
    first["policies"] |= read("followup/raw/reserve-gdsp.json")["policies"]
    return {"first": [first], "second": [read("followup/raw/twitter.json"), read("followup/raw/transfer.json")], "third": [read("third/raw/counts.json")]}


def replay_all(block: dict, sources=None, **kw) -> dict:
    """Raw counts of one block of stored results, replayed anew, in the format of rq2.final."""
    cells, logs = block["suite"]["cells"], {}
    for c in cells:
        if sources is None or c["source"] in sources:
            logs.setdefault((c["trace"], c["source"], c["warmup"]), []).append(c)
    folder = lambda source, trace: prepare.TRACES / source / f"{trace}.rqt"  # noqa: E731
    lengths = kw.pop("lengths", False)

    def one(log):
        (trace, source, warmup), its = log
        other = prepare.TRACES / "readings" / "length" / f"{trace}.rqt" if lengths else None
        if other and not other.exists():
            raise SystemExit("run scripts/block_sizes.py first")
        return replay(PROGRAM_FILE, folder(source, trace), [c["budget"] for c in its], warmup, lengths=other, **kw)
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


def with_stored(block: dict, again: dict, names) -> dict:
    """The replayed policies next to stored ones."""
    return again | {"policies": again["policies"] | {n: block["policies"][n] for n in names}}


def main() -> None:
    global PROGRAM_FILE
    PROGRAM_FILE = build()
    known, count, saved, dear = tests(), [], {}, {}
    for test, blocks in known.items():
        compared, bad, logs = 0, [], 0
        for b in blocks:
            n, wrong = differences(b, replay_all(b))
            compared, bad, logs = compared + n, bad + wrong, logs + len({c["trace"] for c in b["suite"]["cells"]})
        print(f"{test} test: {logs} logs, {compared} results, {len(bad)} different", bad[:3], flush=True)
        if bad:
            raise SystemExit("the two simulators DISAGREE")
        count.append([test, logs, compared, len(bad)])
        dear[test] = [replay_all(b, policies="P", per_ghost=20) for b in blocks]
        saved[f"20 bytes per remembered object, {test} test"] = [{"traces": [c["trace"] for c in x["suite"]["cells"]], "misses": x["policies"][PROGRAM]["misses"]["1"]} for x in dear[test]]

    decide = {"first": followup.CONFIRMATORY, "second": followup.CONFIRMATORY, "third": third.DECIDE}
    rows = []
    for test, blocks in known.items():
        before, after = report.Scores([b | {"runs": {}} for b in blocks]), report.Scores([with_stored(b, x, (BASE, PAPER)) for b, x in zip(blocks, dear[test])])
        rows.append([test, *(followup.span(followup.fewer(s, PROGRAM, other, sources=decide[test])) for s, other in ((before, BASE), (after, BASE), (after, PAPER)))])

    block = known["third"][0]
    longer = replay_all(block, LONGER, lengths=True)
    saved["a longer request is a miss, third test"] = {"traces": [c["trace"] for c in longer["suite"]["cells"]]} | {n: r["misses"]["1"] for n, r in longer["policies"].items()}
    keep = [i for i, c in enumerate(block["suite"]["cells"]) if c["source"] == "cloudphysics"]  # one length per address, so nothing changes
    pick = lambda xs: [xs[i] for i in keep]  # noqa: E731
    disks = {"suite": {"cells": pick(block["suite"]["cells"])}, "requests": pick(block["requests"]), "bytes": pick(block["bytes"]), "runs": {},
             "policies": {n: block["policies"][n] | {k: {"1": pick(next(iter(block["policies"][n][k].values())))} for k in ("misses", "missed_bytes")} for n in NAMES.values()}}
    s = report.Scores([disks, longer])
    names = {PROGRAM: "**the program**", PAPER: "GDSP, first request as in the paper", BASE: "GDSF", "LRU": "LRU"}
    text = ["# A second simulator on the systems of all three tests", "",
            "Written by `python scripts/second_simulator.py` after the tests. It decides nothing. The simulator, tests/second_simulator.cpp, was written by an AI reviewer",
            "from the documents alone.", "",
            "## The stored results, replayed anew", "", "Four policies (the program, GDSF, GDSP with the first request as in the paper, LRU), three cache sizes; compared are misses and missed bytes.", "",
            report.table(["test", "logs", "results compared", "different"], count, "lrrr"), "",
            "## Dearer memory of evicted objects", "",
            "The program pays 20 instead of 8 bytes for every evicted object that it remembers; GDSP still pays 8. Fewer misses in percent [95% interval].", "",
            report.table(["test", "program against GDSF, 8 bytes", "against GDSF, 20 bytes", "against GDSP, 20 bytes"], rows, "lrrr"), "",
            "## A request that is longer than the cached copy is a miss", "",
            "Third test. An object is an address, as in the test, but a longer request replaces the copy, and a shorter one leaves it as it is. On CloudPhysics every address", "has one length, so nothing changes there. Object miss ratios in percent.", "",
            followup.comparison(s, names, BASE, sources=third.DECIDE), ""]
    path = OUT.with_suffix(".json")
    if path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(saved)):
        raise SystemExit(f"DIFFERENT from {path.relative_to(engine.ROOT)}")
    path.write_text(select.dump(saved))
    OUT.with_suffix(".md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
