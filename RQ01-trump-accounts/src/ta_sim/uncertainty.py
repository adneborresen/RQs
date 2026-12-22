"""Uncertainty across market paths, variance decomposition over assumptions, and robustness of the inputs.

The three are kept apart on purpose. Market paths are draws from history. Behavioral ranges are
assumptions without probabilities. Robustness runs replace one data or modeling choice at a time.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import qmc

from .engine import QUINTILES, TRUMP_ACCOUNT, Scenario, apply, baseline_terms, factor_tables, group_loadings, group_means, total
from .experiments import FIFTHS, PATTERNS, combined, run, saving_grid, summary_row
from .markets import bootstrap, load_history
from .setup import (World, contribution_pattern, current_design, equal_budget_designs, make_assets, make_world, with_contributions, with_employer,
                    with_share_gift)


# ---------------------------------------------------------------- market paths

def draw_paths(cfg: dict, n: int | None = None, block: int | None = None, equity_shift: float = 0.0, since: str | None = None,
               seed_offset: int = 0) -> dict[str, np.ndarray]:
    s = cfg["simulation"]
    return bootstrap(load_history(), n or s["market_paths"], block or s["block_months"], cfg["seed"] + 1 + seed_offset, equity_shift, since)


def market_scenarios(cfg: dict, world: World) -> dict[str, Scenario]:
    now, c, d = current_design(cfg), cfg["contributions"], cfg["displacement"]["per_saver"]
    pace = c["pace_per_child"]
    out = {f"current: {name}": current_design(cfg, name) for name in cfg["receipt"]["scenarios"]}
    out |= {"displacement central": now.but(displacement=d["central"]), "displacement high": now.but(displacement=d["high"]),
            "contributions education, new": with_contributions(now, cfg, world, pace, "education"),
            "contributions education, all moved": with_contributions(now, cfg, world, pace, "education", shifted=1.0),
            "contributions uk_trust_fund, new": with_contributions(now, cfg, world, pace, "uk_trust_fund"),
            "combined central": combined(cfg, world, now)}
    designs = equal_budget_designs(cfg, now)
    return out | {f"design: {k}": designs[k] for k in ("uniform", "progressive", "steep", "universal_1000")}


def across_markets(world: World, scenarios: dict[str, Scenario], paths: dict[str, np.ndarray], batch: int = 125) -> dict[str, dict[str, np.ndarray]]:
    """Group means of every scenario on every market path. Behavior is the same on all paths."""
    ch = world.children
    base_load = group_loadings(ch, baseline_terms(ch))
    loads = {k: group_loadings(ch, apply(ch, sc, world.price).terms) for k, sc in scenarios.items()}
    out = {k: {"base": [], "gain": [], "account": []} for k in loads}
    for i in range(0, len(paths["price"]), batch):
        tables = factor_tables({k: v[i:i + batch] for k, v in paths.items()}, world.assets)
        base = total(group_means(base_load, tables))
        for k, load in loads.items():
            parts = group_means(load, tables)
            for key, value in (("base", base), ("gain", total(parts)), ("account", total(parts, TRUMP_ACCOUNT))):
                out[k][key].append(value)
    return {k: {key: np.concatenate(v) for key, v in d.items()} for k, d in out.items()}


def market_summary(results: dict[str, dict[str, np.ndarray]]) -> pd.DataFrame:
    rows = []
    for name, d in results.items():
        change, before = d["gain"][:, -1] - d["gain"][:, 0], d["base"][:, -1] - d["base"][:, 0]
        after = d["base"] + d["gain"]
        q = np.percentile(change, [5, 10, 25, 50, 75, 90, 95])
        rows.append({"scenario": name, "paths": len(change), "gap_change_mean": change.mean(), "mc_error_of_mean": change.std(ddof=1) / len(change) ** .5,
                     **{f"gap_change_p{p}": v for p, v in zip((5, 10, 25, 50, 75, 90, 95), q)},
                     "share_of_paths_widening": (change > 1e-6).mean(), "share_of_paths_narrowing": (change < -1e-6).mean(),
                     "gap_no_program_p10": np.percentile(before, 10), "gap_no_program_p50": np.median(before), "gap_no_program_p90": np.percentile(before, 90),
                     "ratio_falls_share": (after[:, -1] / after[:, 0] < d["base"][:, -1] / d["base"][:, 0]).mean()})
    return pd.DataFrame(rows)


def market_by_fifth(results: dict[str, dict[str, np.ndarray]]) -> pd.DataFrame:
    rows = []
    for name, d in results.items():
        for key in ("account", "gain", "base"):
            for q in range(QUINTILES):
                p = np.percentile(d[key][:, q], [10, 50, 90])
                rows.append({"scenario": name, "measure": key, "income_fifth": FIFTHS[q], "mean": d[key][:, q].mean(), "p10": p[0], "p50": p[1], "p90": p[2]})
    return pd.DataFrame(rows)


MARKET_SETTINGS = {"main: 60-month blocks, 1926-2026": {}, "12-month blocks": dict(block=12), "120-month blocks": dict(block=120),
                   "equity return 3 points lower": dict(equity_shift=-0.03), "history since 1952 only": dict(since="1952-01")}


def experiment_markets(cfg: dict, setting: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every market scenario under one market model: summary of the gap change, and percentiles by fifth."""
    world = make_world(cfg)
    results = across_markets(world, market_scenarios(cfg, world), draw_paths(cfg, **MARKET_SETTINGS[setting]))
    return market_summary(results).assign(market_model=setting), market_by_fifth(results).assign(market_model=setting)


# ---------------------------------------------------------------- variance decomposition

GROUPS = {"family money (amount, who gives, source)": ("contribution_pace", "contribution_concentration", "contribution_shifted"),
          "federal deposit (receipt level and gap, delay, displacement)": ("receipt_mean", "receipt_gap", "late_delay_years", "displacement_per_saver")}
OUTPUTS = ("gap_change", "gap_no_program", "log_ratio_change")


def jansen(f_a: np.ndarray, f_b: np.ndarray, f_ab: np.ndarray) -> tuple[float, float]:
    """First-order and total-order Sobol indices for the columns that AB takes from B (Jansen 1999)."""
    v = np.concatenate([f_a, f_b]).var()
    return 1 - ((f_b - f_ab) ** 2).mean() / (2 * v), ((f_a - f_ab) ** 2).mean() / (2 * v)


def scenario_from_inputs(cfg: dict, world: World, x: dict[str, float], money_follows_accounts: bool = False) -> Scenario:
    """`money_follows_accounts`: family money in a fifth rises and falls with the share of its children who have an account."""
    half = x["receipt_gap"] / 2  # capped at 100% where a high level meets a wide gap
    receipt = tuple(np.round(np.clip(np.linspace(x["receipt_mean"] - half, x["receipt_mean"] + half, QUINTILES), 0, 1), 6))
    sc = current_design(cfg, receipt, late_delay=x["late_delay_years"]).but(displacement=x["displacement_per_saver"])
    giving = contribution_pattern(cfg, x["contribution_concentration"], world.education)
    if money_follows_accounts:
        giving = giving * np.divide(receipt, cfg["receipt"]["scenarios"]["central"])
    sc = with_contributions(sc, cfg, world, x["contribution_pace"], giving, shifted=x["contribution_shifted"])
    return with_share_gift(with_employer(sc, cfg, x["employer_coverage"]), cfg, x["share_gift"])


@lru_cache(maxsize=None)
def _worlds(per_fifth: int, steps: tuple[float, ...]) -> dict[float, World]:
    from .setup import load_config
    cfg = load_config()
    return {s: make_world(cfg, per_fifth, equity_shift=s) for s in steps}


def evaluate_rows(cfg: dict, names: list[str], rows: np.ndarray, money_follows_accounts: bool = False) -> np.ndarray:
    steps = tuple(cfg["sensitivity"]["equity_shift_steps"])
    worlds, out = _worlds(cfg["simulation"]["children_per_fifth_sensitivity"], steps), np.empty((len(rows), len(OUTPUTS)))
    for i, row in enumerate(rows):
        x = dict(zip(names, row))
        shift = x["equity_return_shift"]
        lo = max(s for s in steps if s <= shift + 1e-12)
        hi = min(s for s in steps if s >= shift - 1e-12)
        w = (shift - lo) / (hi - lo) if hi > lo else 0.0
        # outcomes are linear in the factor tables, so mixing tables equals mixing outcomes
        world = replace(worlds[lo], tables={k: (1 - w) * v + w * worlds[hi].tables[k] for k, v in worlds[lo].tables.items()})
        r = run(world, scenario_from_inputs(cfg, world, x, money_follows_accounts))
        base, gain = r.base[0], r.gain[0]
        out[i] = gain[-1] - gain[0], base[-1] - base[0], np.log((base + gain)[-1] / (base + gain)[0]) - np.log(base[-1] / base[0])
    return out


@dataclass(frozen=True)
class SobolDesign:
    """Sample matrices A and B, and A with one input (or group) at a time taken from B."""
    names: list[str]
    subsets: dict[str, tuple[str, ...]]
    rows: np.ndarray  # (samples x blocks, inputs), all blocks of a sample next to each other
    money_follows_accounts: bool = False


def sobol_design(cfg: dict, base_samples: int | None = None, money_follows_accounts: bool = False, **narrower) -> SobolDesign:
    """`narrower` replaces individual ranges, to see how much the answer owes to them."""
    ranges, n = {**cfg["sensitivity"]["ranges"], **narrower}, base_samples or cfg["sensitivity"]["base_samples"]
    names = list(ranges)
    lo, hi = np.array(list(ranges.values()), float).T
    u = qmc.Sobol(2 * len(names), scramble=True, rng=np.random.default_rng(cfg["seed"])).random(n)
    a, b = lo + (hi - lo) * u[:, :len(names)], lo + (hi - lo) * u[:, len(names):]
    subsets = {name: (name,) for name in names} | GROUPS
    blocks = [a, b]
    for members in subsets.values():
        ab, cols = a.copy(), [names.index(m) for m in members]
        ab[:, cols] = b[:, cols]
        blocks.append(ab)
    return SobolDesign(names, subsets, np.stack(blocks, axis=1).reshape(-1, len(names)), money_follows_accounts)


def sobol_indices(cfg: dict, design: SobolDesign, f: np.ndarray) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sobol indices of the change in the gap, with bootstrap intervals, and the sampled scenario space."""
    f = f.reshape(-1, 2 + len(design.subsets), len(OUTPUTS)).transpose(1, 0, 2)
    n = f.shape[1]
    rng, table = np.random.default_rng(cfg["seed"]), []
    picks = rng.integers(0, n, size=(1000, n))
    for k, (name, members) in enumerate(design.subsets.items()):
        for j, output in enumerate(OUTPUTS):
            if output == "gap_no_program":
                continue
            fa, fb, fab = f[0, :, j], f[1, :, j], f[2 + k, :, j]
            s1, st = jansen(fa, fb, fab)
            boot = np.array([jansen(fa[p], fb[p], fab[p]) for p in picks])
            (l1, lt), (h1, ht) = np.percentile(boot, [2.5, 97.5], axis=0)
            table.append({"input": name, "inputs_in_group": len(members), "output": output, "first_order": s1, "first_low": l1, "first_high": h1,
                          "total_order": st, "total_low": lt, "total_high": ht})
    x = design.rows.reshape(n, -1, len(design.names))
    space = pd.DataFrame(np.concatenate([x[:, 0], x[:, 1]]), columns=design.names)
    for j, output in enumerate(OUTPUTS):
        space[output] = np.concatenate([f[0, :, j], f[1, :, j]])
    return pd.DataFrame(table), space


# ---------------------------------------------------------------- robustness

def baseline_variants(cfg: dict) -> dict[str, dict]:
    mix = {k: tuple(v) for k, v in cfg["assets"]["education_equity_alternatives"].items()}
    return {
        "main": {},
        "2025 survey only": dict(baseline=dict(waves=(2025,))),
        "four surveys 2016-2025": dict(baseline=dict(waves=(2016, 2019, 2022, 2025))),
        "SIPP child-specific 529 accounts": dict(source="sipp"),
        "all code-2 accounts (may include health accounts)": dict(baseline=dict(edu="edu_all")),
        "deposits titled to the child only": dict(baseline=dict(deposits="child_only")),
        "older siblings share the balance": dict(baseline=dict(older_siblings=True)),
        "ranked by usual income": dict(baseline=dict(income="norminc")),
        "donors aged 13-17 only": dict(baseline=dict(bands=("k13_17",))),
        "income rank persists for 70%": dict(population=dict(persistence=0.7)),
        "planned saving 25% higher": dict(population=dict(scale=1.25)),
        "529s invested as in actual accounts": dict(assets=make_assets(cfg, edu_equity_by_age=mix["actual_accounts"])),
        "529s in age-based target portfolios": dict(assets=make_assets(cfg, edu_equity_by_age=mix["target_portfolios"])),
        "529 fee equals the Trump Account fee": dict(assets=make_assets(cfg, fee_edu=cfg["assets"]["fee_trump_account"])),
        "Trump Account fee at the 0.1% cap": dict(assets=make_assets(cfg, fee_ta=0.001)),
        "equity return 3 points lower": dict(equity_shift=-0.03),
        **{f"529 saving stops at ${limit:,} per child": dict(balance_limit=limit) for limit in cfg["assets"]["education_balance_limits"]},
    }


GRID_CHECKS = ("main", "SIPP child-specific 529 accounts", "donors aged 13-17 only", "income rank persists for 70%")


def grid_check(cfg: dict, name: str) -> pd.DataFrame:
    """The whole scenario grid under another baseline: in how many combinations do the gap and the ratio rise or fall?"""
    g = saving_grid(cfg, make_world(cfg, **baseline_variants(cfg)[name]))
    up = g.ratio_after >= g.ratio_no_program
    return pd.DataFrame([{"baseline": name, "combinations": len(g), "ratio_no_program": g.ratio_no_program.iloc[0], "gap_narrows": (g.gap_change < 0).sum(),
                          "gap_narrows_over_50": (g.gap_change < -50).sum(), "gap_widens_over_50": (g.gap_change > 50).sum(), "ratio_rises": up.sum(),
                          "ratio_rises_only_with": ", ".join(sorted(g.pattern[up].unique()))}])


def redraw_results(cfg: dict, seed: int) -> dict[str, float]:
    """Change in the gap in the main cases for another random draw of the simulated children."""
    w, c = make_world(cfg, seed=seed), cfg["contributions"]
    now = current_design(cfg)
    cases = {"federal deposit only": now, "equal receipt": current_design(cfg, "equal"), "combined central": combined(cfg, w, now)}
    cases |= {f"contributions {pattern}, {source}": with_contributions(now, cfg, w, c["pace_per_child"], pattern, shifted=share)
              for pattern in PATTERNS for source, share in (("new", 0.0), ("all moved", 1.0))}
    return {name: run(w, sc).gap_change[0] for name, sc in cases.items()}


def redraws(cfg: dict) -> pd.DataFrame:
    """How far the results depend on which children happened to be drawn."""
    d = pd.DataFrame([redraw_results(cfg, cfg["seed"] + 1000 + i) for i in range(cfg["simulation"]["redraws"])])
    return pd.DataFrame({"scenario": d.columns, "redraws": len(d), "gap_change_mean": d.mean().values, "gap_change_sd": d.std().values})


def robustness(cfg: dict) -> pd.DataFrame:
    """Five policy cases under every alternative baseline, on the central market path."""
    rows, c, d = [], cfg["contributions"], cfg["displacement"]["per_saver"]
    for name, kw in baseline_variants(cfg).items():
        w = make_world(cfg, **kw)
        now = current_design(cfg)
        top = w.children.quintile == QUINTILES - 1
        cases = {"federal deposit only": now, "automatic": now.but(automatic=True), "displacement high": now.but(displacement=d["high"]),
                 "contributions education, new": with_contributions(now, cfg, w, c["pace_per_child"], "education"),
                 "contributions education, all moved": with_contributions(now, cfg, w, c["pace_per_child"], "education", shifted=1.0),
                 "combined central": combined(cfg, w, now)}
        for case, sc in cases.items():
            rows.append(summary_row(case, run(w, sc), baseline=name, top_fifth_savers=w.children.saver[top].mean(),
                                    top_fifth_plan=(w.children.plan_edu + w.children.plan_dep)[top].mean()))
    return pd.DataFrame(rows)
