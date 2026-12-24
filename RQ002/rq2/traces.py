"""Trace files and the synthetic workloads of the pilot."""
from __future__ import annotations

import hashlib
import random
from pathlib import Path

import numpy as np

MAGIC = b"RQT1"


def write(path: str | Path, keys, sizes) -> Path:
    """Write a trace. Keys may be any hashable or integer labels; sizes are bytes per request."""
    keys = np.asarray(keys)
    sizes = np.asarray(sizes, dtype=np.uint32)
    if len(keys) != len(sizes):
        raise ValueError("one size per request is required")
    _, first, inverse = np.unique(keys, return_index=True, return_inverse=True)
    rank = np.empty(len(first), dtype=np.uint32)
    rank[np.argsort(first, kind="stable")] = np.arange(len(first), dtype=np.uint32)
    ids = rank[inverse]  # dense ids in order of first appearance
    head = MAGIC + np.uint32(len(first)).tobytes() + np.uint64(len(ids)).tobytes() + bytes(16)
    body = np.empty((len(ids), 2), dtype="<u4")
    body[:, 0] = ids
    body[:, 1] = sizes
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(head + body.tobytes())
    return path


def read(path: str | Path, limit: int = 0) -> tuple[np.ndarray, np.ndarray]:
    raw = Path(path).read_bytes()
    if raw[:4] != MAGIC:
        raise ValueError(f"{path}: not a trace")
    a = np.frombuffer(raw, dtype="<u4", offset=32).reshape(-1, 2)
    if limit:
        a = a[:limit]
    return a[:, 0], a[:, 1]


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ synthetic pilot
KIB = 1024
PILOT_REQUESTS = 20_000
PILOT_BUDGET = 64 * KIB


def _zipf_weights(n: int, alpha: float) -> list[float]:
    return [1.0 / (r + 1) ** alpha for r in range(n)]


def hot(rng: random.Random, n: int):
    """A stable 32-object hot set takes 80% of requests; the rest hit a cold tail of 20,000."""
    return [("h", rng.randrange(32)) if rng.random() < 0.8 else ("c", rng.randrange(20_000)) for _ in range(n)]


def scan(rng: random.Random, n: int):
    """The same hot set, interrupted once by a scan over 2,000 new objects."""
    start = rng.randrange(int(0.4 * n), int(0.6 * n))
    out, scanned = [], 0
    while len(out) < n:
        if len(out) >= start and scanned < 2_000:
            out.append(("s", scanned))
            scanned += 1
        else:
            out.append(("h", rng.randrange(32)) if rng.random() < 0.8 else ("c", rng.randrange(20_000)))
    return out


def bursts(rng: random.Random, n: int):
    """Short-lived groups: 24 new objects are requested heavily for about 400 requests, then
    never again. A small steady set of 16 objects runs underneath."""
    out, group = [], 0
    while len(out) < n:
        for _ in range(rng.randrange(300, 500)):
            r = rng.random()
            if r < 0.65:
                out.append(("b", group, rng.randrange(24)))
            elif r < 0.90:
                out.append(("h", rng.randrange(16)))
            else:
                out.append(("c", rng.randrange(20_000)))
        group += 1
    return out[:n]


def reversal(rng: random.Random, n: int):
    """Zipf(1.0) popularity over 400 objects; halfway through, the ranking is reversed."""
    w = _zipf_weights(400, 1.0)
    ranks = rng.choices(range(400), weights=w, k=n)
    return [("z", r if i < n // 2 else 399 - r) for i, r in enumerate(ranks)]


def loop(rng: random.Random, n: int):
    """A cyclic scan over 65 objects, one more than 64 KiB could hold without metadata."""
    order = list(range(65))
    rng.shuffle(order)
    off = rng.randrange(65)
    return [("l", order[(i + off) % 65]) for i in range(n)]


def mixed(rng: random.Random, n: int):
    """128-byte and 8 KiB objects, half of the requests each. Zipf(0.8) over 600 small and 60 large."""
    small, large = _zipf_weights(600, 0.8), _zipf_weights(60, 0.8)
    s = rng.choices(range(600), weights=small, k=n)
    b = rng.choices(range(60), weights=large, k=n)
    return [("S", s[i]) if rng.random() < 0.5 else ("L", b[i]) for i in range(n)]


SYNTHETIC = {"hot": hot, "scan": scan, "bursts": bursts, "reversal": reversal, "loop": loop, "mixed": mixed}
# Seeds never overlap between splits.
SYNTHETIC_SEEDS = {"development": (101, 102, 103), "validation": (201, 202, 203),
                   "test": tuple(range(301, 311))}


def object_size(key: tuple) -> int:
    return {"S": 128, "L": 8 * KIB}.get(key[0], KIB)


def make_synthetic(directory: str | Path) -> dict[str, list[Path]]:
    """Write every synthetic trace. Returns split -> paths."""
    out: dict[str, list[Path]] = {}
    for split, seeds in SYNTHETIC_SEEDS.items():
        out[split] = []
        for name, fn in SYNTHETIC.items():
            for seed in seeds:
                reqs = fn(random.Random(f"{name}-{seed}"), PILOT_REQUESTS)
                label = {k: i for i, k in enumerate(dict.fromkeys(reqs))}
                p = Path(directory) / f"{name}-{seed}.rqt"
                write(p, [label[k] for k in reqs], [object_size(k) for k in reqs])
                out[split].append(p)
    return out
