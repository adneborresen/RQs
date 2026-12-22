"""A suite is a fixed set of traces, memory budgets and replay settings.

It turns policies into scores. Averages are taken the way the brief asks: over the
memory budgets of a trace, then over the traces of a source, then over sources.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Sequence

from . import engine, traces

ROOT = engine.ROOT
MANIFEST = ROOT / "data" / "manifest.json"
SPLITS = ROOT / "data" / "splits.json"
PILOT_DIR = ROOT / "traces" / "pilot"
MAX_FIRST_READS = 0.95  # above this share of first-time reads no cache can do anything
TIMEOUT = 120.0         # seconds per replay; a rule that exceeds it scores nothing
BATCH = 16  # policies replayed before the results are saved


@dataclasses.dataclass(frozen=True)
class Cell:
    """One replay: a trace with one memory budget."""

    trace: str
    source: str
    path: str
    sha256: str
    budget: int
    warmup: int


@dataclasses.dataclass(frozen=True)
class Score:
    """Exact counts per cell, after warm-up, in the order of `suite.cells`."""

    cells: tuple[Cell, ...]
    requests: tuple[int, ...]
    misses: tuple[int, ...]
    bytes: tuple[int, ...]
    missed_bytes: tuple[int, ...]
    signature: str  # equal signatures mean equal evictions in every cell
    seconds: float
    timed_out: bool

    def _mean(self, num: Sequence[int], den: Sequence[int]) -> float:
        by_source: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        for c, a, b in zip(self.cells, num, den):
            by_source[c.source][c.trace].append(a / b)
        return _avg(_avg(_avg(v) for v in t.values()) for t in by_source.values())

    @property
    def omr(self) -> float:
        """Object miss ratio."""
        return self._mean(self.misses, self.requests)

    @property
    def bmr(self) -> float:
        """Byte miss ratio."""
        return self._mean(self.missed_bytes, self.bytes)

    def by_trace(self, what: str = "omr") -> dict[str, float]:
        num, den = (self.misses, self.requests) if what == "omr" else (self.missed_bytes, self.bytes)
        d = defaultdict(list)
        for c, a, b in zip(self.cells, num, den):
            d[c.trace].append(a / b)
        return {k: _avg(v) for k, v in d.items()}

    def cell_omr(self) -> list[float]:
        return [a / b for a, b in zip(self.misses, self.requests)]

    def cell_bmr(self) -> list[float]:
        return [a / b for a, b in zip(self.missed_bytes, self.bytes)]


def _avg(xs: Iterable[float]) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def _engine_id() -> str:
    h = hashlib.sha256()
    for f in ("common.hpp", "rule.hpp", "policies.hpp", "simulate.hpp"):
        h.update((ROOT / "src" / f).read_bytes())
    return h.hexdigest()[:12]


# Policies with a simulator file of their own, which must not invalidate the main study.
SEPARATE = {"program": "program.hpp", "greedydual": "relatives.hpp", "lncr": "relatives.hpp", "policysmith": "policysmith.hpp", "pooled": "pool.hpp"}


def _kind(policy: engine.Policy) -> str:
    """Name of the simulator in the memory of finished replays."""
    if policy.kind not in SEPARATE:
        return policy.kind
    return f"{policy.kind}@{hashlib.sha256((ROOT / 'src' / SEPARATE[policy.kind]).read_bytes()).hexdigest()[:12]}"


class Suite:
    def __init__(self, name: str, cells: Sequence[Cell], *, limit: int = 0, seed: int = 1, metadata: bool = True):
        self.name, self.cells, self.limit, self.seed, self.metadata = name, tuple(cells), limit, seed, metadata
        key = json.dumps([[c.sha256, c.budget, c.warmup] for c in self.cells] + [limit, metadata, _engine_id()])
        self.id = hashlib.sha256(key.encode()).hexdigest()[:12]
        self._memo_file = engine.BUILD / "memo" / f"{self.id}.jsonl"
        self._memo: dict[str, list] = {}
        if self._memo_file.exists():
            for line in self._memo_file.read_text().splitlines():
                k, v = json.loads(line)
                self._memo[k] = v

    def seeded(self, seed: int) -> "Suite":
        """The same replays with another sampling seed. Shares the memory of finished ones."""
        other = copy.copy(self)
        other.seed = seed
        return other

    def describe(self) -> dict:
        """Everything needed to repeat the replays."""
        return {"name": self.name, "id": self.id, "limit": self.limit, "seed": self.seed, "metadata": self.metadata,
                "cells": [{"trace": c.trace, "source": c.source, "sha256": c.sha256[:16], "budget": c.budget,
                           "warmup": c.warmup} for c in self.cells]}

    def measure(self, policies: Sequence[engine.Policy], seed: int | None = None) -> list[Score]:
        """Like `evaluate`, but refuses to return a replay that was cut off. For everything outside a search."""
        scores = self.evaluate(policies, seed)
        if late := [p.name for p, s in zip(policies, scores) if s.timed_out]:
            raise RuntimeError(f"{self.name}: replays exceeded {TIMEOUT:g} seconds: {late}")
        return scores

    def evaluate(self, policies: Sequence[engine.Policy], seed: int | None = None) -> list[Score]:
        """Replays are deterministic, so finished ones are remembered on disk, batch by batch."""
        seed = self.seed if seed is None else seed
        keys = [f"{_kind(p)}|{p.args}|{seed if p.randomised else 0}" for p in policies]
        todo = list({k: p for k, p in zip(keys, policies) if k not in self._memo}.items())
        for i in range(0, len(todo), BATCH):
            self._replay(dict(todo[i:i + BATCH]), seed)
        out = []
        for k in keys:
            q, m, b, mb, sig, sec, late = self._memo[k]
            out.append(Score(self.cells, tuple(q), tuple(m), tuple(b), tuple(mb), sig, sec, late))
        return out

    def _replay(self, todo: dict[str, engine.Policy], seed: int) -> None:
        jobs = [engine.Job(str(ROOT / c.path), p, c.budget, c.warmup, self.limit, self.metadata, seed, TIMEOUT)
                for p in todo.values() for c in self.cells]
        results = engine.run(jobs)
        n = len(self.cells)
        lines = []
        for i, k in enumerate(todo):
            r = results[i * n:(i + 1) * n]
            sig = hashlib.sha256("|".join(x.decisions for x in r).encode()).hexdigest()[:16]
            self._memo[k] = [[x.requests for x in r], [x.misses for x in r], [x.bytes for x in r],
                             [x.missed_bytes for x in r], sig, round(sum(x.seconds for x in r), 3),
                             any(x.timed_out for x in r)]
            if not self._memo[k][-1]:  # a timeout depends on the machine's load; never remember it
                lines.append(json.dumps([k, self._memo[k]]) + "\n")
        if lines:
            self._memo_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._memo_file, "a") as f:
                f.write("".join(lines))


# ------------------------------------------------------------------ the suites of this project
def excluded(entry: dict) -> str | None:
    """Reason to leave a trace out, from request counts alone. No policy result is consulted."""
    if "excluded" in entry:
        return entry["excluded"]
    s = entry["stats"]
    share = s["first_requests_after_prefix"] / (s["requests"] - s["prefix_requests"])
    if share >= MAX_FIRST_READS:
        return f"{share:.1%} of the measured reads are first-time reads"
    return None


def real(name: str, trace_names: Iterable[str], **kw) -> Suite:
    manifest = json.loads(MANIFEST.read_text())
    cells = []
    for t in trace_names:
        e = manifest[t]
        if excluded(e):
            continue
        cells += [Cell(t, t.rsplit("-", 1)[0], e["file"], e["sha256"], b, e["warmup"]) for b in e["budgets"]]
    return Suite(name, cells, **kw)


def trace_name(source: str, which: int | str) -> str:
    return f"{source}-{which:02d}" if isinstance(which, int) else f"{source}-{which.rpartition('Block_')[2]}"  # volumes are listed as folder/provider and number


def split(name: str, sources: Iterable[str] | None = None, **kw) -> Suite:
    """All traces that data/splits.json assigns to one split, of every source or of some."""
    table = {k: v for k, v in json.loads(SPLITS.read_text()).items() if isinstance(v, dict)}
    names = [trace_name(s, w) for s, splits in table.items() if not sources or s in sources for w in splits.get(name, [])]
    return real(f"{'+'.join(sources) if sources else 'all'}/{name}", names, **kw)


def twitter(name: str, **kw) -> Suite:
    return split(name, ["twitter"], **kw)


def pilot(split: str, **kw) -> Suite:
    """Synthetic traces of the pilot: 20,000 requests, 64 KiB, every request counts."""
    names = [(pattern, f"{pattern}-{seed}") for pattern in traces.SYNTHETIC for seed in traces.SYNTHETIC_SEEDS[split]]
    if not all((PILOT_DIR / f"{n}.rqt").exists() for _, n in names):
        traces.make_synthetic(PILOT_DIR)
    cells = []
    for pattern, n in names:
        f = PILOT_DIR / f"{n}.rqt"
        cells.append(Cell(n, pattern, str(f.relative_to(ROOT)), traces.sha256(f), traces.PILOT_BUDGET, 0))
    return Suite(f"pilot/{split}", cells, **kw)
