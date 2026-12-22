"""The extension: search over priority programs (docs/EXTENSION.md).

    python -m rq2.programs gp 1 10
    python -m rq2.programs prompts --arm llm-guided --runs 1-10 --workflow <file.js>
    python -m rq2.programs record <answers.json>

Same archive, same budget of 32 attempts and same choice of parents as the main study.
What differs is the language and the eight starting points, which are known policies.
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import functools
import json
import random
import time
from pathlib import Path

from . import dsl, engine, llm, search, suite as suites

ROOT = engine.ROOT
FEATURES = ("now", "clock", "prev", "hits", "size", "gap", "res", "hit", "past", "away")
PARTS = ("priority", "renew", "start")
DEFAULT = {"renew": "-1", "start": "0", "ghosts": "0"}
MAX_NODES = 47  # all three expressions together; each alone is limited like a rule
MAX_GHOSTS = 4.0
GHOSTS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)  # what random mutation chooses from

START = (
    ("FIFO", "priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0"),
    ("LRU", "priority: now; renew: -1; start: 0; ghosts: 0"),
    ("CLOCK", "priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0"),
    ("LFU", "priority: hits; renew: -1; start: 0; ghosts: 0"),
    ("LFU with aging", "priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0"),
    ("GDSF, size with metadata", "priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0"),
    ("LRU-2 without history", "priority: now - gap; renew: -1; start: 0; ghosts: 0"),
    ("close to S3-FIFO", "priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1"),
)


@dataclasses.dataclass(frozen=True)
class Program:
    parts: tuple[dsl.Node, dsl.Node, dsl.Node]  # priority, renew, start
    ghosts: float

    @property
    def features(self) -> set[str]:
        return set().union(*map(dsl.features, self.parts))

    @property
    def size(self) -> int:
        return sum(map(dsl.size, self.parts))

    def show(self) -> str:
        return "; ".join([f"{n}: {dsl.show(p)}" for n, p in zip(PARTS, self.parts)] + [f"ghosts: {dsl._num(self.ghosts)}"])

    def args(self) -> str:
        """What the engine reads. Ghosts that no expression asks about are not kept."""
        ghosts = self.ghosts if self.features & {"past", "away"} else 0.0
        return "|".join([repr(ghosts), *map(dsl.rpn, self.parts)])


def parse(text: str) -> Program:
    """`name: expression; ...` in any order; everything but the priority has a default."""
    if not isinstance(text, str):
        raise dsl.RuleError("a program must be text")
    given: dict[str, str] = {}
    for field in filter(str.strip, text.split(";")):
        name, colon, value = field.partition(":")
        name = name.strip()
        if not colon or name not in (*PARTS, "ghosts") or name in given:
            raise dsl.RuleError(f"expected 'priority: ...; renew: ...; start: ...; ghosts: ...', found {field.strip()!r}")
        given[name] = value
    if "priority" not in given:
        raise dsl.RuleError("no priority")
    given = DEFAULT | given
    try:
        ghosts = float(given["ghosts"])
    except ValueError:
        raise dsl.RuleError(f"ghosts must be a number, found {given['ghosts'].strip()!r}") from None
    return check(Program(tuple(dsl.parse(given[n], FEATURES) for n in PARTS), ghosts))


def from_args(args: str) -> Program:
    """The program behind an engine policy."""
    ghosts, *parts = args.split("|")
    return Program(tuple(dsl.from_rpn(p, FEATURES) for p in parts), float(ghosts))


def check(p: Program) -> Program:
    for part in p.parts:
        dsl.validate(part)
    if p.size > MAX_NODES:
        raise dsl.RuleError(f"{p.size} nodes in total, limit {MAX_NODES}")
    if not 0 <= p.ghosts <= MAX_GHOSTS:
        raise dsl.RuleError(f"ghosts must lie between 0 and {MAX_GHOSTS:g}")
    return p


def policy(p: Program | str, name: str | None = None) -> engine.Policy:
    p = parse(p) if isinstance(p, str) else p
    return engine.Policy(name or p.show(), "program", p.args())


def charged(p: Program | str) -> engine.Policy:
    """The policy for validation and test. The engine forgets to charge the counter of a program that renews
    victims but reads neither `hits` nor `past`. Reading it, times zero, makes the program pay the 4 bytes."""
    p = parse(p) if isinstance(p, str) else p
    name, renew = p.show(), p.parts[1]
    never = len(renew) == 1 and isinstance(renew[0], float) and renew[0] < 0
    if not never and "hits" not in p.features and not (p.ghosts and "past" in p.features):
        i = min(range(3), key=lambda i: dsl.size(p.parts[i]))
        p = _with(p, i, ("+", p.parts[i], ("*", (0.0,), ("hits",))))
    return policy(p, name)


# ------------------------------------------------------------------ archive
class Run(search.Run):
    start, start_names = tuple(t for _, t in START), tuple(n for n, _ in START)
    shown = ("age", "res", "hits", "size")  # what the failure cases list for each object

    @staticmethod
    def read(text):
        p = parse(text)
        return p.args(), p.size, p.features, policy(p, text)

    def diagnose(self, attempt: dict, cell: suites.Cell) -> dict:
        return engine.diagnose_program(str(ROOT / cell.path), parse(attempt["rule"]).args(), cell.budget, cell.warmup, self.suite.limit)


# ------------------------------------------------------------------ genetic programming
def _choose(rng: random.Random, p: Program) -> int:
    """Index of a part, so that every node of the program is equally likely. 3 stands for ghosts."""
    return rng.choices(range(4), weights=[*map(dsl.size, p.parts), 1])[0]


def _with(p: Program, i: int, node: dsl.Node) -> Program:
    return Program((*p.parts[:i], node, *p.parts[i + 1:]), p.ghosts)


def crossover(rng: random.Random, a: Program, b: Program) -> tuple[Program, str]:
    """Half the time whole parts change sides, half the time subtrees of the same part."""
    if rng.random() < 0.5:
        mix = [rng.choice((x, y)) for x, y in zip((*a.parts, a.ghosts), (*b.parts, b.ghosts))]
        return Program(tuple(mix[:3]), mix[3]), "exchange of parts"
    i = rng.choices(range(3), weights=[dsl.size(x) + dsl.size(y) for x, y in zip(a.parts, b.parts)])[0]
    child = _with(a, i, search.crossover(rng, a.parts[i], b.parts[i]))
    return dataclasses.replace(child, ghosts=rng.choice((a.ghosts, b.ghosts))), "crossover"


def mutation(rng: random.Random, a: Program) -> tuple[Program, str]:
    i = _choose(rng, a)
    if i == 3:
        return dataclasses.replace(a, ghosts=rng.choice([g for g in GHOSTS if g != a.ghosts])), "ghost mutation"
    op = rng.choice(search.MIXED)
    return _with(a, i, op(rng, a.parts[i], FEATURES)), op.__name__.replace("_", " ")


def gp_children(run: Run, rng: random.Random) -> list[dict]:
    """As in the main study: illegal children and known texts are redrawn free of charge."""
    seen = {a.get("rpn") for a in run.attempts}
    parents = run.parents()
    out = []
    while len(out) < search.CHILDREN:
        chosen = rng.sample(parents, 2) if rng.random() < 0.5 else [rng.choice(parents)]
        trees = [parse(p["rule"]) for p in chosen]
        child, how = crossover(rng, *trees) if len(trees) == 2 else mutation(rng, *trees)
        try:
            child = parse(check(child).show())
        except dsl.RuleError:
            continue
        if not child.features or child.args() in seen:
            continue
        seen.add(child.args())
        out.append({"rule": child.show(), "how": how, "parents": [p["id"] for p in chosen]})
    return out


# ------------------------------------------------------------------ language model
BASE = """You design the eviction policy of an in-memory object cache.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The cache

* Read-only cache with a fixed memory budget in bytes. A request for a resident object is
  a hit. A miss loads the object and always stores it.
* Every resident has a priority. When memory is short, the resident with the LOWEST
  priority is the next victim. This repeats until the new object fits.
* Goal: the lowest object miss ratio, misses divided by requests. Every miss counts the
  same, whatever the size of the object.

## What a policy is

Three expressions and one number.

| part | evaluated | meaning |
|---|---|---|
| `priority` | when an object is inserted, hit or renewed | its new priority; between these moments it does not change |
| `renew` | for the next victim, if its counter is at least 1 | a value of 0 or more keeps the object: the value, rounded down and capped at counter - 1, becomes its counter, `priority` is evaluated again and the next victim is chosen. A negative value evicts it. |
| `start` | on insertion, before `priority` | the counter of the new object, rounded down, 0 to 255 |
| `ghosts` | a constant from 0 to 4 | how many evicted keys are remembered per resident |

## What the expressions can use

Time is counted in requests.

| name | meaning |
|---|---|
| `now` | number of the current request |
| `clock` | priority that the last evicted object had; 0 at the start |
| `prev` | priority the object had until now; equals `clock` for a new object |
| `hits` | the object's counter: its start value plus one for every hit, the current one included, unless lowered by a renewal; 0 while `start` is evaluated |
| `size` | payload in bytes |
| `gap` | requests since the previous access of this object; for a new one, requests since it was last evicted, or `now` if it is not remembered |
| `res` | requests since insertion |
| `hit` | 1 when `priority` is evaluated because of a hit, 0 on insertion and renewal |
| `past` | on insertion: the counter the object had when it was last evicted, at most 255, 0 if it is not remembered; otherwise 0 |
| `away` | on insertion: requests since that eviction, 0 if it is not remembered; otherwise 0 |

Metadata is paid from the same memory budget: 36 bytes per resident, plus 4 bytes each if
any expression reads `hits` or `past`, `gap`, `res`, and 8 bytes per remembered key.
Nothing is remembered unless `past` or `away` is read.

## Language

* Numbers, the ten names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most {part} nodes per expression and {total} in total. Every name, number and operator
  is one node; `min`, `max` and `if` are one node each. `max(size, 3) - gap * gap` has 7.
  Constants up to 1e9.
* Only the order of the priorities matters. Between equal ones, the object whose priority
  changed longest ago goes first.
* A policy that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development traffic

{traffic}
"""

TASK = """## Your task

Propose exactly {n} new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round {round_} of {rounds}; you will see the results before
the next round.
"""

FAILURE = """An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access."""


def schema() -> dict:
    s = copy.deepcopy(llm.SCHEMA)
    item = s["properties"]["proposals"]["items"]
    del item["properties"]["rule"]
    item["required"] = [r for r in item["required"] if r != "rule"] + [*PARTS, "ghosts"]
    item["properties"] |= {"priority": {"type": "string"}, "renew": {"type": "string"}, "start": {"type": "string"},
                           "ghosts": {"type": "number", "description": "0 to 4"}}
    item["properties"]["parents"]["description"] = "ids of the policies it builds on"
    return s


def prompt(run: Run, rounds: int) -> str:
    round_ = max(a["round"] for a in run.attempts) + 1
    best = run.parents()
    others = [a for a in run.distinct() if a["id"] not in {b["id"] for b in best}]
    text = BASE.format(part=dsl.MAX_NODES, total=MAX_NODES, traffic=llm.traffic_table(run.suite))
    names = "\n".join(f"| {a['id']} | {a['note']} |" for a in run.attempts if a["round"] == 0)
    text += f"\n## Starting policies\n\n| id | known as |\n|---|---|\n{names}\n"
    text += f"\n## The four best policies so far (miss ratio in percent, lower is better)\n\n{llm.results_table(run, best)}\n"
    text += f"\n## All other distinct policies tried\n\n{llm.results_table(run, others)}\n"
    if round_ > 1:
        text += f"\n## Your last proposals and what happened\n\n{llm.predictions_table(run)}\n"
    text += f"\n## Where policy {best[0]['id']} still fails (middle cache size)\n\n{FAILURE}\n\n{llm.failures(run, best[0])}\n\n"
    return text + TASK.format(n=search.CHILDREN, round_=round_, rounds=rounds)


# ------------------------------------------------------------------ command line
ROUNDS = {"session": 10}  # the session may think longer than the arms that are compared
OUT = ROOT / "results" / "extension"


@functools.cache
def _suite() -> suites.Suite:
    return search.SUITES["development"](1)  # nothing is sampled here, so the seed has no effect


def open_run(arm: str, n: int) -> Run:
    p = OUT / arm / f"run-{n:03d}.json"
    return Run.load(p, _suite()) if p.exists() else Run(arm, n, _suite(), p)


def cmd_gp(first: int, last: int, rounds: int, out: Path) -> None:
    for n in range(first, last + 1):
        t, rng = time.time(), random.Random(f"programs-{n}")
        run = Run("gp", n, _suite(), out / f"run-{n:03d}.json")
        for _ in range(rounds):
            run.spend(gp_children(run, rng), rounds * search.CHILDREN)
        best = run.distinct()[0]
        print(f"gp {n}: {best['omr']:.5f}  {best['rule']}  ({time.time() - t:.0f}s)", flush=True)


def cmd_prompts(arm: str, runs: list[int], workflow: Path | None, effort: str) -> None:
    calls = {}
    for n in runs:
        run = open_run(arm, n)
        round_, path = llm.next_prompt(run)
        rounds = ROUNDS.get(arm, search.ROUNDS)
        if round_ > rounds:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(prompt(run, rounds))
        calls[f"{arm}/{n}/{round_}"] = path.read_text()
        print(f"{path.relative_to(ROOT)}  ({len(path.read_text())} characters)")
    if workflow:
        workflow.write_text(llm.WORKFLOW.replace("eviction-rule proposals", "cache-policy proposals")
                            .replace("__CALLS__", json.dumps(calls)).replace("__SCHEMA__", json.dumps(schema()))
                            .replace("__EFFORT__", json.dumps(effort)))
        print(f"{len(calls)} calls in {workflow}")


def cmd_record(answers: Path) -> None:
    for key, x in sorted(json.loads(answers.read_text()).items()):
        arm, n, round_ = key.split("/")
        run = open_run(arm, int(n))
        if llm.next_prompt(run)[0] != int(round_):
            print(f"{key}: already recorded")
            continue
        for p in x["answer"]["proposals"]:
            p["rule"] = "; ".join(f"{k}: {str(p.pop(k)).strip()}" for k in (*PARTS, "ghosts"))
        new = llm.record(run, x["answer"], x.get("call", {}), ROUNDS.get(arm, search.ROUNDS) * search.CHILDREN)
        best = run.distinct()[0]
        print(f"{key}: {sum(a['status'] == 'ok' for a in new)} of {len(new)} ok  best {best['omr']:.5f} #{best['id']} {best['rule']}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gp")
    g.add_argument("first", type=int)
    g.add_argument("last", type=int)
    g.add_argument("--rounds", type=int, default=search.ROUNDS)
    g.add_argument("--out", type=Path, default=OUT / "gp")
    p = sub.add_parser("prompts")
    p.add_argument("--arm", choices=["llm-guided", "session"], default="llm-guided")
    p.add_argument("--runs", type=llm.seeds, required=True)
    p.add_argument("--workflow", type=Path)
    p.add_argument("--effort", default="high")
    r = sub.add_parser("record")
    r.add_argument("answers", type=Path)
    a = ap.parse_args()
    if a.cmd == "gp":
        cmd_gp(a.first, a.last, a.rounds, a.out)
    elif a.cmd == "prompts":
        cmd_prompts(a.arm, a.runs, a.workflow, a.effort)
    else:
        cmd_record(a.answers)


if __name__ == "__main__":
    main()
