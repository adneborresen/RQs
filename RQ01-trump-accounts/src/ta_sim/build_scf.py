"""SCF families with resident children -> data/processed/scf_families.csv.gz

One row per family x implicate, waves 2016, 2019, 2022 and 2025. Account balances come from the full
public file and are nominal at the survey date; baseline.py converts them to the study's price base.
Income, usual income and net worth come from the summary extract and are already in 2025 dollars.

What the public file does and does not show
-------------------------------------------
* Account type 2 merges Coverdell, 529 AND health savings accounts (codes 3 and 7 are combined with
  code 2 in the public data). `edu_inv` keeps only accounts reported as invested at least partly in
  stocks or mutual funds, which removes cash-like HSAs. This rule was chosen because it reproduces the
  child-level ownership shares in the SIPP, where 529/Coverdell accounts are separately identified.
  `edu_all` keeps every type 2 account (upper bound).
* Children's ages are banded in the public data: 0-3, 4-6, 7-12, 13-17, 18-25.
* `childsav` is deposit accounts titled to a child alone; `childjoint` is titled jointly with a child.
* Custodial brokerage accounts, savings bonds and trusts are not identified as belonging to a child.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .fetch import RAW, ROOT, unzip_member

OUT = ROOT / "data" / "processed"
WAVES = (2016, 2019, 2022, 2025)
REL = "x108 x114 x120 x126 x132 x202 x208 x214 x220 x226".split()
AGE = "x110 x116 x122 x128 x134 x204 x210 x216 x222 x228".split()
AMT = "x3730 x3736 x3742 x3748 x3754 x3760".split()
OWN = "x3731 x3737 x3743 x3749 x3755 x3761".split()
TYP = "x3732 x3738 x3744 x3750 x3756 x3762".split()
INV = "x7074 x7077 x7080 x7083 x7086 x7089".split()
PCT = "x7075 x7078 x7081 x7084 x7087 x7090".split()
OWN_CHILD = (4, 13, 36)  # child of respondent/spouse, as in the Fed's KIDS variable
BANDS = {"k0_3": 3, "k4_6": 6, "k7_12": 12, "k13_17": 17, "k18_25": 25}


def load_wave(year: int) -> pd.DataFrame:
    yy = str(year)[2:]
    full = pd.read_stata(
        unzip_member(f"scf{year}s.zip", ".dta"), convert_categoricals=False,
        columns=["yy1", "y1", "x5729", "x7362", "x7001"] + REL + AGE + AMT + OWN + TYP + INV + PCT,
    )
    summ = pd.read_stata(
        unzip_member(f"scfp{year}s.zip", ".dta"),
        columns=["yy1", "y1", "wgt", "income", "norminc", "networth", "fin", "married", "edcl", "age"],
    )
    d = full.merge(summ, on=["yy1", "y1"], validate="one_to_one")
    rel, age = d[REL].values, d[AGE].values
    for name, code in BANDS.items():
        d[name] = (np.isin(rel, OWN_CHILD) & (age == code)).sum(1)

    amt, typ = d[AMT].clip(lower=0).values, d[TYP].values
    own, inv, pct = d[OWN].values, d[INV].values, d[PCT].values
    edu, invested = typ == 2, np.isin(inv, (1, 3, 30, -7))
    share = np.select([inv == 1, np.isin(inv, (3, 30))], [1.0, np.clip(pct, 0, None) / 1e4], 0.0)
    d["edu_all"] = (amt * edu).sum(1)
    d["edu_inv"] = (amt * (edu & invested)).sum(1)
    d["edu_inv_equity"] = (amt * (edu & invested) * share).sum(1)
    d["childsav"] = (amt * (~edu & (own == 5))).sum(1)
    d["childjoint"] = (amt * (~edu & (own == 6))).sum(1)

    d["wave"], d["implicate"], d["family"] = year, d.y1 % 10, d.yy1
    keep = d[list(BANDS)[:4]].sum(axis=1) > 0
    cols = ["wave", "family", "implicate", "wgt", "income", "norminc", "networth", "married", "edcl", "age",
            *BANDS, "edu_all", "edu_inv", "edu_inv_equity", "childsav", "childjoint"]
    return d.loc[keep, cols]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.concat([load_wave(y) for y in WAVES], ignore_index=True)
    assert (df.groupby(["wave", "family"]).size() == 5).all(), "every family must have five implicates"
    df["wgt"] = df.wgt.round(4)
    money = ["income", "norminc", "networth", "edu_all", "edu_inv", "edu_inv_equity", "childsav", "childjoint"]
    df[money] = df[money].round(0)
    df.astype({c: "int64" for c in df.columns if c != "wgt"}).to_csv(
        OUT / "scf_families.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    print("scf_families.csv.gz:", df.groupby("wave").family.nunique().to_dict())


if __name__ == "__main__":
    main()
