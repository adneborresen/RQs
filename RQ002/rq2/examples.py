"""One short sequence where the finalist saves a miss, and one where it costs a miss. If the finalist
remembers evicted objects, a third one shows what that is good for.

    python -m rq2.examples development|extension

Draws random request sequences, shortest first, over a handful of objects and a cache that
holds only a few of them, until candidate and comparator differ by one miss because one step
earlier they threw out different objects, neither of them by a tie. Then it shows the cache at that
decisive eviction.
With at most eight residents a sampled rule sees all of them, so nothing here is random.
Contents and scores are recomputed in Python and checked against the engine's own log.
Writes results/<study>/examples.md.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import tempfile
from pathlib import Path

from . import dsl, engine, programs, report, select, traces

ROOT = engine.ROOT
SIZES = (60, 200, 500, 1000)
PER_LENGTH = 6000
HEADER = 64


class Rule:
    """The state of a scoring rule: per object its size, hits, last use, insertion and last gap."""

    order = "The highest score leaves."

    def __init__(self, policy: engine.Policy):
        self.node = dsl.from_rpn(policy.args.split("|")[1])
        self.now, self.items = 0, {}

    def values(self, key) -> dict:
        o = self.items[key]
        age = self.now - o["last"]
        return {"size": o["size"], "hits": o["hits"], "age": age, "res": self.now - o["in"], "gap": o["gap"] or age}

    def table(self) -> tuple[list[str], dict]:
        used = [n for n in ("size", "hits", "age", "res", "gap") if n in dsl.features(self.node) | {"size"}]
        rows = {}
        for k in self.items:
            v = self.values(k)
            rows[k] = [*(v[n] for n in used), dsl.evaluate(self.node, v)]
        return [*used, "score"], rows

    def renew(self) -> list[str]:
        return []  # rules never spare a victim

    def expected(self) -> set:
        rows = self.table()[1]
        top = max(r[-1] for r in rows.values())
        return {k for k, r in rows.items() if r[-1] == top}

    tied = expected  # every object with the highest score

    def request(self, key, size, evicted: list) -> bool:
        """`evicted`: what the engine threw out for this request, after `self.now` has moved on."""
        hit = key in self.items
        if hit:
            o = self.items[key]
            o["gap"], o["last"], o["hits"] = self.now - o["last"], self.now, o["hits"] + 1
        for k in evicted:
            del self.items[k]
        if not hit:
            self.items[key] = {"size": size, "hits": 0, "last": self.now, "in": self.now, "gap": 0}
        return hit


class Program:
    """The state of a priority program (docs/EXTENSION.md), GDSF included."""

    order = "The lowest priority leaves."

    def __init__(self, program: programs.Program):
        self.p = program
        self.remembers = program.ghosts > 0 and bool(program.features & {"past", "away"})
        self.now, self.clock, self.items, self.ghosts, self.count = 0, 0.0, {}, {}, itertools.count()

    def _value(self, part: int, o: dict, gap, hit=0, past=0, away=0, prev=0.0) -> float:
        return dsl.evaluate(self.p.parts[part], {
            "now": self.now, "clock": self.clock, "prev": prev, "hits": o["hits"], "size": o["size"], "gap": gap,
            "res": self.now - o["in"], "hit": hit, "past": past, "away": away})

    def _rank(self, o: dict, gap, hit=0, past=0, away=0) -> None:
        p = self._value(0, o, gap, hit, past, away, o["priority"])
        p = -math.inf if math.isnan(p) else p
        if not hit or p != o["priority"]:  # among equals, the one that changed longest ago leaves first
            o["priority"], o["since"] = p, next(self.count)

    def table(self) -> tuple[list[str], dict]:
        return ["size", "counter", "priority"], {k: [o["size"], o["hits"], o["priority"]] for k, o in self.items.items()}

    def _next(self):
        return min(self.items, key=lambda k: (self.items[k]["priority"], self.items[k]["since"]))

    def renew(self) -> list[str]:
        """Spare the next victim as long as the program asks for it."""
        out = []
        while True:
            k = self._next()
            o = self.items[k]
            gap = self.now - o["last"]
            back = self._value(1, o, gap, prev=o["priority"]) if o["hits"] else -1
            if not back >= 0:
                return out
            before = o["hits"]
            o["hits"] = int(min(back, before - 1))
            self._rank(o, gap)
            out.append(f"{k} is spared: its counter falls from {before} to {o['hits']}, its priority becomes {number(o['priority'])}.")

    def expected(self) -> set:
        return {self._next()}

    def tied(self) -> set:
        low = min(o["priority"] for o in self.items.values())
        return {k for k, o in self.items.items() if o["priority"] == low}

    def request(self, key, size, evicted: list) -> bool:
        if key in self.items:
            o = self.items[key]
            o["hits"] += 1
            self._rank(o, self.now - o["last"], 1)
            o["last"] = self.now
            return True
        past, left = self.ghosts.pop(key, (0, None))
        away = 0 if left is None else self.now - left
        for k in evicted:
            self.renew()
            assert k == self._next(), f"request {self.now}: engine evicts {k}, expected {self._next()}"
            o = self.items.pop(k)
            self.clock = o["priority"]
            if self.remembers:
                self.ghosts[k] = (min(o["hits"], 255), self.now)
        gap = away or self.now
        o = self.items[key] = {"size": size, "hits": 0, "last": self.now, "in": self.now, "priority": self.clock}
        o["hits"] = int(min(max(self._value(2, o, gap, 0, past, away, self.clock), 0), 255))
        self._rank(o, gap, 0, past, away)
        return False


def viewer(p: engine.Policy):
    if p.kind == "rule":
        return Rule(p)
    if p.kind == "gdsf":
        return Program(programs.parse(f"priority: clock + (hits + 1) * 1000000 / {'(size + 40)' if p.args == 'footprint' else 'size'}"))
    return Program(programs.from_args(p.args))


def replay(p: engine.Policy, keys: list, sizes: list, budget: int, path: Path) -> list[dict]:
    """State before every eviction and hit or miss of every request, checked against the engine."""
    counters, log = engine.decision_log(str(path), p, budget)
    first = list(dict.fromkeys(keys))
    by_request: dict[int, list] = {}
    for t, k in log:
        by_request.setdefault(t, []).append(first[k])
    v, out = viewer(p), []
    for i, (k, s) in enumerate(zip(keys, sizes)):
        v.now = i + 1
        gone = by_request.get(i + 1, [])
        spared, before, tied = v.renew() if gone else [], v.table() if gone else None, False
        if gone:
            assert gone[0] in v.expected(), f"request {i + 1}: engine evicts {gone[0]}, expected {v.expected()}"
            tied = len(v.tied()) > 1
        clock, ghosts = getattr(v, "clock", None), dict(getattr(v, "ghosts", {}))
        out.append({"key": k, "size": s, "evicted": gone, "before": before, "spared": spared, "tied": tied, "clock": clock, "ghosts": ghosts, "hit": v.request(k, s, gone)})
    assert sum(not x["hit"] for x in out) == counters["misses"], counters
    return out


def decisive(pair, drawn) -> int | None:
    """Number of evictions if the first difference between the two logs is one object against another, else None."""
    logs = []
    for p in pair:
        by: dict[int, list] = {}
        for t, k in engine.decision_log(str(drawn[3]), p, drawn[2])[1]:
            by.setdefault(t, []).append(k)
        logs.append(by)
    a, b = logs
    first = min(t for t in {*a, *b} if a.get(t) != b.get(t))
    return len(a) if len(a.get(first, [])) == len(b.get(first, [])) == 1 else None


def split(a: list[dict], b: list[dict]) -> int:
    """The request at which two replays first throw out different objects."""
    return next(i for i in range(len(a)) if a[i]["evicted"] != b[i]["evicted"])


def by_a_tie(pair, drawn) -> bool:
    a, b = (replay(p, *drawn) for p in pair)
    at = split(a, b)
    return a[at]["tied"] or b[at]["tied"]


def find(candidate: engine.Policy, comparator: engine.Policy, sign: int, directory: Path, seed: int = 1):
    """The shortest sequence on which misses(candidate) - misses(comparator) = sign."""
    rng = random.Random(seed)
    for length in range(6, 40):
        drawn = []
        for n in range(PER_LENGTH):
            objects = {k: rng.choice(SIZES) for k in "ABCDEF"[: rng.randint(4, 6)]}
            weights = [rng.random() for _ in objects]
            keys = rng.choices(list(objects), weights, k=length)
            budget = HEADER + rng.choice((700, 1000, 1500, 2200))
            path = traces.write(directory / f"{length}-{n}.rqt", [ord(k) for k in keys], [objects[k] for k in keys])
            drawn.append((keys, [objects[k] for k in keys], budget, path))
        jobs = [engine.Job(str(path), p, budget, 0) for _, _, budget, path in drawn for p in (candidate, comparator)]
        r = engine.run(jobs)
        ok = [d for i, d in enumerate(drawn) if r[2 * i].misses - r[2 * i + 1].misses == sign]
        ok = [(e, len(set(d[0])), d) for d in ok if (e := decisive((candidate, comparator), d))]
        for *_, d in sorted(ok, key=lambda x: (x[0], x[1], x[2][0])):  # the plainest one: few evictions, few objects
            if not by_a_tie((candidate, comparator), d):
                return d
        for *_, path in drawn:
            path.unlink()
    raise SystemExit("no example found")


def number(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.4g}"


def describe(title: str, names: tuple[str, str], policies, found) -> str:
    keys, sizes, budget, path = found
    a, b = (replay(p, keys, sizes, budget, path) for p in policies)
    at = split(a, b)
    objects = dict(sorted(zip(keys, sizes)))
    mark = lambda r: " ".join("hit " if x["hit"] else "miss" for x in r)  # noqa: E731
    wide = max(map(len, (*names, "request")))
    out = [f"## {title}", "", f"Budget: {budget:,} bytes with metadata. Objects: " + ", ".join(f"{k} {s} bytes" for k, s in objects.items()) + ".", "",
           "```", f"{'request':<{wide}} " + " ".join(f"{i + 1:<4}" for i in range(len(keys))), f"{'object':<{wide}} " + " ".join(f"{k:<4}" for k in keys),
           f"{names[0]:<{wide}} {mark(a)}", f"{names[1]:<{wide}} {mark(b)}", "```", "",
           f"Up to request {at + 1} both caches hold the same objects. Then {keys[at]} needs room.", ""]
    for name, r, p in zip(names, (a, b), policies):
        (gone,), (head, rows) = r[at]["evicted"], r[at]["before"]
        clock = f" Clock: {number(r[at]['clock'])}." if r[at]["clock"] is not None else ""
        ghosts = "".join(f" It remembers {k}, thrown out at request {t} with counter {c}." for k, (c, t) in r[at]["ghosts"].items())
        spared = "".join(f" {x}" for x in r[at]["spared"])
        out += [f"{name[0].upper() + name[1:]} throws out {gone}. {viewer(p).order}{clock}{spared}{ghosts}", "",
                report.table(["object", *head], [[f"**{k}**" if k == gone else k, *map(number, v)] for k, v in sorted(rows.items())]), ""]
    later = [i for i in range(at, len(keys)) if a[i]["hit"] != b[i]["hit"]]
    out += ["Afterwards the outcome differs at " + ", ".join(
        f"request {i + 1} ({keys[i]}: {names[0]} {'hits' if a[i]['hit'] else 'misses'}, {names[1]} {'hits' if b[i]['hit'] else 'misses'})" for i in later)
        + f". Misses in total: {names[0]} {sum(not x['hit'] for x in a)}, {names[1]} {sum(not x['hit'] for x in b)}.", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(select.STUDIES))
    ap.add_argument("--rule", help="use this rule instead of the frozen candidate and print only")
    ap.add_argument("--against", help="name of the baseline to compare with, instead of the comparator")
    a = ap.parse_args()
    frozen = {} if a.rule and a.against else json.loads(select.frozen_path(a.study).read_text())
    rule = a.rule or frozen["candidate"]["rule"]
    name = a.against or frozen["comparator"]["name"]
    pair = select.STUDIES[a.study].policy(rule), {p.name: p for p in select.ESTABLISHED}[name]
    text = [f"# Short sequences: {a.study}", "", f"Written by `python -m rq2.examples {a.study}`. The finalist is `{rule}`, the comparator {name}.", ""]
    cases = [("The finalist saves a miss", ("finalist", name), pair, -1), ("The finalist costs a miss", ("finalist", name), pair, 1)]
    if pair[0].kind == "program" and (p := programs.from_args(pair[0].args)).ghosts:
        bare = programs.policy(programs.Program((*p.parts[:2], (0.0,)), 0.0))
        cases.append(("What the memory of evicted objects is good for: the finalist against itself without memory",
                      ("finalist", "no memory"), (pair[0], bare), -1))
    for title, names, policies, sign in cases:
        with tempfile.TemporaryDirectory() as d:
            text.append(describe(title, names, policies, find(*policies, sign, Path(d))))
    print("\n".join(text))
    if not a.rule:
        (ROOT / "results" / a.study / "examples.md").write_text("\n".join(text))


if __name__ == "__main__":
    main()
