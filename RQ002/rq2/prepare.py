"""Download and convert public traces. Nothing here runs a cache policy.

    python -m rq2.prepare twitter development          # one split
    python -m rq2.prepare twitter validation --jobs 4

Each trace becomes traces/<source>/<name>.rqt plus a manifest entry with the source
object, its ETag, what was kept and the checksum of the result.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from . import engine, traces

ROOT = engine.ROOT
TRACES = ROOT / "traces"
MANIFEST = ROOT / "data" / "manifest.json"
BUCKET = "https://cache-datasets.s3.amazonaws.com/"

READS = 5_000_000       # requests kept per trace
MAX_LINES = 60_000_000  # give up looking for reads after this many log lines
MIN_READS = 500_000     # traces with fewer reads than this are excluded
WARMUP = 0.10           # share of requests used to warm up and to size the cache
FRACTIONS = (0.01, 0.05, 0.10)

_lock = threading.Lock()


def head(key: str) -> dict:
    req = urllib.request.Request(BUCKET + key, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return {"url": BUCKET + key, "etag": r.headers["ETag"].strip('"'), "bytes": int(r.headers["Content-Length"]),
                "last_modified": r.headers["Last-Modified"]}


def record(name: str, entry: dict) -> None:
    with _lock:
        m = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
        m[name] = entry
        MANIFEST.write_text(json.dumps(dict(sorted(m.items())), indent=1) + "\n")


def describe(path: Path) -> dict:
    """Facts about the finished trace, the memory budgets among them."""
    with open(path, "rb") as f:
        n = int.from_bytes(f.read(16)[8:16], "little")
    prefix = int(n * WARMUP)
    s = engine.stats(str(path), 0, prefix)
    return {"file": str(path.relative_to(ROOT)), "sha256": traces.sha256(path), "warmup": prefix,
            "budgets": [int(s["prefix_bytes"] * f) for f in FRACTIONS], "stats": s}


def kv_log(name: str, key: str, out: Path, fmt: str) -> dict:
    """Stream a raw key-value log through prep_kv, keeping the first READS reads."""
    out.parent.mkdir(parents=True, exist_ok=True)
    src = head(key)
    t0 = time.time()
    curl = subprocess.Popen(["curl", "-sS", "--retry", "5", src["url"]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    conv = subprocess.run([str(engine.BUILD / "prep_kv"), "--format", fmt, "--reads", str(READS), "--max-lines",
                           str(MAX_LINES), "--out", str(out)], stdin=curl.stdout, capture_output=True, text=True)
    curl.stdout.close()
    curl.wait()
    if conv.returncode:
        raise RuntimeError(f"{name}: {conv.stderr.strip()}")
    kept = json.loads(conv.stdout)
    entry = {"source": src, "conversion": {"kept": "reads (get, gets) only, sizes repaired, see docs/DATA.md", **kept},
             "seconds": round(time.time() - t0, 1)}
    if kept["reads"] < MIN_READS:
        entry["excluded"] = f"only {kept['reads']} reads in {kept['lines']} lines"
        out.unlink()
    else:
        entry.update(describe(out))
    return entry


def twitter(cluster: int) -> str:
    name = f"twitter-{cluster:02d}"
    out = TRACES / "twitter" / f"{name}.rqt"
    entry = kv_log(name, f"cache_trace_twitter_memcache/sample10/cluster{cluster}.sort.sample10.zst", out, "twitter")
    record(name, entry)
    return f"{name}: {entry.get('excluded') or entry['stats']['requests']} ({entry['seconds']}s)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", choices=["twitter"])
    ap.add_argument("split")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    subprocess.run(["make", "-s", "-C", str(ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    names = json.loads((ROOT / "data" / "splits.json").read_text())[a.source][a.split]
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for f in cf.as_completed([ex.submit(twitter, c) for c in names]):
            print(f.result(), flush=True)


if __name__ == "__main__":
    main()
