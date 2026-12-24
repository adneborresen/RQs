"""The Meta CDN logs once more: requests for parts of files, and sizes that the log gives only later.

    python scripts/partial_requests.py

Found by an AI reviewer on 2026-12-22, after all tests and after scripts/unknown_sizes.py. The original text logs say which bytes of a
file a request asks for (columns rangeStart and rangeEnd); the published binary files do not. 12 to 23% of the requests ask for less than
the whole file, but the replay charges the whole file each time and takes a later request for another part for a hit.

This script reads the text logs, stops unless their rows are exactly the requests that were replayed, and replays them in three other
readings. In all of them the size of a file is the first one in the log, and a request that starts behind the end of the file is left
out (it gets 9 bytes back):

* parts:  every part of a file is an object of its own, and the whole file is one more. Files of unknown size are left out.
* pieces: every file is cut into pieces of 1 MB, and a request asks for every piece that it touches. Files of unknown size are left out.
* later:  whole files, as in scripts/unknown_sizes.py, but a file without a size at its first request gets the next one in the log.
  Only files that never get one are left out. Requests behind the end of a file stay in.

Warm-up and cache sizes are computed anew for each reading, by the rules of the test. One sampling seed. The reviewer had replayed all
of this with scripts of its own before this one was written, so nothing here is a prediction, and it decides nothing.

Downloads about 1 GB. Writes results/extension/raw/meta-cdn-*.json and results/extension/partial-requests.md.
"""
import concurrent.futures as cf
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import larger_sample  # noqa: E402
import unknown_sizes  # noqa: E402
from rq2 import engine, final, followup, prepare, report, select, suite as suites, traces  # noqa: E402

PIECE = 1 << 20
COLUMNS = ("objectSize", "rangeStart", "rangeEnd")
PROGRAM, BASE, PAPER, RULE = followup.PROGRAM, followup.BASE, followup.PAPER, "candidate of the main study"
SHOWN = {n: t for n, t in unknown_sizes.SHOWN.items() if not n.startswith("best of")}
OUT = engine.ROOT / "results" / "extension"
LOGS = OUT / "raw" / "meta-cdn-logs.json"
READINGS = {"parts": "every part an object of its own", "pieces": "pieces of 1 MB", "later": "whole files, sizes from later requests"}


def rows_of(name: str) -> tuple[np.ndarray, np.ndarray, int]:
    """Object number, and size, start and end of the range (-1: not given) of every replayed request, from the text log. Also counts the
    rows of size 0, which the binary file lacks, as it lacks the very first row."""
    n = json.loads(suites.MANIFEST.read_text())[name]["stats"]["requests"]
    p, text = unknown_sizes.stream(f"https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2023_metaCDN/{unknown_sizes.TEXT[name]}.csv.zst")
    rows = csv.reader(io.TextIOWrapper(text))
    head = next(rows)
    key, (size, start, end) = head.index("cacheKey"), (head.index(c) for c in COLUMNS)
    ids, number, values, k, empty = {}, np.empty(n, np.int64), np.empty((n, 3), np.int64), 0, 0
    next(rows)
    for r in rows:
        if r[size] == "0":
            empty += 1
            continue
        number[k] = ids.setdefault(r[key], len(ids))
        values[k] = int(r[size]), int(r[start]), int(r[end])
        k += 1
        if k == n:
            break
    p.kill()
    p.wait()
    return number[:k], values[:k], empty


def read_as(files: np.ndarray, size: np.ndarray, start: np.ndarray, end: np.ndarray, piece: int = PIECE) -> tuple[dict, dict]:
    """The requests in the three readings, as (keys, sizes), and what the replay of whole files misses. `size` is -1 where unknown."""
    first = np.unique(files, return_index=True)[1]
    given = np.flatnonzero(size >= 0)[::-1]
    later = np.full(len(first), -1, np.int64)
    later[files[given]] = size[given]  # the first size that the log gives for each file
    at_first = size[first]
    of_file, known = at_first[files], at_first[files] >= 0
    later = np.where(at_first >= 0, at_first, later)[files]
    ranged = start >= 0
    a = np.where(ranged, start, 0)
    b = np.where(ranged & (end >= 0), np.minimum(end, of_file - 1), of_file - 1)
    use = known & (a < of_file)  # the others start behind the end of the file, or its size is unknown
    f, a, b, whole = files[use], a[use], b[use], of_file[use]
    asked = b - a + 1
    part = asked < whole
    label = np.empty(len(f), dtype=[("file", "<i8"), ("a", "<i8"), ("b", "<i8")])
    label["file"], label["a"], label["b"] = f, np.where(part, a, -1), np.where(part, b, -1)
    parts = np.unique(label, return_inverse=True)[1], asked

    count = b // piece - a // piece + 1
    request = np.repeat(np.arange(len(f)), count)
    number = a[request] // piece + np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    keys = f[request] * (int(whole.max()) // piece + 1) + number
    pieces = keys, np.minimum(whole[request] - number * piece, piece)

    new_piece = np.zeros(len(keys), bool)
    new_piece[np.unique(keys, return_index=True)[1]] = True
    touches_new = np.bincount(request, new_piece, len(f)) > 0
    repeated = np.ones(len(f), bool)
    repeated[np.unique(f, return_index=True)[1]] = False
    left_out = ~known
    facts = {"requests": len(files), "for less than the whole file": float(part.sum() / known.sum()), "start behind the end": float((known & ~(np.where(ranged, start, 0) < of_file)).sum() / known.sum()),
             "bytes counted": int(whole.sum()), "bytes counted for parts": int(whole[part].sum()), "bytes asked for by parts": int(asked[part].sum()),
             "repeated requests that touch a new piece": float((repeated & touches_new).sum() / repeated.sum()),
             "files without a size at first": int((at_first < 0).sum()), "of these with a size later": float(((at_first < 0) & (_per_file(files, later) >= 0)).sum() / max((at_first < 0).sum(), 1)),
             "requests left out that carry a size": float((left_out & (size >= 0)).sum() / max(left_out.sum(), 1))}
    has = later >= 0
    return {"parts": parts, "pieces": pieces, "later": (files[has], later[has])}, facts


def _per_file(files: np.ndarray, x: np.ndarray) -> np.ndarray:
    return x[np.unique(files, return_index=True)[1]]


def convert(name: str) -> tuple[str, dict]:
    files, values, empty = rows_of(name)
    keys, sizes = traces.read(engine.ROOT / json.loads(suites.MANIFEST.read_text())[name]["file"])
    if not (np.array_equal(files, keys) and np.array_equal(values[np.unique(files, return_index=True)[1], 0][files] % 2**32, sizes)):
        raise SystemExit(f"{name}: the text log is NOT the replayed log")
    found, facts = read_as(files, *values.T)
    for reading, (k, s) in found.items():
        traces.write(prepare.TRACES / "readings" / f"meta-cdn-{reading}" / f"{name}.rqt", k, s)
    return name, {"rows of size 0 left out": empty} | facts


def replay(reading: str, names: list[str]) -> dict:
    cells = []
    for name in names:
        path = prepare.TRACES / "readings" / f"meta-cdn-{reading}" / f"{name}.rqt"
        e = prepare.describe(path)
        cells += [suites.Cell(name, "metacdn", str(path.relative_to(engine.ROOT)), e["sha256"], b, e["warmup"]) for b in e["budgets"]]
    ps = final.policies("extension") | followup.published() | larger_sample.policies()
    return followup.save(f"meta-cdn-{reading}", larger_sample.replay(suites.Suite(reading, cells), {n: ps[n] for n in SHOWN}), OUT)


def against(s: report.Scores, a: str, b: str, what: str, sources=None) -> float:
    return 100 * (s.mean(a, sources, what) - s.mean(b, sources, what))


def main() -> None:
    engine.build()
    names = sorted(unknown_sizes.TEXT)
    with cf.ProcessPoolExecutor(len(names)) as ex:
        logs = dict(ex.map(convert, names))
    if LOGS.exists() and json.loads(LOGS.read_text()) != logs:
        raise SystemExit(f"DIFFERENT from {LOGS.relative_to(engine.ROOT)}")
    LOGS.write_text(select.dump(logs))
    new = {r: replay(r, names) for r in READINGS}

    cdn, base = ("metacdn",), json.loads((OUT / "raw" / "known-sizes.json").read_text())
    budgets = {r: {n: [c["budget"] / 1e9 for c in d["suite"]["cells"] if c["trace"] == n] for n in names} for r, d in ({"known-sizes": base} | new).items()}
    gb = lambda xs: " / ".join(f"{x:.1f}" for x in xs)  # noqa: E731
    share, tb = lambda x: f"{100 * x:.1f}%", lambda x: f"{x / 1e12:.2f}"  # noqa: E731
    first = [[n, f"{v['requests']:,}", share(v["for less than the whole file"]), share(v["bytes counted for parts"] / v["bytes counted"]), f"{tb(v['bytes counted for parts'])} / {tb(v['bytes asked for by parts'])}",
              share(v["repeated requests that touch a new piece"]), share(v["start behind the end"])] for n, v in logs.items()]
    unknown = [[n, f"{v['files without a size at first']:,}", share(v["of these with a size later"]), share(v["requests left out that carry a size"])] for n, v in logs.items()]
    sizes = [[n, *(gb(budgets[r][n]) for r in ("known-sizes", *READINGS))] for n in names]

    scores = {"known-sizes": report.Scores(followup.repaired())} | {r: report.Scores(followup.repaired(f"meta-cdn-{r}")) for r in READINGS}
    titles = {"known-sizes": "whole files, as in known-sizes.md"} | READINGS
    text = ["# The Meta CDN logs: requests for parts of files, and sizes that come later", "",
            "Written by `python scripts/partial_requests.py` after all tests. It decides nothing. The original text logs say which bytes of a file a request asks for. The published",
            "binary files do not, so the test charged the whole file each time and took a later request for another part for a hit. The text rows were compared with the replayed",
            "requests: same objects in the same order, same sizes. (The binary files lack the very first row and all rows of size 0.)", "",
            "## The logs", "", "Files of unknown size are left out of this table. A piece has 1 MB.", "",
            report.table(["log", "requests", "for less than the whole file", "their share of the bytes that the replay counts", "TB counted for them / TB they ask for", "repeated requests that touch a piece nobody had asked for",
                          "requests that start behind the end of the file"], first, "lrrrrrr"), "",
            "Files without a size at their first request:", "",
            report.table(["log", "files", "with a size in a later request", "requests left out in known-sizes.md that carry a size themselves"], unknown, "lrrr"), "",
            "Cache sizes in GB:", "", report.table(["log", *titles.values()], sizes, "l" + "r" * len(titles)), ""]
    for r, s in scores.items():
        lru = s.mean("LRU", cdn, "bmr")
        order = sorted(SHOWN, key=lambda n: s.mean(n, cdn))  # noqa: B023
        text += [f"## {titles[r][0].upper()}{titles[r][1:]}", "",
                 "Miss ratios in percent, means of three logs and three cache sizes." + (" Every piece counts as one request." if r == "pieces" else ""), "",
                 report.table(["policy", "objects", "fewer misses than GDSF, %", "bytes", "missed bytes, LRU = 1"],
                              [[SHOWN[n], report.pct(s.mean(n, cdn)), "" if n == BASE else followup.span(followup.fewer(s, n, BASE, sources=cdn)).split(" ")[0], report.pct(s.mean(n, cdn, "bmr")),
                                f"{s.mean(n, cdn, 'bmr') / lru:.2f}"] for n in order], "lrrrr"), ""]
    judged = [[titles[r], f"{against(s, PROGRAM, BASE, 'bmr'):+.2f}", f"{against(s, PROGRAM, PAPER, 'bmr'):+.2f}", f"{against(s, PROGRAM, BASE, 'omr', cdn):+.2f}",
               *(f"{against(s, n, BASE, 'omr', cdn):+.2f}" for n in (RULE, "the rule, 32 objects", "the rule, 64 objects"))] for r, s in scores.items()]
    text += ["## The conditions of the plan that use these logs", "",
             "In points. Bytes: average of all four sources; Twitter, CloudPhysics and Tencent photo as in the test. The plan allows 1 point more than GDSF there, and 2 points on a single",
             "source. GDSP was not the opponent; the column shows what the condition on bytes would say if it were.", "",
             report.table(["Meta CDN read as", "program against GDSF, bytes", "program against GDSP, bytes", "program against GDSF on Meta CDN, objects", "rule of the main study against GDSF on Meta CDN, objects: 8 per decision", "32", "64"],
                          judged, "lrrrrrr"), ""]
    (OUT / "partial-requests.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
