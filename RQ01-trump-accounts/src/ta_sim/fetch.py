"""Download the public source files used to build data/processed/.

Only needed for ``python run_all.py --rebuild-data``. The committed extracts in
data/processed/ are enough to reproduce every table and figure offline.

Each download is checked against the SHA-256 recorded on the retrieval date.
Statistical agencies revise files, so a mismatch is reported, not hidden: the
run stops unless ``--accept-revised-data`` is given.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "raw_manifest.json"

FED = "https://www.federalreserve.gov/econres/files/"
SIPP = "https://www2.census.gov/programs-surveys/sipp/data/datasets/"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
SOURCES = {
    **{f"scf{y}s.zip": f"{FED}scf{y}s.zip" for y in (2016, 2019, 2022, 2025)},
    **{f"scfp{y}s.zip": f"{FED}scfp{y}s.zip" for y in (2016, 2019, 2022, 2025)},
    **{f"scf{y}rw1s.zip": f"{FED}scf{y}rw1s.zip" for y in (2022, 2025)},
    "pu2024_csv.zip": f"{SIPP}2024/pu2024_csv.zip",
    "pu2025_csv.zip": f"{SIPP}2025/pu2025_csv.zip",
    "ff_monthly.zip": "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip",
    "CPIAUCNS.csv": f"{FRED}CPIAUCNS",
    "GS10.csv": f"{FRED}GS10",
    "LTGOVTBD.csv": f"{FRED}LTGOVTBD",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _get(item: tuple[str, str]) -> tuple[str, str]:
    name, url = item
    out = RAW / name
    if not out.exists():
        # curl honors the usual proxy and CA environment variables
        part = out.with_name(out.name + ".part")
        subprocess.run(["curl", "-sSfL", "--retry", "3", "-m", "600", "-o", str(part), url], check=True)
        part.rename(out)  # a broken download is never mistaken for a revised file
    return name, sha256(out)


def fetch(accept_revised: bool = False) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    known = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    with ThreadPoolExecutor(4) as pool:
        got = dict(pool.map(_get, SOURCES.items()))
    changed = [n for n, h in got.items() if n in known and known[n]["sha256"] != h]
    if changed and not accept_revised:
        raise SystemExit(
            f"Source files changed since retrieval: {changed}. Rerun with --accept-revised-data "
            "to rebuild from the revised files (results may then differ from the committed ones)."
        )
    if not known:
        MANIFEST.write_text(json.dumps(
            {n: {"url": SOURCES[n], "sha256": h, "bytes": (RAW / n).stat().st_size} for n, h in sorted(got.items())},
            indent=1) + "\n")


def unzip_member(zip_name: str, suffix: str) -> Path:
    """Extract the single member with this suffix and return its path."""
    dest = RAW / zip_name.removesuffix(".zip")
    with zipfile.ZipFile(RAW / zip_name) as z:
        member = next(m for m in z.namelist() if m.lower().endswith(suffix))
        out = dest / Path(member).name
        if not out.exists():
            dest.mkdir(parents=True, exist_ok=True)
            z.extract(member, dest)
    return out
