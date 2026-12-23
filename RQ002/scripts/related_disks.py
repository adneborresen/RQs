"""Are the disks of the tests independent of each other?

    python scripts/related_disks.py

The intervals treat every machine and every cloud volume as a system of its own. But one customer can run the same application on several of
them. A reviewer of the fourth test noticed that eleven volumes of Alibaba read largely the same places. This script takes the first 300,000
reads of every disk that counts in the four tests, as far as they are among its first 20 million requests: the address on the disk and the
number of blocks. For every two disks it counts the different places that both read, as a share of the places of the disk with fewer. Disks
that share more than a limit belong to one family, directly or through others. Then the intervals of all tests are computed again, with whole
families drawn in place of single disks. What two disks share that have nothing to do with each other, pairs of different sources show.

Written after the tests. It decides nothing. Downloads the beginning of 238 logs. Writes results/related-disks.json (all pairs that share more
than 1%) and results/related-disks.md.
"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, fourth, prepare, report, select, stats, suite as suites  # noqa: E402
from rq2.report import SOURCE, table  # noqa: E402

READS, MOST = 300_000, 20_000_000
LIMITS = (0.10, 0.02)
OUT = engine.ROOT / "results" / "related-disks"
PLACES = fourth.READINGS / "places"
DISKS = ("cloudphysics", "alibaba", "tencentblock")


def places(source: str, which) -> np.ndarray:
    """The different places that a disk reads: address and number of blocks in one number."""
    name = suites.trace_name(source, which)
    path = PLACES / name
    if not path.exists():
        pinned = json.loads(fourth.CHOICE.read_text())["files"][name]
        for f in ("log", "lcs"):
            if prepare.head(pinned[f]["url"].removeprefix(prepare.BUCKET)) != pinned[f]:
                raise SystemExit(f"{name}: the published file changed: {pinned[f]['url']}")
        PLACES.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=PLACES) as d:
            curls = [subprocess.Popen(["curl", "-sS", "--fail", "--retry", "5", pinned[f]["url"]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) for f in ("lcs", "log")]
            fds = [c.stdout.fileno() for c in curls]
            found = json.loads(subprocess.run([str(engine.BUILD / "disks"), "--lcs", f"/dev/fd/{fds[0]}", "--log", f"/dev/fd/{fds[1]}", "--unit", str(fourth.UNIT[source]), "--requests", str(READS),
                                               "--most", str(MOST), "--skip", str(fourth.SKIP.get(name, 0)), *(("--base", str(fourth.BASE_BLOCK[source])) if source in fourth.BASE_BLOCK else ()),
                                               "--places", f"{d}/places"], pass_fds=fds, capture_output=True, text=True, check=True).stdout)
            for c in curls:
                c.stdout.close()
                c.wait()
            if not (found["reads_found"] == READS or found["passed_for_reads"] == MOST or (found["ended"] and found["blocks_passed"] == pinned["blocks"])):
                raise SystemExit(f"{name}: the download broke off: {found}")
            os.replace(f"{d}/places", path)
    x = np.fromfile(path, "<u8").reshape(-1, 2)
    assert (x[:, 0] < 1 << 46).all() and (x[:, 1] < 1 << 17).all()
    return np.unique(x[:, 0] << np.uint64(17) | x[:, 1])


def families(names: list[str], pairs: list[tuple[str, str, float]], limit: float) -> dict[str, str]:
    """Every disk -> the first member of its family."""
    head = {n: n for n in names}

    def find(n: str) -> str:
        while head[n] != n:
            n = head[n]
        return n
    for a, b, share in pairs:
        if share >= limit:
            x, y = sorted((find(a), find(b)), key=names.index)
            head[y] = x
    return {n: find(n) for n in names}


def write_up(names: list[str], pairs: list[tuple[str, str, float]], strange: np.ndarray, every: dict[str, np.ndarray], counts: dict[str, int], raw: dict) -> str:
    short = lambda n: n.rpartition("-")[2]  # noqa: E731
    source = lambda n: n.rpartition("-")[0]  # noqa: E731
    rows = [[what, len(x), *(f"{100 * v:.2f}" for v in (np.median(x), np.quantile(x, 0.99), x.max())), *(int((x >= limit).sum()) for limit in LIMITS[::-1])]
            for what, x in [*((f"two disks of {SOURCE[s]}", every[s]) for s in DISKS), ("two disks of different sources", strange)]]
    share = {frozenset((a, b)): x for a, b, x in pairs}
    text = ["# Which disks belong together?", "", "Written by `python scripts/related_disks.py` after all tests. It decides nothing. Compared are the different places (address and length) among the first",
            f"{READS:,} reads of every disk, as a share of those of the disk that has fewer. Share in percent.", "",
            table(["pairs", "number", "median", "99%", "largest", *(f"pairs with at least {100 * x:g}%" for x in LIMITS[::-1])], rows), ""]
    few = [n for n in names if counts[n] < 1000]
    text += [f"{len(few)} disks have fewer than 1,000 different places" + (": " + ", ".join(few) if few else "") + ".", ""]
    head = {x: families(names, pairs, x) for x in LIMITS}
    for limit in LIMITS:
        groups = {}
        for n in names:
            groups.setdefault(head[limit][n], []).append(n)
        many = sorted((g for g in groups.values() if len(g) > 1), key=lambda g: (DISKS.index(source(g[0])), -len(g)))
        inside = lambda g: [share.get(frozenset((a, b)), 0.0) for i, a in enumerate(g) for b in g[i + 1:]]  # noqa: E731
        text += [f"## Families that share at least {100 * limit:g}%", "", table(["source", "disks", "members", "median share within"], [[SOURCE[source(g[0])], len(g), ", ".join(map(short, g)), f"{100 * np.median(inside(g)):.0f}%"] for g in many], "lrlr"), "",
                 f"{len(names)} disks, {len(groups)} families, {len(names) - len(groups)} fewer.", ""]
    tests, rows, won = fourth.tests() | {"fourth test": ([raw], fourth.NEW, fourth.PROGRAM)}, [], []
    scores = {t: (report.Scores(b), q, p) for t, (b, q, p) in tests.items()}
    for t, (s, q, p) in scores.items():
        a, b = s.by_source(p, q), s.by_source(followup.BASE, q)
        traces = {n: [x for x, y in zip(s.traces, s.source) if y == n] for n in q}
        line = [t, followup.span(stats.improvement(a, b))]
        for limit in LIMITS:
            line.append(followup.span(stats.by_family(a, b, {n: [head[limit].get(x, x) for x in traces[n]] for n in q})))
        label = {n: np.array([head[LIMITS[-1]].get(x, x) for x in traces[n]]) for n in q}
        once = [{n: np.array([v[n][label[n] == f].mean() for f in dict.fromkeys(label[n])]) for n in q} for v in (a, b)]
        rows.append([*line, followup.span(stats.improvement(*once))])
        won.append([t, sum(map(len, traces.values())), sum(int((a[n] < b[n]).sum()) for n in q), sum(len(once[0][n]) for n in q), sum(int((once[0][n] < once[1][n]).sum()) for n in q)])
    text += ["## The intervals again", "", "Fewer misses than GDSF in percent [95% interval]. Twitter clusters count as unrelated.", "",
             table(["test", "every disk by itself, as reported", *(f"families from {100 * x:g}% drawn as a whole" for x in LIMITS), f"every family from {100 * LIMITS[-1]:g}% counts like one disk"], rows), "",
             table(["test", "systems", "with fewer misses than GDSF", f"families from {100 * LIMITS[-1]:g}% and single systems", "with fewer misses than GDSF"], won), ""]
    s, q, p = scores["fourth test"]
    old = {x for t in ("third test",) for x in scores[t][0].traces}
    kin = sorted({x for a, b, y in pairs if y >= LIMITS[-1] for x, z in ((a, b), (b, a)) if x in s.traces and z in old}, key=names.index)
    left = report.Scores([fourth.only(raw, lambda t, _: t not in kin)])
    text += [f"{len(kin)} volumes of the fourth test share at least {100 * LIMITS[-1]:g}% with a volume of the third ({', '.join(kin)}). Without them the program has {followup.span(followup.fewer(left, p, followup.BASE, sources=q))}% fewer misses than GDSF.", ""]
    return "\n".join(text)


def main() -> None:
    engine.build()
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    raw = json.loads((fourth.OUT / "raw" / "new-volumes.json").read_text())
    counted = {c["trace"] for b, *_ in fourth.tests().values() for d in b for c in d["suite"]["cells"]} | {c["trace"] for c in raw["suite"]["cells"]}
    drawn = json.loads(fourth.CHOICE.read_text())["new"]
    disks = [x for x in [*fourth.known(), *((s, w) for s in fourth.NEW for w in drawn[s])] if x[0] in DISKS and suites.trace_name(*x) in counted]
    disks.sort(key=lambda x: DISKS.index(x[0]))
    names = [suites.trace_name(*x) for x in disks]
    assert len(set(names)) == len(names) == 238
    with cf.ThreadPoolExecutor(4) as ex:
        found = dict(zip(names, ex.map(lambda x: places(*x), disks)))
    pairs, every, strange = [], {s: [] for s in DISKS}, []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            share = len(np.intersect1d(found[a], found[b], assume_unique=True)) / min(len(found[a]), len(found[b]))
            same = a.rpartition("-")[0] == b.rpartition("-")[0]
            (every[a.rpartition("-")[0]] if same else strange).append(share)
            if same and share > 0.01:
                pairs.append((a, b, round(share, 4)))
    counts = {n: len(x) for n, x in found.items()}
    d = {"different places": counts, "pairs above 1%": pairs}
    path = OUT.with_suffix(".json")
    if path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(d)):
        raise SystemExit(f"DIFFERENT from {path.relative_to(engine.ROOT)}")
    path.write_text(select.dump(d))
    text = write_up(names, pairs, np.array(strange), {s: np.array(x) for s, x in every.items()}, counts, raw)
    OUT.with_suffix(".md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
