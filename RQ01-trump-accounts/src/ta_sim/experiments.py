"""The three experiments and the break-even boundary on the central market path.

Every function takes the configuration and a World and returns tidy data frames. Nothing here chooses
parameter values: they all come from config.yaml.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from .calibrate import paid_by
from .engine import AGES, NO_PROGRAM, QUINTILES, Children, Scenario, Terms, apply, by_quintile, factor_tables, mean_by_fifth
from .evaluate import Result, break_even, child_level, evaluate, fifth_means, gain_after_cuts, with_top
from .setup import (World, contribution_pattern, current_design, equal_budget_designs, redirect_share, with_contributions, with_drawn_in,
                    with_employer, with_share_gift)

FIFTHS = ["lowest", "second", "middle", "fourth", "highest"]
PATTERNS = ("equal", "signups", "uk_trust_fund", "pennsylvania", "education")
ALL_PATTERNS = ("top_stays_out", *PATTERNS)  # the first was added after review and is run for new money only
SOURCES = ("as assumed", "all new", "child's accounts first")  # of family money in the combined case; the last two were added after review


# ---------------------------------------------------------------- summaries

def run(world: World, sc: Scenario) -> Result:
    return evaluate(world.children, sc, world.tables, world.price)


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
        "cut_per_recipient": r.ledger["displaced"] / np.maximum(r.receives, 1e-12),
        **{f"part_{k}": v[0] for k, v in r.parts.items()},
    })


def summary_row(name: str, r: Result, **extra) -> dict:
    yearly = lambda k: r.ledger[k].mean() / (AGES / 12)
    return {
        "scenario": name, **extra,
        "gap_no_program": r.gap_before[0], "gap_change": r.gap_change[0], "gap_change_pct": 100 * r.gap_change[0] / r.gap_before[0],
        "account_gap": r.account[0, -1] - r.account[0, 0], "family_wealth_gap_change": r.family[0, -1] - r.family[0, 0],
        "ratio_no_program": r.ratio_before[0], "ratio_after": r.ratio_after[0],
        "gain_lowest": r.gain[0, 0], "gain_highest": r.gain[0, -1],
        "receipt_lowest": r.receives[0], "receipt_highest": r.receives[-1], "receipt_mean": r.receives.mean(),
        "federal_deposit_per_child": r.federal_nominal.mean(),
        "cut_per_top_recipient": r.ledger["displaced"][-1] / max(r.receives[-1], 1e-12),
        "cut_per_dollar_of_deposit": r.ledger["displaced"].sum() / max(r.ledger["federal_real"].sum(), 1e-12),
        "contributions_per_child_year": yearly("family_total"), "of_which_moved_from_child_accounts": yearly("family_redirected"),
        "of_which_from_parents_saving": yearly("family_from_parents"),
    }


# ---------------------------------------------------------------- the main question: receipt x family response

def family_responses(cfg: dict, world: World, now: Scenario, pace: float) -> dict[str, Scenario]:
    """What families might do besides claiming the deposit, one response at a time; `pace` is the average added a year per child."""
    give = lambda pattern, shifted=0.0: with_contributions(now, cfg, world, pace, pattern, shifted=shifted)
    return {"nothing else changes": now,
            "savers cut other saving": now.but(displacement=cfg["displacement"]["per_saver"]["high"]),
            "deposit draws in money, lowest fifth": with_drawn_in(now, cfg, world, [1, 0, 0, 0, 0]),
            "deposit draws in money, every fifth": with_drawn_in(now, cfg, world, np.ones(QUINTILES)),
            **{f"{pattern}, new": give(pattern) for pattern in ALL_PATTERNS},
            **{f"{pattern}, moved": give(pattern, 1.0) for pattern in PATTERNS}}


def combinations(cfg: dict, world: World) -> pd.DataFrame:
    """Change in the gap for every receipt scenario and every family response, at the pace seen so far and at the central pace."""
    c = cfg["contributions"]
    return pd.DataFrame([summary_row(name, run(world, sc), receipt=receipt, pace=pace) for receipt in cfg["receipt"]["scenarios"]
                         for pace in (c["pace_all_children"], c["pace_per_child"])
                         for name, sc in family_responses(cfg, world, current_design(cfg, receipt), pace).items()])


# ---------------------------------------------------------------- experiment 1: reaching eligible children

def experiment_reach(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Who gets the deposit, and what missing or waiting for it costs."""
    tables, rows, parts = [], [], []
    auto = run(world, current_design(cfg).but(automatic=True))
    slow = by_quintile(cfg["receipt"]["late_delay_years"]) * np.array(cfg["receipt"]["delay_gradient"])
    lo, hi = cfg["sensitivity"]["ranges"]["late_delay_years"]
    arms = {"no program": NO_PROGRAM, "automatic": current_design(cfg).but(automatic=True)}
    arms |= {f"current: {name}": current_design(cfg, name) for name in cfg["receipt"]["scenarios"]}
    arms |= {f"current: {name}, lowest fifths later": current_design(cfg, name, late_delay=slow) for name in ("equal", "central")}
    arms |= {f"current: central, late electors wait {years} years": current_design(cfg, late_delay=years) for years in (lo, hi)}
    for name, sc in arms.items():
        r = run(world, sc)
        tables.append(by_fifth_table(name, r))
        rows.append(summary_row(name, r))
        if name.startswith("current"):
            never = (1 - r.receives) * auto.gain[0]  # shortfall against automatic payment = never paid + paid late
            short = auto.gain[0] - r.gain[0]
            parts.append(pd.DataFrame({"scenario": name, "income_fifth": FIFTHS, "receipt": r.receives, "automatic_gain": auto.gain[0],
                                       "current_gain": r.gain[0], "lost_never_received": never, "lost_to_delay": short - never,
                                       "delay_share_of_shortfall": (short - never) / short,
                                       "mean_age_at_deposit": fifth_means(world.children, apply(world.children, sc).deposit_age) / 12}))
    return pd.concat(tables), pd.DataFrame(rows), pd.concat(parts)


def value_by_deposit_age(world: World, paths: dict) -> pd.DataFrame:
    """Real value at 18 of one $1,000 deposit by age at deposit, children born January 2027."""
    b = 24
    central = 1000 * world.tables["N_ta"][0, b, :AGES:12]
    draws = 1000 * factor_tables(paths, world.assets)["N_ta"][:, b, :AGES:12]
    q = np.percentile(draws, [10, 50, 90], axis=0)
    return pd.DataFrame({"age_at_deposit": np.arange(18), "central_path": central, "p10": q[0], "p50": q[1], "p90": q[2]})


# ---------------------------------------------------------------- experiment 2: changes in family saving

def experiment_sources(world: World) -> pd.DataFrame:
    """The same $500 a year in the account, financed three ways, for a child with $1,000 a year already going into a 529."""
    ch = Children(np.arange(QUINTILES), np.full(QUINTILES, 24), np.full(QUINTILES, 1000.0), np.zeros(QUINTILES), np.full(QUINTILES, 0.5))
    base = Scenario(grant=0)
    ways = {"moved from the child's 529": base.but(redirect=0.5),
            "moved from the parents' own saving": base.but(contrib_share=1, contrib_amount=500, from_parents=1.0),
            "extra saving: the family spends less": base.but(contrib_share=1, contrib_amount=500)}
    rows = []
    for source, sc in ways.items():
        r = evaluate(ch, sc, world.tables, world.price)
        rows.append({"source_of_500_a_year": source, "account_at_18": r.account[0, 0], "change_in_child_assets": r.gain[0, 0],
                     "change_in_family_wealth": r.family[0, 0]})
    return pd.DataFrame(rows)


def saving_scenarios(cfg: dict, world: World, receipt="central") -> dict[str, tuple[dict, Scenario]]:
    """Named combinations of displacement, contributions, their distribution and their source."""
    now = current_design(cfg, receipt)
    c, d = cfg["contributions"], cfg["displacement"]["per_saver"]
    out = {"federal deposit only": ({}, now)}
    for level in ("low", "central", "high"):
        out[f"displacement {level}"] = ({"displacement": d[level]}, now.but(displacement=d[level]))
    for pattern in PATTERNS:
        for source, shift in (("new", 0.0), ("half moved", 0.5), ("all moved", 1.0)):
            sc = with_contributions(now, cfg, world, c["pace_per_child"], pattern, shifted=shift)
            out[f"contributions {pattern}, {source}"] = ({"pace": c["pace_per_child"], "pattern": pattern, "shifted": shift}, sc)
    m = cfg["employer"]["coverage"]
    out["employer match, equal coverage"] = ({"employer": m}, with_employer(now, cfg, m, graded=False))
    out["employer match, graded coverage"] = ({"employer": m}, with_employer(now, cfg, m))
    out["share gifts to claimed accounts"] = ({"share_gift": 1}, with_share_gift(now, cfg))
    out["existing balances moved in"] = ({"stock_transfer": c["stock_transfer"]}, now.but(stock_transfer=c["stock_transfer"]))
    out["parents save less elsewhere"] = ({"parent_offset": 1}, now.but(parent_offset=1.0))
    for source in SOURCES:
        name = "combined central" if source == "as assumed" else f"combined, {source}"
        out[name] = ({"displacement": d["central"], "pace": c["pace_per_child"], "pattern": "education", "shifted": source}, combined(cfg, world, now, source=source))
    return out


def combined(cfg: dict, world: World, sc: Scenario, pattern="education", pace: float | None = None, source="as assumed") -> Scenario:
    """Central displacement plus family money, by default at the central pace.

    `source`: "as assumed" takes what is not new half from the child's other accounts and half from the parents' own
    saving, "child's accounts first" takes it from the child's accounts as far as they reach, "all new" from neither.
    """
    c = cfg["contributions"]
    child, parents = np.array(c["shifted_central"]), np.array(c["from_parents_central"])
    shifted, own = {"as assumed": (child, parents), "all new": (0.0, 0.0), "child's accounts first": (child + parents, 0.0)}[source]
    return with_contributions(sc.but(displacement=cfg["displacement"]["per_saver"]["central"]), cfg, world, pace or c["pace_per_child"], pattern, shifted=shifted, from_parents=own)


def experiment_saving(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame]:
    tables, rows = [], []
    for name, (settings, sc) in saving_scenarios(cfg, world).items():
        r = run(world, sc)
        tables.append(by_fifth_table(name, r))
        rows.append(summary_row(name, r, **settings))
    return pd.concat(tables), pd.DataFrame(rows)


def moved_as_first_coded(cfg: dict, world: World, pattern="education") -> float:
    """Change in the gap when "all moved" is coded as in commit d0e8c0f, before any result was seen.

    There, contributors were drawn as for new money and could move only what they had themselves planned to
    save. Most had planned nothing, so most of the money stayed new to the child, which is not what the
    hypothesis describes. Kept so that readers can see what the revision changed.
    """
    ch, sc = world.children, with_contributions(current_design(cfg), cfg, world, cfg["contributions"]["pace_per_child"], pattern)
    o, plan, t = apply(ch, sc, world.price), ch.plan_edu + ch.plan_dep, Terms()
    moved = o.contributes * np.minimum(by_quintile(sc.contrib_amount)[ch.quintile], plan) / 12
    for table, x in (("C_edu", ch.plan_edu), ("C_dep", ch.plan_dep)):
        t.window("moved_out", table, -moved * np.divide(x, plan, out=np.zeros(len(ch)), where=plan > 0), o.claim_age, ch.growth_end)
    out = mean_by_fifth(ch, t, world.tables)["moved_out"][0]
    return float(run(world, sc).gap_change[0] + out[-1] - out[0])


def private_money(cfg: dict, world: World) -> pd.DataFrame:
    """New family money under each observed pattern: who gives more, and what it does to the gap."""
    c, rows = cfg["contributions"], []
    for pattern in ALL_PATTERNS:
        weights = contribution_pattern(cfg, pattern, world.education)
        for pace in (c["pace_all_children"], c["pace_per_child"], cfg["grid"]["pace"][-1]):
            r = run(world, with_contributions(current_design(cfg), cfg, world, pace, pattern))
            rows.append({"pattern": pattern, "pace_per_child": pace, "highest_to_lowest": weights[-1] / weights[0],
                         "dollars_lowest": pace * weights[0], "dollars_highest": pace * weights[-1],
                         "difference_per_year": pace * (weights[-1] - weights[0]), "gap_change": r.gap_change[0],
                         "gap_change_pct": 100 * r.gap_change[0] / r.gap_before[0], "ratio_after": r.ratio_after[0]})
    return pd.DataFrame(rows)


def rule_of_thumb(levers: pd.DataFrame, receipt_gap, new_money, moved_money, cut, receipt_highest: float) -> float:
    """Linear approximation of the change in the gap, built from the four levers.

    All arguments are highest-minus-lowest differences per eligible child: receipt (0 to 1), dollars a year that are
    new to the child, dollars a year moved in from the child's other accounts, and dollars cut once from other child
    saving. `receipt_highest` is the receipt at which the last lever, stated per recipient, was measured.
    """
    per_unit = (levers.change_in_gap / levers.step_size).set_axis(levers.lever)
    return (100 * receipt_gap * per_unit["receipt gap"] + new_money * per_unit["new family money, highest fifth"]
            + moved_money * per_unit["family money moved from other child accounts, highest fifth"] + cut * per_unit["other child saving, highest fifth"] / receipt_highest)


def saving_grid(cfg: dict, world: World) -> pd.DataFrame:
    """Full factorial over receipt, displacement, contribution pace, distribution and source, next to the rule of thumb."""
    rows, lever, highest = [], levers(cfg, world), current_design(cfg).receipt[-1]
    apart = lambda x: x[-1] - x[0]
    for receipt in cfg["receipt"]["scenarios"]:
        now = current_design(cfg, receipt)
        for pace in cfg["grid"]["pace"]:
            for pattern in (("none",) if pace == 0 else ("equal", "signups", "education")):
                given = pace * contribution_pattern(cfg, pattern, world.education) if pace else np.zeros(QUINTILES)
                for shift in ((0.0,) if pace == 0 else cfg["grid"]["shifted"]):
                    sc = with_contributions(now, cfg, world, pace, pattern, shifted=shift) if pace else now
                    for disp in cfg["grid"]["displacement"]:
                        r = run(world, sc.but(displacement=disp))
                        flows = r.ledger
                        moved = given * np.divide(flows["family_redirected"], flows["family_total"], out=np.zeros(QUINTILES), where=flows["family_total"] > 0)
                        differ = {"receipt_gap": apart(r.receives), "new_money_gap": apart(given - moved), "moved_money_gap": apart(moved), "cut_gap": apart(flows["displaced"])}
                        rows.append(summary_row(receipt, r, displacement=disp, pace=pace, pattern=pattern, shifted=shift, **differ,
                                                rule_of_thumb=rule_of_thumb(lever, *differ.values(), highest)))
    return pd.DataFrame(rows)


def levers(cfg: dict, world: World) -> pd.DataFrame:
    """How far each lever moves the dollar gap, one at a time from the central deposit-only case."""
    now = current_design(cfg)
    r, claims = run(world, now), now.receipt
    change = lambda sc: run(world, sc).gap_change[0] - r.gap_change[0]
    redirect, _ = redirect_share(world.children, now, np.array([0, 0, 0, 0, 10.0]))
    cut = run(world, now.but(displacement=with_top(0.0, 0.5)))
    rows = [("receipt gap", "10 points wider", 10, 0.10 * r.gain[0, -1] / r.receives[-1]),
            ("new family money, highest fifth", "$10 more a year per child", 10,
             change(now.but(contrib_share=with_top(0.0, claims[-1]), contrib_amount=10 / claims[-1]))),
            ("new family money, lowest fifth", "$10 more a year per child", 10,
             change(now.but(contrib_share=[claims[0], 0, 0, 0, 0], contrib_amount=10 / claims[0]))),
            ("family money moved from other child accounts, highest fifth", "$10 more a year per child", 10, change(now.but(redirect=redirect))),
            ("other child saving, highest fifth", "$100 less per recipient, once", 100,
             100 * (cut.gap_change[0] - r.gap_change[0]) / (cut.ledger["displaced"][-1] / cut.receives[-1]))]
    out = pd.DataFrame(rows, columns=["lever", "step", "step_size", "change_in_gap"])
    out["size_that_equals_the_central_deposit_effect"] = out.step_size * r.gap_change[0] / out.change_in_gap.abs()
    return out


def unseen_cuts(cfg: dict, world: World) -> pd.DataFrame:
    """What cuts in savings that the survey does not show would do to the gap, by who cuts and what the savings would have earned."""
    ch, t, now, per_dollar = world.children, world.tables, current_design(cfg), cfg["displacement"]["unseen_per_dollar"]
    o, before, rows = apply(ch, now, world.price), run(world, now).gap_change[0], []
    for label, x in (("as in a 529 plan", "edu"), ("as in a bank account", "dep")):
        lost = fifth_means(ch, o.ledger["federal_real"] * t[f"V_{x}"][0, ch.birth, o.deposit_age])  # per $1 cut for every $1 received
        for who, sign in (("lowest", 1), ("highest", -1)):
            value = lost[0 if who == "lowest" else -1]
            rows.append({"fifth_that_cuts": who, "savings_would_have_grown": label, "cut_per_dollar": per_dollar, "gap_change": before + sign * per_dollar * value,
                         "added_to_gap_change": sign * per_dollar * value, "cut_per_dollar_that_gives_zero": before / value if who == "highest" else np.nan})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- experiment 3: designs with the same federal deposits

def experiment_designs(cfg: dict, world: World) -> tuple[pd.DataFrame, pd.DataFrame]:
    tables, rows = [], []
    for receipt in cfg["receipt"]["scenarios"]:
        now = current_design(cfg, receipt)
        behaviors = {"deposit only": now, "with displacement": now.but(displacement=cfg["displacement"]["per_saver"]["central"]),
                      "with family saving": combined(cfg, world, now)}
        for behavior, sc in behaviors.items():
            designs = equal_budget_designs(cfg, sc)
            budget = run(world, designs["current"]).federal_nominal.mean()
            for name, design in designs.items():
                r = run(world, design)
                per_child = r.federal_nominal.mean()
                rows.append(summary_row(name, r, receipt=receipt, behavior=behavior, extra_deposit_per_child=per_child - budget,
                                        extra_cost_billion=(per_child - budget) * cfg["program"]["eligible_children"] / 1e9,
                                        pv_deposit_per_child=pv_of_deposits(cfg, world, design)))
                tables.append(by_fifth_table(name, r).assign(receipt=receipt, behavior=behavior))
    return pd.concat(tables), pd.DataFrame(rows)


def design_patterns(cfg: dict, world: World) -> pd.DataFrame:
    """The same designs, central receipt, with family money that follows each giving pattern at two paces, by where the money comes from."""
    now, c = current_design(cfg), cfg["contributions"]
    return pd.DataFrame([summary_row(name, run(world, design), source=source, pace=pace, pattern=pattern) for source in SOURCES for pace in (c["pace_all_children"], c["pace_per_child"])
                         for pattern in ALL_PATTERNS for name, design in equal_budget_designs(cfg, combined(cfg, world, now, pattern, pace, source)).items()])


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
    """Cut in other child saving per top-fifth recipient that leaves the dollar gap unchanged.

    Held fixed: receipt of 70% in the highest fifth, timing fitted to official payments, no displacement
    in other fifths, central market path. Private money varies between curves and takes no displacement.
    """
    b, rows = cfg["break_even"], []
    for name, private in b["private_money"].items():
        for gap in np.round(np.arange(b["gap_min"], b["gap_max"] + 1e-9, b["gap_step"]), 4):
            sc = current_design(cfg, tuple(receipt_from_gap(gap, b["top_receipt"])))
            if private["pace"]:
                sc = with_contributions(sc, cfg, world, private["pace"], private["pattern"], shifted=private["shifted"])
            be = break_even(world.children, sc, world.tables, world.price, b["max_cut_per_dollar"])
            rows.append({"private_money": name, "receipt_gap": gap, "receipt_lowest": b["top_receipt"] - gap, "receipt_highest": b["top_receipt"],
                         "gap_change_without_cut": be.gap_change_without_cut, "break_even_cut": be.cut_per_recipient, "feasible": be.feasible,
                         "displacement_per_saver": be.displacement, "largest_feasible_cut": be.largest_feasible_cut})
    return pd.DataFrame(rows)


def break_even_limits(cfg: dict, world: World) -> pd.DataFrame:
    """The widest receipt gap that cuts by highest-fifth savers can offset, by how and when they cut and how likely savers are to claim."""
    b, rows = cfg["break_even"], []

    def dollar_for_dollar(sc):
        return run(world, sc.but(displacement=with_top(0.0, b["max_cut_per_dollar"]))).gap_change[0]

    def otherwise(sc, no_better_off):
        return gain_after_cuts(world.children, sc, world.tables, world.price, no_better_off)[-1] - run(world, sc).gain[0, 0]

    for rule, change in (("$1 per $1, right after the deposit", dollar_for_dollar), ("$1 per $1, in equal steps to age 18", lambda sc: otherwise(sc, False)),
                         ("until the child has no more at 18", lambda sc: otherwise(sc, True))):
        for odds in b["limit_saver_odds"]:
            at = lambda gap: current_design(cfg, tuple(receipt_from_gap(gap, b["top_receipt"]))).but(saver_odds=odds)
            now = current_design(cfg).but(saver_odds=odds)
            o, top = apply(world.children, now, world.price), world.children.quintile == QUINTILES - 1
            rows.append({"highest_fifth_savers_cut": rule, "saver_odds": odds,
                         "savers_among_highest_fifth_recipients": o.receives[top & world.children.saver].sum() / o.receives[top].sum(),
                         "receipt_gap_offset": brentq(lambda gap: change(at(gap)), 0, b["top_receipt"] - 0.01, xtol=1e-4), "gap_change_central": change(now)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- checks against official payments

def payments(cfg: dict) -> pd.DataFrame:
    """Children paid by month in every receipt scenario, next to the official totals."""
    o, rows = cfg["official_payments"], []
    for name in cfg["receipt"]["scenarios"]:
        sc = current_design(cfg, name)
        ever, prompt = sc.receipt.mean(), sc.prompt[0] * sc.receipt.mean()
        for month in sorted({*np.arange(18.5, 48.1, 0.5), *o["fit"], *o["check"]}):
            rows.append({"scenario": name, "months_since_jan_2025": month,
                         "model": paid_by(month, prompt, sc.prompt_delay_years, ever - prompt, cfg["receipt"]["late_delay_years"], o["births_per_year"],
                                          cfg["program"]["processing_months"]),
                         "official": {**o["fit"], **o["check"]}.get(month), "used_in_fit": month in o["fit"]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- children, not only means

def child_distribution(cfg: dict, world: World) -> pd.DataFrame:
    """Percentiles across children within a fifth on the central path, once it is settled who takes part."""
    ch, rows = world.children, []
    now = current_design(cfg)
    for name, sc in {"federal deposit only": now, "automatic": now.but(automatic=True), "combined central": combined(cfg, world, now)}.items():
        base, gain = child_level(ch, sc, world.tables, world.price, seed=cfg["seed"])
        for q, label in enumerate(FIFTHS):
            m = ch.quintile == q
            for measure, x in (("without program", base[m]), ("with program", (base + gain)[m])):
                held = lambda share: np.sort(x)[-round(share * len(x)):].sum() / x.sum()  # by the children with most
                rows.append({"scenario": name, "income_fifth": label, "measure": measure, "mean": x.mean(), "share_with_nothing": (x < 1).mean(),
                             "held_by_top_1pct": held(0.01), "held_by_top_10pct": held(0.10),
                             **{f"p{p}": np.percentile(x, p) for p in (10, 25, 50, 75, 90, 99)}})
    return pd.DataFrame(rows)
