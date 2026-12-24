"""Does the third test depend on what counts as an object, and on sizes at all?

    python scripts/block_sizes.py

In the disk logs an object is an address, and it keeps the size of the first request to it. In the logs of Alibaba, Tencent and Meta
storage a quarter to two fifths of the requests have another length. This script replays the program and seven other policies on
the same logs with two other readings:

* length:  address and length together name the object, so a request with another length is a miss.
  The CloudPhysics and MSR logs do not change; downloads the other three sources again,
* uniform: every object has 4,096 bytes, so sizes tell a policy nothing.

Written after the third test. It decides nothing. Writes results/third/raw/<reading>.json and results/third/readings.md.
"""
import concurrent.futures as cf
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, prepare, report, suite as suites, third, traces  # noqa: E402

SHOWN = {third.PROGRAM: "**the program**", third.CONTROL: "control, best of 40 settings", third.PAPER: "GDSP, first request as in the paper", third.BASE: "GDSF",
         "S3-FIFO": "S3-FIFO", "ARC": "ARC", "SIEVE": "SIEVE", "LRU": "LRU"}
CHANGED = ("alibaba", "tencentblock", "metastorage")
SPLIT = {n: v["third"] for n, v in json.loads(suites.SPLITS.read_text()).items() if n != "note" and "third" in v}


def by_length(source: str, which, new: Path) -> None:
    pinned = json.loads(prepare.PINS.read_text())[suites.trace_name(source, which)]
    if prepare.head(prepare.SOURCES[source][1].format(which)) != pinned:
        raise SystemExit(f"{source} {which}: the published file changed")
    curl = subprocess.Popen(["curl", "-sS", "--fail", "--retry", "5", pinned["url"]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    subprocess.run([str(engine.BUILD / "prep"), "--format", "oracle", "--reads", str(prepare.READS), "--length-in-key", "1", "--out", str(new)],
                   stdin=curl.stdout, stdout=subprocess.DEVNULL, check=True)
    curl.stdout.close()
    curl.wait()


def uniform(source: str, which, new: Path) -> None:
    keys, sizes = traces.read(prepare.TRACES / source / f"{suites.trace_name(source, which)}.rqt")
    traces.write(new, keys, np.full(len(sizes), 4096))


def cells(reading: str, source: str, which) -> list[suites.Cell]:
    """One log in another reading, with its own budgets. Logs that the third test left out stay out."""
    name = suites.trace_name(source, which)
    old = suites.real("", [name]).cells
    if not old or (reading == "length" and source not in CHANGED):
        return list(old)
    path = prepare.TRACES / "readings" / reading / f"{name}.rqt"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            {"length": by_length, "uniform": uniform}[reading](source, which, new := Path(d) / path.name)
            new.replace(path)
    e = prepare.describe(path)
    assert e["stats"]["requests"] == json.loads(suites.MANIFEST.read_text())[name]["stats"]["requests"], f"{name}: the download broke off"
    if reason := suites.excluded(e):
        print(f"{reading}: {name} left out, {reason}", flush=True)
        return []
    return [suites.Cell(name, source, str(path.relative_to(engine.ROOT)), e["sha256"], b, e["warmup"]) for b in e["budgets"]]


def main() -> None:
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    ps = {n: p for n, p in third.policies().items() if n in SHOWN}
    text = ["# The third test with two other readings of the disk logs", "",
            "Written by `python scripts/block_sizes.py` after the third test. It decides nothing. Object miss ratios in percent; average, interval and wins refer to",
            "CloudPhysics, Alibaba and Tencent, each with the same weight. One sampling seed; the policies are those of the test.", ""]
    for reading, title in (("length", "Address and length together name the object"), ("uniform", "Every object has 4,096 bytes")):
        with cf.ThreadPoolExecutor(4) as ex:
            found = list(ex.map(lambda x: cells(reading, *x), [(n, w) for n in SPLIT for w in SPLIT[n]]))
        d = followup.save(reading, third.measure(suites.Suite(reading, [c for f in found for c in f]), ps, {}), third.OUT)
        s = report.Scores([d])
        order = dict(sorted(SHOWN.items(), key=lambda kv: s.mean(kv[0], third.DECIDE)))
        text += [f"## {title}", "", followup.comparison(s, order, third.BASE, sources=third.DECIDE), ""]
    (third.OUT / "readings.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
