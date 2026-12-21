"""Children under 18 in the SIPP -> data/processed/sipp_children.csv.gz

The SIPP records the beneficiary's person number for each 529/Coverdell account, so balances can be
attached to a specific child. It is the check on the SCF, which only observes household totals.

Limits: only the first three accounts per household are detailed; high values are top-coded (the Census
Bureau substitutes the mean of the top-coded values); accounts owned by someone outside the household,
such as a grandparent, are covered only if the respondent reports them.
"""
from __future__ import annotations

import json
import zipfile

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv

from .fetch import RAW, ROOT

OUT = ROOT / "data" / "processed"
YEARS = (2024, 2025)  # survey years; balances are at 31 December of the previous year
TEXT = ("SSUID", "SHHADID")
COLS = [*TEXT, "PNUM", "SPANEL", "MONTHCODE", "WPFINWGT", "TAGE", "ECITIZEN", "TFTOTINC", "TESAV_NUM",
        *(f"EESAV{i}BENEF" for i in (1, 2, 3)), *(f"TESAV{i}VAL" for i in (1, 2, 3)),
        *(f"AESAV{i}VAL" for i in (1, 2, 3))]


def load_year(year: int) -> pd.DataFrame:
    """Stream the 3 GB csv from inside the zip and keep children only."""
    types = {c: (pa.string() if c in TEXT else pa.float64()) for c in COLS}
    kept = []
    with zipfile.ZipFile(RAW / f"pu{year}_csv.zip") as z, z.open(z.namelist()[0]) as fh:
        reader = pacsv.open_csv(
            fh, parse_options=pacsv.ParseOptions(delimiter="|"),
            convert_options=pacsv.ConvertOptions(include_columns=COLS, column_types=types),
            read_options=pacsv.ReadOptions(block_size=1 << 25))
        for batch in reader:
            b = batch.to_pandas()
            kept.append(b[b.TAGE < 18])
    d = pd.concat(kept, ignore_index=True)
    person = ["SSUID", "PNUM"]
    income = d.groupby(person).TFTOTINC.mean().mul(12).rename("famincome")
    dec = d[d.MONTHCODE == 12].drop_duplicates(person).merge(income, on=person)

    balance, accounts, imputed = np.zeros(len(dec)), np.zeros(len(dec)), np.zeros(len(dec), bool)
    for i in (1, 2, 3):
        mine = (dec[f"EESAV{i}BENEF"] == dec.PNUM).values
        balance += np.where(mine, dec[f"TESAV{i}VAL"].fillna(0), 0)
        accounts += mine
        imputed |= mine & (dec[f"AESAV{i}VAL"] != 1).values
    return pd.DataFrame({
        "year": year, "panel": dec.SPANEL.astype(int),
        "household": pd.factorize(dec.SSUID + dec.SHHADID)[0], "age": dec.TAGE.astype(int),
        "weight": dec.WPFINWGT.round(2), "citizen": (dec.ECITIZEN == 1).astype(int),
        "famincome": dec.famincome.round(0).astype("int64"), "edu_balance": balance.round(0).astype("int64"),
        "edu_accounts": accounts.astype(int), "balance_imputed": imputed.astype(int),
        "hh_accounts": dec.TESAV_NUM.fillna(0).astype(int),
    })


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.concat([load_year(y) for y in YEARS], ignore_index=True)
    df.to_csv(OUT / "sipp_children.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    print("sipp_children.csv.gz:", json.dumps(df.groupby("year").size().to_dict()))


if __name__ == "__main__":
    main()
