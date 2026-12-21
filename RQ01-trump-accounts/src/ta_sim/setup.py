"""From config.yaml to a simulated population, market tables and named scenarios."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd
import yaml

from .baseline import scf_children, sipp_children, synthetic_children
from .calibrate import fit_prompt, prompt_by_fifth
from .engine import Assets, Children, Scenario, by_quintile, factor_tables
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
    tables: dict
    price: np.ndarray
    assets: Assets


def central_path(cfg: dict, equity_shift: float = 0.0) -> dict[str, np.ndarray]:
    return deterministic(load_history(), equity_shift=equity_shift)


def make_world(cfg: dict, per_fifth: int | None = None, source: str = "scf", baseline: dict | None = None, population: dict | None = None,
               equity_shift: float = 0.0, assets: Assets | None = None) -> World:
    assets = assets or make_assets(cfg)
    donors = scf_children(assets, **(baseline or {})) if source == "scf" else sipp_children(assets, **(baseline or {}))
    ch = synthetic_children(donors, per_fifth or cfg["simulation"]["children_per_fifth"], cfg["seed"], **(population or {}))
    path = central_path(cfg, equity_shift)
    return World(ch, donors, factor_tables(path, assets), path["price"][0], assets)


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
                    late_delay_years=late, processing_months=prog["processing_months"], contribution_limit=prog["contribution_limit"],
                    employer_limit=prog["employer_limit"])


# ---------------------------------------------------------------- private money

def education_pattern(donors: pd.DataFrame) -> np.ndarray:
    """Relative planned education saving by fifth (mean 1), from the survey baseline."""
    g = donors.groupby("quintile")[["plan_edu", "weight"]].apply(lambda d: np.average(d.plan_edu, weights=d.weight)).values
    return g / g.mean()


def contribution_pattern(cfg: dict, pattern, donors: pd.DataFrame) -> np.ndarray:
    """Relative family contributions per child by fifth, mean 1. A number mixes equal (0) and education (1)."""
    if isinstance(pattern, str):
        if pattern == "education":
            return education_pattern(donors)
        w = by_quintile(cfg["contributions"]["patterns"][pattern])
        return w / w.mean()
    return (1 - pattern) + pattern * education_pattern(donors)


def with_contributions(sc: Scenario, cfg: dict, donors: pd.DataFrame, pace: float, pattern="education", shifted=0.0,
                       from_parents=0.0) -> Scenario:
    """Add family contributions averaging `pace` real dollars per eligible child per year.

    Contributing families are a share of those who hold the account. Up to that ceiling a higher pace means
    more contributors; beyond it, larger amounts.
    """
    c = cfg["contributions"]
    per_child = pace * contribution_pattern(cfg, pattern, donors)
    ceiling = c["max_share_of_recipients"] * by_quintile(sc.receipt)
    amount = np.maximum(c["amount_per_contributing_child"], per_child / np.maximum(ceiling, 1e-12))
    return sc.but(contrib_share=per_child / amount, contrib_amount=amount, contrib_saver_odds=c["saver_odds"], shifted=shifted,
                  from_parents=from_parents)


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

    Claiming, family, employer and donor behaviour is the same in every design.
    """
    budget = float((by_quintile(current.receipt) * by_quintile(current.grant)).mean())
    out = {"current": current, "uniform": current.but(automatic=True, grant=budget)}
    for name, w in cfg["designs"]["progressive_weights"].items():
        w = by_quintile(w)
        out[name] = current.but(automatic=True, grant=budget * w / w.mean())
    out["universal_1000"] = current.but(automatic=True)
    return out
