"""Python side of the native engine: build it, run batches of replays, read results."""
from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import tempfile
from pathlib import Path

from . import dsl

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(os.environ.get("RQ2_BUILD", ROOT / "build"))
BINARY = BUILD / "rqsim"
THREADS = int(os.environ.get("RQ2_THREADS", os.cpu_count() or 1))
SAMPLE = 8  # residents examined per eviction


def build() -> Path:
    subprocess.run(["make", "-s", "-C", str(ROOT), "engine", f"BUILD={BUILD}"], check=True)
    return BINARY


@dataclasses.dataclass(frozen=True)
class Policy:
    """What the engine needs to know to run a policy."""

    name: str  # label used in tables
    kind: str  # engine policy name
    args: str = ""

    @property
    def randomised(self) -> bool:
        return self.kind in ("rule", "random", "oracle", "lncr", "pooled")


def rule(text_or_node, name: str | None = None, k: int = SAMPLE) -> Policy:
    node = dsl.parse(text_or_node) if isinstance(text_or_node, str) else text_or_node
    return Policy(name or dsl.show(node), "rule", f"{k}|{dsl.rpn(node)}")


BASELINES = {
    p.name: p
    for p in (
        Policy("Random", "random"),
        Policy("FIFO", "fifo"),
        Policy("LRU", "lru"),
        Policy("LFU", "lfu"),
        Policy("CLOCK", "clock"),
        Policy("SIEVE", "sieve"),
        Policy("S3-FIFO", "s3fifo"),
        Policy("ARC", "arc"),
        Policy("GDSF", "gdsf"),
        rule("age", "Sampled LRU"),
    )
}

# Published eviction scores that the rule language can express. They run on the same
# eight sampled residents as the evolved rules (sources in docs/RELATED_WORK.md).
PUBLISHED_SCORES = {
    p.name: p
    for p in (
        rule("res / (hits + 1)", "Hyperbolic"),
        rule("res * size / (hits + 1)", "Hyperbolic-size"),
        rule("age * size", "Size-adjusted LRU"),
        rule("age * size / (hits + 1)", "LRU-SP"),
        rule("size / (hits + 1)", "Frequency per byte"),
        rule("if(hits > 0, age + gap, 100000000 + age)", "LRU-2, no history"),
    )
}
GDSF_FOOTPRINT = Policy("GDSF-footprint", "gdsf", "footprint")  # size includes metadata


@dataclasses.dataclass(frozen=True)
class Job:
    trace: str  # path of an .rqt file
    policy: Policy
    budget: int  # bytes, metadata included
    warmup: int = 0
    limit: int = 0
    metadata: bool = True
    seed: int = 1
    timeout: float = 0.0


@dataclasses.dataclass(frozen=True)
class Result:
    requests: int
    misses: int
    bytes: int
    missed_bytes: int
    oversized: int
    evictions: int
    peak_used: int
    peak_objects: int
    decisions: str  # hash over (request number, victim) pairs
    resident_cost: int
    ghost_cost: int
    seconds: float
    timed_out: bool

    @property
    def omr(self) -> float:
        return self.misses / self.requests

    @property
    def bmr(self) -> float:
        return self.missed_bytes / self.bytes


def run(jobs: list[Job], threads: int = THREADS) -> list[Result]:
    """Replay all jobs in parallel; results come back in job order."""
    if not jobs:
        return []
    if not BINARY.exists():
        build()
    # Jobs on the same trace sit next to each other so its pages stay cached.
    order = sorted(range(len(jobs)), key=lambda i: (jobs[i].trace, -jobs[i].budget))
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as f:
        for i in order:
            j = jobs[i]
            f.write("\t".join(map(str, (i, j.trace, j.limit, j.warmup, j.budget, int(j.metadata), j.seed,
                                        j.policy.kind, j.policy.args, j.timeout))) + "\n")
    try:
        p = subprocess.run([str(BINARY), "run", f.name, str(threads)], capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    if p.returncode:
        raise RuntimeError(f"engine failed: {p.stderr.strip()[:2000]}")
    out: list[Result | None] = [None] * len(jobs)
    for line in p.stdout.splitlines():
        f = line.split("\t")
        out[int(f[0])] = Result(*map(int, f[1:9]), f[9], int(f[10]), int(f[11]), float(f[12]), f[13] == "1")
    if any(r is None for r in out):
        raise RuntimeError("engine returned too few results")
    return out  # type: ignore[return-value]


def decision_log(trace: str, policy: Policy, budget: int, *, metadata=True, seed=1, limit=0):
    """All evictions as (request number, key). Returns (counters, evictions)."""
    if not BINARY.exists():
        build()
    p = subprocess.run([str(BINARY), "log", trace, str(limit), str(budget), str(int(metadata)), str(seed),
                        policy.kind, policy.args], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip())
    lines = p.stdout.splitlines()
    head = lines[0].split()
    counters = {head[i]: int(head[i + 1]) for i in range(0, len(head), 2)}
    return counters, [tuple(map(int, s.split())) for s in lines[1:]]


def stats(trace: str, limit: int = 0, prefix: int = 0) -> dict:
    if not BINARY.exists():
        build()
    p = subprocess.run([str(BINARY), "stats", trace, str(limit), str(prefix)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout)


def _diagnose(*args) -> dict:
    p = subprocess.run([str(BINARY), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout)


def diagnose(trace: str, node: dsl.Node, budget: int, warmup: int, limit: int = 0, seed: int = 1) -> dict:
    return _diagnose("diagnose", trace, limit, warmup, budget, seed, dsl.rpn(node))


def diagnose_program(trace: str, args: str, budget: int, warmup: int, limit: int = 0) -> dict:
    return _diagnose("diagnose-program", trace, limit, warmup, budget, args)
