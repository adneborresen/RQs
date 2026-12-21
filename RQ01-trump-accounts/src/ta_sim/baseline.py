"""From SCF households to children: planned saving in the world without the program.

Mapping from households to children (SCF)
-----------------------------------------
1. Unit: a child under 18 living with a parent who is the respondent or the respondent's partner. Each
   child carries the family weight. Grandchildren in the household are left out.
2. Earmarked assets are education accounts plus deposit accounts titled to the child. No other parental
   asset is ever attributed to a child.
3. The survey reports household totals. Siblings are assumed to have received the same real contribution
   per year of life, so an older child holds a larger share of the household's balance.
4. That contribution is backed out from the balance using the returns that were actually realised over
   the children's lives, then repeated for the simulated child from birth to 18 under the simulated
   market. Balances are therefore not extrapolated from one unusually good or bad period.
5. Donors are children aged 7-17, when account ownership has stopped rising with age.
6. Fifths are ranks of family income among children of the same age group, so a newborn in the top fifth
   is given the saving of a school-age child in the top fifth (rank persistence, relaxed in a check).
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from .engine import COHORTS, QUINTILES, Assets, Children
from .fetch import ROOT
from .markets import load_history

PRICE_BASE = "2026-07"
BAND_AGE = {"k0_3": 2.0, "k4_6": 5.5, "k7_12": 10.0, "k13_17": 15.5, "k18_25": 18.0}
YOUNG, DONOR = ("k0_3",), ("k7_12", "k13_17")
MINORS = ("k0_3", "k4_6", "k7_12", "k13_17")


def weighted_quantile(x: np.ndarray, w: np.ndarray, q) -> np.ndarray:
    order = np.argsort(x, kind="stable")
    return np.interp(q, (np.cumsum(w[order]) - 0.5 * w[order]) / w.sum(), x[order])


def fifths(income: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted income fifths, 0 .. 4. Ties share a fifth."""
    return np.searchsorted(weighted_quantile(income, w, [0.2, 0.4, 0.6, 0.8]), income, side="left")


@lru_cache(maxsize=None)
def past_annuity(age_years: float, month: str, kind: str, assets: Assets) -> float:
    """Real value in `month` of $1 a year saved monthly since birth, at realised returns net of fees."""
    hist = load_history()
    end, n = hist.index.get_loc(month), int(round(12 * age_years))
    k = np.arange(n)  # months before the survey
    eq, bd, bl = (hist[c].values[end - k] for c in ("r_equity", "r_bond", "r_bill"))
    if kind == "dep":
        r = bl
    else:
        w = assets.edu_equity(age_years - (k + 0.5) / 12)
        r = w * eq + (1 - w) * bd - assets.fee_edu / 12
    return float(np.cumprod(1 + r).sum() / 12)


def scf_children(assets: Assets, edu: str = "edu_inv", deposits: str = "child_and_joint", older_siblings: bool = False,
                 income: str = "income", bands: tuple[str, ...] = DONOR, waves: tuple[int, ...] = (2022, 2025),
                 path: str | None = None) -> pd.DataFrame:
    """One row per family x implicate with the planned saving per child and the weight of its children."""
    d = pd.read_csv(path or ROOT / "data" / "processed" / "scf_families.csv.gz")
    d = d[d.wave.isin(waves)].copy()
    hist = load_history()
    d["to_base"] = d.wave.map({y: hist.cpi[PRICE_BASE] / hist.cpi[f"{y}-09"] for y in waves})
    claimants = MINORS + (("k18_25",) if older_siblings else ())
    for kind in ("edu", "dep"):
        d[f"ann_{kind}"] = sum(d[b] * d.wave.map({y: past_annuity(BAND_AGE[b], f"{y}-09", kind, assets) for y in waves})
                               for b in claimants)
    d["dep_balance"] = d.childsav + (d.childjoint if deposits == "child_and_joint" else 0)
    d["plan_edu"] = d[edu] * d.to_base / d.ann_edu
    d["plan_dep"] = d.dep_balance * d.to_base / d.ann_dep
    d["n_minor"] = d[list(MINORS)].sum(axis=1)
    d["n_child"] = d[list(bands)].sum(axis=1)
    d = d[d.n_child > 0].copy()
    d["weight"] = d.wgt * d.n_child
    d["quintile"] = -1
    for _, idx in d.groupby(["wave", "implicate"]).groups.items():
        d.loc[idx, "quintile"] = fifths(d.loc[idx, income].values, d.loc[idx, "weight"].values)
    # every wave and implicate gets the same total weight, so averages are averages over both
    d["weight"] /= d.groupby(["wave", "implicate"]).weight.transform("sum")
    return d


def sipp_children(assets: Assets, ages: tuple[int, int] = (7, 17), years: tuple[int, ...] = (2024, 2025)) -> pd.DataFrame:
    """Child-specific 529/Coverdell balances from the SIPP, treated the same way as the SCF."""
    d = pd.read_csv(ROOT / "data" / "processed" / "sipp_children.csv.gz")
    d = d[d.year.isin(years) & d.age.between(*ages)].copy()
    hist = load_history()
    when = {y: f"{y - 1}-12" for y in years}
    d["to_base"] = d.year.map({y: hist.cpi[PRICE_BASE] / hist.cpi[m] for y, m in when.items()})
    ann = {(y, a): past_annuity(a + 0.5, when[y], "edu", assets) for y in years for a in range(ages[0], ages[1] + 1)}
    d["plan_edu"] = d.edu_balance * d.to_base / [ann[k] for k in zip(d.year, d.age)]
    d["plan_dep"] = 0.0
    d["quintile"] = -1
    for _, idx in d.groupby("year").groups.items():
        d.loc[idx, "quintile"] = fifths(d.loc[idx, "famincome"].values, d.loc[idx, "weight"].values)
    d["weight"] /= d.groupby("year").weight.transform("sum")
    return d


def synthetic_children(donors: pd.DataFrame, per_fifth: int, seed: int, persistence: float = 1.0, scale: float = 1.0) -> Children:
    """Equal-weight children: donors drawn within fifths with probability proportional to weight.

    Systematic sampling on donors sorted by planned saving keeps group means close to the weighted survey
    means; a small proportional adjustment then makes them equal. `persistence` < 1 draws that share's
    complement from the whole population instead of the child's own fifth. `scale` multiplies planned
    saving (survey under-coverage check).
    """
    rng = np.random.default_rng(seed)
    parts = []
    pools = [donors[donors.quintile == q] for q in range(QUINTILES)] + [donors]
    pools = [p.sort_values(["plan_edu", "plan_dep"], kind="stable") for p in pools]
    for q in range(QUINTILES):
        n_own = int(round(per_fifth * persistence))
        picks, target = [], np.zeros(2)
        for pool, n in ((pools[q], n_own), (pools[-1], per_fifth - n_own)):
            if n:
                plans, edges = pool[["plan_edu", "plan_dep"]].values, np.cumsum(pool.weight.values) / pool.weight.sum()
                points = (np.arange(n) + rng.uniform()) / n
                picks.append(plans[np.minimum(np.searchsorted(edges, points), len(pool) - 1)])
                target += n / per_fifth * np.average(plans, axis=0, weights=pool.weight.values)
        plan = np.concatenate(picks)
        plan = plan * scale * np.divide(target, plan.mean(axis=0), out=np.ones(2), where=plan.mean(axis=0) > 0)
        birth = rng.permutation(np.arange(per_fifth) % COHORTS)
        lag = rng.permutation((np.arange(per_fifth) + 0.5) / per_fifth)
        parts.append((np.full(per_fifth, q), birth, plan[:, 0], plan[:, 1], lag))
    return Children(*(np.concatenate(c) for c in zip(*parts)))
