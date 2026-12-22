"""What does a winning rule need? Uses development and validation traffic only.

    python -m rq2.explain pilot|development|extension

Starting from the frozen candidate, the tool looks for ever simpler rules. In every step it
tries all single edits (replace a node by one of its operands, by 0 or by 1; give a constant
fewer digits; drop the ghosts of a program) and keeps the simplest rule whose development
miss ratio stays within a tolerance of the original. The tolerance grows from rung to rung, so
the result is a ladder from the candidate down to a rule of a few nodes. All rungs are then
measured on validation traffic as well. Writes results/<study>/ladder.json and ladder.md.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
from typing import Iterator

from . import dsl, engine, programs, report, search, select

ROOT = engine.ROOT
TOLERANCES = (0.0001, 0.0002, 0.0005, 0.001, 0.002, 0.004, 0.008)  # in OMR above the candidate
SEEDS = (301, 302, 303)  # sampling seeds of the final table; the ladder itself uses seed 1


def digits(x: float) -> int:
    m = f"{abs(x):.12g}".replace(".", "").split("e")[0].strip("0")
    return max(1, len(m))


def shorter(x: float) -> float:
    """The constant with one significant digit less."""
    return float(f"{x:.{digits(x) - 1}g}")


def tree_edits(node: dsl.Node) -> Iterator[dsl.Node]:
    for path in dsl.paths(node):
        at = dsl.get(node, path)
        new = [*at[1:], (0.0,), (1.0,)] if len(at) > 1 or not isinstance(at[0], float) else [(0.0,), (1.0,)]
        if len(at) == 1 and isinstance(at[0], float) and digits(at[0]) > 1:
            new.append((shorter(at[0]),))
        for n in new:
            if n != at:
                yield dsl.put(node, path, n)


def cost(node: dsl.Node) -> float:
    """Nodes, plus a tenth for every digit of a constant beyond the first."""
    return dsl.size(node) + 0.1 * sum(digits(n[0]) - 1 for n in dsl.walk(node) if isinstance(n[0], float))


@dataclasses.dataclass(frozen=True)
class Language:
    """What the ladder needs to know about rules or programs."""
    parse: callable
    show: callable
    edits: callable
    cost: callable
    policy: callable


def _program_edits(p: programs.Program) -> Iterator[programs.Program]:
    for i, part in enumerate(p.parts):
        for t in tree_edits(part):
            yield programs._with(p, i, t)
        if i and part != dsl.parse(programs.DEFAULT[programs.PARTS[i]], programs.FEATURES):
            yield programs._with(p, i, dsl.parse(programs.DEFAULT[programs.PARTS[i]], programs.FEATURES))
    if p.ghosts:
        yield dataclasses.replace(p, ghosts=0.0)
        yield dataclasses.replace(p, ghosts=float(math.ceil(p.ghosts)))


RULES = Language(dsl.parse, dsl.show, tree_edits, cost, lambda n: engine.rule(dsl.show(n)))
PROGRAMS = Language(programs.parse, lambda p: p.show(), _program_edits,
                    lambda p: sum(map(cost, p.parts)) + (0.5 if p.ghosts else 0) + 0.1 * (p.ghosts % 1 > 0), programs.policy)


def legal(lang: Language, x) -> bool:
    try:
        return bool(lang.parse(lang.show(x)))
    except dsl.RuleError:
        return False


def ladder(lang: Language, start: str, suite) -> list[dict]:
    here = lang.parse(start)
    score = lambda xs: [s.omr for s in suite.evaluate([lang.policy(x) for x in xs])]  # noqa: E731
    base = score([here])[0]
    rungs = [{"rule": lang.show(here), "tolerance": 0.0, "cost": round(lang.cost(here), 1)}]
    for tol in TOLERANCES:
        moved = False
        while True:
            pool = {lang.show(x): x for x in lang.edits(here) if lang.cost(x) < lang.cost(here) and legal(lang, x)}
            if not pool:
                break
            ok = [(lang.cost(x), o, t, x) for (t, x), o in zip(pool.items(), score(list(pool.values()))) if o <= base + tol]
            if not ok:
                break
            here, moved = min(ok, key=lambda e: e[:3])[3], True
            print(f"  +{100 * tol:.2f}: {lang.show(here)}", flush=True)
        if moved:
            rungs.append({"rule": lang.show(here), "tolerance": tol, "cost": round(lang.cost(here), 1)})
    return rungs


def measure(lang: Language, rules: list[str], suites: dict) -> list[dict]:
    """Mean over sampling seeds on every suite."""
    out: list[dict] = [{} for _ in rules]
    ps = [lang.policy(lang.parse(r)) for r in rules]
    seeds = SEEDS if any(p.randomised for p in ps) else SEEDS[:1]
    for name, s in suites.items():
        for x, *scores in zip(out, *(s.measure(ps, seed) for seed in seeds)):
            x[name] = sum(y.omr for y in scores) / len(scores)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(select.STUDIES))
    ap.add_argument("--rule", help="start from this rule instead of the frozen candidate")
    a = ap.parse_args()
    lang = PROGRAMS if a.study == "extension" else RULES
    start = a.rule or json.loads(select.frozen_path(a.study).read_text())["candidate"]["rule"]
    dev = search.SUITES["pilot" if a.study == "pilot" else "development"](1)
    rungs = ladder(lang, start, dev)
    for r, m in zip(rungs, measure(lang, [r["rule"] for r in rungs], {"development": dev, "validation": select.STUDIES[a.study].validation()})):
        r |= m
    out = ROOT / "results" / a.study
    if a.rule:
        print(json.dumps(rungs, indent=1))
        return
    (out / "ladder.json").write_text(json.dumps(rungs, indent=1) + "\n")
    nodes = (lambda t: sum(map(dsl.size, programs.parse(t).parts))) if lang is PROGRAMS else (lambda t: dsl.size(dsl.parse(t)))
    rows = [[f"`{r['rule']}`", nodes(r["rule"]), report.pct(r["development"]), report.pct(r["validation"])] for r in rungs]
    (out / "ladder.md").write_text("\n".join([
        f"# From the candidate to simpler rules: {a.study}", "", f"Written by `python -m rq2.explain {a.study}`. Object miss ratio in percent on development and",
        "validation traffic. The tool only looked at development traffic. Test traffic was not used.", "",
        report.table(["rule", "nodes", "development", "validation"], rows, "lrrr"), ""]))
    print("wrote", (out / "ladder.md").relative_to(ROOT))


if __name__ == "__main__":
    main()
