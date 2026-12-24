"""Which mechanisms do the finalists of the search runs share? Counted by behaviour, not by text.

    python -m rq2.mechanisms development|extension
    python -m rq2.mechanisms development --best      # best rule of every run on development traffic, prints only

Every property is tested by evaluating the formulas at a grid of states that can occur. It counts if
it holds at more than half of the points where it can be judged. Reads the frozen finalists and
writes results/<study>/mechanisms.md. Once the test has run, a second table asks whether guided finalists with
a property did better or worse on validation and test than those without.
"""
from __future__ import annotations

import argparse
import itertools
import json

import numpy as np
from scipy import stats as sp

from . import dsl, engine, programs, report, select

ROOT = engine.ROOT

# ------------------------------------------------------------------ rules of the main study: the highest score leaves
# An object with three hits. Only states that can occur are compared: an object without a hit has age = res = gap, see never_hit.
RULE_POINTS = [dict(age=0.05 * res, res=res, size=size, gap=0.95 * res / 3, hits=3)
               for res, size in itertools.product((2e3, 2e4, 2e5, 1e6), (60, 200, 1000, 5000))]


def never_hit(age: float) -> dict:
    return {"hits": 0, "age": age, "res": age, "gap": age}


def score(r: dsl.Node, at: dict, **change) -> float | None:
    s = dsl.evaluate(r, at | change)
    return s if s > 0 else None  # ratios mean something for positive scores only


def times(r: dsl.Node, at: dict, a: dict, b: dict) -> float | None:
    """How many times higher is the score with `a` than with `b`?"""
    x, y = score(r, at, **a), score(r, at, **b)
    return x / y if x and y else None


def shield(r, at, hits: int, idle: float) -> float | None:
    """How many times lower than without a hit is the score of an object with hits that was idle for this share of its residence? Both were idle equally long."""
    age = idle * at["res"]
    return times(r, at, never_hit(age), {"hits": hits, "age": age, "gap": (at["res"] - age) / hits})


def above(x: float | None, limit: float):
    return None if x is None else x > limit


def by_size(r, at, large: float, small: float, holds):
    """Does the ratio of the scores of two sizes pass a test, for objects with hits and for those without?"""
    seen = [holds(x) for state in ({}, never_hit(at["age"])) if (x := times(r, at, state | {"size": large}, state | {"size": small})) is not None]
    return all(seen) if seen else None


def fading(r, at):
    early, late = shield(r, at, 20, 0.02), shield(r, at, 20, 0.5)
    return early > 1.5 * late if early and late and early > 1.05 else None


def flattens(r, at):
    x = [shield(r, at, h, 0.02) for h in (1, 2, 20, 40)]
    return (x[3] - x[2]) / 20 < 0.5 * (x[1] - x[0]) if all(x) and x[1] > 1.02 * x[0] else None


RULES = (
    ("larger objects leave earlier", lambda r, at: by_size(r, at, 1000, 100, lambda x: x > 1.5)),
    ("among small ones size matters little: 100 bytes score less than 1.7 times as high as 50", lambda r, at: by_size(r, at, 100, 50, lambda x: 1 < x < 1.7)),
    ("hits protect", lambda r, at: above(shield(r, at, 5, 0.02), 1.5)),
    ("the protection flattens: hits 20 to 40 add less than half as much per hit as the second", flattens),
    ("the protection fades when an object has been idle for long, compared with its time in the cache", fading),
    ("idle time saturates: from 100,000 to 1,000,000 requests the score rises less than threefold", lambda r, at: (
        lambda x: None if x is None else x < 3)(times(r, at, {"age": 1e6, "res": 2e6}, {"age": 1e5, "res": 2e6}))),
    ("an object without hits is spared at first: from 1,000 to 4,000 idle requests the score rises more than fivefold", lambda r, at: above(
        times(r, at, never_hit(4e3), never_hit(1e3)), 5)),
)

# ------------------------------------------------------------------ programs of the extension: the lowest priority leaves
POINTS = [dict(now=now, clock=clock, prev=clock, size=size, gap=gap, res=min(3 * gap, now), past=0, away=0, hit=0, hits=0)
          for now, clock, size, gap in itertools.product((2e5, 1e6, 5e6), (3e3, 3e4, 3e5), (60, 200, 1000, 5000), (100, 3000, 100000))]


def credit(p: programs.Program, at: dict, hits: int) -> float:
    """What the priority adds to the clock on a hit, or for a new object if there is none yet."""
    return dsl.evaluate(p.parts[0], at | {"hits": hits, "hit": int(hits > 0)} | ({} if hits else {"res": 0, "gap": at["now"]})) - at["clock"]


def start(p: programs.Program, at: dict, away: float, past: float = 0) -> float:
    return min(max(dsl.evaluate(p.parts[2], at | {"away": away, "gap": away, "past": past, "res": 0}), 0), 255)


def saturates(p, at):
    first = credit(p, at, 2) - credit(p, at, 1)
    return (credit(p, at, 40) - credit(p, at, 20)) / 20 < 0.5 * first if first > 0 else None


def small_first(p, at):
    small, large = credit(p, at | {"size": 100}, 1), credit(p, at | {"size": 1000}, 1)
    return small > 1.5 * large if large > 0 else None


def burst(p, at):
    short, long = (credit(p, at | {"gap": gap, "res": max(gap, at["res"])}, 20) for gap in (100, 100_000))
    return short < 0.8 * long if long > 0 else None


def fades(p, at, past=5):
    return start(p, at, 30, past) > start(p, at, 300_000, past)


def on_clock(p, at):
    if not fades(p, at):
        return None
    return any(start(p, at | {"clock": 0.3 * at["clock"]}, a, 5) != start(p, at | {"clock": 3 * at["clock"]}, a, 5) for a in (300, 3000, 30_000))


def renews(p, at):
    return any(dsl.evaluate(p.parts[1], at | {"now": max(r, at["now"]), "hits": h, "gap": g, "res": r}) >= 0 for h in (1, 3, 20) for g in (100, 100_000) for r in (100_000, 1_000_000))


PROGRAMS = (
    ("smaller objects get more credit per hit", small_first),
    ("the credit saturates: hits 20 to 40 add less than half as much per hit as the second", saturates),
    ("the first request earns less than 45% of the credit after one hit (GDSF: 50%)", lambda p, at: credit(p, at, 0) < 0.45 * credit(p, at, 1) if credit(p, at, 1) > 0 else None),
    ("a hit after a short gap earns less than one after a long gap", burst),
    ("evicted objects are remembered", lambda p, at: p.ghosts > 0 and bool(p.features & {"past", "away"})),
    ("a returning object takes over some of its old count", lambda p, at: p.ghosts > 0 and start(p, at, 3000, 20) > start(p, at, 3000, 0)),
    ("a returning object gets at least one extra hit", lambda p, at: p.ghosts > 0 and start(p, at, 100) >= 1),
    ("the head start shrinks with the time away", lambda p, at: p.ghosts > 0 and fades(p, at)),
    ("... and that time is measured on the clock", on_clock),
    ("the priority itself sets time against the clock", lambda p, at: any(
        abs(credit(p, at | {"now": 0.3 * at["now"]}, h) - credit(p, at, h)) > 1e-6 * abs(credit(p, at, h)) for h in (0, 1, 5))),
    ("victims can be renewed", renews),
)

LANGUAGE = {"development": (dsl.parse, RULE_POINTS, RULES), "extension": (programs.parse, POINTS, PROGRAMS)}
ARMS = {"development": ("llm-guided", "llm-no-feedback", "llm-hidden", "gp-textbook", "gp-mixed", "gp-long@320", "random"),
        "extension": ("llm-guided", "session", "gp")}
KNOWN = {"development": engine.PUBLISHED_SCORES["LRU-SP"], "extension": programs.START[5][1]}


def has(x, test, points) -> bool:
    seen = [r for at in points if (r := test(x, at)) is not None]
    return bool(seen) and sum(seen) > len(seen) / 2


def finalists(study: str, best: bool) -> dict[str, dict[int, str]]:
    if not best:
        return {m: {int(n): e["rule"] for n, e in by.items()} for m, by in json.loads(select.frozen_path(study).read_text())["runs"].items()}
    out: dict[str, dict[int, str]] = {}
    for f in sorted((ROOT / "results" / study).glob("*/run-*.json")):
        d = json.loads(f.read_text())
        ok = [a for a in d["attempts"] if a["status"] == "ok"]
        if max(a["round"] for a in ok) >= 4:
            out.setdefault(f.parent.name, {})[d["seed"]] = min(ok, key=lambda a: a["omr"])["rule"]
    return out


def with_and_without(study: str, tests, points, parse) -> str:
    """Median miss ratio of the guided finalists that have a property and of those that lack it."""
    frozen = json.loads(select.frozen_path(study).read_text())["runs"]["llm-guided"]
    runs = sorted(map(int, frozen))
    validation = 100 * np.array([frozen[str(r)]["validation"] for r in runs])
    test = 100 * report.stored(study).run_means("llm-guided", report.LAYOUT[study].outcome)
    rows = []
    for text, holds in tests:
        w = np.array([has(parse(frozen[str(r)]["rule"]), holds, points) for r in runs])
        if min(w.sum(), (~w).sum()) >= 4:
            rows.append([text, f"{w.sum()} / {(~w).sum()}", *(f"{np.median(x[w]):.2f} / {np.median(x[~w]):.2f}" for x in (validation, test)),
                         f"{sp.mannwhitneyu(test[w], test[~w], method='exact').pvalue:.2g}"])
    return report.table(["property", "runs with / without", "validation OMR, median", "test OMR, median", "p (test)"], rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(LANGUAGE))
    ap.add_argument("--best", action="store_true", help="take the best rules on development traffic instead of the finalists")
    a = ap.parse_args()
    parse, points, tests = LANGUAGE[a.study]
    found = {m: [parse(r) for r in by.values()] for m, by in finalists(a.study, a.best).items()}
    order = [m for m in ARMS[a.study] if m in found]
    known = KNOWN[a.study]
    known = parse(known) if isinstance(known, str) else dsl.from_rpn(known.args.split("|")[1])
    rows = [[text, "yes" if has(known, test, points) else "no", *(f"{sum(has(x, test, points) for x in found[m])} of {len(found[m])}" for m in order)]
            for text, test in tests]
    text = [f"# What the finalists have in common: {a.study}", "", f"Written by `python -m rq2.mechanisms {a.study}`. Every formula was evaluated at a grid of states that can occur. A property",
            "counts if it holds at more than half of the points where it can be judged. The runs did not see each other's results. But all",
            "proposals of the LLM arms come from one model, so twenty runs with the same idea are not twenty independent discoveries.", "",
            report.table(["property", "LRU-SP" if a.study == "development" else "GDSF", *(report.METHOD.get(m, m) for m in order)], rows), ""]
    if not a.best and all((ROOT / "results" / a.study / "test" / f"{t}.json").exists() for t in report.LAYOUT[a.study].tests):
        text += ["LLM-guided finalists with a property against those without, where both groups have at least four runs. Exact Mann-Whitney", "test on the Twitter test clusters, not corrected for the number of properties.", "",
                 with_and_without(a.study, tests, points, parse), ""]
    print("\n".join(text))
    if not a.best:
        (ROOT / "results" / a.study / "mechanisms.md").write_text("\n".join(text))


if __name__ == "__main__":
    main()
