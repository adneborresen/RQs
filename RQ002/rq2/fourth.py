"""Fourth test: only the reads of disk logs, on volumes that nobody here had opened. And the disk logs of the earlier tests in other readings.

    python -m rq2.fourth choose       draws the volumes of part A and pins all files, once
    python -m rq2.fourth prepare      downloads and converts, for all parts of the plan
    python -m rq2.fourth              replays and writes results/fourth/

Plan and predictions: docs/FOURTH_TEST.md, committed before the draw. Counts that are already stored are compared and never overwritten.
src/disks.cpp turns the two published forms of a log into traces. Part C of the plan is scripts/read_misses.py.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import zstandard

from . import engine, final, followup, plots, prepare, report, suite as suites, third
from .followup import BASE, CONTROL, PAPER, PROGRAM, span
from .report import SOURCE, pct, table

ROOT = engine.ROOT
OUT = ROOT / "results" / "fourth"
PLAN = ROOT / "docs" / "FOURTH_TEST.md"
CHOICE, MANIFEST = ROOT / "data" / "fourth.json", ROOT / "data" / "fourth-manifest.json"
READINGS = prepare.TRACES / "readings"
NEW = ("alibaba", "tencentblock")
SEEN = {"alibaba": (0, 1, 11, 12, 100, 103), "tencentblock": (10000, 10001, 10100, 10348, 10512, 10533)}  # an agent had read a published average of these twelve
DRAW, SEED, ENOUGH = 40, 20261224, 5_000_000  # volumes per source, seed of the draw, blocks read according to the header
UNIT = {"cloudphysics": 512, "alibaba": 1, "tencentblock": 1, "msr": 1}  # bytes per unit of an address
LCS = {"cloudphysics": "cloudphysics/w{:02d}_", "alibaba": "alibaba/{}.lcs.zst", "tencentblock": "tencentBlock/{}.lcs.zst", "msr": "msr/{}.csv.lcs.zst"}
BASE_BLOCK = {"cloudphysics": 0, "msr": 0}  # in the others the numbers of the blocks begin elsewhere on every volume, and the first request tells where
SKIP = {"cloudphysics-01": 30_422_853, "cloudphysics-03": 193_034_872}  # so many blocks stand at the front of these two files before the log begins (again)
OTHER = 0.01  # largest share of requests that may have no blocks
RULE = third.RULE.format(8)


# ------------------------------------------------------------------ the draw
def listing(prefix: str) -> list[str]:
    """Names of all published files that begin like this."""
    names, token = [], ""
    while True:
        q = {"list-type": "2", "prefix": prefix} | ({"continuation-token": token} if token else {})
        with urllib.request.urlopen(f"{prepare.BUCKET}?{urllib.parse.urlencode(q)}", timeout=60) as r:
            page = r.read().decode()
        names += re.findall(r"<Key>([^<]+)</Key>", page)
        if "<IsTruncated>true" not in page:
            return names
        token = re.search(r"<NextContinuationToken>([^<]+)<", page)[1]


def header(key: str) -> dict:
    """Blocks in an LCS file, and how many of them were read, as its header says."""
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(prepare.BUCKET + key, headers={"Range": "bytes=0-262143"}), timeout=60) as r:
                h = np.frombuffer(zstandard.ZstdDecompressor(max_window_size=2**31).stream_reader(r.read()).read(8192), "<i8")
            break
        except OSError:
            time.sleep(2**attempt)
    else:
        raise RuntimeError(f"{key}: no answer")
    # magic, version, version of the statistics, requests, objects, their bytes, times of the first and the last, reads, writes
    assert h[0] == 0x123456789ABCDEF0 and h[1] == 2 and h[9] + h[10] == h[3], key
    return {"blocks": int(h[3]), "blocks_read": int(h[9])}


def number(which) -> str:
    return str(which).rpartition("Block_")[2]


def known() -> list[tuple[str, int | str]]:
    """The disk logs that count in the first three tests."""
    manifest, splits = json.loads(suites.MANIFEST.read_text()), json.loads(suites.SPLITS.read_text())
    return [(s, w) for s in UNIT for split in splits[s].values() for w in split if not suites.excluded(manifest[suites.trace_name(s, w)])]


def choose() -> None:
    followup.committed(PLAN)
    if CHOICE.exists():
        raise SystemExit(f"{CHOICE.relative_to(ROOT)} exists; the volumes are drawn once")
    splits, rng = json.loads(suites.SPLITS.read_text()), random.Random(SEED)
    lcs = {s: listing("cache_dataset_lcs/" + LCS[s].partition("/")[0] + "/") for s in UNIT}
    drawn, count, heads = {}, {}, {}
    for s in NEW:
        folder = prepare.SOURCES[s][1].partition("{")[0]
        pattern = re.compile(re.escape(folder) + r"((?:1M/)?\w+Block_(\d+))\.oracleGeneral\.zst")
        every = sorted(m[1] for k in listing(folder) if (m := pattern.fullmatch(k)))
        used = {number(w) for split in splits[s].values() for w in split} | {str(n) for n in SEEN[s]}
        free = [w for w in every if number(w) not in used and "cache_dataset_lcs/" + LCS[s].format(number(w)) in lcs[s]]
        with cf.ThreadPoolExecutor(16) as ex:
            heads |= dict(zip([suites.trace_name(s, w) for w in free], ex.map(header, ["cache_dataset_lcs/" + LCS[s].format(number(w)) for w in free])))
        enough = [w for w in free if heads[suites.trace_name(s, w)]["blocks_read"] >= ENOUGH]
        drawn[s] = sorted(rng.sample(enough, min(DRAW, len(enough))), key=lambda w: int(number(w)))
        count[s] = {"volumes with more than 100,000 objects": len(every), "never used, never seen": len(free), "at least 5 million blocks read": len(enough)}
        print(s, count[s], flush=True)

    def pins(log: tuple[str, int | str]) -> dict:
        s, w = log
        start = "cache_dataset_lcs/" + (LCS[s].format(w) if s in ("cloudphysics", "msr") else LCS[s].format(number(w)))
        [key] = [k for k in lcs[s] if k.startswith(start) and k.endswith(".lcs.zst")]
        return {"log": prepare.head(prepare.SOURCES[s][1].format(w)), "lcs": prepare.head(key)} | (heads.get(suites.trace_name(s, w)) or header(key))
    logs = [(s, w) for s in NEW for w in drawn[s]] + known()
    with cf.ThreadPoolExecutor(8) as ex:
        files = {suites.trace_name(*x): p for x, p in zip(logs, ex.map(pins, logs))}
    old = json.loads(prepare.PINS.read_text())
    assert all(files[n]["log"] == old[n] for n in map(lambda x: suites.trace_name(*x), known())), "a published file changed"
    CHOICE.write_text(json.dumps({"note": "Fourth test. Drawn by rq2/fourth.py after docs/FOURTH_TEST.md was committed. log: the file as in data/sources.json; lcs: the same log with "
                                          "operations; blocks and blocks_read: from the header of the latter.", "drawn from": count, "new": drawn, "files": {}}, indent=1)[:-3]
                      + "\n" + ",\n".join(f'  "{n}": {json.dumps(v)}' for n, v in files.items()) + "\n }\n}\n")
    print(f"{len(files)} logs, {sum(v['lcs']['bytes'] + v['log']['bytes'] for v in files.values()) / 1e9:.0f} GB if read to the end")


# ------------------------------------------------------------------ download and conversion
def made_of(source: str, new: bool) -> tuple[str, ...]:
    """The readings of a log, besides the one with reads and writes for part C."""
    return ("reads", "read-lengths", "read-blocks") if new else ("reads", "blocks", *(("lengths",) if source in ("cloudphysics", "msr") else ()))


def convert(source: str, which, new: bool) -> str:
    """Both forms of one log, streamed through build/disks."""
    name = suites.trace_name(source, which)
    pinned = json.loads(CHOICE.read_text())["files"][name]
    for f in ("log", "lcs"):
        if prepare.head(pinned[f]["url"].removeprefix(prepare.BUCKET)) != pinned[f]:
            raise RuntimeError(f"{name}: the published file changed: {pinned[f]['url']}")
    old = None if new else json.loads(suites.MANIFEST.read_text())[name]
    # A log whose header counts too few blocks cannot have enough reads. The other readings need no more than the first requests.
    wanted = [r for r in made_of(source, new) if r != "reads" or pinned["blocks_read"] >= prepare.MIN_READS]
    READINGS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=READINGS) as d:
        curls = [subprocess.Popen(["curl", "-sS", "--fail", "--retry", "5", pinned[f]["url"]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) for f in ("lcs", "log")]
        fds = [c.stdout.fileno() for c in curls]
        conv = subprocess.run([str(engine.BUILD / "disks"), "--lcs", f"/dev/fd/{fds[0]}", "--log", f"/dev/fd/{fds[1]}", "--unit", str(UNIT[source]), "--requests", str(prepare.READS),
                               "--most", str(prepare.MAX_LINES), "--skip", str(SKIP.get(name, 0)), *(("--base", str(BASE_BLOCK[source])) if source in BASE_BLOCK else ()),
                               *(x for r in (*wanted, "all", "operations") for x in (f"--{r}", f"{d}/{r}"))], pass_fds=fds, capture_output=True, text=True)
        for c in curls:
            c.stdout.close()
            c.wait()
        if conv.returncode:
            raise RuntimeError(f"{name}: {conv.stderr.strip()}")
        found = json.loads(conv.stdout)
        if found["other_commands_on_the_way"] > OTHER * found["passed_for_reads"]:
            raise RuntimeError(f"{name}: {found['other_commands_on_the_way']} requests have no blocks")
        if found["ended"] and (found["blocks_passed"], found["blocks_read_passed"]) != (pinned["blocks"], pinned["blocks_read"]):
            raise RuntimeError(f"{name}: the download broke off, or the header is wrong: {found} {pinned}")
        entry = {"found": found}
        for r in made_of(source, new):
            if r.startswith("read") and (r not in wanted or found["reads_found"] < prepare.MIN_READS):
                entry[r] = {"excluded": f"only {found['reads_found']:,} reads in {found['passed_for_reads']:,} requests" if r in wanted else f"only {pinned['blocks_read']:,} blocks read in the whole log"}
            else:
                e = prepare.describe(Path(d) / r)
                entry[r] = e | ({"excluded": why} if (why := suites.excluded(e)) else {})
                if "excluded" not in entry[r]:
                    (READINGS / r).mkdir(exist_ok=True)
                    os.replace(Path(d) / r, READINGS / r / f"{name}.rqt")
        entry["mixed"] = mixed(name, Path(d), found, old)
    with prepare._lock:
        m = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
        if any(entry.get(k) != v for k, v in m.get(name, {}).items()):
            raise RuntimeError(f"{name}: DIFFERENT from {MANIFEST.relative_to(ROOT)}")
        m[name] = entry
        MANIFEST.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in sorted(m.items())) + "\n}\n")
    return f"{name}: {found['reads'] / found['requests']:.0%} reads, " + ", ".join(f"{r} {entry[r].get('excluded', 'ok')}" for r in made_of(source, new))


def mixed(name: str, d: Path, found: dict, old: dict | None) -> dict:
    """Reads and writes as the tests replayed them, and the operation of every request. The logs of the earlier tests have to come out the same."""
    e, operations = prepare.describe(d / "all"), (d / "operations").read_bytes()
    if old and any(e[k] != old[k] for k in ("sha256", "warmup", "budgets")):
        raise RuntimeError(f"{name}: not the requests that the tests replayed")
    e["operations"] = hashlib.sha256(operations).hexdigest()
    if why := f"only {found['reads']:,} reads in the first {found['requests']:,} requests" if found["reads"] < prepare.MIN_READS else suites.excluded(e):
        return e | {"excluded": why}
    (READINGS / "mixed").mkdir(exist_ok=True)
    if not old:
        os.replace(d / "all", READINGS / "mixed" / f"{name}.rqt")
    os.replace(d / "operations", READINGS / "mixed" / f"{name}.operations")
    return e


def complete(source: str, which, new: bool) -> bool:
    e = (json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}).get(name := suites.trace_name(source, which), {})
    there = lambda r: (READINGS / r / f"{name}.{'operations' if r == 'mixed' else 'rqt'}").exists()  # noqa: E731
    return all(r in e and ("excluded" in e[r] or there(r)) for r in (*made_of(source, new), "mixed"))


def fetch() -> None:
    followup.committed(PLAN)
    followup.committed(CHOICE)
    final.frozen_commits("extension")
    subprocess.run(["make", "-s", "-C", str(ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    drawn = json.loads(CHOICE.read_text())["new"]
    logs = [(s, w, True) for s in NEW for w in drawn[s]] + [(*x, False) for x in known()]
    logs = [x for x in logs if not complete(*x)]
    failed = []

    def one(x) -> None:
        for attempt in range(3):
            try:
                print(convert(*x), flush=True)
                return
            except (RuntimeError, OSError) as e:
                print(f"{e} (attempt {attempt + 1})", flush=True)
        failed.append(suites.trace_name(*x[:2]))
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(one, logs))
    if failed:
        raise SystemExit(f"failed: {failed}")
    print(f"{len(logs)} logs converted", flush=True)


# ------------------------------------------------------------------ replays
def suite(reading: str, logs) -> suites.Suite:
    manifest, cells = json.loads(MANIFEST.read_text()), []
    for s, w in logs:
        name = suites.trace_name(s, w)
        e = manifest[name].get(reading)
        if e and "excluded" not in e:
            path = (READINGS / reading / f"{name}.rqt").relative_to(ROOT)
            cells += [suites.Cell(name, s, str(path), e["sha256"], b, e["warmup"]) for b in e["budgets"]]
    return suites.Suite(reading, cells)


def only(d: dict, keep) -> dict:
    """The part of some raw counts that belongs to the traces for which keep(name, source) holds."""
    at = [i for i, c in enumerate(d["suite"]["cells"]) if keep(c["trace"], c["source"])]
    pick = lambda xs: [xs[i] for i in at]  # noqa: E731
    return {"suite": {"cells": pick(d["suite"]["cells"])}, "requests": pick(d["requests"]), "bytes": pick(d["bytes"]), "runs": {},
            "policies": {n: p | {k: {seed: pick(v) for seed, v in p[k].items()} for k in ("misses", "missed_bytes")} for n, p in d["policies"].items()}}


def tests() -> dict[str, tuple[list[dict], tuple[str, ...], str]]:
    """The four earlier tests: raw counts, sources that decide, and the policy that was tested."""
    read = lambda f: json.loads((ROOT / "results" / f).read_text())  # noqa: E731
    main = [read(f"development/test/{t}.json") for t in report.LAYOUT["development"].tests]
    for d in main:
        d["policies"][RULE] = d["policies"].pop("candidate")
    both = ("twitter", "cloudphysics")
    return {"main study, its rule": (main, both, RULE), "first test of the program": (followup.repaired(), both, PROGRAM),
            "second test": ([read("followup/raw/twitter.json"), read("followup/raw/transfer.json")], both, PROGRAM), "third test": ([read("third/raw/counts.json")], third.DECIDE, PROGRAM)}


# ------------------------------------------------------------------ part A: new volumes
def yes(ok: bool) -> str:
    return "yes" if ok else "**no**"


def names(s: report.Scores, sources) -> dict[str, str]:
    """Label in the raw counts -> label in the table, best first."""
    out = {PROGRAM: "**the program**", CONTROL: "control, best of 40 settings", PAPER: "GDSP, first request as in the paper", next(iter(followup.simpler())): "simpler program 1"}
    return {k: out.get(k, k) for k in sorted((k for k in s.cell), key=lambda k: s.mean(k, sources))}


def left_out(reading: str, logs) -> list[list[str]]:
    manifest = json.loads(MANIFEST.read_text())
    return [[n, e["excluded"]] for x in logs if "excluded" in (e := manifest[n := suites.trace_name(*x)].get(reading, {}))]


def dropped(out: list[list[str]]) -> str:
    few = sum(why.startswith("only") for _, why in out)
    reasons = [f"{n} {why}" for n, why in ((few, "with too few reads"), (len(out) - few, "with 95% first-time requests")) if n]
    return f"Left out: {len(out)} logs, {' and '.join(reasons)}." if len(reasons) == 2 else f"Left out: {len(out)} logs {reasons[0].partition(' ')[2]}." if out else "No log dropped out."


def same_reads(d: dict, more: dict[str, dict]) -> list[str]:
    """Part D: the reads of the new volumes with their true lengths and in blocks."""
    drawn, s = json.loads(CHOICE.read_text())["new"], {r: report.Scores([x]) for r, x in more.items()}
    less = lambda r, a, b: followup.fewer(s[r], a, b, sources=NEW)  # noqa: E731
    text = ["## The same reads in two more readings", "", "Part D of the plan, added after all other results. It decides nothing.", ""]
    for r, title in (("read-lengths", "Address and number of blocks together name the object"), ("read-blocks", "Blocks of 4 KB, the first 5 million blocks read")):
        text += [f"### {title}", "", followup.comparison(s[r], names(s[r], NEW), BASE, sources=NEW), "", dropped(left_out(r, [(n, w) for n in NEW for w in drawn[n]])), ""]
    as_tested = report.Scores([d])
    three, rivals = {"as in part A": as_tested, "true lengths": s["read-lengths"], "blocks of 4 KB": s["read-blocks"]}, {"GDSF": BASE, "GDSP, first request as in the paper": PAPER, third.SMITH: third.SMITH, "S3-FIFO": "S3-FIFO", "ARC": "ARC"}
    text += ["### The program against single policies", "", "Fewer misses in percent [95% interval], and the volumes on which it has fewer.", "",
             table(["reading", *rivals], [[r, *(f"{span(followup.fewer(x, PROGRAM, b, sources=NEW))}; {int((x.per_trace(PROGRAM) < x.per_trace(b)).sum())} of {len(x.traces)}" for b in rivals.values())] for r, x in three.items()]), ""]
    before, true, cut = followup.fewer(as_tested, PROGRAM, BASE, sources=NEW), less("read-lengths", PROGRAM, BASE), less("read-blocks", PROGRAM, BASE)
    fifo, rule, smith = less("read-blocks", PROGRAM, "S3-FIFO"), less("read-blocks", RULE, BASE), less("read-lengths", PROGRAM, third.SMITH)
    held = [("15. with true lengths the program has fewer misses than GDSF, interval above zero", span(true), true.low > 0),
            ("... its lead is smaller than in part A, by at most 1.5 points", f"{100 * true.value:+.1f} against {100 * before.value:+.1f}", 0 < before.value - true.value <= 0.015),
            ("16. in blocks the program has fewer misses than GDSF, interval above zero", span(cut), cut.low > 0),
            ("... but not fewer than S3-FIFO", span(fifo), fifo.value <= 0),
            ("17. in blocks the rule of the main study has fewer misses than GDSF", span(rule), rule.value > 0),
            ("18. with true lengths the program has fewer misses than the PolicySmith rule, but the interval includes zero", span(smith), smith.value > 0 >= smith.low)]
    return [*text, "### Predictions", "", table(["prediction", "result", "held"], [[p, r, yes(ok)] for p, r, ok in held], "lrl"), ""]


def write_up(d: dict) -> str:
    s = report.Scores([d])
    wins = s.per_trace(PROGRAM) < s.per_trace(BASE)
    less = lambda a, b, sources=NEW, what="omr": followup.fewer(s, a, b, what, sources)  # noqa: E731
    lead, single = less(PROGRAM, BASE), {n: less(PROGRAM, BASE, (n,)) for n in NEW}
    points = {n: 100 * (s.by_source(PROGRAM)[n].mean() - s.by_source(BASE)[n].mean()) for n in NEW}
    bmr = 100 * (s.mean(PROGRAM, NEW, "bmr") - s.mean(BASE, NEW, "bmr"))
    paper, control = less(PROGRAM, PAPER), less(PROGRAM, CONTROL)
    c = report.compare(s, ("gp",), NEW)["gp"]
    gain, worst = -c.difference["runs"].value, max(points, key=points.get)
    eight, many = (less(third.RULE.format(k), BASE) for k in (8, 64))
    before = followup.fewer(report.Scores([json.loads((third.OUT / "raw" / "counts.json").read_text())]), PROGRAM, BASE, sources=NEW)
    held = [("1. 1 to 5% fewer misses than GDSF, interval above zero", span(lead), lead.low > 0 and 0.01 <= lead.value <= 0.05),
            ("... fewer on both sources", ", ".join(f"{SOURCE[n]} {span(single[n])}" for n in NEW), all(r.value > 0 for r in single.values())),
            ("... and wins on at least 75% of the volumes", f"{wins.sum()} of {len(wins)}", wins.mean() >= 0.75),
            ("2. a smaller lead than on the same two sources in the third test", f"{100 * lead.value:+.1f} here, {100 * before.value:+.1f} there", lead.value < before.value),
            ("3. byte miss ratio at most 1 point above GDSF", f"{bmr:+.2f} points", bmr <= 1),
            ("... neither source more than 2 points above GDSF", f"worst: {SOURCE[worst]} {points[worst]:+.2f} points", points[worst] <= 2),
            ("4. 0 to 3% fewer misses than GDSP, interval above zero", span(paper), paper.low > 0 and paper.value <= 0.03),
            ("5. less than 1.5% from the control, and ahead", span(control), 0 < control.value < 0.015),
            ("6. guided finalists 0.5 to 3% fewer misses than genetic programming", f"{100 * gain:+.2f}", 0.005 <= gain <= 0.03),
            ("... in at least 18 of 20 pairs", f"{int((c.d < 0).sum())} of {len(c.d)}", (c.d < 0).sum() >= 18),
            ("7. the main study's rule has more misses than GDSF with 8 objects", span(eight), eight.value < 0),
            ("... and is within 2% of it with 64", span(many), abs(many.value) <= 0.02)]
    best = {n: third.best_established(s, (n,)) for n in NEW}
    rows = [[SOURCE[n], int((s.source == n).sum()), pct(s.by_source(PROGRAM)[n].mean()), pct(s.by_source(BASE)[n].mean()), span(single[n]), f"{int(wins[s.source == n].sum())} of {int((s.source == n).sum())}",
             best[n], span(less(PROGRAM, best[n], (n,)))] for n in NEW]
    drawn = json.loads(CHOICE.read_text())["new"]
    out, ratio = left_out("reads", [(n, w) for n in NEW for w in drawn[n]]), s.per_trace(PROGRAM) / s.per_trace(BASE)
    text = ["# Fourth test: only the reads of disk logs", "",
            "Written by `python -m rq2.fourth`. Plan and predictions: docs/FOURTH_TEST.md, committed before the volumes were drawn. Object miss ratios in percent, one sampling seed.",
            "Averages give Alibaba and Tencent the same weight. Nobody here had opened any of these volumes.", "",
            "## Verdict", "", table(["condition", "result", "met"], [
                ["fewer misses than GDSF, interval above zero", span(lead) + " %", yes(lead.low > 0)],
                ["byte miss ratio at most 1 point above GDSF", f"{bmr:+.2f} points", yes(bmr <= 1)],
                ["miss ratio of neither source more than 2 points above GDSF", f"worst: {SOURCE[worst]} {points[worst]:+.2f} points", yes(points[worst] <= 2)]], "lrl"), "",
            table(["source", "volumes", "program", "GDSF", "fewer misses, %", "volumes won", "best established policy here", "fewer misses of the program than that, %"], rows, "lrrrrrlr"), "",
            f"On both sources together the best established policy is {third.best_established(s, NEW)}; the program has {span(less(PROGRAM, third.best_established(s, NEW)))} % fewer misses than it.", "",
            f"Largest loss of the program on one volume: {100 * (ratio.max() - 1):.1f}% more misses, {s.traces[int(ratio.argmax())]}." if ratio.max() > 1 else "The program loses on no volume.", "",
            "![By source](by-source.png)", "",
            "## All policies", "", followup.comparison(s, names(s, NEW), BASE, sources=NEW), "",
            "Byte miss ratio, average of the two: " + ", ".join(f"{names(s, NEW)[n]} {pct(s.mean(n, NEW, 'bmr'))}" for n in (PROGRAM, CONTROL, PAPER, BASE, "S3-FIFO", "ARC", "LRU")) + ".", "",
            "## LLM-guided search against genetic programming, finalists of single runs", "", report.question2(s, ("gp",), NEW), "",
            "## Predictions", "", table(["prediction", "result", "held"], [[p, r, yes(ok)] for p, r, ok in held], "lrl"), "",
            "## Volumes left out", "", table(["log", "reason"], out, "ll") if out else "None.", ""]
    return "\n".join(text)


def draw(d: dict) -> None:
    plots.by_source(report.by_source_rows(report.Scores([d]), BASE, NEW), "Fewer misses than GDSF on reads from volumes that nobody here had opened",
                    "Frozen program of the extension; one dot per volume", OUT / "by-source.png")
    # All four tests in one figure. The new volumes are sources of their own there, because only their reads count.
    apart = d | {"suite": {"cells": [c | {"source": c["source"] + ", reads"} for c in d["suite"]["cells"]]}, "runs": {}, "policies": {n: d["policies"][n] for n in (PROGRAM, BASE)}}
    every = third.all_tests(json.loads((third.OUT / "raw" / "counts.json").read_text()))
    every._add(apart)
    every.source = np.array(every.sources)
    title = SOURCE | {"metacdn": "Meta CDN, corrected"} | {f"{n}, reads": f"{SOURCE[n]}, reads only" for n in NEW}
    rows = dict(zip(every.names(), report.by_source_rows(every, BASE, every.names(), title)))
    order = ("twitter", "cloudphysics", "alibaba", "tencentblock", *(f"{n}, reads" for n in NEW), "msr", "metastorage", "metakv", "wikimedia", "metacdn", "tencentphoto")
    plots.by_source([rows[n] for n in order], "Fewer misses than GDSF in all four tests", f"Frozen program of the extension; one dot for each of the {len(every.traces)} systems and logs",
                    OUT / "all-tests.png")
    # The average of every test, next to the best rule that was known before. Stands at the top of the README.
    series = {"the best program": plots.CANDIDATE, "GDSP, published in 2000": plots.SOFT}
    found = [(blocks, sources) for blocks, sources, policy in tests().values() if policy == PROGRAM] + [([d], NEW)]
    what = ("First test: {} systems", "Second test: {} systems", "Third test: {} disk logs", "Fourth test: reads of {} disks")
    means = []
    for text, (blocks, sources) in zip(what, found, strict=True):
        s = report.Scores(keep_common([b | {"runs": {}} for b in blocks]))
        means.append((text.format(np.isin(s.source, sources).sum()), {name: followup.fewer(s, p, BASE, sources=sources) for name, p in zip(series, (PROGRAM, PAPER))}))
    plots.leads(means, series, "GDSF", "More than half of the gain over GDSF was already known", "Fewer misses than GDSF on systems that no search had used. 95% intervals.", OUT / "four-tests.png")


# ------------------------------------------------------------------ part B: the logs of the earlier tests
def what_is_in_them() -> str:
    manifest, rows = json.loads(MANIFEST.read_text()), []
    middle = lambda v, digits=0: f"{np.median(v):.{digits}f} ({min(v):.{digits}f} to {max(v):.{digits}f})"  # noqa: E731
    drawn = json.loads(CHOICE.read_text())["new"]
    groups = [(f"{SOURCE[s]}, earlier tests", [x for x in known() if x[0] == s]) for s in UNIT] + [(f"{SOURCE[s]}, new volumes", [(s, w) for w in drawn[s]]) for s in NEW]
    for title, logs in groups:
        f = [manifest[suites.trace_name(*x)]["found"] for x in logs]
        reads = [100 * e["reads"] / e["requests"] for e in f]
        rows.append([title, len(f), middle(reads), sum(r < 50 for r in reads), middle([100 * e["other_length"] / e["requests"] for e in f]),
                     middle([e["blocks"] / (e["requests"] - e["other_commands"]) for e in f], 1), f"{100 * max(e['other_commands'] / e['requests'] for e in f):.2f}"])
    return table(["logs", "number", "reads, % of the requests", "logs with more writes than reads", "requests with another number of blocks than the first one to the address, %", "blocks of 4 KB per request",
                  "other commands to the disk, % of the requests, most in one log"], rows)


def with_reading(blocks: list[dict], reading: list[dict], replaced: tuple[str, ...]) -> tuple[report.Scores, report.Scores]:
    """A test with some sources in another reading; and the test as it was, on the logs that remain."""
    mine = {c["trace"] for d in blocks for c in d["suite"]["cells"] if c["source"] in replaced}
    new = [x for d in reading if (x := only(d, lambda t, s: t in mine))["requests"]]
    remain = {c["trace"] for d in new for c in d["suite"]["cells"]}
    rest = [x for d in blocks if (x := only(d, lambda t, s: s not in replaced))["requests"]]
    keep = lambda ds: [d | {"policies": {n: d["policies"][n] for n in (PROGRAM, RULE, BASE) if n in d["policies"]}} for d in ds]  # noqa: E731
    same = [x for d in blocks if (x := only(d, lambda t, s: t in remain))["requests"]]
    return report.Scores(keep_common(keep(rest + new))), report.Scores(keep_common(keep(rest + same)))


def keep_common(ds: list[dict]) -> list[dict]:
    common = set.intersection(*(set(d["policies"]) for d in ds))
    return [d | {"policies": {n: p for n, p in d["policies"].items() if n in common}} for d in ds]


def machines_with_writes(keep) -> report.Scores:
    """The CloudPhysics machines of all three tests, reads and writes: the program, GDSF and the rule from the PolicySmith paper."""
    label, ds, runs = "last access updated first, age at eviction since the last access, history entry stays on return, 2 entries per resident", [], tests()
    for test, raw in (("first test of the program", "extension/raw/policysmith-extension.json"), ("second test", "extension/raw/policysmith-main.json"), ("third test", None)):
        [ours] = [d for d in runs[test][0] if "cloudphysics" in {c["source"] for c in d["suite"]["cells"]}]
        ours = only(ours, lambda t, s: s == "cloudphysics" and t in keep)
        if raw:
            smith = only(json.loads((ROOT / "results" / raw).read_text()), lambda t, s: s == "cloudphysics" and t in keep)
            assert [(c["trace"], c["budget"]) for c in smith["suite"]["cells"]] == [(c["trace"], c["budget"]) for c in ours["suite"]["cells"]] and smith["requests"] == ours["requests"]
            ours["policies"][third.SMITH] = smith["policies"][label]
        ds.append(ours | {"runs": {}, "policies": {n: ours["policies"][n] for n in (PROGRAM, BASE, third.SMITH)}})
    return report.Scores(ds)


def printed_rule(reads: dict, smith: dict) -> list[str]:
    """The rule from the PolicySmith paper on disk logs with writes and without, against GDSF and against the program."""
    remain, both, cp = {c["trace"] for c in reads["suite"]["cells"]}, reads | {"policies": reads["policies"] | smith["policies"]}, ("cloudphysics",)
    with_writes = report.Scores([only(json.loads((third.OUT / "raw" / "counts.json").read_text()), lambda t, s: s in third.DECIDE and t in remain)])
    without = report.Scores([only(both, lambda t, s: t in with_writes.traces)])
    new = report.Scores([json.loads((OUT / "raw" / "new-volumes.json").read_text())])
    sets = (("logs of the third test, reads and writes", with_writes, third.DECIDE), ("the same logs, only reads", without, third.DECIDE),
            ("logs of the first three tests, only reads", report.Scores([only(both, lambda t, s: s in third.DECIDE)]), third.DECIDE),
            ("the CloudPhysics machines among them, reads and writes", machines_with_writes(remain), cp), ("new volumes, only reads (part A)", new, NEW))

    def against(a: str, b: str) -> str:
        rows = []
        for title, s, sources in sets:
            less, change = lambda *q: span(followup.fewer(s, a, b, sources=q)), 100 * (s.per_trace(a) / s.per_trace(b) - 1)  # noqa: B023, E731
            rows.append([title, len(s.traces), less(*sources) if len(sources) > 1 else "", f"{int((change < 0).sum())} of {len(change)}", f"{change.max():+.0f}", *(less(n) if n in sources else "" for n in third.DECIDE)])
        return table(["logs", "number", "average", "systems won", "worst system, % more misses", *(SOURCE[n] for n in third.DECIDE)], rows, "lrrrrrrr")
    return ["## The rule from the PolicySmith paper", "",
            "*Not in the plan.* On the logs of the third test this rule had far more misses than GDSF, on the reads of the new volumes fewer. So we replayed it on the same logs without the writes. Fewer misses than GDSF in percent [95% interval]:", "",
            against(third.SMITH, BASE), "", "The program against this rule, fewer misses in percent:", "", against(PROGRAM, third.SMITH), ""]


def readings(raw: dict[str, dict], smith: dict) -> str:
    longer = json.loads((third.OUT / "raw" / "length.json").read_text())  # Alibaba, Tencent and Meta storage with their true lengths
    lead, rows = {}, []
    for test, (blocks, sources, policy) in tests().items():
        s = report.Scores(keep_common([d | {"runs": {}} for d in blocks]))
        lead[test, "tested"] = followup.fewer(s, policy, BASE, sources=sources)
        row = [test, span(lead[test, "tested"])]
        for reading, ds, replaced in (("reads", [raw["reads"]], tuple(UNIT)), ("lengths", [raw["lengths"], only(longer, lambda t, x: x not in ("cloudphysics", "msr"))], tuple(UNIT)), ("blocks", [raw["blocks"]], tuple(UNIT))):
            new, same = with_reading(blocks, ds, replaced)
            lead[test, reading], lead[test, reading, "tested"] = (followup.fewer(x, policy, BASE, sources=sources) for x in (new, same))
            keep = np.isin(new.source, sources)
            row += [span(lead[test, reading, "tested"]), span(lead[test, reading]), f"{int((new.per_trace(policy) < new.per_trace(BASE))[keep].sum())} of {keep.sum()}"] if reading == "reads" else [span(lead[test, reading])]
        rows.append(row)
    scores = {r: report.Scores([d]) for r, d in raw.items()}
    shown = {PROGRAM: "**the program**", CONTROL: "control, best of 40 settings", PAPER: "GDSP, first request as in the paper", RULE: RULE}
    parts = []
    for r, title in (("reads", "Reads only"), ("lengths", "Address and number of blocks together name the object"), ("blocks", "Blocks of 4 KB, reads and writes")):
        s, sources = scores[r], tuple(n for n in third.DECIDE if n in scores[r].names())
        order = {k: shown.get(k, k) for k in sorted(s.cell, key=lambda k: s.mean(k, sources))}
        parts += [f"## {title}", "", followup.comparison(s, order, BASE, sources=sources), "",
                  f"Average, interval and wins: {', '.join(SOURCE[n] for n in sources)}{', each with the same weight' * (len(sources) > 1)}. {dropped(left_out(r, known()))}", ""]
    cp = ("cloudphysics",)
    tested = report.Scores(keep_common([only(d, lambda t, s: s == "cloudphysics") for bs, _, p in tests().values() if p == PROGRAM for d in bs if "cloudphysics" in {c["source"] for c in d["suite"]["cells"]}]))
    as_tested, true = followup.fewer(tested, PROGRAM, BASE, sources=cp), followup.fewer(scores["lengths"], PROGRAM, BASE, sources=cp)
    mean = {n: scores["blocks"].mean(n, third.DECIDE) for n in scores["blocks"].cell}
    ours = [t for t in tests() if t != "main study, its rule"]
    held = [("8. with reads only the program has fewer misses than GDSF in each of its three tests, intervals above zero", "; ".join(span(lead[t, "reads"]) for t in ours), all(lead[t, "reads"].low > 0 for t in ours)),
            *((what, span(lead["main study, its rule", r]), lead["main study, its rule", r].low <= 0) for r, what in (("reads", "9. the rule of the main study has no fewer misses than GDSF: with reads only"), ("lengths", "... with true lengths"), ("blocks", "... in blocks"))),
            ("10. true lengths change the program's lead on CloudPhysics by at most half a point", f"{span(as_tested)} as tested, {span(true)} so", abs(true.value - as_tested.value) <= 0.005),
            ("11. with blocks the program has fewer misses than GDSF and LRU", f"{pct(mean[PROGRAM])}; GDSF {pct(mean[BASE])}, LRU {pct(mean['LRU'])}", mean[PROGRAM] < min(mean[BASE], mean["LRU"])),
            ("... but not than the better one of S3-FIFO and ARC", f"S3-FIFO {pct(mean['S3-FIFO'])}, ARC {pct(mean['ARC'])}", mean[PROGRAM] >= min(mean["S3-FIFO"], mean["ARC"]))]
    return "\n".join(["# The disk logs of the earlier tests in three other readings", "",
                      "Written by `python -m rq2.fourth` after the tests. It decides nothing. Plan and predictions: docs/FOURTH_TEST.md, part B. Object miss ratios in percent, one sampling seed.", "",
                      "## What is in the logs", "", "The first 5 million requests of each log; the median, and in brackets the range.", "", what_is_in_them(), "",
                      "## The tests again", "", "Fewer misses than GDSF in percent [95% interval], of the policy that was tested. Twitter counts as tested. With reads only many logs drop out;", "the third column shows the test on the logs that remain, and \"systems won\" belongs to the fourth.", "",
                      table(["test", "as tested", "as tested, on the logs that remain", "reads only", "systems won", "true lengths", "blocks of 4 KB"], rows), "",
                      *parts, *printed_rule(raw["reads"], smith), "## Predictions", "", table(["prediction", "result", "held"], [[p, r, yes(ok)] for p, r, ok in held], "lrl"), ""])


def main() -> None:
    if len(sys.argv) > 1:
        return {"choose": choose, "prepare": fetch}[sys.argv[1]]()
    engine.build()
    followup.committed(PLAN)
    followup.committed(CHOICE)
    final.frozen_commits("extension")
    OUT.mkdir(parents=True, exist_ok=True)
    drawn = json.loads(CHOICE.read_text())["new"]
    every = third.policies()
    d = followup.save("new-volumes", third.measure(suite("reads", [(s, w) for s in NEW for w in drawn[s]]), every, third.finalists()), OUT)
    few = {n: every[n] for n in (PROGRAM, CONTROL, PAPER, BASE, "S3-FIFO", "ARC", "SIEVE", "LRU", RULE)}
    more = {r: followup.save(r, third.measure(suite(r, [(s, w) for s in NEW for w in drawn[s]]), few | {third.SMITH: every[third.SMITH]}, {}), OUT) for r in ("read-lengths", "read-blocks")}
    (OUT / "report.md").write_text("\n".join([write_up(d), *same_reads(d, more)]))
    draw(d)
    raw = {r: followup.save(r, third.measure(suite(r, known()), few, {}), OUT) for r in ("reads", "lengths", "blocks")}
    smith = followup.save("reads-policysmith", third.measure(suite("reads", known()), {third.SMITH: every[third.SMITH]}, {}), OUT)  # added after the replays
    (OUT / "readings.md").write_text(readings(raw, smith))
    print((OUT / "report.md").read_text(), (OUT / "readings.md").read_text(), sep="\n")


if __name__ == "__main__":
    main()
