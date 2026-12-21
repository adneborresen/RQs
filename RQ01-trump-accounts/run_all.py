"""Reproduce every table, figure and README number of this study: python run_all.py

Order: unit tests, all experiments, comparison with the committed tables, figures, README tables, tests of the
outputs, run log. Options:

  --rebuild-data          download the public source files again (about 300 MB) and rebuild data/processed/
  --accept-revised-data   go on if an agency has revised a source file since 21 December 2026
"""
from __future__ import annotations

import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")  # one thread per worker process; the pipeline starts four

import argparse
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd

from ta_sim import figures, pipeline, report

PACKAGES = ("numpy", "pandas", "scipy", "matplotlib", "PyYAML", "pytest")


def tests(*args: str) -> str:
    """Run pytest and return its summary line. Any failure stops the run."""
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", *args], cwd=ROOT, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(run.stdout + run.stderr)
    return run.stdout.strip().splitlines()[-1]


def rebuild_data(accept_revised: bool) -> None:
    from ta_sim import build_markets, build_scf, build_scf_errors, build_sipp
    from ta_sim.fetch import fetch
    from ta_sim.setup import load_config
    fetch(accept_revised)
    build_markets.main()
    build_scf.main()
    build_scf_errors.main(load_config())
    build_sipp.main()


def compare(old: dict[str, pd.DataFrame], new: dict[str, pd.DataFrame]) -> list[str]:
    """Differences between the committed tables and the ones just computed, largest first."""
    out = [f"{name}: only in {'the committed' if name in old else 'the new'} tables" for name in sorted(old.keys() ^ new.keys())]
    largest = (0.0, "")
    for name in sorted(old.keys() & new.keys()):
        a, b = old[name], new[name]
        if list(a) != list(b) or len(a) != len(b):
            out.append(f"{name}: different rows or columns")
            continue
        for col in a:
            x, y = a[col], b[col]
            if pd.api.types.is_float_dtype(x) or pd.api.types.is_float_dtype(y):
                # differences below a hundredth of a cent or of a percentage point are rounding, not results
                apart = np.where(x.isna() & y.isna(), 0, (x - y).abs() / np.maximum(np.maximum(x.abs(), y.abs()), 1e-4))
                largest = max(largest, (float(np.max(apart, initial=0)), f"{name}.{col}"))
            elif not x.astype(str).equals(y.astype(str)):
                out.append(f"{name}.{col}: different text")
    return [f"largest relative difference in any number: {largest[0]:.1e}" + (f" ({largest[1]})" if largest[0] else ""), *out]


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--rebuild-data", action="store_true")
    args.add_argument("--accept-revised-data", action="store_true")
    opt = args.parse_args()
    start, lines = time.perf_counter(), []

    def log(text: str) -> None:
        print(text, flush=True)
        lines.append(f"- {text.strip()}")

    if opt.rebuild_data:
        rebuild_data(opt.accept_revised_data)
        log("data/processed/ rebuilt from the original files; checksums " + ("not enforced" if opt.accept_revised_data else "match data/raw_manifest.json"))
    log(f"tests of the model: {tests('--ignore=tests/test_outputs.py')}")
    before = pipeline.read()
    pipeline.write(pipeline.run_all(log))
    after = pipeline.read()
    log(f"{len(after)} tables written to outputs/")
    for line in compare(before, after) if before else ["no committed tables to compare with"]:
        log(line)
    figures.draw(after)
    report.update_readme(after)
    log(f"{len(figures.ALL)} figures and {len(report.TABLES)} README tables redrawn from outputs/")
    log(f"tests of outputs and README: {tests('tests/test_outputs.py')}")
    log(f"finished in {time.perf_counter() - start:.0f} s")

    head = ["# Run log", "", "Written by `run_all.py`. Shows the last complete run; times differ between machines.", "",
            f"- Command: `python run_all.py{' --rebuild-data' * opt.rebuild_data}{' --accept-revised-data' * opt.accept_revised_data}`",
            f"- Finished: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
            f"- Python {platform.python_version()}, {', '.join(f'{p} {version(p)}' for p in PACKAGES)}; {platform.system()} {platform.machine()}, {os.cpu_count()} CPUs", "",
            "## Checks", ""]
    (pipeline.OUT / "run_log.md").write_text("\n".join(head + lines) + "\n")


if __name__ == "__main__":
    main()
