"""Reproduce every table, figure and README number of this study: python run_all.py

Order: unit tests, all experiments, comparison with the committed tables, figures, README tables, the same for the
two follow-ups, tests of the outputs, run log. Options:

  --rebuild-data          download the public source files again (about 300 MB) and rebuild data/processed/
  --accept-revised-data   go on if an agency has revised a source file since 21 December 2026
"""
from __future__ import annotations

import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")  # one thread per worker process; the pipeline starts four

import argparse
import io
import platform
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import numpy as np
import pandas as pd

import followups
from ta_sim import figures, pipeline, report

PACKAGES = ("numpy", "pandas", "scipy", "matplotlib", "PyYAML", "pytest")
TOLERANCE = 1e-3  # relative difference up to which a number counts as reproduced
OUTPUT_TESTS = ("tests/test_outputs.py", "tests/test_followups.py")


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


def committed(out: Path) -> tuple[dict[str, pd.DataFrame], str]:
    """The tables of the last commit, so that a second run is not compared with the first; without git, those on disk."""
    try:
        archive = subprocess.run(["git", "archive", "HEAD", str(out.relative_to(ROOT))], cwd=ROOT, capture_output=True, check=True).stdout
        with tempfile.TemporaryDirectory() as tmp:
            tarfile.open(fileobj=io.BytesIO(archive)).extractall(tmp, filter="data")
            return pipeline.read(Path(tmp) / out.relative_to(ROOT)), "the last commit"
    except (OSError, subprocess.CalledProcessError):
        return pipeline.read(out), "the files on disk before this run"


def compare(old: dict[str, pd.DataFrame], new: dict[str, pd.DataFrame]) -> tuple[bool, list[str]]:
    """Whether two sets of tables agree to within TOLERANCE, and the differences found."""
    out = [f"{name}: only in the {'old' if name in old else 'new'} tables" for name in sorted(old.keys() ^ new.keys())]
    largest = (0.0, "")
    for name in sorted(old.keys() & new.keys()):
        a, b = old[name], new[name]
        if list(a) != list(b) or len(a) != len(b):
            out.append(f"{name}: different rows or columns")
            continue
        for col in a:
            x, y = a[col], b[col]
            if pd.api.types.is_float_dtype(x) or pd.api.types.is_float_dtype(y):
                if (x.isna() != y.isna()).any():
                    out.append(f"{name}.{col}: a number is missing in one of the two")
                # differences below a hundredth of a cent or of a percentage point are rounding, not results
                apart = ((x - y).abs() / np.maximum(np.maximum(x.abs(), y.abs()), 1e-4)).fillna(0)
                largest = max(largest, (float(apart.max()) if len(apart) else 0.0, f"{name}.{col}"))
            elif not x.astype(str).equals(y.astype(str)):
                out.append(f"{name}.{col}: different text")
    return not out and largest[0] <= TOLERANCE, [f"largest relative difference in any number: {largest[0]:.1e}" + (f" ({largest[1]})" if largest[0] else ""), *out]


def update(tables: dict[str, pd.DataFrame], out: Path, log) -> tuple[dict[str, pd.DataFrame], bool]:
    """Write the tables, log how they differ from the committed ones, and say whether they agree."""
    before, where = committed(out)
    pipeline.write(tables, out)
    after = pipeline.read(out)  # figures and texts use the files, not memory
    same, lines = compare(before, after)
    log(f"{len(after)} tables written to {out.relative_to(ROOT)}/ and compared with {where}")
    for line in lines:
        log(line)
    return after, same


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
    log(f"tests of the model: {tests(*(f'--ignore={path}' for path in OUTPUT_TESTS))}")
    after, same = update(pipeline.run_all(log), pipeline.OUT, log)
    figures.draw(after)
    report.update(after, report.README, report.TABLES)
    report.update(after, report.RESULTS, report.MORE)
    log(f"{len(figures.ALL)} figures, {len(report.TABLES)} tables in README.md and {len(report.MORE)} in docs/RESULTS.md redrawn from outputs/")
    for name, model in followups.MODELS.items():
        after, also = update(model.run(), model.HERE / "outputs", log)
        same &= also
        model.draw(after)
        report.update(after, model.HERE / "README.md", model.TABLES)
    log(f"tests of outputs, follow-ups and README files: {tests(*OUTPUT_TESTS)}")
    log("reproduced: every number agrees with the committed tables" if same else "NOT REPRODUCED: some results differ from the committed tables, see above")
    log(f"finished in {time.perf_counter() - start:.0f} s")

    head = ["# Run log", "", "Written by `run_all.py`. Shows the last complete run; times differ between machines.", "",
            f"- Command: `python run_all.py{' --rebuild-data' * opt.rebuild_data}{' --accept-revised-data' * opt.accept_revised_data}`",
            f"- Finished: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
            f"- Python {platform.python_version()}, {', '.join(f'{p} {version(p)}' for p in PACKAGES)}; {platform.system()} {platform.machine()}, {os.cpu_count()} CPUs", "",
            "## Checks", ""]
    (pipeline.OUT / "run_log.md").write_text("\n".join(head + lines) + "\n")
    if not same:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
