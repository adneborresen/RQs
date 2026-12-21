"""The three experiments, the break-even boundary, market uncertainty, sensitivity and robustness checks.

Every function takes the configuration and a World and returns tidy data frames. Nothing here chooses
parameter values: they all come from config.yaml.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .baseline import weighted_quantile
from .engine import (AGES, NO_PROGRAM, QUINTILES, TRUMP_ACCOUNT, Scenario, apply, baseline_terms, by_quintile, child_values, factor_tables,
                     group_loadings, group_means, total)
from .evaluate import Result, break_even, evaluate, fifth_means, with_top
from .markets import bootstrap, load_history
from .setup import (World, current_design, equal_budget_designs, make_assets, make_world, with_contributions, with_employer, with_share_gift)

FIFTHS = ["lowest", "second", "middle", "fourth", "highest"]


# ---------------------------------------------------------------- summaries

def by_fifth_table(name: str, r: Result) -> pd.DataFrame:
    return pd.DataFrame({
        "scenario": name, "income_fifth": FIFTHS,
        "share_receiving_federal": r.receives,
        "expected_federal_deposit": r.federal_nominal,
        "child_assets_no_program": r.base[0],
        "trump_account_balance": r.account[0],
        "gain_in_child_assets": r.gain[0],
        "gain_in_family_wealth": r.family[0],
        "share_invested_no_program": r.invested_before,
        "share_invested": r.invested,
        **{f"part_{k}": v[0] for k, v in r.parts.items()},
    })


def summary_row(name: str, r: Result, **extra) -> dict:
    return {
        "scenario": name, **extra,
        "gap_no_program": r.gap_before[0], "gap_change": r.gap_change[0], "gap_change_pct": 100 * r.gap_change[0] / r.gap_before[0],
        "account_gap": r.account[0, -1] - r.account[0, 0], "family_wealth_gap_change": r.family[0, -1] - r.family[0, 0],
        "ratio_no_program": r.ratio_before[0], "ratio_after": r.ratio_after[0],
        "gain_lowest": r.gain[0, 0], "gain_highest": r.gain[0, -1],
        "receipt_lowest": r.receives[0], "receipt_highest": r.receives[-1], "receipt_mean": r.receives.mean(),
        "federal_deposit_per_child": r.federal_nominal.mean(),
        "cut_per_top_recipient": r.ledger["displaced"][-1] / max(r.receives[-1], 1e-12),
        "contributions_per_child": r.ledger["family_total"].mean() / (AGES / 12),
    }


def run(world: World, sc: Scenario) -> Result:
    return evaluate(world.children, sc, world.tables, world.price)


# ---------------------------------------------------------------- experiment 1: reaching eligible children

def experiment_reach(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    tables, rows, parts = [], [], []
    auto = run(world, current_design(cfg).but(automatic=True))
    arms = {"no program": NO_PROGRAM, "automatic": current_design(cfg).but(automatic=True)}
    arms |= {f"current: {name}": current_design(cfg, name) for name in cfg["receipt"]["scenarios"]}
    slow = by_quintile(cfg["receipt"]["late_delay_years"]) * np.array(cfg["receipt"]["delay_gradient"])
    arms["current: equal, lowest fifths later"] = current_design(cfg, "equal", late_delay=slow)
    for name, sc in arms.items():
        r = run(world, sc)
        tables.append(by_fifth_table(name, r))
        rows.append(summary_row(name, r))
        if name.startswith("current"):
            # shortfall against automatic payment = never paid + paid late
            never = (1 - r.receives) * auto.gain[0]
            parts.append(pd.DataFrame({"scenario": name, "income_fifth": FIFTHS, "receipt": r.receives, "automatic_gain": auto.gain[0],
                                       "current_gain": r.gain[0], "lost_never_received": never,
                                       "lost_to_delay": auto.gain[0] - r.gain[0] - never,
                                       "mean_age_at_deposit": fifth_means(world.children, apply(world.children, sc).deposit_age) / 12}))
    return pd.concat(tables), pd.DataFrame(rows), pd.concat(parts)


def value_by_deposit_age(cfg: dict, world: World, paths: dict) -> pd.DataFrame:
    """Real value at 18 of one $1,000 deposit by age at deposit, children born January 2027."""
    b = 24
    central = 1000 * world.tables["N_ta"][0, b, :AGES:12]
    draws = 1000 * factor_tables({k: v[:, :] for k, v in paths.items()}, world.assets)["N_ta"][:, b, :AGES:12]
    q = np.percentile(draws, [10, 50, 90], axis=0)
    return pd.DataFrame({"age_at_deposit": np.arange(18), "central_path": central, "p10": q[0], "p50": q[1], "p90": q[2]})


# ---------------------------------------------------------------- experiment 2: changes in family saving

def experiment_sources(cfg: dict, world: World) -> pd.DataFrame:
    """The same $500 a year in the account, financed three ways, for a child who has other savings and one who has none."""
    from .engine import Children
    rows = []
    for label, plan in (("child with $1,000 a year already saved", 1000.0), ("child with no other savings", 0.0)):
        ch = Children(np.arange(QUINTILES), np.full(QUINTILES, 24), np.full(QUINTILES, plan), np.zeros(QUINTILES), np.full(QUINTILES, 0.5))
        base = Scenario(grant=0, contrib_share=1, contrib_amount=500)
        for source, kw in (("moved from the child's other account", dict(shifted=1.0)), ("moved from the parents' own savings", dict(from_parents=1.0)),
                           ("new: spending falls", {})):
            r = evaluate(ch, base.but(**kw), world.tables, world.price)
            rows.append({"child": label, "source_of_500_a_year": source, "account_at_18": r.account[0, 0], "change_in_child_assets": r.gain[0, 0],
                         "change_in_family_wealth": r.family[0, 0]})
    return pd.DataFrame(rows)


def saving_scenarios(cfg: dict, world: World, receipt="central") -> dict[str, tuple[dict, Scenario]]:
    """Named combinations of displacement, contributions, their distribution and their source."""
    now = current_design(cfg, receipt)
    c, d = cfg["contributions"], cfg["displacement"]["per_saver"]
    out = {"federal deposit only": ({}, now)}
    for level in ("low", "central", "high"):
        out[f"displacement {level}"] = ({"displacement": d[level]}, now.but(displacement=d[level]))
    for pattern in ("equal", "signups", "education"):
        for source, shift in (("new", 0.0), ("half shifted", 0.5), ("all shifted", 1.0)):
            sc = with_contributions(now, cfg, world.donors, c["pace_per_child"], pattern, shifted=shift)
            out[f"contributions {pattern}, {source}"] = ({"pace": c["pace_per_child"], "pattern": pattern, "shifted": shift}, sc)
    m = cfg["employer"]["coverage"]
    out["employer match, equal coverage"] = ({"employer": m}, with_employer(now, cfg, m, graded=False))
    out["employer match, graded coverage"] = ({"employer": m}, with_employer(now, cfg, m))
    out["share gifts to claimed accounts"] = ({"share_gift": 1}, with_share_gift(now, cfg))
    out["existing balances moved in"] = ({"stock_transfer": c["stock_transfer"]}, now.but(stock_transfer=c["stock_transfer"]))
    out["parents save less elsewhere"] = ({"parent_offset": 1}, now.but(parent_offset=1.0))
    mix = with_contributions(now.but(displacement=d["central"]), cfg, world.donors, c["pace_per_child"], "education",
                             shifted=c["shifted_central"], from_parents=c["from_parents_central"])
    out["combined central"] = ({"displacement": d["central"], "pace": c["pace_per_child"], "pattern": "education", "shifted": c["shifted_central"]}, mix)
    return out


def experiment_saving(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame]:
    tables, rows = [], []
    for name, (settings, sc) in saving_scenarios(cfg, world).items():
        r = run(world, sc)
        tables.append(by_fifth_table(name, r))
        rows.append(summary_row(name, r, **settings))
    return pd.concat(tables), pd.DataFrame(rows)


def saving_grid(cfg: dict, world: World) -> pd.DataFrame:
    """Full factorial over receipt, displacement, contribution pace, distribution and source."""
    rows = []
    for receipt in cfg["receipt"]["scenarios"]:
        now = current_design(cfg, receipt)
        for disp in cfg["grid"]["displacement"]:
            for pace in cfg["grid"]["pace"]:
                for pattern in (("none",) if pace == 0 else ("equal", "signups", "education")):
                    for shift in ((0.0,) if pace == 0 else cfg["grid"]["shifted"]):
                        sc = now.but(displacement=disp)
                        if pace:
                            sc = with_contributions(sc, cfg, world.donors, pace, pattern, shifted=shift)
                        r = run(world, sc)
                        rows.append(summary_row(receipt, r, displacement=disp, pace=pace, pattern=pattern, shifted=shift))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- experiment 3: designs with the same federal deposits

def experiment_designs(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame]:
    tables, rows = [], []
    d, c = cfg["displacement"]["per_saver"], cfg["contributions"]
    for receipt in cfg["receipt"]["scenarios"]:
        now = current_design(cfg, receipt)
        behaviours = {"deposit only": now, "with displacement": now.but(displacement=d["central"]),
                      "with family saving": with_contributions(now.but(displacement=d["central"]), cfg, world.donors, c["pace_per_child"], "education",
                                                               shifted=c["shifted_central"], from_parents=c["from_parents_central"])}
        for behaviour, sc in behaviours.items():
            designs = equal_budget_designs(cfg, sc)
            budget = run(world, designs["current"]).federal_nominal.mean()
            for name, design in designs.items():
                r = run(world, design)
                per_child = r.federal_nominal.mean()
                pv = pv_of_deposits(cfg, world, design)
                rows.append(summary_row(name, r, receipt=receipt, behaviour=behaviour, extra_deposit_per_child=per_child - budget,
                                        extra_cost_billion=(per_child - budget) * cfg["program"]["eligible_children"] / 1e9, pv_deposit_per_child=pv))
                tables.append(by_fifth_table(name, r).assign(receipt=receipt, behaviour=behaviour))
    return pd.concat(tables), pd.DataFrame(rows)


def pv_of_deposits(cfg: dict, world: World, sc: Scenario) -> float:
    """Real present value per eligible child at July 2026 (automatic payment spends the same dollars earlier)."""
    ch = world.children
    o = apply(ch, sc)
    when = ch.birth + o.deposit_age
    discount = (1 + cfg["simulation"]["budget_discount_rate"]) ** (-(when - 18) / 12)
    return float((o.federal_nominal / world.price[when] * discount).mean())


# ---------------------------------------------------------------- break-even boundary

def receipt_from_gap(gap: float, top: float) -> np.ndarray:
    """Receipt by fifth, linear in income rank, holding the highest fifth at `top`."""
    return np.linspace(top - gap, top, QUINTILES)


def break_even_curves(cfg: dict, world: World) -> pd.DataFrame:
    """Cut in other child saving per top-fifth recipient that leaves the dollar gap unchanged."""
    b, c = cfg["break_even"], cfg["contributions"]
    rows = []
    for name, private in b["private_money"].items():
        for gap in np.round(np.arange(b["gap_min"], b["gap_max"] + 1e-9, b["gap_step"]), 4):
            sc = current_design(cfg, tuple(receipt_from_gap(gap, b["top_receipt"])))
            if private["pace"]:
                sc = with_contributions(sc, cfg, world.donors, private["pace"], private["pattern"], shifted=private["shifted"])
            be = break_even(world.children, sc, world.tables, world.price)
            most = run(world, sc.but(displacement=with_top(0.0, 1.0)))
            rows.append({"private_money": name, "receipt_gap": gap, "receipt_lowest": b["top_receipt"] - gap, "receipt_highest": b["top_receipt"],
                         "break_even_cut": be.cut_per_recipient, "feasible": be.feasible, "displacement_per_saver": be.displacement,
                         "largest_feasible_cut": most.ledger["displaced"][-1] / most.receives[-1],
                         "gap_change_without_cut": run(world, sc).gap_change[0]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- uncertainty across market paths

def draw_paths(cfg: dict, n: int | None = None, block: int | None = None, seed_offset: int = 0, equity_shift: float = 0.0,
               since: str | None = None) -> dict[str, np.ndarray]:
    s = cfg["simulation"]
    return bootstrap(load_history(), n or s["market_paths"], block or s["block_months"], cfg["seed"] + 1 + seed_offset, equity_shift, since)


def across_markets(world: World, scenarios: dict[str, Scenario], paths: dict[str, np.ndarray], batch: int = 200) -> dict[str, dict[str, np.ndarray]]:
    """Group means of every scenario on every market path. Behaviour is the same on all paths."""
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
                     "share_of_paths_widening": (change > 0).mean(), "gap_no_program_p50": np.median(before),
                     "gap_no_program_p10": np.percentile(before, 10), "gap_no_program_p90": np.percentile(before, 90),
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


def child_distribution(world: World, sc: Scenario, seed: int) -> pd.DataFrame:
    """Child-level balances and gains on the central path with receipt and contributions drawn, not averaged."""
    ch, rng = world.children, np.random.default_rng(seed)
    o = apply(ch, sc, world.price)
    u = rng.uniform(size=len(ch))
    gets, gives = u < o.receives, u < o.contributes
    grant = child_values(ch, apply(ch, sc.but(contrib_share=0.0, employer_share=0.0, donor_share=0.0), world.price).terms, world.tables)
    full = child_values(ch, o.terms, world.tables)
    family = {k: np.divide(full[k], o.contributes, out=np.zeros(len(ch)), where=o.contributes > 0) for k in ("family", "redirected")}
    scale = np.divide(gets, o.receives, out=np.zeros(len(ch)), where=o.receives > 0)
    account = scale * total(grant, TRUMP_ACCOUNT) + gives * family["family"]
    gain = scale * total(grant) + gives * (family["family"] + family["redirected"])
    return pd.DataFrame({"income_fifth": np.array(FIFTHS)[ch.quintile], "receives": gets, "contributes": gives, "account": account, "gain": gain,
                         "assets_no_program": total(child_values(ch, baseline_terms(ch), world.tables))})


# ---------------------------------------------------------------- global sensitivity

def sensitivity_model(cfg: dict, world: World, markets: dict[float, tuple[dict, np.ndarray]], x: dict[str, float]) -> tuple[float, float, float]:
    """Gap change, no-program gap and change in the ratio for one draw of the uncertain inputs."""
    receipt = tuple(np.round(np.linspace(x["receipt_lowest"], x["receipt_highest"], QUINTILES), 6))
    sc = current_design(cfg, receipt, late_delay=round(x["late_delay_years"], 2)).but(displacement=x["displacement_per_saver"])
    sc = with_contributions(sc, cfg, world.donors, x["contribution_pace"], x["contribution_concentration"], shifted=x["contribution_shifted"])
    sc = with_share_gift(with_employer(sc, cfg, x["employer_coverage"]), cfg, x["share_gift"])
    shift = min(markets, key=lambda s: abs(s - x["equity_return_shift"]))
    tables, price = markets[shift]
    r = evaluate(world.children, sc, tables, price)
    return float(r.gap_change[0]), float(r.gap_before[0]), float(np.log(r.ratio_after[0] / r.ratio_before[0]))


# ---------------------------------------------------------------- robustness of the baseline and the market model

def baseline_variants(cfg: dict) -> dict[str, dict]:
    glide = cfg["assets"]["education_equity_glide"]
    return {
        "main": {},
        "2025 survey only": dict(baseline=dict(waves=(2025,))),
        "four surveys 2016-2025": dict(baseline=dict(waves=(2016, 2019, 2022, 2025))),
        "SIPP child-specific accounts": dict(source="sipp"),
        "all code-2 accounts (may include health accounts)": dict(baseline=dict(edu="edu_all")),
        "deposits titled to the child only": dict(baseline=dict(deposits="child_only")),
        "older siblings share the balance": dict(baseline=dict(older_siblings=True)),
        "ranked by usual income": dict(baseline=dict(income="norminc")),
        "donors aged 13-17 only": dict(baseline=dict(bands=("k13_17",))),
        "income rank persists for 70%": dict(population=dict(persistence=0.7)),
        "planned saving 25% higher": dict(population=dict(scale=1.25)),
        "education accounts on an age-based glide path": dict(assets=make_assets(cfg, edu_equity_birth=glide[0], edu_equity_18=glide[1])),
        "education fee equals Trump Account fee": dict(assets=make_assets(cfg, fee_edu=cfg["assets"]["fee_trump_account"])),
        "Trump Account fee at the 0.1% cap": dict(assets=make_assets(cfg, fee_ta=0.001)),
        "equity return 3 points lower": dict(equity_shift=-0.03),
    }


def robustness(cfg: dict, per_fifth: int | None = None) -> pd.DataFrame:
    rows = []
    c, d = cfg["contributions"], cfg["displacement"]["per_saver"]
    for name, kw in baseline_variants(cfg).items():
        w = make_world(cfg, per_fifth, **kw)
        now = current_design(cfg)
        top = w.children.quintile == QUINTILES - 1
        cases = {"federal deposit only": now, "automatic": now.but(automatic=True), "high displacement": now.but(displacement=d["high"]),
                 "contributions like education saving, new": with_contributions(now, cfg, w.donors, c["pace_per_child"], "education"),
                 "contributions like education saving, all shifted": with_contributions(now, cfg, w.donors, c["pace_per_child"], "education", shifted=1.0)}
        for case, sc in cases.items():
            rows.append(summary_row(case, run(w, sc), baseline=name, top_fifth_savers=w.children.saver[top].mean(),
                                    top_fifth_plan=(w.children.plan_edu + w.children.plan_dep)[top].mean()))
    return pd.DataFrame(rows)


def weighted_share(x: np.ndarray, w: np.ndarray) -> float:
    return float(np.average(x, weights=w))


__all__ = [n for n in dir() if not n.startswith("_")]
