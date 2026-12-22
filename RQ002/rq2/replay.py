"""Replay saved search archives without any model call and compare every number.

    python -m rq2.replay results/pilot/*/run-*.json
    python -m rq2.replay results/extension/*/run-*.json

Scores all rules of an archive again and checks misses, missed bytes, decision hashes and
which attempts were wasted. After a change to the engine that alters no decision,
`--update` writes the new engine id and CPU times into archives that pass.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import engine, programs, search

FIELDS = ("rpn", "nodes", "status", "same_as", "omr", "bmr", "signature", "misses", "missed_bytes")


def replay(path: Path, update: bool = False) -> list[str]:
    """Differences between the archive and a fresh evaluation; empty if none."""
    saved = json.loads(path.read_text())
    extension = saved["attempts"][0]["rule"].startswith("priority:")
    name = "pilot" if saved["suite"]["name"].startswith("pilot") else "development"
    s = search.SUITES[name](1 if extension else saved["seed"])  # programs draw no random samples
    if not update and (saved["suite"]["id"], saved["suite"]["seed"]) != (s.id, s.seed):
        return [f"other suite, engine or seed: {saved['suite']['id']} is now {s.id}"]
    run = (programs.Run if extension else search.Run)(saved["method"], saved["seed"], s)
    rounds = max(a["round"] for a in saved["attempts"])
    for r in range(1, rounds + 1):
        run.spend([{"rule": a["rule"], "how": a["how"]} for a in saved["attempts"] if a["round"] == r],
                  budget=len(saved["attempts"]))
    out = []
    for old, new in zip(saved["attempts"], run.attempts, strict=True):
        out += [f"#{old['id']} {k}: {old.get(k)} is now {new.get(k)}" for k in FIELDS if old.get(k) != new.get(k)]
        if "cpu_seconds" in old and "cpu_seconds" in new:
            old["cpu_seconds"] = new["cpu_seconds"]
    if update and not out:
        saved["suite"] = s.describe()
        path.write_text(search.dump(saved))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archives", nargs="+", type=Path)
    ap.add_argument("--update", action="store_true")
    a = ap.parse_args()
    engine.build()
    bad = 0
    for p in a.archives:
        diff = replay(p, a.update)
        bad += bool(diff)
        for line in diff[:5]:
            print(f"{p}: {line}")
    print(f"{len(a.archives) - bad} of {len(a.archives)} archives reproduced exactly")
    raise SystemExit(bad > 0)


if __name__ == "__main__":
    main()
