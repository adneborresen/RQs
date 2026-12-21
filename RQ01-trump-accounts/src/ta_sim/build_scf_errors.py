"""Standard errors for the SCF baseline -> data/processed/scf_baseline_errors.csv

Sampling variance: the 999 bootstrap replicate weights, applied to the first implicate, with income
fifths recomputed in every replicate. Imputation variance: spread of the estimate over the five
implicates. Combined as in the SCF codebook (Rubin's rule):

    total variance = sampling variance + (1 + 1/5) x between-implicate variance

Estimates for 2022 and 2025 are averaged; the samples are independent, so variances add. Mean assets at 18
use the central market path, so their errors describe the survey only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .baseline import fifths, scf_children
from .engine import AGES, QUINTILES, Assets, factor_tables
from .fetch import ROOT, unzip_member
from .setup import central_path, load_config, make_assets

OUT = ROOT / "data" / "processed"
WAVES = (2022, 2025)
N_REP = 999


def rubin(sampling_variance: np.ndarray, by_implicate: np.ndarray) -> np.ndarray:
    m = len(by_implicate)
    return np.sqrt(sampling_variance + (1 + 1 / m) * by_implicate.var(axis=0, ddof=1))


def statistics(income: np.ndarray, plan_edu: np.ndarray, plan_dep: np.ndarray, w: np.ndarray, at_18: tuple[float, float]) -> np.ndarray:
    """Per fifth: ownership, mean plans and mean assets at 18; then the highest-minus-lowest gaps."""
    q, out = fifths(income, w), []
    for f in (plan_edu > 0, plan_edu + plan_dep > 0, plan_edu, plan_dep, plan_edu + plan_dep, at_18[0] * plan_edu + at_18[1] * plan_dep):
        num = np.bincount(q, weights=w * f, minlength=QUINTILES)
        out.append(num / np.bincount(q, weights=w, minlength=QUINTILES))
    return np.concatenate([*out, [out[4][4] - out[4][0], out[5][4] - out[5][0]]])


NAMES = [f"{s}_q{k + 1}" for s in ("own_edu", "own_any", "plan_edu", "plan_dep", "plan_total", "assets_at_18") for k in range(QUINTILES)]
NAMES += ["plan_gap", "gap_at_18"]


def value_of_saving(cfg: dict, assets: Assets) -> tuple[float, float]:
    """Value at 18 of $1 a year from birth in education and deposit accounts, central path, mean over birth months."""
    tables = factor_tables(central_path(cfg), assets)
    return tuple(float(tables[f"C_{x}"][0, :, AGES].mean() / 12) for x in ("edu", "dep"))


def main(cfg: dict) -> None:
    assets = make_assets(cfg)
    at_18 = value_of_saving(cfg, assets)
    points, variances = [], []
    for wave in WAVES:
        d = scf_children(assets, waves=(wave,))
        arr = lambda z: (z.income.values.astype(float), z.plan_edu.values, z.plan_dep.values)
        est = np.array([statistics(*arr(z), (z.wgt * z.n_child).values, at_18) for _, z in d.groupby("implicate")])
        first = d[d.implicate == 1]
        rep = pd.read_stata(unzip_member(f"scf{wave}rw1s.zip", ".dta"))
        rep.columns = rep.columns.str.lower()
        rep = first[["family", "n_child"]].merge(rep, left_on="family", right_on="yy1", how="left", validate="one_to_one")
        wt = rep[[f"wt1b{r}" for r in range(1, N_REP + 1)]].fillna(0).values
        mm = rep[[f"mm{r}" for r in range(1, N_REP + 1)]].fillna(0).values
        w = wt * mm * rep.n_child.values[:, None]
        x = arr(first)
        reps = np.array([statistics(*(v[w[:, r] > 0] for v in x), w[w[:, r] > 0, r], at_18) for r in range(N_REP)])
        points.append(est.mean(axis=0))
        variances.append(rubin(reps.var(axis=0, ddof=1), est) ** 2)
    estimate, se = np.mean(points, axis=0), np.sqrt(np.sum(variances, axis=0)) / len(WAVES)
    out = pd.DataFrame({"statistic": NAMES, "estimate": estimate, "se": se,
                        **{f"estimate_{w}": p for w, p in zip(WAVES, points)}, **{f"se_{w}": np.sqrt(v) for w, v in zip(WAVES, variances)}})
    out.round(4).to_csv(OUT / "scf_baseline_errors.csv", index=False)
    print("scf_baseline_errors.csv written")


if __name__ == "__main__":
    main(load_config())
