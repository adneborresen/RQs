"""Repeat the whole pilot and compare every number with the stored results.

    python -m rq2.pilot

1. Writes the synthetic traces.
2. Runs the random and the two evolutionary searches again from their seeds.
3. Replays the stored proposals of the language model. No model is called.
4. Repeats validation, selection and the final test, and writes the report.

Stored scores, tables and the text of the report must come out identical. CPU times and figures
are not compared.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import engine, final, replay, report, search, select

ROOT = engine.ROOT
FOLDER = ROOT / "results" / "pilot"


def main() -> None:
    engine.build()
    bad = []
    for m in search.GENERATORS:
        paths = sorted((FOLDER / m).glob("run-*.json"))
        for p in paths:
            old = json.loads(p.read_text())
            new = search.search(m, old["seed"], search.SUITES["pilot"](old["seed"]), None).attempts
            if [[a.get(k) for k in replay.FIELDS] for a in old["attempts"]] != [[a.get(k) for k in replay.FIELDS] for a in new]:
                bad.append(p)
        print(f"{m}: {len(paths)} searches repeated from their seeds", flush=True)
    stored = sorted(p for m in ("llm-guided", "llm-no-feedback") for p in (FOLDER / m).glob("run-*.json"))
    bad += [p for p in stored if replay.replay(p)]
    print(f"language model: {len(stored)} runs replayed from stored proposals", flush=True)
    if json.loads(select.dump(select.select("pilot"))) != final.load("pilot"):
        bad.append(select.frozen_path("pilot"))
    for name, make in final.TEST["pilot"].items():
        saved, new = json.loads((FOLDER / "test" / f"{name}.json").read_text()), json.loads(json.dumps(final.measure(make(), "pilot")))
        if any(saved[k] != new[k] for k in new):
            bad.append(FOLDER / "test" / f"{name}.json")
    texts = [FOLDER / n for n in ("report.md", "traces.csv", "runs.csv")]
    before = [p.read_text() for p in texts]
    report.build("pilot")
    bad += [p for p, old in zip(texts, before) if p.read_text() != old]
    print("wrote results/pilot/report.md")
    print("everything is identical to the stored results" if not bad else "\n".join(f"DIFFERENT: {Path(p).relative_to(ROOT)}" for p in bad))
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
