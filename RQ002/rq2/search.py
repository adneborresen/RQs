"""The search: one archive format, one budget, four ways to propose rules.

Every method starts from the same eight rules and gets 32 attempts in four rounds of
eight. An attempt is spent when it is proposed. Invalid rules, duplicates and timeouts
are kept in the archive and count like any other attempt.

    python -m rq2.search gp-mixed 1 20    # seeds 1..20 on the development clusters
    python -m rq2.search random 1 20
    python -m rq2.search gp-textbook 1 5 --suite pilot
"""
from __future__ import annotations

import argparse
import functools
import json
import random
import time
from pathlib import Path
from typing import Callable

from . import dsl, engine, suite as suites

ROOT = engine.ROOT
START = ("res", "age", "0 - hits", "size", "gap", "0 - age", "0 - res", "0")
START_NAMES = ("oldest first", "least recent first", "least frequent first", "largest first",
               "longest gap first", "most recent first", "newest first", "random")
ROUNDS, CHILDREN, PARENTS = 4, 8, 4
DEVELOPMENT_READS = 2_000_000  # requests per trace replayed during search


class Run:
    """The archive of one search."""

    start, start_names = START, START_NAMES
    shown = ("age", "res", "hits", "size", "gap")  # what a diagnosis lists for each object

    def __init__(self, method: str, seed: int, suite: suites.Suite, path: Path | None = None):
        self.method, self.seed, self.suite, self.path = method, seed, suite, path
        self.attempts: list[dict] = []
        self._spend([{"rule": r, "how": "start", "note": n} for r, n in zip(self.start, self.start_names)], 0)

    @staticmethod
    def read(text: str) -> tuple[str, int, set[str], engine.Policy]:
        """Canonical text, number of nodes, features and engine policy. Raises RuleError."""
        node = dsl.parse(text)
        return dsl.rpn(node), dsl.size(node), dsl.features(node), engine.rule(node, text)

    def diagnose(self, attempt: dict, cell: suites.Cell) -> dict:
        """Avoidable mistakes of one rule in one replay."""
        return engine.diagnose(str(ROOT / cell.path), dsl.parse(attempt["rule"]), cell.budget, cell.warmup,
                               self.suite.limit, self.suite.seed)

    # -------------------------------------------------------------- evaluation
    def _spend(self, proposals: list[dict], round_: int) -> list[dict]:
        t0 = time.time()
        first_of = {a["rpn"]: a["id"] for a in self.attempts if "rpn" in a}
        new, policy = [], {}
        for p in proposals:
            a = {"id": len(self.attempts) + len(new) + 1, "round": round_, **p}
            try:
                a["rpn"], a["nodes"], used, policy[a["id"]] = self.read(p["rule"])
                if not used and round_ > 0:
                    raise dsl.RuleError("the rule uses no feature")
                a["status"] = "ok"
                if a["rpn"] in first_of:
                    a["status"], a["same_as"] = "duplicate", first_of[a["rpn"]]
                first_of.setdefault(a["rpn"], a["id"])
            except dsl.RuleError as e:
                a["status"], a["error"] = "invalid", str(e)
            new.append(a)
        live = [a for a in new if a["status"] == "ok"]
        scores = self.suite.evaluate([policy[a["id"]] for a in live])
        seen = {a["signature"]: a["id"] for a in self.attempts if a["status"] == "ok"}
        for a, s in zip(live, scores):
            a["cpu_seconds"] = s.seconds
            if s.timed_out:
                a["status"] = "timeout"
                continue
            a.update(omr=s.omr, bmr=s.bmr, signature=s.signature, misses=list(s.misses),
                     missed_bytes=list(s.missed_bytes), trace_omr=s.by_trace())
            if s.signature in seen:  # another formula for decisions already in the archive
                a["status"], a["same_as"] = "duplicate", seen[s.signature]
            else:
                seen[s.signature] = a["id"]
        for a in new:
            if a["status"] == "duplicate" and "omr" not in a:
                twin = self.attempts + new
                a["omr"] = twin[a["same_as"] - 1].get("omr")
        self.attempts += new
        self.wall = getattr(self, "wall", 0.0) + time.time() - t0
        self.save()
        return new

    def spend(self, proposals: list[dict], budget: int = ROUNDS * CHILDREN) -> list[dict]:
        """Evaluate the next round of proposals. The budget cannot be exceeded."""
        spent = len(self.attempts) - len(START)
        if spent + len(proposals) > budget:
            raise ValueError(f"{self.method}: {spent} attempts spent, {len(proposals)} more do not fit the budget")
        return self._spend(proposals, self.attempts[-1]["round"] + 1)

    # -------------------------------------------------------------- views
    def distinct(self) -> list[dict]:
        """Rules that make different decisions, best first; earlier attempts win ties."""
        return sorted((a for a in self.attempts if a["status"] == "ok"), key=lambda a: (a["omr"], a["id"]))

    def parents(self) -> list[dict]:
        return self.distinct()[:PARENTS]

    def curve(self) -> list[float]:
        """Best development score after each attempt; index 0 is the best starting rule."""
        best = min(a["omr"] for a in self.attempts if a["round"] == 0)
        out = [best]
        for a in self.attempts[len(START):]:
            if a["status"] == "ok":
                best = min(best, a["omr"])
            out.append(best)
        return out

    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = {"method": self.method, "seed": self.seed, "suite": self.suite.describe(), "sample": engine.SAMPLE,
                "requests": list(self._requests()), "bytes": list(self._bytes()), "attempts": self.attempts}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(dump(body))
        tmp.replace(self.path)

    def _requests(self):
        return self.suite.evaluate([self.read(self.start[0])[3]])[0].requests

    def _bytes(self):
        return self.suite.evaluate([self.read(self.start[0])[3]])[0].bytes

    @classmethod
    def load(cls, path: Path, suite: suites.Suite) -> "Run":
        d = json.loads(Path(path).read_text())
        if (d["suite"]["id"], d["suite"]["seed"]) != (suite.id, suite.seed):
            raise ValueError(f"{path} was scored on another suite, engine or sampling seed ({d['suite']['id']} != {suite.id})")
        run = cls.__new__(cls)
        run.method, run.seed, run.suite, run.path, run.attempts = d["method"], d["seed"], suite, Path(path), d["attempts"]
        return run


def dump(body: dict) -> str:
    """JSON with one attempt per line: compact, and readable in a diff."""
    head = {k: v for k, v in body.items() if k != "attempts"}
    lines = [json.dumps(a, ensure_ascii=False) for a in body["attempts"]]
    return json.dumps(head, ensure_ascii=False)[:-1] + ', "attempts": [\n' + ",\n".join(lines) + "\n]}\n"


# ------------------------------------------------------------------ random search
def random_children(run: Run, rng: random.Random) -> list[dict]:
    """Independent samples. Texts already in the archive are redrawn, which favours this method."""
    seen = {a.get("rpn") for a in run.attempts}
    out = []
    while len(out) < CHILDREN:
        node = dsl.random_rule(rng)
        if dsl.rpn(node) not in seen:
            seen.add(dsl.rpn(node))
            out.append({"rule": dsl.show(node), "how": "random", "parents": []})
    return out


# ------------------------------------------------------------------ genetic programming
def pick(rng: random.Random, node: dsl.Node) -> tuple[int, ...]:
    """Koza's choice of a crossover point: an inner node nine times out of ten."""
    inner = [p for p in dsl.paths(node) if len(dsl.get(node, p)) > 1]
    if inner and rng.random() < 0.9:
        return rng.choice(inner)
    return rng.choice([p for p in dsl.paths(node) if len(dsl.get(node, p)) == 1])


def crossover(rng: random.Random, a: dsl.Node, b: dsl.Node) -> dsl.Node:
    return dsl.put(a, pick(rng, a), dsl.get(b, pick(rng, b)))


def subtree_mutation(rng: random.Random, a: dsl.Node, names=dsl.FEATURES) -> dsl.Node:
    return dsl.put(a, rng.choice(list(dsl.paths(a))), dsl.random_tree(rng, rng.randint(1, 4), False, names))


def point_mutation(rng: random.Random, a: dsl.Node, names=dsl.FEATURES) -> dsl.Node:
    p = rng.choice(list(dsl.paths(a)))
    old = dsl.get(a, p)
    if len(old) == 1:
        return dsl.put(a, p, dsl.random_terminal(rng, names))
    if old[0] == "if":
        return dsl.put(a, p, ("if", old[1], old[3], old[2]))
    return dsl.put(a, p, (rng.choice(dsl.BINARY), *old[1:]))


def constant_mutation(rng: random.Random, a: dsl.Node, names=dsl.FEATURES) -> dsl.Node:
    spots = [p for p in dsl.paths(a) if isinstance(dsl.get(a, p)[0], float)]
    if not spots:
        return point_mutation(rng, a, names)
    p = rng.choice(spots)
    return dsl.put(a, p, (float(f"{(dsl.get(a, p)[0] or 1.0) * 2 ** rng.gauss(0, 1.5):.3g}"),))


def hoist_mutation(rng: random.Random, a: dsl.Node, names=dsl.FEATURES) -> dsl.Node:
    p = rng.choice(list(dsl.paths(a)))
    sub = dsl.get(a, p)
    return dsl.put(a, p, dsl.get(sub, rng.choice(list(dsl.paths(sub)))))


def growth_mutation(rng: random.Random, a: dsl.Node, names=dsl.FEATURES) -> dsl.Node:
    """Wrap a random subtree in a new operator. Lets one-node rules grow without being replaced."""
    p = rng.choice(list(dsl.paths(a)))
    args = [dsl.get(a, p), dsl.random_tree(rng, rng.randint(1, 2), False, names)]
    rng.shuffle(args)
    return dsl.put(a, p, (rng.choice(dsl.BINARY), *args))


MIXED = (subtree_mutation, point_mutation, constant_mutation, hoist_mutation, growth_mutation)


def gp_children(run: Run, rng: random.Random, mixed: bool = False, p_crossover: float = 0.5) -> list[dict]:
    """Children of the four best distinct rules, chosen uniformly.

    A child that is too long, uses no feature or repeats a known text is redrawn without
    spending an attempt, which favours this method over the LLM arms.
    """
    seen = {a.get("rpn") for a in run.attempts}
    parents = run.parents()
    out = []
    while len(out) < CHILDREN:
        if rng.random() < p_crossover:
            chosen = rng.sample(parents, 2)
            node, how = crossover(rng, *(dsl.parse(p["rule"]) for p in chosen)), "crossover"
        else:
            chosen = [rng.choice(parents)]
            op = rng.choice(MIXED) if mixed else subtree_mutation
            node, how = op(rng, dsl.parse(chosen[0]["rule"])), op.__name__.replace("_", " ")
        # Text and back: the archive stores text, so the text must mean the same tree.
        if dsl.size(node) > dsl.MAX_NODES or not dsl.features(node) or dsl.rpn(node) in seen:
            continue
        if any(len(n) == 1 and isinstance(n[0], float) and abs(n[0]) > dsl.MAX_CONST for n in dsl.walk(node)):
            continue
        seen.add(dsl.rpn(node))
        out.append({"rule": dsl.show(node), "how": how, "parents": [p["id"] for p in chosen]})
    return out


GENERATORS: dict[str, Callable[[Run, random.Random], list[dict]]] = {
    "random": random_children,
    "gp-textbook": lambda run, rng: gp_children(run, rng, mixed=False),
    "gp-mixed": lambda run, rng: gp_children(run, rng, mixed=True),
}


def search(method: str, seed: int, suite: suites.Suite, path: Path | None, rounds: int = ROUNDS) -> Run:
    rng = random.Random(f"{method}-{seed}")
    run = Run(method, seed, suite, path)
    for _ in range(rounds):
        run.spend(GENERATORS[method](run, rng), rounds * CHILDREN)
    return run


@functools.cache
def _development() -> suites.Suite:
    return suites.twitter("development", limit=DEVELOPMENT_READS)


@functools.cache
def _pilot() -> suites.Suite:
    return suites.pilot("development")


# What run i is scored on. On real traffic, run i of every method uses sampling seed i, so
# runs with the same number share the evaluator's randomness and the average over runs is
# not tied to one draw of samples. The pilot uses seed 1 throughout.
SUITES: dict[str, Callable[[int], suites.Suite]] = {
    "development": lambda run: _development().seeded(run),
    "pilot": lambda run: _pilot(),
    "smaller": lambda run: _development().seeded(run),  # the main study's runs with a smaller model, docs/SMALLER_MODEL.md
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("method", choices=sorted(GENERATORS))
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--suite", choices=sorted(SUITES), default="development")
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--out", default=None, help="directory for the archives")
    a = ap.parse_args()
    out = Path(a.out) if a.out else ROOT / "results" / a.suite / a.method
    for seed in range(a.first, a.last + 1):
        t = time.time()
        run = search(a.method, seed, SUITES[a.suite](seed), out / f"run-{seed:03d}.json", a.rounds)
        best = run.distinct()[0]
        print(f"{a.method} {seed}: {best['omr']:.5f}  {best['rule']}  ({time.time() - t:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
