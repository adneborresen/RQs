"""From search archives to frozen finalists. Nothing here touches test traffic.

    python -m rq2.select pilot          # or: development, extension, smaller
    python -m rq2.select development --look gp-textbook gp-mixed    # validation medians only, freezes nothing

1. Every run sends its three best distinct rules to validation.
2. The rule with the lowest validation miss ratio becomes that run's finalist.
3. The best validated rule of all guided runs, the session's own run included, becomes the
   overall candidate, and the best validated baseline the comparator. The extension keeps the
   comparator of the main study.

The result goes to frozen/<study>.json. The test commands read nothing else.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import statistics
from pathlib import Path
from typing import Callable

from . import engine, programs, search, suite as suites

ROOT = engine.ROOT
TOP = 3
CANDIDATES = ("llm-guided", "session")
VALIDATION_SEED = 101


@dataclasses.dataclass(frozen=True)
class Study:
    validation: Callable[[], suites.Suite]
    # Directory in results/<study> -> attempts that every run must have. "name@n" stands for the
    # runs in `name`, looked at after their first n attempts.
    methods: dict[str, int]
    runs: dict[str, int]  # directory -> runs that the plan asks for; nothing is frozen before all exist
    policy: Callable[[str], engine.Policy] = engine.rule

    def partial(self, method: str) -> bool:
        """Does this method look at runs before their last attempt?"""
        same = [n for m, n in self.methods.items() if m.split("@")[0] == method.split("@")[0]]
        return self.methods[method] < max(same)


_real = lambda: suites.twitter("validation", seed=VALIDATION_SEED)  # noqa: E731
_equal = dict.fromkeys(("random", "gp-textbook", "gp-mixed", "llm-no-feedback", "llm-guided", "session"),
                       search.ROUNDS * search.CHILDREN)
_blind = {"random": 40, "gp-textbook": 40, "gp-mixed": 40}
STUDIES = {
    "pilot": Study(lambda: suites.pilot("validation"), _equal, _blind | {"llm-no-feedback": 4, "llm-guided": 4}),
    # Outside the four planned contrasts: the model's first batch alone, the hidden-domain arm, GP that
    # continues from the model's first batch, and GP with a larger budget.
    "development": Study(_real, _equal | {"llm-guided@8": 8, "llm-no-feedback@8": 8, "llm-hidden": 32, "gp-after-llm": 32,
                                          **{f"gp-long@{n}": n for n in (32, 80, 160, 320)}, **{f"gp-longest@{n}": n for n in (320, 640, 1600)}},
                         _blind | {"llm-no-feedback": 20, "llm-guided": 20, "session": 1, "llm-hidden": 10, "gp-after-llm": 20,
                                   "gp-long": 10, "gp-longest": 3}),
    "extension": Study(_real, {"gp": 32, "llm-guided": 32, "llm-guided@8": 8, "session": 80}, {"gp": 20, "llm-guided": 20, "session": 1},
                       programs.charged),
    "smaller": Study(_real, {"llm-guided": 32, "llm-guided@8": 8, "llm-no-feedback": 32, "llm-no-feedback@8": 8, "gp-after-llm": 32},
                     {"llm-guided": 20, "llm-no-feedback": 20, "gp-after-llm": 20}),
}
# Everything a comparator may be: the baselines of the brief, a GDSF whose sizes include
# metadata, and published scores that the rule language can express.
ESTABLISHED = [*engine.BASELINES.values(), engine.GDSF_FOOTPRINT, *engine.PUBLISHED_SCORES.values()]


def frozen_path(study: str) -> Path:
    return ROOT / "frozen" / f"{study}.json"


def archives(study: str, method: str) -> list[tuple[int, dict]]:
    """Finished runs of one method, by run number."""
    out, (directory, *partial) = [], method.split("@")
    for p in sorted((ROOT / "results" / study / directory).glob("run-*.json")):
        d, wanted = json.loads(p.read_text()), len(search.START) + STUDIES[study].methods[method]
        if partial:
            d["attempts"] = d["attempts"][:wanted]
        if len(d["attempts"]) != wanted:
            raise SystemExit(f"{p} is not finished")
        out.append((d["seed"], d))
    return out


def best(attempts: list[dict], n: int) -> list[dict]:
    return sorted((a for a in attempts if a["status"] == "ok"), key=lambda a: (a["omr"], a["id"]))[:n]


def comparator(study: str, table: list[dict]) -> dict:
    if study == "extension":
        return json.loads(frozen_path("development").read_text())["comparator"]
    return table[0]


def finalists(study: str, methods: list[str]) -> tuple[dict, dict]:
    """The three best rules of every run with their validation scores, and the finalist of every run."""
    s, policy = STUDIES[study].validation(), STUDIES[study].policy
    entries = [(m, run, a) for m in methods for run, d in archives(study, m) for a in best(d["attempts"], TOP)]
    scores = s.measure([policy(a["rule"]) for _, _, a in entries])
    validated: dict[str, dict[str, list[dict]]] = {}
    for (m, run, a), x in zip(entries, scores):
        validated.setdefault(m, {}).setdefault(str(run), []).append(
            {"id": a["id"], "rule": a["rule"], "development": a["omr"], "validation": x.omr, "validation_bmr": x.bmr})
    return validated, {m: {r: min(v, key=lambda e: (e["validation"], e["id"])) for r, v in by_run.items()}
                       for m, by_run in validated.items()}


def select(study: str) -> dict:
    there = {d: len(list((ROOT / "results" / study / d).glob("run-*.json"))) for d in STUDIES[study].runs}
    if there != STUDIES[study].runs:
        raise SystemExit(f"runs found: {there}, planned: {STUDIES[study].runs}")
    s = STUDIES[study].validation()
    baselines = s.measure(ESTABLISHED)
    validated, runs = finalists(study, list(STUDIES[study].methods))

    def champion(m: str) -> dict:
        r, e = min(runs[m].items(), key=lambda kv: (kv[1]["validation"], int(kv[0])))
        return {"method": m, "run": int(r), **e}

    table = sorted(({"name": p.name, "kind": p.kind, "args": p.args, "validation": x.omr, "validation_bmr": x.bmr}
                    for p, x in zip(ESTABLISHED, baselines)), key=lambda e: e["validation"])
    return {"study": study, "validation_suite": s.describe(),
            "candidate": min((champion(m) for m in CANDIDATES if m in runs), key=lambda e: e["validation"]),
            "comparator": comparator(study, table),
            "best_of_method": {m: champion(m) for m in runs}, "baselines": table, "runs": runs, "validated": validated}


def dump(d: dict) -> str:
    """Two levels of indentation, then one line per item."""
    def value(x, depth):
        if depth and isinstance(x, dict) and x:
            pad = " " * (3 - depth)
            return "{\n" + ",\n".join(f"{pad}{json.dumps(k)}: {value(v, depth - 1)}" for k, v in x.items()) + "\n" + pad[1:] + "}"
        return json.dumps(x, ensure_ascii=False)
    return value(d, 2) + "\n"


def show(runs: dict[str, dict[str, dict]]) -> None:
    for m, by_run in runs.items():
        v = sorted(by_run.values(), key=lambda e: e["validation"])
        print(f"{m:16} {len(v):3} runs  validation: best {v[0]['validation']:.5f}  median {statistics.median(e['validation'] for e in v):.5f}"
              f"  worst {v[-1]['validation']:.5f}   {v[0]['rule']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(STUDIES))
    ap.add_argument("--look", nargs="+", metavar="METHOD")
    a = ap.parse_args()
    if a.look:
        return show(finalists(a.study, a.look)[1])
    d = select(a.study)
    out = frozen_path(a.study)
    out.parent.mkdir(exist_ok=True)
    out.write_text(dump(d))
    show(d["runs"])
    print("comparator: ", d["comparator"]["name"], f"{d['comparator']['validation']:.5f}")
    print("candidate:  ", d["candidate"]["rule"], f"{d['candidate']['validation']:.5f}  (run {d['candidate']['run']}, #{d['candidate']['id']})")
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
