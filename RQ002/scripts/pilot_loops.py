"""Is the pilot's winner a general idea or tuned to the pilot's loop?

    python scripts/pilot_loops.py

The pilot has one loop, over 65 objects of 1 KiB in a 64 KiB cache. This replays loops of other
lengths with the frozen pilot candidate and the usual baselines. Writes results/pilot/loops.md.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, report, select, traces  # noqa: E402

LENGTHS = (55, 58, 60, 62, 65, 70, 80, 100, 128, 132, 160, 200, 300)
SEEDS = range(1, 11)
REQUESTS = 20_000


def main() -> None:
    frozen = json.loads(select.frozen_path("pilot").read_text())
    named = {p.name: p for p in select.ESTABLISHED}
    policies = {"candidate": engine.rule(frozen["candidate"]["rule"])} | {n: named[n] for n in ("LRU-SP", "Random", "LRU", "S3-FIFO", "ARC", "GDSF")}
    rows = []
    with tempfile.TemporaryDirectory() as d:
        files = {n: traces.write(Path(d) / f"loop-{n}.rqt", [i % n for i in range(REQUESTS)], [1024] * REQUESTS) for n in LENGTHS}
        jobs = [(n, p, s) for n in LENGTHS for p in policies for s in (SEEDS if policies[p].randomised else [1])]
        out = engine.run([engine.Job(str(files[n]), policies[p], traces.PILOT_BUDGET, 0, 0, True, s) for n, p, s in jobs])
        omr: dict = {}
        for (n, p, _), r in zip(jobs, out):
            omr.setdefault((n, p), []).append(r.misses / r.requests)
        residents = out[0].peak_objects
    mean = {k: sum(v) / len(v) for k, v in omr.items()}
    for n in LENGTHS:
        rows.append([n, *(report.pct(mean[n, p], 1) for p in policies)])
    text = ["# Loops of other lengths", "", "Written by `python scripts/pilot_loops.py`. Object miss ratio in percent, 1 KiB objects, 64 KiB with",
            f"metadata, {REQUESTS:,} requests, sampled policies averaged over {len(SEEDS)} seeds. The search only ever saw the loop over 65 objects.", "",
            f"The candidate is `{frozen['candidate']['rule']}`.", "",
            report.table(["loop length", *policies], rows), ""]
    (engine.ROOT / "results" / "pilot" / "loops.md").write_text("\n".join(text))
    print("\n".join(text), residents)


if __name__ == "__main__":
    main()
