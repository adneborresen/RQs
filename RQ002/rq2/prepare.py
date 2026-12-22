"""Download and convert public traces. Nothing here runs a cache policy.

    python -m rq2.prepare pin                          # record size and ETag of every source file, download nothing
    python -m rq2.prepare development                  # every source with that split
    python -m rq2.prepare transfer --source wikimedia metakv
    python -m rq2.prepare sensitivity                  # two other versions of the Twitter test clusters
    python -m rq2.prepare third                        # disk logs for the third test

Each trace becomes traces/<source>/<name>.rqt plus a manifest entry with the source
object, its ETag, what was kept and the checksum of the result. Test, transfer and reserve
traffic can only be downloaded once the finalists are committed.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from . import engine, final, traces
from .suite import excluded, trace_name

ROOT = engine.ROOT
TRACES = ROOT / "traces"
MANIFEST = ROOT / "data" / "manifest.json"
PINS = ROOT / "data" / "sources.json"
BUCKET = "https://cache-datasets.s3.amazonaws.com/"

READS = 5_000_000       # requests kept per trace
MAX_LINES = 60_000_000  # give up looking for reads after this many log lines
MIN_READS = 500_000     # traces with fewer reads than this are excluded
WARMUP = 0.10           # share of requests used to warm up and to size the cache
FRACTIONS = (0.01, 0.05, 0.10)
AFTER = {"test": "development", "transfer": "development", "sensitivity": "development", "reserve": "extension", "third": "extension"}  # split -> study to freeze first

_lock = threading.Lock()


def head(key: str) -> dict:
    req = urllib.request.Request(BUCKET + key, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return {"url": BUCKET + key, "etag": r.headers["ETag"].strip('"'), "bytes": int(r.headers["Content-Length"]),
                "last_modified": r.headers["Last-Modified"]}


def record(name: str, entry: dict) -> None:
    """Add a new trace to the manifest. A trace that is already there has to come out the same."""
    with _lock:
        m = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
        if name not in m:
            m[name] = entry
            MANIFEST.write_text(json.dumps(dict(sorted(m.items())), indent=1) + "\n")
        elif changed := [k for k in ("sha256", "warmup", "budgets", "excluded", "stats") if m[name].get(k) != entry.get(k)]:
            raise RuntimeError(f"{name}: DIFFERENT from data/manifest.json in {', '.join(changed)}")


def describe(path: Path) -> dict:
    """Facts about a finished trace, the memory budgets among them."""
    with open(path, "rb") as f:
        n = int.from_bytes(f.read(16)[8:16], "little")
    prefix = int(n * WARMUP)
    s = engine.stats(str(path), 0, prefix)
    return {"sha256": traces.sha256(path), "warmup": prefix, "budgets": [int(s["prefix_bytes"] * f) for f in FRACTIONS], "stats": s}


# source -> (log format, object key in the bucket); {} is the entry of data/splits.json
SOURCES = {
    "twitter": ("twitter", "cache_trace_twitter_memcache/sample10/cluster{}.sort.sample10.zst"),
    "metakv": ("metakv", "cache_dataset_txt/2022_metaKV/kvcache_{}/kvcache_traces_1.csv.zst"),
    "wikimedia": ("oracle", "cache_dataset_oracleGeneral/2019_wiki/wiki_{}.oracleGeneral.zst"),
    "cloudphysics": ("oracle", "cache_dataset_oracleGeneral/2015_cloudphysics/w{:02d}.oracleGeneral.bin.zst"),
    "metacdn": ("oracle", "cache_dataset_oracleGeneral/2022_metaCDN/meta_{}.oracleGeneral.zst"),
    "tencentphoto": ("oracle", "cache_dataset_oracleGeneral/2018_tencentPhoto/tencent_photo{}.oracleGeneral.zst"),
    # For the third test only, see docs/THIRD_TEST.md. The names of the volumes contain their folder.
    "alibaba": ("oracle", "cache_dataset_oracleGeneral/2020_alibabaBlock/{}.oracleGeneral.zst"),
    "tencentblock": ("oracle", "cache_dataset_oracleGeneral/2020_tencentBlock/{}.oracleGeneral.zst"),
    "msr": ("oracle", "cache_dataset_oracleGeneral/2007_msr/msr_{}.oracleGeneral.zst"),
    "metastorage": ("oracle", "cache_dataset_oracleGeneral/2022_metaStorage/block_traces_{}.oracleGeneral.bin.zst"),
    # For rq2/sensitivity.py only: the published binary files, and all operations of the raw logs.
    "twitterbin": ("oracle", "cache_dataset_oracleGeneral/2020_twitter/cluster{}.oracleGeneral.sample10.zst"),
    "twitterall": ("twitter", "cache_trace_twitter_memcache/sample10/cluster{}.sort.sample10.zst"),
}
BINARY = "every record; next_access_vtime skipped; size of the first request to a key"
KEPT = {"twitter": "reads (get, gets) only, sizes repaired, see docs/DATA.md",
        "metakv": "reads (GET, GET_LEASE) only, repeated op_count times, sizes repaired, see docs/DATA.md",
        "twitterall": "every operation counts as a request; sizes repaired, see docs/DATA.md"}


def load_splits() -> dict:
    splits = json.loads((ROOT / "data" / "splits.json").read_text())
    return splits | {s: {"sensitivity": splits["twitter"]["test"]} for s in ("twitterbin", "twitterall")}


def pin(splits: dict) -> None:
    """Fix the identity of every file named in the splits without opening any of them. Entries that exist stay."""
    known = json.loads(PINS.read_text()) if PINS.exists() else {}
    todo = {trace_name(s, w): SOURCES[s][1].format(w) for s in SOURCES for ids in splits.get(s, {}).values() for w in ids}
    with cf.ThreadPoolExecutor(8) as ex:
        found = dict(zip(todo, ex.map(head, todo.values())))
    if changed := [n for n in known if found.get(n, known[n]) != known[n]]:
        raise SystemExit(f"published files that are no longer the recorded ones: {changed}")
    PINS.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in sorted((found | known).items())) + "\n}\n")
    print(f"{len(known)} files unchanged, {len(set(found) - set(known))} added, {sum(v['bytes'] for v in found.values()) / 1e9:.0f} GB")


def prepare(source: str, which) -> str:
    """Stream one log through build/prep, keeping the first READS reads."""
    fmt, pattern = SOURCES[source]
    name = trace_name(source, which)
    out = TRACES / source / f"{name}.rqt"
    out.parent.mkdir(parents=True, exist_ok=True)
    src = head(pattern.format(which))
    pinned = json.loads(PINS.read_text())[name]
    if src != pinned:
        raise RuntimeError(f"{name}: the published file changed: {src} instead of {pinned}")
    t0 = time.time()
    with tempfile.TemporaryDirectory(dir=out.parent) as d:  # the trace moves to its place once it has passed every check
        new = Path(d) / out.name
        everything = source == "twitterall"
        kept = convert(fmt, src["url"], new, everything)
        entry = {"source": src, "conversion": {"kept": KEPT.get(source, BINARY), **kept},
                 "downloaded": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "seconds": round(time.time() - t0, 1)}
        if kept["lines" if everything else "reads"] < MIN_READS:
            entry["excluded"] = f"only {kept['reads']} reads in {kept['lines']} lines"
        else:
            entry |= {"file": str(out.relative_to(ROOT)), **describe(new)}
            if reason := excluded(entry):  # nothing but first-time reads
                entry["excluded"] = reason
        record(name, entry)
        if "file" in entry:
            new.replace(out)
    return f"{name}: {entry.get('excluded') or entry['stats']['requests']} ({entry['seconds']}s)"


def convert(fmt: str, url: str, new: Path, everything: bool) -> dict:
    """Download and convert at the same time. With `everything`, keep the first READS operations of any kind."""
    name = new.stem
    curl = subprocess.Popen(["curl", "-sS", "--fail", "--retry", "5", url], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    files = ["--out", f"{new}.reads", "--all-ops", str(new)] if everything else ["--out", str(new)]
    max_lines = READS if everything else MAX_LINES
    conv = subprocess.run([str(engine.BUILD / "prep"), "--format", fmt, "--reads", str(READS),
                           "--max-lines", str(max_lines), *files], stdin=curl.stdout, capture_output=True, text=True)
    curl.stdout.close()
    trouble = curl.stderr.read().strip()
    curl.stderr.close()
    curl.wait()
    if conv.returncode:
        raise RuntimeError(f"{name}: {conv.stderr.strip()} {trouble}")
    kept = json.loads(conv.stdout)
    # curl fails with a write error once prep has seen enough. Any other failure means that the file broke off.
    if curl.returncode and kept["reads"] < READS and kept["lines"] < max_lines:
        raise RuntimeError(f"{name}: the download broke off after {kept['lines']} lines: {trouble}")
    return kept


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("split")
    ap.add_argument("--source", nargs="*", choices=sorted(SOURCES), default=sorted(SOURCES))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    subprocess.run(["make", "-s", "-C", str(ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    splits = load_splits()
    if a.split == "pin":
        return pin(splits)
    if a.split in AFTER:
        final.frozen_commits(AFTER[a.split])
    todo = [(s, w) for s in a.source for w in splits.get(s, {}).get(a.split, [])]
    if not todo:
        raise SystemExit(f"no trace has the split {a.split!r}")
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for f in cf.as_completed([ex.submit(prepare, *t) for t in todo]):
            print(f.result(), flush=True)


if __name__ == "__main__":
    main()
