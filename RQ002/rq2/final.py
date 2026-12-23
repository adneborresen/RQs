"""Replay frozen finalists on test traffic and save raw counts.

    python -m rq2.final pilot
    python -m rq2.final development
    python -m rq2.final extension
    python -m rq2.final smaller

Reads frozen/*.json and nothing else about the search. The files have to be committed
first, so that git shows the finalists were fixed before the test traffic was opened. The
commit is stored with the results. Tables are made later, by rq2.report. If results are already
stored, every count is compared with them and nothing is overwritten.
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
        "development": {"twitter": lambda: suites.twitter("test"), "transfer": lambda: suites.split("transfer")},
        "extension": {"reserve": lambda: suites.split("reserve")}}
TEST["smaller"] = TEST["development"]  # opened long before, see docs/SMALLER_MODEL.md
# Every study replays the finalists it needs from these files.
NEEDS = {"pilot": ("pilot",), "development": ("development", "tuned"), "extension": ("extension", "development", "tuned", "tuned-extension"), "smaller": ("smaller",)}


def frozen_commits(study: str) -> dict[str, str] | None:
    """The commits that fixed the finalists; refuses to go on if one is missing or changed."""
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)  # noqa: E731
    if git("rev-parse").returncode:
        print("not a git checkout: cannot check when the finalists were frozen")
        return None
    out = {}
    for name in NEEDS[study]:
        path = str(select.frozen_path(name).relative_to(ROOT))
        out[name] = git("log", "-1", "--format=%H", "--", path).stdout.strip()
        if not out[name] or git("status", "--porcelain", "--", path).stdout.strip():
            raise SystemExit(f"{path} is not committed. Commit the finalists before opening the test traffic.")
    return out


def load(name: str) -> dict:
    return json.loads(select.frozen_path(name).read_text())


def policies(study: str) -> dict[str, engine.Policy]:
    """label -> policy, for everything that is reported with all seeds."""
    frozen, policy = load(study), select.STUDIES[study].policy
    out = {"candidate": policy(frozen["candidate"]["rule"])}
    for m, c in frozen["best_of_method"].items():
        if not select.STUDIES[study].partial(m):  # those are compared as search runs only
            out[f"best of {m}"] = policy(c["rule"])
    if study == "extension":
        out["candidate of the main study"] = engine.rule(load("development")["candidate"]["rule"])
    for name in (n for n in NEEDS[study] if n.startswith("tuned")):
        for family, d in load(name)["families"].items():
            out[f"tuned {family}"] = engine.Policy(*(d["winner"][k] for k in ("name", "kind", "args")))
    out |= {p.name: p for p in select.ESTABLISHED}
    out["(oracle) farthest reuse, 8 samples"] = engine.Policy("oracle", "oracle", "8|dist")
    out["(oracle) reuse distance x size, 8 samples"] = engine.Policy("oracle", "oracle", "8|size")
    return out


def row(p: engine.Policy, scores: dict[int, suites.Score]) -> dict:
    return {"kind": p.kind, "args": p.args,
            "misses": {str(k): list(x.misses) for k, x in scores.items()},
            "missed_bytes": {str(k): list(x.missed_bytes) for k, x in scores.items()},
            "signature": {str(k): x.signature for k, x in scores.items()}}


def measure(s: suites.Suite, study: str) -> dict:
    policy = select.STUDIES[study].policy
    main_, runs = policies(study), {(m, r): policy(e["rule"]) for m, by in load(study)["runs"].items() for r, e in by.items()}
    by_seed = {k: s.measure(list(main_.values()), seed=k) for k in SEEDS}
    out = {"suite": s.describe(), "seeds": list(SEEDS), "requests": list(by_seed[SEEDS[0]][0].requests),
           "bytes": list(by_seed[SEEDS[0]][0].bytes), "policies": {}, "runs": {}}
    for i, (label, p) in enumerate(main_.items()):
        used = SEEDS if p.randomised else SEEDS[:1]
        out["policies"][label] = row(p, {k: by_seed[k][i] for k in used})
    for ((m, r), p), x in zip(runs.items(), s.measure(list(runs.values()), seed=SEEDS[0])):
        out["runs"].setdefault(m, {})[r] = row(p, {SEEDS[0]: x})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(TEST))
    ap.add_argument("--suites", nargs="*", help="default: all test suites of the study")
    a = ap.parse_args()
    engine.build()
    commits = frozen_commits(a.study)
    for name, make in TEST[a.study].items():
        if a.suites and name not in a.suites:
            continue
        t = time.time()
        d = {"study": a.study, "test": name, "frozen_commits": commits, **measure(make(), a.study)}
        out = ROOT / "results" / a.study / "test" / f"{name}.json"
        print(f"{name}: {len(d['suite']['cells'])} replays per policy, {len(d['policies'])} policies, "
              f"{sum(map(len, d['runs'].values()))} finalists of single runs, {time.time() - t:.0f}s")
        if out.exists():
            old, new = json.loads(out.read_text()), json.loads(json.dumps(d))
            if changed := [k for k in new if k != "frozen_commits" and old.get(k) != new[k]]:
                raise SystemExit(f"DIFFERENT from {out.relative_to(ROOT)} in {', '.join(changed)}")
            print(f"every count is identical to {out.relative_to(ROOT)}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(select.dump(d))
        print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
