"""Compare the engine's baselines with two builds of libCacheSim.

    python scripts/check_libcachesim.py --snapshot <cachesim> --upstream <cachesim> [--out results/libcachesim.json]

`--snapshot` is the cacheMon repository named in the brief, `--upstream` the maintained
one. libCacheSim prints miss ratios with four decimals, so agreement means a
difference of at most 0.00005. Metadata is switched off on both sides because the two
simulators charge for it differently.
"""
import argparse
import concurrent.futures as cf
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rq2 import engine, traces  # noqa: E402

B = engine.BASELINES
P = engine.Policy
# (libCacheSim build, algorithm name there, policy here)
PAIRS = [
    ("snapshot", "fifo", B["FIFO"]), ("upstream", "fifo", B["FIFO"]),
    ("snapshot", "lru", B["LRU"]), ("upstream", "lru", B["LRU"]),
    ("snapshot", "clock", B["CLOCK"]), ("upstream", "clock", B["CLOCK"]),
    ("snapshot", "sieve", B["SIEVE"]), ("upstream", "sieve", B["SIEVE"]),
    ("snapshot", "lfu", B["LFU"]), ("upstream", "lfu", B["LFU"]),
    ("snapshot", "arc", P("ARC as in libCacheSim", "arc", "libcachesim")),
    ("upstream", "arc", P("ARC as in libCacheSim", "arc", "libcachesim")),
    ("snapshot", "arc", B["ARC"]),
    ("snapshot", "s3fifo", P("S3-FIFO as published", "s3fifo", "0.1,0.9,2,1")),
    ("upstream", "s3fifo", B["S3-FIFO"]),
    ("snapshot", "gdsf", B["GDSF"]),
    ("upstream", "gdsf", P("GDSF, insert before evict", "gdsf", "insert_first")),
]


def convert(rqt: str, out: Path, limit: int, unit: bool) -> Path:
    ids, sizes = traces.read(rqt, limit)
    a = np.zeros(len(ids), dtype=np.dtype([("ts", "<u4"), ("id", "<u8"), ("size", "<u4"), ("next", "<i8")]))
    a["ts"] = np.arange(len(ids)) // 1000
    a["id"] = ids.astype("u8") + 1
    a["size"] = 1 if unit else sizes
    a["next"] = -2  # never used by the online algorithms compared here
    a.tofile(out)
    if unit:
        traces.write(out.with_suffix(".rqt"), ids, np.ones(len(ids), dtype="u4"))
    return out


def cachesim(binary: str, trace: Path, algorithm: str, capacity: int) -> tuple[float, str]:
    with tempfile.TemporaryDirectory() as work:  # cachesim writes result files into its cwd
        p = subprocess.run([binary, str(trace), "oracleGeneral", algorithm, str(capacity), "--ignore-obj-size", "0",
                            "--num-thread", "1"], capture_output=True, text=True, cwd=work)
    text = p.stdout + p.stderr
    found = re.findall(r"(?<!byte )miss ratio ([0-9.]+)", text)
    if p.returncode or not found:
        raise RuntimeError(f"{binary} {algorithm}: {text[-400:]}")
    return float(found[0]), text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--traces", nargs="*", default=["twitter-19", "twitter-29", "twitter-34", "twitter-51"])
    ap.add_argument("--limit", type=int, default=1_000_000)
    ap.add_argument("--out", default=str(ROOT / "results" / "libcachesim.json"))
    a = ap.parse_args()
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text())
    builds = {"snapshot": str(Path(a.snapshot).resolve()), "upstream": str(Path(a.upstream).resolve())}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tasks = []
        for name in a.traces:
            entry = manifest[name]
            for unit in (True, False):
                f = convert(entry["file"], Path(tmp) / f"{name}-{'unit' if unit else 'bytes'}.bin", a.limit, unit)
                rqt = str(f.with_suffix(".rqt")) if unit else entry["file"]
                capacities = [1000, 5000] if unit else [entry["budgets"][1], entry["budgets"][2]]
                tasks += [(name, unit, f, rqt, c, *pair) for c in capacities for pair in PAIRS]

        def one(task):
            name, unit, f, rqt, c, build, algorithm, policy = task
            theirs, _ = cachesim(builds[build], f, algorithm, c)
            ours = engine.run([engine.Job(rqt, policy, c, 0, a.limit, False)], 1)[0].omr
            return dict(trace=name, sizes="unit" if unit else "bytes", capacity=c, build=build, algorithm=algorithm,
                        policy=policy.name, libcachesim=theirs, engine=round(ours, 6), agree=abs(ours - theirs) <= 5.1e-5)

        with cf.ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(one, tasks))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rows, indent=1))
    print(f"{'build':9} {'algorithm':9} {'our policy':28} {'unit sizes':>16} {'byte sizes':>16}   largest gap (bytes)")
    for build, algorithm, policy in PAIRS:
        r = [x for x in rows if (x["build"], x["algorithm"], x["policy"]) == (build, algorithm, policy.name)]
        cell = []
        for s in ("unit", "bytes"):
            q = [x for x in r if x["sizes"] == s]
            cell.append(f"{sum(x['agree'] for x in q)}/{len(q)} agree")
        gap = max((x for x in r if x["sizes"] == "bytes"), key=lambda x: abs(x["engine"] - x["libcachesim"]))
        print(f"{build:9} {algorithm:9} {policy.name:28} {cell[0]:>16} {cell[1]:>16}   {gap['engine'] - gap['libcachesim']:+.4f}"
              f" on {gap['trace']}")


if __name__ == "__main__":
    main()
