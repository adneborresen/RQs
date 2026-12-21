"""Replay frozen finalists on test traffic and save raw counts.

    python -m rq2.final pilot
    python -m rq2.final development

Reads frozen/<study>.json and nothing else about the search. The file has to be committed
first, so that git shows the finalists were fixed before the test traffic was opened. The
commit is stored with the results. Tables are made later, by rq2.report.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time

from . import engine, select, suite as suites

ROOT = engine.ROOT
SEEDS = (201, 202, 203, 204, 205)  # sampling seeds; the finalist of each run uses the first only
TEST = {"pilot": {"synthetic": lambda: suites.pilot("test")},
        "development": {"twitter": lambda: suites.twitter("test"), "transfer": lambda: suites.split("transfer")}}


def frozen_commit(study: str) -> str | None:
    """The commit that fixed the finalists; refuses to go on if they are not committed."""
    path = select.frozen_path(study).relative_to(ROOT)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)  # noqa: E731
    if git("rev-parse").returncode:
        print("not a git checkout: cannot check when the finalists were frozen")
        return None
    if git("status", "--porcelain", "--", str(path)).stdout.strip():
        raise SystemExit(f"{path} has uncommitted changes. Commit the finalists before opening the test traffic.")
    return git("log", "-1", "--format=%H", "--", str(path)).stdout.strip()


def policies(frozen: dict) -> dict[str, engine.Policy]:
    """label -> policy, for everything that is reported with all seeds."""
    out = {"candidate": engine.rule(frozen["candidate"]["rule"])}
    for m, c in frozen["best_of_method"].items():
        out[f"best of {m}"] = engine.rule(c["rule"])
    out |= {p.name: p for p in select.ESTABLISHED}
    out["(oracle) farthest reuse, 8 samples"] = engine.Policy("oracle", "oracle", "8|dist")
    out["(oracle) reuse distance x size, 8 samples"] = engine.Policy("oracle", "oracle", "8|size")
    return out


def row(p: engine.Policy, scores: dict[int, suites.Score]) -> dict:
    return {"kind": p.kind, "args": p.args,
            "misses": {str(k): list(x.misses) for k, x in scores.items()},
            "missed_bytes": {str(k): list(x.missed_bytes) for k, x in scores.items()},
            "signature": {str(k): x.signature for k, x in scores.items()}}


def measure(s: suites.Suite, frozen: dict) -> dict:
    main_, runs = policies(frozen), {(m, r): engine.rule(e["rule"]) for m, by in frozen["runs"].items() for r, e in by.items()}
    by_seed = {k: s.evaluate(list(main_.values()), seed=k) for k in SEEDS}
    out = {"suite": s.describe(), "seeds": list(SEEDS), "requests": list(by_seed[SEEDS[0]][0].requests),
           "bytes": list(by_seed[SEEDS[0]][0].bytes), "policies": {}, "runs": {}}
    for i, (label, p) in enumerate(main_.items()):
        used = SEEDS if p.randomised else SEEDS[:1]
        out["policies"][label] = row(p, {k: by_seed[k][i] for k in used})
    for ((m, r), p), x in zip(runs.items(), s.evaluate(list(runs.values()), seed=SEEDS[0])):
        out["runs"].setdefault(m, {})[r] = row(p, {SEEDS[0]: x})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(TEST))
    ap.add_argument("--suites", nargs="*", help="default: all test suites of the study")
    a = ap.parse_args()
    engine.build()
    commit = frozen_commit(a.study)
    frozen = json.loads(select.frozen_path(a.study).read_text())
    for name, make in TEST[a.study].items():
        if a.suites and name not in a.suites:
            continue
        t = time.time()
        d = {"study": a.study, "test": name, "frozen_commit": commit, **measure(make(), frozen)}
        out = ROOT / "results" / a.study / "test" / f"{name}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(select.dump(d))
        print(f"{name}: {len(d['suite']['cells'])} replays per policy, {len(d['policies'])} policies, "
              f"{sum(map(len, d['runs'].values()))} finalists of single runs, {time.time() - t:.0f}s -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
