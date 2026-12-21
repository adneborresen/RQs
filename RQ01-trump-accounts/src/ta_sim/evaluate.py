"""Turn children + scenario + market tables into group results, and solve for break-even points."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .engine import (QUINTILES, TRUMP_ACCOUNT, Children, Outcome, Scenario, apply, baseline_terms, child_values, family_total,
                     group_loadings, group_means, total)


@dataclass
class Result:
    """Group means by market path (rows) and income fifth (columns)."""
    base: np.ndarray
    gain: np.ndarray
    account: np.ndarray
    family: np.ndarray  # child gain plus the change in the parents' own saving
    parts: dict[str, np.ndarray]
    receives: np.ndarray  # by fifth
    federal_nominal: np.ndarray  # expected nominal deposit per eligible child, by fifth
    invested: np.ndarray  # share of children with money in a Trump or education account, by fifth
    invested_before: np.ndarray  # same without the program
    ledger: dict[str, np.ndarray]  # mean undiscounted flows by fifth

    @property
    def gap_before(self) -> np.ndarray:
        return self.base[:, -1] - self.base[:, 0]

    @property
    def gap_change(self) -> np.ndarray:
        return self.gain[:, -1] - self.gain[:, 0]

    @property
    def ratio_before(self) -> np.ndarray:
        return self.base[:, -1] / self.base[:, 0]

    @property
    def ratio_after(self) -> np.ndarray:
        return (self.base + self.gain)[:, -1] / (self.base + self.gain)[:, 0]


def fifth_means(ch: Children, x: np.ndarray) -> np.ndarray:
    return np.bincount(ch.quintile, weights=x, minlength=QUINTILES) / np.bincount(ch.quintile, minlength=QUINTILES)


def share_invested(ch: Children, o: Outcome) -> np.ndarray:
    """Education savers stay invested (a cut never exceeds what is still planned); others need a deposit."""
    return fifth_means(ch, np.where(ch.plan_edu > 0, 1.0, o.receives))


def evaluate(ch: Children, sc: Scenario, tables: dict[str, np.ndarray], price: np.ndarray | None = None) -> Result:
    o = apply(ch, sc, price)
    base = total(group_means(group_loadings(ch, baseline_terms(ch)), tables))
    parts = group_means(group_loadings(ch, o.terms), tables)
    return Result(base, total(parts), total(parts, TRUMP_ACCOUNT), family_total(parts), parts, fifth_means(ch, o.receives),
                  fifth_means(ch, o.federal_nominal), share_invested(ch, o),
                  fifth_means(ch, (ch.plan_edu > 0).astype(float)), {k: fifth_means(ch, v) for k, v in o.ledger.items()})


def child_gain(ch: Children, sc: Scenario, tables, price=None, path: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Child-level no-program assets and gains on one path, for distributions and audits."""
    return (total(child_values(ch, baseline_terms(ch), tables, path)), total(child_values(ch, apply(ch, sc, price).terms, tables, path)))


def with_top(x, value: float) -> np.ndarray:
    out = np.broadcast_to(np.asarray(x, float), (QUINTILES,)).copy()
    out[-1] = value
    return out


@dataclass(frozen=True)
class BreakEven:
    cut_per_recipient: float  # average realised cut in other saving per top-fifth recipient, deposit-date real dollars
    displacement: float  # cut requested per $1 of grant from families that can cut; nan if out of reach
    feasible: bool


def break_even(ch: Children, sc: Scenario, tables, price=None, max_displacement: float = 1.0) -> BreakEven:
    """Cut in other saving by top-fifth recipients that leaves the dollar gap unchanged.

    First with the cap (families cut at most `max_displacement` dollars per grant dollar and never more than
    they planned to save). If the cap binds, the required average cut is extrapolated at the value per
    dollar of the largest feasible cut and flagged as infeasible.
    """
    top = QUINTILES - 1

    def f(d: float) -> tuple[float, float]:
        r = evaluate(ch, sc.but(displacement=with_top(sc.displacement, d)), tables, price)
        return float(r.gap_change[0]), float(r.ledger["displaced"][top] / max(r.receives[top], 1e-12))

    gap0, _ = f(0.0)
    if gap0 <= 0:
        return BreakEven(0.0, 0.0, True)
    gap1, cut1 = f(max_displacement)
    if gap1 > 0:
        value = (gap0 - gap1) / cut1 if cut1 > 0 else np.nan
        return BreakEven(gap0 / value, np.nan, False)
    lo, hi = 0.0, max_displacement
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid)[0] > 0 else (lo, mid)
    return BreakEven(f(hi)[1], hi, True)
