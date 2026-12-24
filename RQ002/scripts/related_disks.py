"""Are the disks of the tests independent of each other?

    python scripts/related_disks.py

The intervals treat every machine and every cloud volume as a system of its own. But one customer can run the same application on several of
them. A reviewer of the fourth test noticed that eleven volumes of Alibaba read largely the same places. This script takes the places that
every disk of the four tests asks for: the address on the disk and the number of blocks. It does so for the first 300,000 reads, as far as they
are among the first 20 million requests, and for the first 300,000 requests of any kind, because some volumes hardly read. For every two disks
it counts the different places that both have, as a share of those of the disk with fewer; the larger of the two shares counts. Disks that
share more than a limit belong to one family, directly or through others. Then the intervals of all tests are computed again, with whole
families drawn in place of single disks. What two disks share that have nothing to do with each other, pairs of different sources show.

The last section asks the same of the 53 volumes that a reviewer drew after the fourth test (scripts/reviewers_draw.py).

Written after the tests. It decides nothing. Downloads the beginning of 291 logs. Writes results/related-disks.json (all pairs that share more
than 1%) and results/related-disks.md.
"""
import concurrent.futures as cf
import functools
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import zstandard
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, fourth, prepare, report, select, stats, suite as suites  # noqa: E402
from rq2.report import SOURCE, table  # noqa: E402

READS, MOST = 300_000, 20_000_000
FEW = 100  # with fewer different places a disk is compared with nobody
LIMITS = (0.10, 0.02)  # the first is hardly ever reached by chance, see the report; the second links disks that have nothing to do with each other, too
OUT = engine.ROOT / "results" / "related-disks"
PLACES = fourth.READINGS / "places"
DISKS = ("cloudphysics", "alibaba", "tencentblock")
LATER = engine.ROOT / "data" / "reviewers-draw.json"


@functools.cache
def files() -> dict[str, dict]:
    """The published files of every disk, as pinned before they were read."""
    return {n: f for p in (fourth.CHOICE, LATER) for n, f in json.loads(p.read_text())["files"].items()}


def places(source: str, which) -> np.ndarray:
    """The different places that a disk reads: address and number of blocks in one number."""
    name = suites.trace_name(source, which)
    path = PLACES / name
    if not path.exists():
        pinned = files()[name]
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
    return different(name, np.fromfile(path, "<u8").reshape(-1, 2))


def requests(source: str, which) -> np.ndarray:
    """The same for the first requests of any kind, which need the published log only."""
    name = suites.trace_name(source, which)
    path = PLACES / f"{name}.requests"
    if not path.exists():
        with urllib.request.urlopen(files()[name]["log"]["url"], timeout=60) as r:
            log = np.frombuffer(zstandard.ZstdDecompressor(max_window_size=2**31).stream_reader(r).read(24 * READS), np.dtype([("time", "<u4"), ("address", "<u8"), ("length", "<u4"), ("next", "<i8")]))
        assert len(log) == READS, name
        np.column_stack([log["address"] * np.uint64(fourth.UNIT[source]), -(-log["length"].astype(np.int64) // 4096)]).astype("<u8").tofile(path)
    return different(name, np.fromfile(path, "<u8").reshape(-1, 2))


def different(name: str, x: np.ndarray) -> np.ndarray:
    if name.rpartition("-")[0] in fourth.NEW:  # there an address is the number of the volume times 10 TiB, plus the address on the volume
        volume, x[:, 0] = np.divmod(x[:, 0], np.uint64(10 << 40))
        assert (volume == int(name.rpartition("-")[2])).all(), name
    assert (x[:, 0] < 1 << 46).all() and (x[:, 1] < 1 << 17).all()
    return np.unique(x[:, 0] << np.uint64(17) | x[:, 1])


def shares(found: list[np.ndarray]) -> np.ndarray:
    """disks x disks: the common places as a share of those of the disk with fewer; 0 if it has very few."""
    names, column = np.unique(np.concatenate(found), return_inverse=True)
    row, size = np.repeat(np.arange(len(found)), [len(x) for x in found]), np.array([len(x) for x in found])
    m = sparse.csr_matrix((np.ones(len(column), np.int32), (row, column)), shape=(len(found), len(names)))
    common, least = (m @ m.T).toarray(), np.minimum.outer(size, size)
    return np.where(least < FEW, 0.0, common / np.maximum(least, 1))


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


def write_up(names: list[str], pairs: list[tuple[str, str, float]], by: dict[str, np.ndarray], counts: dict[str, list[int]], raw: dict) -> str:
    short = lambda n: n.rpartition("-")[2]  # noqa: E731
    source = lambda n: n.rpartition("-")[0]  # noqa: E731
    of, upper, rows = np.array([source(n) for n in names]), np.triu(np.ones((len(names), len(names)), bool), 1), []
    for what, m in by.items():
        for title, x in [*((f"two disks of {SOURCE[s]}", m[upper & np.equal.outer(of, of) & (of == s)]) for s in DISKS), ("two disks of different sources", m[upper & ~np.equal.outer(of, of)])]:
            rows.append([what, title, len(x), *(f"{100 * v:.2f}" for v in (np.median(x), np.quantile(x, 0.99), x.max())), *(int((x >= limit).sum()) for limit in LIMITS[::-1])])
    share = {frozenset((a, b)): x for a, b, x in pairs}
    text = ["# Which disks belong together?", "", "Written by `python scripts/related_disks.py` after all tests. It decides nothing. Compared are the different places (address and number of blocks) that two disks",
            "ask for, as a share of those of the disk that has fewer. Share in percent.", "",
            table(["first 300,000 of", "pairs", "number", "median", "99%", "largest", *(f"pairs with at least {100 * x:g}%" for x in LIMITS[::-1])], rows, "ll" + "r" * 6), ""]
    few = [n for n in names if counts[n][0] < FEW]
    text += [f"{len(few)} disks read fewer than {FEW} different places, so only their requests of any kind are compared: {', '.join(few)}.", ""]
    head = {x: families(names, pairs, x) for x in LIMITS}
    groups = {x: {f: [n for n in names if head[x][n] == f] for f in dict.fromkeys(head[x].values())} for x in LIMITS}
    many = sorted((g for g in groups[LIMITS[0]].values() if len(g) > 1), key=lambda g: (DISKS.index(source(g[0])), -len(g)))
    inside = lambda g: [share.get(frozenset((a, b)), 0.0) for i, a in enumerate(g) for b in g[i + 1:]]  # noqa: E731
    strange = [m[upper & ~np.equal.outer(of, of)] for m in by.values()]
    ten, two = (" and ".join(f"{100 * (x >= limit).mean():.{d}f}" for x in strange) for limit, d in zip(LIMITS, (2, 1)))
    text += ["## Families", "", f"Of the pairs from different sources, which cannot belong together, {ten}% share at least {100 * LIMITS[0]:g}% (among reads and among requests), and {two}% share at least {100 * LIMITS[1]:g}%.",
             f"So {100 * LIMITS[0]:g}% is hardly ever chance. With that limit the {len(names)} disks form {len(groups[LIMITS[0]])} families:", "",
             table(["source", "disks", "members", "median share within"], [[SOURCE[source(g[0])], len(g), ", ".join(map(short, g)), f"{100 * np.median(inside(g)):.0f}%"] for g in many], "lrlr"), "",
             f"All other disks stand alone. With {100 * LIMITS[1]:g}% they form {len(groups[LIMITS[1]])} families, but there chance links a lot: the largest has {max(map(len, groups[LIMITS[1]].values()))} members, most of which share nothing.", ""]
    tests = fourth.tests() | {"fourth test": ([raw], fourth.NEW, fourth.PROGRAM)}
    scores, rows, won = {t: (report.Scores(b), q, p) for t, (b, q, p) in tests.items()}, [], []
    for t, (s, q, p) in scores.items():
        a, b = s.by_source(p, q), s.by_source(followup.BASE, q)
        traces = {n: [x for x, y in zip(s.traces, s.source) if y == n] for n in q}
        line = [t, followup.span(stats.improvement(a, b))]
        for limit in LIMITS:
            label = {n: np.array([head[limit].get(x, x) for x in traces[n]]) for n in q}
            once = [{n: np.array([v[n][label[n] == f].mean() for f in dict.fromkeys(label[n])]) for n in q} for v in (a, b)]
            line += [followup.span(stats.by_family(a, b, label)), followup.span(stats.improvement(*once))]
            if limit == LIMITS[0]:
                won.append([t, sum(map(len, traces.values())), sum(int((a[n] < b[n]).sum()) for n in q), sum(len(once[0][n]) for n in q), sum(int((once[0][n] < once[1][n]).sum()) for n in q)])
        rows.append(line)
    text += ["## The intervals again", "", "Fewer misses than GDSF in percent [95% interval]. Twitter clusters count as unrelated.", "",
             table(["test", "every disk by itself, as reported", *(h for x in LIMITS for h in (f"families from {100 * x:g}%, drawn as a whole", f"families from {100 * x:g}%, each counts like one disk"))], rows), "",
             table(["test", "systems", "with fewer misses than GDSF", f"families from {100 * LIMITS[0]:g}% and single systems", "with fewer misses than GDSF"], won), ""]
    s, q, p = scores["fourth test"]
    kin = sorted({x for a, b, y in pairs if y >= LIMITS[0] for x, z in ((a, b), (b, a)) if x in s.traces and z in scores["third test"][0].traces}, key=names.index)
    left = report.Scores([fourth.only(raw, lambda t, _: t not in kin)])
    text += [f"{len(kin)} volumes of the fourth test share at least {100 * LIMITS[0]:g}% with a volume of the third: {', '.join(kin)}. Without them the program has {followup.span(followup.fewer(left, p, followup.BASE, sources=q))}% fewer misses",
             f"than GDSF on the other {len(left.traces)}.", ""]
    return "\n".join(text)


def drawn_later(names: list[str], pairs: list[tuple[str, str, float]], old: int, raw: dict) -> str:
    """The same for the volumes that a reviewer drew after the fourth test: names[old:]."""
    s, limit = report.Scores([raw]), LIMITS[0]
    head = families(names, pairs, limit)
    new, before = names[old:], set(names[:old])
    kin = {x for a, b, share in pairs if share >= limit for x, y in ((a, b), (b, a)) if x not in before and y in before}
    each_other = {x for a, b, share in pairs if share >= limit and not {a, b} & before for x in (a, b)}
    a, b = s.by_source(fourth.PROGRAM), s.by_source(followup.BASE)
    label = {n: np.array([head[x] for x, y in zip(s.traces, s.source) if y == n]) for n in fourth.NEW}
    once = [{n: np.array([v[n][label[n] == f].mean() for f in dict.fromkeys(label[n])]) for n in fourth.NEW} for v in (a, b)]
    assert sorted(s.traces) == sorted(new)

    def part(source: str, related: bool) -> list:
        """Volumes of one source with or without a relative. One volume alone has no interval."""
        x = report.Scores([fourth.only(raw, lambda t, n: n == source and (t in kin) == related)])
        lead = followup.fewer(x, fourth.PROGRAM, followup.BASE, sources=(source,))
        return [f"{SOURCE[source]}, {'with' if related else 'without'} a relative in the tests", len(x.traces), int((x.per_trace(fourth.PROGRAM) < x.per_trace(followup.BASE)).sum()), followup.span(lead) if len(x.traces) > 1 else f"{100 * lead.value:+.1f}"]
    return "\n".join([
        "## The volumes that a reviewer drew", "", f"Of the {len(new)} volumes in [the second draw](fourth/reviewers-draw.md) {len(kin)} share at least {100 * limit:g}% with a disk of the four tests, and {len(each_other)} with each other. They belong to {len(set(head[x] for x in new))} families, counting",
        "relations through disks of the tests. Fewer misses than GDSF in percent [95% interval]:", "",
        table(["every volume by itself, as reported", f"families from {100 * limit:g}%, drawn as a whole", "each family counts like one volume"],
              [[followup.span(stats.improvement(a, b)), followup.span(stats.by_family(a, b, label)), followup.span(stats.improvement(*once))]], "rrr"), "",
        table(["volumes", "number", "won", "fewer misses than GDSF"], [part(n, related) for n in fourth.NEW for related in (True, False)], "lrrr"), "",
        "Relatives in the tests: " + (", ".join(sorted(kin, key=names.index)) or "none") + ".", ""])


def main() -> None:
    engine.build()
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    raw, second = (json.loads((fourth.OUT / "raw" / f"{n}.json").read_text()) for n in ("new-volumes", "reviewers-draw-reads"))
    counted = {c["trace"] for b, *_ in fourth.tests().values() for d in b for c in d["suite"]["cells"]} | {c["trace"] for c in raw["suite"]["cells"]}
    drawn, later = (json.loads(f.read_text())["new"] for f in (fourth.CHOICE, LATER))
    disks = [x for x in [*fourth.known(), *((s, w) for s in fourth.NEW for w in drawn[s])] if x[0] in DISKS and suites.trace_name(*x) in counted]
    disks.sort(key=lambda x: DISKS.index(x[0]))
    old, usable = len(disks), {c["trace"] for c in second["suite"]["cells"]}
    disks += [(s, w) for s in fourth.NEW for w in later[s] if suites.trace_name(s, w) in usable]
    names = [suites.trace_name(*x) for x in disks]
    assert len(set(names)) == len(names) and (old, len(names)) == (238, 238 + 53)
    with cf.ThreadPoolExecutor(4) as ex:
        found = {"reads": list(ex.map(lambda x: places(*x), disks)), "requests": list(ex.map(lambda x: requests(*x), disks))}
    by = {what: shares(x) for what, x in found.items()}
    most, source = np.maximum(*by.values()), [s for s, _ in disks]
    every = [(names[i], names[j], round(float(most[i, j]), 4)) for i in range(len(names)) for j in range(i + 1, len(names)) if source[i] == source[j] and most[i, j] > 0.01]
    pairs = [x for x in every if x[1] in counted]  # the volumes of the reviewer come last
    counts = {n: [len(x[i]) for x in found.values()] for i, n in enumerate(names)}
    what = "different places among the first reads and among the first requests"
    d = {what: {n: counts[n] for n in names[:old]}, "pairs above 1%": pairs, f"{what}, volumes drawn by a reviewer": {n: counts[n] for n in names[old:]}, "their pairs above 1%": [x for x in every if x not in pairs]}
    path = OUT.with_suffix(".json")
    if path.exists() and json.loads(path.read_text()) != json.loads(json.dumps(d)):
        raise SystemExit(f"DIFFERENT from {path.relative_to(engine.ROOT)}")
    path.write_text(select.dump(d))
    text = write_up(names[:old], pairs, {k: m[:old, :old] for k, m in by.items()}, counts, raw) + "\n" + drawn_later(names, every, old, second)
    OUT.with_suffix(".md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
