"""From config.yaml to a simulated population, market tables and named scenarios."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd
import yaml

from .baseline import scf_children, sipp_children, synthetic_children
from .calibrate import fit_prompt, prompt_by_fifth
from .engine import AGES, QUINTILES, Assets, Children, Scenario, apply, by_quintile, factor_tables, family_flows
from .evaluate import fifth_means
from .fetch import ROOT
from .markets import deterministic, load_history


def load_config(path=None) -> dict:
    with open(path or ROOT / "config.yaml") as f:
        return yaml.safe_load(f)


def make_assets(cfg: dict, **over) -> Assets:
    a = cfg["assets"]
    base = Assets(a["fee_trump_account"], a["fee_education"], a["education_equity_at_birth"], a["education_equity_at_18"])
    return replace(base, **over)


@dataclass(frozen=True)
class World:
    """One population with the central market path: everything a scenario needs to be evaluated."""
    children: Children
    donors: pd.DataFrame
    education: np.ndarray  # relative planned education saving by fifth, mean 1
    tables: dict
    price: np.ndarray
    assets: Assets


def central_path(cfg: dict, equity_shift: float = 0.0) -> dict[str, np.ndarray]:
    return deterministic(load_history(), equity_shift=equity_shift)


def stop_at_balance(ch: Children, tables: dict, limit: float) -> Children:
    """Education saving stops once the balance reaches `limit` real dollars; the balance keeps growing.

    Returned as a lower constant saving with the same value at 18, so that everything else works as before.
    """
    paid_in, growth = tables["C_edu"][0][ch.birth], tables["V_edu"][0][ch.birth]
    reached = ch.plan_edu[:, None] / 12 * paid_in / growth >= limit
    stop = np.where(reached.any(axis=1), reached.argmax(axis=1), AGES)
    return replace(ch, plan_edu=ch.plan_edu * paid_in[np.arange(len(ch)), stop] / paid_in[:, AGES])


def make_world(cfg: dict, per_fifth: int | None = None, source: str = "scf", baseline: dict | None = None, population: dict | None = None,
               equity_shift: float = 0.0, assets: Assets | None = None, balance_limit: float | None = None, seed: int | None = None) -> World:
    assets = assets or make_assets(cfg)
    donors = scf_children(assets, **(baseline or {})) if source == "scf" else sipp_children(assets, **(baseline or {}))
    ch = synthetic_children(donors, per_fifth or cfg["simulation"]["children_per_fifth"], cfg["seed"] if seed is None else seed, **(population or {}))
    path = central_path(cfg, equity_shift)
    tables, pattern = factor_tables(path, assets), education_pattern(donors)
    if balance_limit:
        ch = stop_at_balance(ch, tables, balance_limit)
        pattern = np.bincount(ch.quintile, weights=ch.plan_edu)
        pattern = pattern / pattern.mean()
    return World(ch, donors, pattern, tables, path["price"][0], assets)


# ---------------------------------------------------------------- receipt of the federal deposit

def receipt_vector(cfg: dict, receipt) -> np.ndarray:
    return by_quintile(cfg["receipt"]["scenarios"][receipt] if isinstance(receipt, str) else receipt)


@lru_cache(maxsize=None)
def _fit(ever: float, late_delay: float, births: float, targets: tuple, processing: float) -> tuple[float, float]:
    return fit_prompt(dict(targets), ever, late_delay, births, processing)


def current_design(cfg: dict, receipt="central", late_delay=None) -> Scenario:
    """The federal election as it stands: receipt by fifth, with timing fitted to official payments."""
    ever = receipt_vector(cfg, receipt)
    pay, prog = cfg["official_payments"], cfg["program"]
    late = by_quintile(cfg["receipt"]["late_delay_years"] if late_delay is None else late_delay)
    rate, delay = _fit(float(ever.mean()), float(late.mean()), pay["births_per_year"], tuple(pay["fit"].items()), prog["processing_months"])
    return Scenario(grant=prog["federal_deposit"], receipt=ever, prompt=prompt_by_fifth(ever, rate), prompt_delay_years=delay,
                    late_delay_years=late, processing_months=prog["processing_months"], saver_odds=cfg["receipt"]["saver_odds"],
                    contribution_limit=prog["contribution_limit"], employer_limit=prog["employer_limit"])


# ---------------------------------------------------------------- private money

def education_pattern(donors: pd.DataFrame) -> np.ndarray:
    """Relative planned education saving by fifth (mean 1), from the survey baseline."""
    g = donors.groupby("quintile")[["plan_edu", "weight"]].apply(lambda d: np.average(d.plan_edu, weights=d.weight)).values
    return g / g.mean()


def contribution_pattern(cfg: dict, pattern, education: np.ndarray) -> np.ndarray:
    """Relative family contributions per child by fifth, mean 1. A number mixes equal (0) and education (1); an array is used as it is."""
    if isinstance(pattern, np.ndarray):
        return pattern
    if isinstance(pattern, str):
        if pattern == "education":
            return education
        w = by_quintile(cfg["contributions"]["patterns"][pattern])
        return w / w.mean()
    return (1 - pattern) + pattern * education


def redirect_share(ch: Children, sc: Scenario, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Share of their planned child saving that account holders must redirect to move `target` dollars a year.

    `target` is per eligible child, by fifth. Returns the share (at most 1) and the dollars actually moved.
    """
    claims, plan = family_flows(ch, sc.but(contrib_share=0.0))[0], ch.plan_edu + ch.plan_dep
    size = np.bincount(ch.quintile, minlength=QUINTILES)

    def moved(share):
        return np.bincount(ch.quintile, weights=claims * np.minimum(share[ch.quintile] * plan, sc.contribution_limit), minlength=QUINTILES) / size

    if not (target > 0).any():
        return np.zeros(QUINTILES), np.zeros(QUINTILES)
    lo, hi = np.zeros(QUINTILES), np.ones(QUINTILES)
    for _ in range(30):
        mid = (lo + hi) / 2
        short = moved(mid) < target
        lo, hi = np.where(short, mid, lo), np.where(short, hi, mid)
    share = np.where(target > 0, hi, 0.0)
    return share, moved(share)


def with_contributions(sc: Scenario, cfg: dict, world: "World", pace: float, pattern="education", shifted=0.0, from_parents=0.0) -> Scenario:
    """Add family money averaging `pace` real dollars a year per eligible child while accounts are open.

    `shifted` is the share meant to come out of the child's other planned saving. Families holding an
    account redirect the same share of what they planned to save. Where their plans are too small, the rest
    comes from the parents' own saving and is therefore new to the child. `from_parents` adds to that.
    Everything else is new saving. Families adding new money are a share of account holders: up to a
    ceiling a higher pace means more of them, beyond it larger amounts.
    """
    c = cfg["contributions"]
    dollars = pace * contribution_pattern(cfg, pattern, world.education)
    shifted, from_parents = by_quintile(shifted), by_quintile(from_parents)
    if (shifted + from_parents > 1 + 1e-9).any():
        raise ValueError("shares of contributions taken from other saving add up to more than one")
    redirect, moved = redirect_share(world.children, sc, shifted * dollars)
    rest = np.maximum(dollars - moved, 0)
    own = from_parents * dollars + np.maximum(shifted * dollars - moved, 0)
    ceiling = c["max_share_of_recipients"] * by_quintile(sc.receipt)
    amount = np.maximum(c["amount_per_contributing_child"], rest / np.maximum(ceiling, 1e-12))
    return sc.but(contrib_share=rest / amount, contrib_amount=amount, contrib_saver_odds=c["saver_odds"], redirect=redirect,
                  from_parents=np.clip(np.divide(own, rest, out=np.zeros(QUINTILES), where=rest > 1e-9), 0, 1))


def with_drawn_in(sc: Scenario, cfg: dict, world: "World", fifths) -> Scenario:
    """The deposit draws in new money from parents, as found in Canada: so much per $1 received, spread evenly over the years left.

    `fifths` marks the income fifths whose recipients respond.
    """
    ch, receipt = world.children, by_quintile(sc.receipt)
    o = apply(ch, sc, world.price)
    deposit, years = fifth_means(ch, o.ledger["federal_real"]) / receipt, fifth_means(ch, (ch.growth_end - o.claim_age) / 12)
    return sc.but(contrib_share=receipt * np.asarray(fifths), contrib_amount=cfg["contributions"]["drawn_in_per_dollar"] * deposit / years)


def with_employer(sc: Scenario, cfg: dict, coverage: float, graded: bool = True) -> Scenario:
    e = cfg["employer"]
    weights = by_quintile(e["weights_by_fifth"]) if graded else np.ones(5)
    share = np.minimum(coverage * weights / weights.mean(), by_quintile(sc.receipt))
    return sc.but(employer_share=share, employer_match=e["match"])


def with_share_gift(sc: Scenario, cfg: dict, scale: float = 1.0) -> Scenario:
    """Announced share gifts to claimed accounts of children born before 2027 (none for 2027-28 births)."""
    g = cfg["share_gift"]
    return sc.but(donor_share=sc.receipt, donor_gift=scale * g["value"], donor_births=(0, g["birth_months_covered"]),
                  donor_from=g["first_month"], donor_claim_by=g["claim_by"])


# ---------------------------------------------------------------- designs with the same federal deposits

def equal_budget_designs(cfg: dict, current: Scenario) -> dict[str, Scenario]:
    """Current design and automatic designs that spend the same expected federal deposits per eligible child.

    Claiming, family, employer and donor behavior is the same in every design.
    """
    budget = float((by_quintile(current.receipt) * by_quintile(current.grant)).mean())
    out = {"current": current, "uniform": current.but(automatic=True, grant=budget)}
    for name, w in cfg["designs"]["progressive_weights"].items():
        w = by_quintile(w)
        out[name] = current.but(automatic=True, grant=budget * w / w.mean())
    out["universal_1000"] = current.but(automatic=True)
    return out
