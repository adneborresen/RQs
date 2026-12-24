"""The Meta CDN logs of the extension's test without the requests whose size is unknown.

    python scripts/unknown_sizes.py [--origin]

Found on 2026-12-22, after all tests, because a second simulator disagreed with the first on these three logs only. Where the original
text log says that an object has the size -1, unknown, the published binary file says 4,294,967,295 bytes. The test took that for a
size of 4 GB. Only 0.3 to 0.4% of the objects are concerned, but they make up about 95% of all bytes, and so of the cache sizes.
No other log of this project has a size of 2 GB or more.

This script leaves these requests out, computes warm-up and cache sizes anew by the same rules, and replays everything that the test
had replayed, together with the later comparisons that quote these logs. The test itself stays as it is. The logs belong to no
average that decides, but to two conditions of the plan: on bytes, and on the object miss ratio of every single source.

Expected, written before the replays: the policies that ignore sizes come much closer to GDSF; the frozen program still meets both
conditions; the main study's rule stays behind GDSF, but by less than the 8.3 points of the test.

With --origin (written later) it first lays the beginning of every published binary log next to the original text log: which size does
the text give for the objects of 4,294,967,295 bytes? That needs about 100 MB of downloads.

Writes results/extension/raw/known-sizes.json, results/extension/known-sizes.md and a figure; with --origin also
results/extension/raw/unknown-sizes-origin.json.
"""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import zstandard

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import larger_sample  # noqa: E402
from rq2 import engine, final, followup, plots, prepare, report, suite as suites, traces  # noqa: E402

UNKNOWN = 2**32 - 1
PROGRAM, BASE, RULE = followup.PROGRAM, followup.BASE, "candidate of the main study"
OUT = engine.ROOT / "results" / "extension"
ORIGIN = OUT / "raw" / "unknown-sizes-origin.json"
TEXT = {"metacdn-reag": "reag0c01_20230315_20230322_0.2000", "metacdn-rnha": "rnha0c01_20230315_20230322_0.8000", "metacdn-rprn": "rprn0c01_20230315_20230322_0.2000"}
SHOWN = {PROGRAM: "**the program**", followup.CONTROL: "control, best of 40 settings", followup.PAPER: "GDSP, first request as in the paper", "best of llm-guided": "best LLM-guided run",
         "best of gp": "best program of genetic programming", BASE: "GDSF", RULE: "rule of the main study, 8 objects", "the rule, 32 objects": "rule of the main study, 32 objects",
         "the rule, 64 objects": "rule of the main study, 64 objects", "S3-FIFO": "S3-FIFO", "ARC": "ARC", "SIEVE": "SIEVE", "LRU": "LRU"}


def repaired(name: str) -> tuple[list[suites.Cell], list]:
    old = json.loads(suites.MANIFEST.read_text())[name]
    path = prepare.TRACES / "readings" / "known-sizes" / f"{name}.rqt"
    keys, sizes = traces.read(engine.ROOT / old["file"])
    bad = sizes == UNKNOWN
    if not path.exists():
        traces.write(path, keys[~bad], sizes[~bad])
    e = prepare.describe(path)
    first = np.unique(keys, return_index=True)[1]
    objects = sizes[first].astype(float)
    gb = lambda bs: " / ".join(f"{b / 1e9:.1f}" for b in bs)  # noqa: E731
    row = [name, f"{100 * bad.mean():.2f}%", f"{100 * (objects == UNKNOWN).mean():.2f}%", f"{100 * objects[objects == UNKNOWN].sum() / objects.sum():.0f}%", gb(old["budgets"]), gb(e["budgets"])]
    return [suites.Cell(name, "metacdn", str(path.relative_to(engine.ROOT)), e["sha256"], b, e["warmup"]) for b in e["budgets"]], row


def stream(url: str):
    """An unpacked file from the web, and the process that fetches it."""
    p = subprocess.Popen(["curl", "-sSf", url], stdout=subprocess.PIPE)
    return p, zstandard.ZstdDecompressor().stream_reader(p.stdout)


def compare_with_text(name: str, records: int = 1_000_000) -> dict:
    """Finds the row of the text log for each of the first records of the binary log: same second, same object, same size in 32 bits."""
    url = json.loads((engine.ROOT / "data" / "sources.json").read_text())[name]["url"]
    (p, raw), (q, text) = stream(url), stream(f"https://cache-datasets.s3.amazonaws.com/cache_dataset_txt/2023_metaCDN/{TEXT[name]}.csv.zst")
    kind = np.dtype([("second", "<u4"), ("object", "<u8"), ("size", "<u4"), ("next", "<i8")])
    data = b""
    while len(data) < records * kind.itemsize:
        data += raw.read(records * kind.itemsize - len(data))
    rows, start, known, count = csv.DictReader(io.TextIOWrapper(text)), None, {}, {"records": records, "without a row in the text": 0, "4,294,967,295 bytes": 0, "of these -1 in the text": 0}
    waiting, waiting_for = [], -1  # the rows of one second that no record has claimed
    ahead = next(rows)
    start = int(ahead["timestamp"]) // 1000
    for second, obj, size, _ in np.frombuffer(data, kind).tolist():
        if second != waiting_for:
            waiting, waiting_for = [], second
            while int(ahead["timestamp"]) // 1000 - start <= second:
                if int(ahead["timestamp"]) // 1000 - start == second:
                    waiting.append((ahead["cacheKey"], int(ahead["objectSize"])))
                ahead = next(rows)
        at = next((i for i, (key, s) in enumerate(waiting) if s % 2**32 == size and known.get(obj, key) == key), None)
        count["4,294,967,295 bytes"] += size == UNKNOWN
        if at is None:
            count["without a row in the text"] += 1
            continue
        key, s = waiting.pop(at)
        known[obj] = key
        count["of these -1 in the text"] += size == UNKNOWN and s == -1
    for process, reader in ((p, raw), (q, text)):
        process.kill()
        reader.close()
        process.stdout.close()
        process.wait()
    return count


def main() -> None:
    if "--origin" in sys.argv:
        ORIGIN.write_text(json.dumps({n: compare_with_text(n) for n in TEXT}, indent=1) + "\n")
        print(ORIGIN.read_text())
    engine.build()
    logs = sorted({c.trace for c in suites.split("reserve").cells if c.source == "metacdn"})
    found = [repaired(n) for n in logs]
    s = suites.Suite("known-sizes", [c for cells, _ in found for c in cells])
    new = final.measure(s, "extension")
    for more in (followup.plain(s, followup.published() | followup.simpler()), larger_sample.replay(s)):
        assert (more["requests"], more["bytes"]) == (new["requests"], new["bytes"])
        new["policies"] |= more["policies"]
    new = followup.save("known-sizes", new, OUT)

    read = lambda f: json.loads((engine.ROOT / "results" / f).read_text())  # noqa: E731
    old = read("extension/test/reserve.json")
    for later in ("reserve-gdsp", "reserve-larger-sample"):
        old["policies"] |= read(f"followup/raw/{later}.json")["policies"]
    before, after, cdn = report.Scores([old]), report.Scores(followup.repaired()), ("metacdn",)
    plots.miss_curves(after, BASE, OUT / "figures" / "miss-ratio-curves-corrected.png", {n: report.SOURCE[n] + (", corrected" if n in cdn else "") for n in after.names()})
    rows = [[name, *(report.pct(x.mean(n, cdn, what)) for x in (before, after) for what in ("omr", "bmr")), followup.span(followup.fewer(after, n, BASE, sources=cdn)).split(" ")[0] if n != BASE else ""]
            for n, name in sorted(SHOWN.items(), key=lambda kv: after.mean(kv[0], cdn))]
    points = lambda x, n, what: 100 * (x.mean(n, None, what) - x.mean(BASE, None, what))  # noqa: E731
    worst = lambda x, n: max((100 * (x.mean(n, (q,)) - x.mean(BASE, (q,))), report.SOURCE[q]) for q in x.names())  # noqa: E731
    judged = [[SHOWN[n], *(f"{points(x, n, 'bmr'):+.2f}" for x in (before, after)), *("{1} {0:+.2f}".format(*worst(x, n)) for x in (before, after)),
               *(followup.span(followup.fewer(x, n, BASE, sources=tuple(x.names()))) for x in (before, after))] for n in (PROGRAM, RULE, "the rule, 32 objects", "the rule, 64 objects")]
    text = ["# The Meta CDN logs without the requests whose size is unknown", "",
            "Written by `python scripts/unknown_sizes.py` after all tests. The published binary logs give objects of unknown size (-1 in the original text) a size of",
            "4,294,967,295 bytes. The test took that at its word. Here these requests are left out, and the cache sizes are computed anew.", "",
            "Requests for a part of a file still count as requests for the whole file here, as in the test. So the byte miss ratios mean little even in this report.",
            "`partial-requests.md` shows other readings.", "",
            report.table(["log", "requests of unknown size", "objects of unknown size", "their share of the bytes of all objects", "cache sizes in the test, GB", "cache sizes here, GB"], [r for _, r in found], "lrrrrr"), "",
            *(["The first million records of every binary log, looked up in the original text log (same second, same object, same size in 32 bits):", "",
               report.table(["log", *next(iter(o.values()))], [[n, *(f"{x:,}" for x in c.values())] for n, c in o.items()], "lrrrr"), ""]
              if (o := json.loads(ORIGIN.read_text()) if ORIGIN.exists() else {}) else []),
            "## The policies on the three logs", "", "Miss ratios in percent, means of three logs and three cache sizes.", "",
            report.table(["policy", "objects, as tested", "bytes, as tested", "objects, corrected", "bytes, corrected", "fewer misses than GDSF, corrected, %"], rows, "lrrrrr"), "",
            "## The conditions of the plan that use these logs", "", "Against GDSF. Twitter, CloudPhysics and Tencent photo as in the test.", "",
            report.table(["policy", "byte miss ratio, average of all four sources, points: as tested", "corrected", "worst source, object miss ratio, points: as tested", "corrected",
                          "fewer misses over all four sources, %: as tested", "corrected"], judged, "lrrrrrr"), ""]
    (OUT / "known-sizes.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
