"""Turn children + scenario + market tables into group results, and solve for break-even points."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from .engine import AGES, QUINTILES, TRUMP_ACCOUNT, Children, Outcome, Scenario, apply, baseline_terms, child_values, family_total, mean_by_fifth, total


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
    base = total(mean_by_fifth(ch, baseline_terms(ch), tables))
    parts = mean_by_fifth(ch, o.terms, tables)
    return Result(base, total(parts), total(parts, TRUMP_ACCOUNT), family_total(parts), parts, fifth_means(ch, o.receives),
                  fifth_means(ch, o.federal_nominal), share_invested(ch, o),
                  fifth_means(ch, (ch.plan_edu > 0).astype(float)), {k: fifth_means(ch, v) for k, v in o.ledger.items()})


def child_level(ch: Children, sc: Scenario, tables, price=None, seed: int = 0, path: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Each child's assets at 18 without the program, and the change with it, once it is settled who takes part."""
    draw = np.random.default_rng(seed).uniform(size=len(ch))
    return (total(child_values(ch, baseline_terms(ch), tables, path)), total(child_values(ch, apply(ch, sc, price, draw).terms, tables, path)))


def gain_after_cuts(ch: Children, sc: Scenario, tables, price=None, no_better_off: bool = False, path: int = 0) -> np.ndarray:
    """Mean gain by fifth, deposit only, under two ways of cutting other saving that `Scenario` does not cover.

    By default savers cut $1 per $1 of deposit in equal steps up to age 18, not right away. With `no_better_off` they cut
    until the child has no more at 18 than without the deposit. Neither can exceed what they still planned to save.
    """
    o = apply(ch, sc, price)
    deposit, years = child_values(ch, o.terms, tables, path)["federal"], (AGES - o.deposit_age) / 12
    still = lambda table: (tables[table][path, ch.birth, AGES] - tables[table][path, ch.birth, o.deposit_age]) / 12
    planned = o.receives * (ch.plan_edu * still("C_edu") + ch.plan_dep * still("C_dep"))  # value at 18 of saving still to come
    dollars = o.receives * (ch.plan_edu + ch.plan_dep) * years
    share = np.minimum(1, np.divide(o.ledger["federal_real"], dollars, out=np.zeros(len(ch)), where=dollars > 0))
    return fifth_means(ch, deposit - (np.minimum(deposit, planned) if no_better_off else share * planned))


def with_top(x, value: float) -> np.ndarray:
    out = np.broadcast_to(np.asarray(x, float), (QUINTILES,)).copy()
    out[-1] = value
    return out


@dataclass(frozen=True)
class BreakEven:
    cut_per_recipient: float  # average cut in other child saving per top-fifth recipient, real dollars at deposit
    displacement: float  # cut per $1 of grant asked of families that can cut; nan if out of reach
    feasible: bool
    largest_feasible_cut: float  # average per recipient when every saver cuts dollar for dollar
    gap_change_without_cut: float


def break_even(ch: Children, sc: Scenario, tables, price=None, max_displacement: float = 1.0) -> BreakEven:
    """Cut in other saving by top-fifth recipients that leaves the dollar gap unchanged.

    Families cut at most `max_displacement` dollars per grant dollar and never more than they planned to
    save. If that is not enough, the required average cut is extrapolated at the value per dollar of the
    largest feasible cut and flagged as infeasible.
    """
    top = QUINTILES - 1

    def f(d: float) -> tuple[float, float]:
        r = evaluate(ch, sc.but(displacement=with_top(sc.displacement, d)), tables, price)
        return float(r.gap_change[0]), float(r.ledger["displaced"][top] / max(r.receives[top], 1e-12))

    (gap0, _), (gap1, most) = f(0.0), f(max_displacement)
    if gap0 <= 0:
        return BreakEven(0.0, 0.0, True, most, gap0)
    if gap1 > 0:
        value = (gap0 - gap1) / most if most > 0 else np.nan
        return BreakEven(gap0 / value, np.nan, False, most, gap0)
    d = brentq(lambda x: f(x)[0], 0.0, max_displacement, xtol=1e-6)
    return BreakEven(f(d)[1], float(d), True, most, gap0)
