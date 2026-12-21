"""Monthly real US returns and inflation, 1926-07 onward -> data/processed/market_monthly.csv.

equity  CRSP value-weighted US market total return (Ken French library, Mkt-RF + RF)
bond    10-year Treasury total return implied by monthly average yields: buy a par bond at last
        month's yield, reprice it one month later at this month's yield. Yields are LTGOVTBD
        (long-term US government bonds) to 1953-03 and GS10 from 1953-04.
bill    one-month Treasury bill return (RF)
infl    CPI-U, not seasonally adjusted. October 2025 was never published (federal shutdown);
        it is interpolated geometrically between September and November 2025.

All returns are converted to real terms here, once. Nothing downstream deflates them again.
"""
from __future__ import annotations

import io
import zipfile

import numpy as np
import pandas as pd

from .fetch import RAW, ROOT

OUT = ROOT / "data" / "processed"


def _fred(name: str) -> pd.Series:
    return pd.read_csv(RAW / f"{name}.csv", index_col=0, parse_dates=True).iloc[:, 0].astype(float)


def par_bond_return(y0: float, y1: float, maturity_years: int = 10) -> float:
    """One-month total return on a par bond bought at yield y0 and repriced at y1 (semiannual coupons)."""
    t = np.arange(1, 2 * maturity_years + 1) - 1 / 6
    disc = (1 + y1 / 2) ** (-t)
    return float((y0 / 2 * disc).sum() + disc[-1] - 1)


def build() -> pd.DataFrame:
    with zipfile.ZipFile(RAW / "ff_monthly.zip") as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    lines = [ln for ln in text.splitlines() if ln[:6].isdigit() and ln[6] == ","]
    ff = pd.read_csv(io.StringIO("\n".join(lines)), header=None, names=["ym", "mktrf", "smb", "hml", "rf"])
    ff.index = pd.to_datetime(ff.ym.astype(str), format="%Y%m")
    equity, bill = (ff.mktrf + ff.rf) / 100, ff.rf / 100

    y = pd.concat([_fred("LTGOVTBD")[:"1953-03"], _fred("GS10")]) / 100
    bond = pd.Series([par_bond_return(a, b) for a, b in zip(y.values[:-1], y.values[1:])], index=y.index[1:])

    cpi = _fred("CPIAUCNS")
    gaps = cpi.index[cpi.isna()]
    assert list(gaps.strftime("%Y-%m")) in ([], ["2025-10"]), f"unexpected CPI gaps {gaps}"
    cpi = np.exp(np.log(cpi).interpolate())
    infl = cpi.pct_change()

    df = pd.DataFrame({"equity": equity, "bond": bond, "bill": bill, "infl": infl}).dropna()
    real = df[["equity", "bond", "bill"]].add(1).div(1 + df.infl, axis=0) - 1
    real.columns = ["r_equity", "r_bond", "r_bill"]
    out = pd.concat([real, df.infl.rename("infl"), cpi.reindex(df.index).rename("cpi")], axis=1)
    out.index = out.index.strftime("%Y-%m")
    out.index.name = "month"
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = build()
    df.round({"r_equity": 6, "r_bond": 6, "r_bill": 6, "infl": 6, "cpi": 3}).to_csv(OUT / "market_monthly.csv")
    print(f"market_monthly.csv: {len(df)} months, {df.index[0]} to {df.index[-1]}")


if __name__ == "__main__":
    main()
