"""From search archives to frozen finalists. Nothing here touches test traffic.

    python -m rq2.select pilot          # or: development

1. Every run sends its three best distinct rules to validation.
2. The rule with the lowest validation miss ratio becomes that run's finalist.
3. The best validated rule of all guided runs, the session's own run included, becomes the
   overall candidate, and the best validated baseline the comparator.

The result goes to frozen/<study>.json. The test commands read nothing else.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import engine, search, suite as suites

ROOT = engine.ROOT
TOP = 3
METHODS = ("random", "gp-textbook", "gp-mixed", "llm-no-feedback", "llm-guided", "session")
CANDIDATES = ("llm-guided", "session")
VALIDATION_SEED = 101
VALIDATION = {"pilot": lambda: suites.pilot("validation"),
              "development": lambda: suites.twitter("validation", seed=VALIDATION_SEED)}
# Everything a comparator may be: the baselines of the brief, a GDSF whose sizes include
# metadata, and published scores that the rule language can express.
ESTABLISHED = [*engine.BASELINES.values(), engine.GDSF_FOOTPRINT, *engine.PUBLISHED_SCORES.values()]


def frozen_path(study: str) -> Path:
    return ROOT / "frozen" / f"{study}.json"


def archives(study: str, method: str) -> list[tuple[int, dict]]:
    """Finished runs of one method, by run number."""
    out = []
    for p in sorted((ROOT / "results" / study / method).glob("run-*.json")):
        d = json.loads(p.read_text())
        if len(d["attempts"]) != len(search.START) + search.ROUNDS * search.CHILDREN:
            raise SystemExit(f"{p} is not finished")
        out.append((d["seed"], d))
    return out


def best(attempts: list[dict], n: int) -> list[dict]:
    return sorted((a for a in attempts if a["status"] == "ok"), key=lambda a: (a["omr"], a["id"]))[:n]


def select(study: str, methods: tuple[str, ...] = METHODS) -> dict:
    s = VALIDATION[study]()
    entries = [(m, run, a) for m in methods for run, d in archives(study, m) for a in best(d["attempts"], TOP)]
    scores = s.evaluate([engine.rule(a["rule"]) for _, _, a in entries])
    baselines = s.evaluate(ESTABLISHED)
    validated: dict[str, dict[str, list[dict]]] = {}
    for (m, run, a), x in zip(entries, scores):
        validated.setdefault(m, {}).setdefault(str(run), []).append(
            {"id": a["id"], "rule": a["rule"], "development": a["omr"], "validation": x.omr, "validation_bmr": x.bmr})
    runs = {m: {r: min(v, key=lambda e: (e["validation"], e["id"])) for r, v in by_run.items()}
            for m, by_run in validated.items()}

    def champion(m: str) -> dict:
        r, e = min(runs[m].items(), key=lambda kv: (kv[1]["validation"], int(kv[0])))
        return {"method": m, "run": int(r), **e}

    table = sorted(({"name": p.name, "kind": p.kind, "args": p.args, "validation": x.omr, "validation_bmr": x.bmr}
                    for p, x in zip(ESTABLISHED, baselines)), key=lambda e: e["validation"])
    return {"study": study, "validation_suite": s.describe(),
            "candidate": min((champion(m) for m in CANDIDATES if m in runs), key=lambda e: e["validation"]),
            "comparator": table[0],
            "best_of_method": {m: champion(m) for m in runs}, "baselines": table, "runs": runs, "validated": validated}


def dump(d: dict) -> str:
    """Two levels of indentation, then one line per item."""
    def value(x, depth):
        if depth and isinstance(x, dict) and x:
            pad = " " * (3 - depth)
            return "{\n" + ",\n".join(f"{pad}{json.dumps(k)}: {value(v, depth - 1)}" for k, v in x.items()) + "\n" + pad[1:] + "}"
        return json.dumps(x, ensure_ascii=False)
    return value(d, 2) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(VALIDATION))
    a = ap.parse_args()
    d = select(a.study)
    out = frozen_path(a.study)
    out.parent.mkdir(exist_ok=True)
    out.write_text(dump(d))
    for m, c in d["best_of_method"].items():
        v = sorted(e["validation"] for e in d["runs"][m].values())
        print(f"{m:16} {len(v):3} runs  validation: best {v[0]:.5f}  median {v[len(v) // 2]:.5f}  worst {v[-1]:.5f}   {c['rule']}")
    print("comparator: ", d["comparator"]["name"], f"{d['comparator']['validation']:.5f}")
    print("candidate:  ", d["candidate"]["rule"], f"{d['candidate']['validation']:.5f}  (run {d['candidate']['run']}, #{d['candidate']['id']})")
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
