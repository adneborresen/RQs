"""Which mechanisms do the finalists of the extension share? Counted by behaviour, not by text.

    python -m rq2.mechanisms                  # the frozen finalists of all runs
    python -m rq2.mechanisms --development    # the best program of every run on development traffic, prints only

Every property is tested by evaluating the formulas at a grid of plausible values. It counts if
it holds at more than half of the points where it can be judged. GDSF itself has only the first.
Writes results/extension/mechanisms.md.
"""
from __future__ import annotations

import argparse
import itertools
import json

from . import dsl, engine, programs, report, select

ROOT = engine.ROOT
POINTS = [dict(now=now, clock=clock, prev=clock, size=size, gap=gap, res=3 * gap, past=0, away=0, hit=0, hits=0)
          for now, clock, size, gap in itertools.product((2e5, 1e6, 5e6), (3e3, 3e4, 3e5), (60, 200, 1000, 5000), (100, 3000, 100000))]


def credit(p: programs.Program, at: dict, hits: int, **more) -> float:
    """What the priority adds to the clock."""
    return dsl.evaluate(p.parts[0], at | {"hits": hits, "hit": int(hits > 0)} | more) - at["clock"]


def start(p: programs.Program, at: dict, away: float, past: float = 0, **more) -> float:
    return min(max(dsl.evaluate(p.parts[2], at | {"away": away, "gap": away, "past": past} | more), 0), 255)


def saturates(p, at):
    first = credit(p, at, 2) - credit(p, at, 1)
    return (credit(p, at, 40) - credit(p, at, 20)) / 20 < 0.5 * first if first > 0 else None


def small_first(p, at):
    small, large = credit(p, at | {"size": 100}, 1), credit(p, at | {"size": 1000}, 1)
    return small > 1.5 * large if large > 0 else None


def fades(p, at, past=5):
    return start(p, at, 30, past) > start(p, at, 300_000, past)


def on_clock(p, at):
    if not fades(p, at):
        return None
    return any(start(p, at | {"clock": 0.3 * at["clock"]}, a, 5) != start(p, at | {"clock": 3 * at["clock"]}, a, 5) for a in (300, 3000, 30_000))


def renews(p, at):
    return any(dsl.evaluate(p.parts[1], at | {"hits": h, "gap": g, "res": r}) >= 0 for h in (1, 3, 20) for g in (100, 100_000) for r in (100_000, 1_000_000))


MECHANISMS = (
    ("small objects get more credit per hit", small_first),
    ("the credit saturates: hits 20 to 40 add less than half as much per hit as the second", saturates),
    ("the first request earns less than 45% of the credit after one hit (GDSF: 50%)", lambda p, at: credit(p, at, 0) < 0.45 * credit(p, at, 1) if credit(p, at, 1) > 0 else None),
    ("evicted objects are remembered", lambda p, at: p.ghosts > 0 and bool(p.features & {"past", "away"})),
    ("a returning object takes over some of its old count", lambda p, at: p.ghosts > 0 and start(p, at, 3000, 20) > start(p, at, 3000, 0)),
    ("a returning object gets at least one extra hit", lambda p, at: p.ghosts > 0 and start(p, at, 100) >= 1),
    ("the head start shrinks with the time away", lambda p, at: p.ghosts > 0 and fades(p, at)),
    ("... and that time is measured on the clock L", on_clock),
    ("the priority itself sets time against the clock L", lambda p, at: any(
        abs(credit(p, at | {"now": 0.3 * at["now"]}, h) - credit(p, at, h)) > 1e-6 * abs(credit(p, at, h)) for h in (0, 1, 5))),
    ("victims can be renewed", renews),
)


def has(p: programs.Program, test) -> bool:
    seen = [r for at in POINTS if (r := test(p, at)) is not None]
    return bool(seen) and sum(seen) > len(seen) / 2


def finalists(development: bool) -> dict[str, dict[int, str]]:
    if not development:
        return {m: {int(n): e["rule"] for n, e in by.items()} for m, by in json.loads(select.frozen_path("extension").read_text())["runs"].items()
                if m in ("llm-guided", "gp", "session")}
    out: dict[str, dict[int, str]] = {}
    for f in sorted((ROOT / "results" / "extension").glob("*/run-*.json")):
        d = json.loads(f.read_text())
        ok = [a for a in d["attempts"] if a["status"] == "ok"]
        if max(a["round"] for a in ok) >= 4:
            out.setdefault(d["method"], {})[d["seed"]] = min(ok, key=lambda a: a["omr"])["rule"]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--development", action="store_true")
    a = ap.parse_args()
    found = {m: {n: programs.parse(r) for n, r in by.items()} for m, by in finalists(a.development).items()}
    order = [m for m in ("llm-guided", "session", "gp") if m in found]
    rows = []
    for text, test in MECHANISMS:
        having = {m: [n for n, p in found[m].items() if has(p, test)] for m in order}
        rows.append([text, *(f"{len(having[m])} of {len(found[m])}" for m in order)])
    text = ["# What the finalists of the extension have in common", "", "Written by `python -m rq2.mechanisms`. Every formula was evaluated at a grid of plausible values; a property counts",
            "if it holds at more than half of them. The runs did not see each other's results. But all proposals of the LLM arms come from",
            "one model, so twenty runs with the same idea are not twenty independent discoveries.", "", report.table(["property", *(report.METHOD[m] for m in order)], rows), ""]
    print("\n".join(text))
    if not a.development:
        (ROOT / "results" / "extension" / "mechanisms.md").write_text("\n".join(text))


if __name__ == "__main__":
    main()
