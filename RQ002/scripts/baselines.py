"""Baselines, published scores and clairvoyant bounds on one split.

    python scripts/baselines.py development [--limit N] [--out results/...json]
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rq2 import engine, suite  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("split")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--no-metadata", action="store_true")
ap.add_argument("--out")
a = ap.parse_args()
s = suite.twitter(a.split, limit=a.limit, metadata=not a.no_metadata)
policies = [*engine.BASELINES.values(), engine.GDSF_FOOTPRINT, *engine.PUBLISHED_SCORES.values(),
            engine.Policy("(oracle) farthest reuse, 8 samples", "oracle", "8|dist"),
            engine.Policy("(oracle) reuse distance x size, 8 samples", "oracle", "8|size")]
t = time.time()
scores = s.evaluate(policies)
names = list(dict.fromkeys(c.trace for c in s.cells))
print(f"{len(names)} traces, {len(s.cells)} replays per policy, {time.time() - t:.0f}s")
print(f"{'':42} {'OMR':>7} {'BMR':>7}   " + " ".join(n[-2:].rjust(5) for n in names))
for x, p in sorted(zip(scores, policies), key=lambda z: z[0].omr):
    print(f"{p.name:42} {x.omr:7.4f} {x.bmr:7.4f}   " + " ".join(f"{v:.3f}" for v in x.by_trace().values()))
if a.out:
    rows = {p.name: {"kind": p.kind, "args": p.args, "omr": x.omr, "bmr": x.bmr, "misses": x.misses,
                     "missed_bytes": x.missed_bytes} for x, p in zip(scores, policies)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"suite": s.describe(), "requests": scores[0].requests, "bytes": scores[0].bytes,
                                       "policies": rows}) + "\n")
