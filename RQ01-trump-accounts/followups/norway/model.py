"""Follow-up question: a NOK 50,000 birth deposit in Norway, locked until age 25.

Closed-form arithmetic, no simulation of families. Every design has the same expected present value per birth.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.lines import Line2D
from scipy.stats import norm

from ta_sim.figures import BLUE, CLEAR, INK, MUTED, ORANGE, STYLE, save
from ta_sim.report import markdown

HERE = Path(__file__).resolve().parent
FIFTHS = ["lowest", "second", "middle", "fourth", "highest"]


def load_config() -> dict:
    return yaml.safe_load((HERE / "config.yaml").read_text())


# ---------------------------------------------------------------- starting point

def mean_by_group(persons: np.ndarray, mean: np.ndarray, rank_correlation: float, groups: int = 5) -> np.ndarray:
    """Mean deposits of young adults by fifth (or half) of parents' income, if the two ranks have this correlation.

    `persons` and `mean` describe size groups from small to large. Gaussian copula.
    """
    rho = 2 * np.sin(np.pi * rank_correlation / 6)
    upper = norm.ppf(np.append(np.cumsum(persons)[:-1] / persons.sum(), 1.0))
    parents = norm.ppf((np.arange(5000) + 0.5) / 5000)[:, None]
    below = norm.cdf((upper - rho * parents) / np.sqrt(1 - rho**2))
    return (np.diff(below, axis=1, prepend=0) @ mean).reshape(groups, -1).mean(axis=1)


def savings_at_25(cfg: dict, rank_correlation: float, groups: int = 5) -> np.ndarray:
    """Assumed liquid savings at 25 by parents' income. Age 25 lies halfway between the centers of the two published age groups."""
    d = pd.read_csv(HERE / "data" / "bank_deposits_2024.csv", comment="#")
    prices = cfg["baseline_gap"]["prices"]
    d["mean"] = 1e6 * d.total_million / d.persons * prices["November 2026"] / prices["end of 2024"]
    return np.mean([mean_by_group(g.persons.values, g["mean"].values, rank_correlation, groups) for _, g in d.groupby("age")], axis=0)


def baseline(cfg: dict) -> pd.DataFrame:
    return pd.DataFrame([{"case": case, "rank_correlation": corr, "income_fifth": q, "liquid_savings_at_25": v}
                         for case, corr in cfg["baseline_gap"]["rank_correlation"].items() for q, v in zip(FIFTHS, savings_at_25(cfg, corr))])


def halves(cfg: dict) -> pd.DataFrame:
    """A check: savings of the half with higher-income parents over those of the other half, next to an observed ratio by parents' wealth."""
    ratio, seen = lambda corr: float(np.divide(*savings_at_25(cfg, corr, groups=2)[::-1])), cfg["baseline_gap"]["seen_by_halves"]
    rows = [{"case": case, "rank_correlation": corr, "upper_half_over_lower_half": ratio(corr)} for case, corr in cfg["baseline_gap"]["rank_correlation"].items()]
    return pd.DataFrame([*rows, {"case": "observed by parents' wealth", "upper_half_over_lower_half": seen["upper"] / seen["lower"]}])


def spent_by_fifth(cfg: dict, rank_correlation: float) -> np.ndarray:
    """Share of the payout spent within a year, by fifth of parents' income. Spending is known by quarter of bank deposits."""
    return mean_by_group(np.ones(4), np.array(cfg["spent_within_a_year"]), rank_correlation)


# ---------------------------------------------------------------- designs

def growth(rate: float, years: float) -> float:
    return (1 + rate) ** years


def designs(cfg: dict) -> pd.DataFrame:
    """What each design does to the gap at 25. Same expected present value per birth, at the main discount rate."""
    years, g = cfg["unlock_age"], cfg["account"]["real_return"]
    r = cfg["discount_rates"][cfg["main_rate"]]
    spread = np.exp(norm.ppf([0.1, 0.9]) * cfg["account"]["volatility"] * np.sqrt(years))
    keep = {case: 1 - spent_by_fifth(cfg, corr) for case, corr in cfg["baseline_gap"]["rank_correlation"].items()}
    savers, cut = np.array(cfg["parents"]["savers"]), cfg["parents"]["cut_per_krone"]
    base = baseline(cfg).pivot(index="case", columns="income_fifth", values="liquid_savings_at_25")[FIFTHS]
    gap = base.highest - base.lowest
    later = gap["central"] * growth(cfg["baseline_gap"]["growth_check"]["rate"], cfg["baseline_gap"]["growth_check"]["years"])
    everyone = cfg["births"] / cfg["residents_at_unlock"]
    plans = [("Birth deposit", "flat", "birth", 1.0), ("Birth deposit", "progressive", "birth", 1.0), ("Birth deposit", "steeper", "birth", 1.0),
             ("Payment at 25", "flat", "25", 1.0), ("Payment at 25, all residents", "flat", "25", everyone), ("Payment at 25", "progressive", "25", 1.0)]
    rows = []
    for name, weights, when, share in plans:
        paid = cfg["deposit"] * np.array(cfg["designs"][weights]) * (growth(r, years) * share if when == "25" else 1)
        at_25 = paid * (growth(g, years) if when == "birth" else 1)
        change = at_25[-1] - at_25[0]
        market = sorted(change * spread) if when == "birth" else [change, change]
        total = base.loc["central"].values + at_25
        rows.append({
            "design": name, "weights": weights, "paid_lowest": paid[0], "paid_highest": paid[-1], "value_at_25_lowest": at_25[0], "value_at_25_highest": at_25[-1],
            "gap_change": change, "gap_change_market_p10": market[0], "gap_change_market_p90": market[1],
            "gap_closed_pct": -100 * change / gap["central"], "gap_closed_pct_if_gap_small": -100 * change / gap["low"], "gap_closed_pct_if_gap_large": -100 * change / gap["high"],
            "gap_closed_pct_if_savings_grow": -100 * change / later,
            "ratio_before": base.loc["central"].iloc[-1] / base.loc["central"].iloc[0], "ratio_after": total[-1] / total[0],
            "gap_change_if_parents_cut": change - cut * (savers[-1] * at_25[-1] - savers[0] * at_25[0]),
            "spent_lowest": 1 - keep["central"][0], "spent_highest": 1 - keep["central"][-1],
            **{f"gap_change_one_year_later{suffix}": keep[case][-1] * at_25[-1] - keep[case][0] * at_25[0]
               for case, suffix in (("central", ""), ("low", "_if_link_weak"), ("high", "_if_link_strong"))},
            "present_value_per_birth": paid.mean() / (growth(r, years) if when == "25" else 1) / share,
            "market_risk_carried_by": "the young adult" if when == "birth" else "the state"})
    return pd.DataFrame(rows)


def discounting(cfg: dict) -> pd.DataFrame:
    """The payment at 25 that costs as much as the birth deposit, and what the deposit itself grows to."""
    years, d = cfg["unlock_age"], cfg["deposit"]
    rows = [{"discount_rate": r, "basis": name, "equal_cost_payment_at_25": d * growth(r, years),
             "same_paid_to_all_residents": d * growth(r, years) * cfg["births"] / cfg["residents_at_unlock"],
             "present_value_of_50000_paid_at_25": d / growth(r, years)} for name, r in cfg["discount_rates"].items()]
    out = pd.DataFrame(rows)
    lo, hi = cfg["account"]["real_return_range"]
    for name, rate in (("low", lo), ("central", cfg["account"]["real_return"]), ("high", hi)):
        out[f"birth_deposit_at_25_{name}_return"] = d * growth(rate, years)
    return out


def after_gains_tax(cfg: dict) -> tuple[float, float]:
    """The deposit at 25 if gains are taxed like a share savings account, and the tax paid, both in constant prices.

    A yearly return on the money paid in is tax-free; what is not used is carried forward and earns the same rate.
    """
    a, years = cfg["account"], cfg["unlock_age"]
    prices = growth(a["inflation"], years)
    nominal = growth(a["real_return"], years) * prices
    tax = a["gains_tax"] * max(nominal - growth(a["tax_free_return"], years), 0) / prices
    return cfg["deposit"] * (nominal / prices - tax), cfg["deposit"] * tax


# ---------------------------------------------------------------- who pays, and who owns the money

def tax_shares() -> np.ndarray:
    """Share of assessed personal taxes paid by each fifth of the population, ranked by equivalent after-tax income."""
    d = pd.read_csv(HERE / "data" / "income_and_tax_by_decile_2024.csv", comment="#")
    paid = d.share_of_after_tax_income * d.assessed_taxes_pct_of_total_income / d.after_tax_income_pct_of_total_income
    return (paid / paid.sum()).values.reshape(5, 2).sum(axis=1)


def financing(cfg: dict) -> pd.DataFrame:
    """Kroner received and paid today per newborn in each fifth, for one year of births."""
    d = cfg["deposit"]
    paid = {"oil fund": np.zeros(5), "child benefit": np.full(5, 0.2), "personal taxes": tax_shares()}
    rows = []
    for source, share in paid.items():
        for design in ("flat", "progressive"):
            got = d * np.array(cfg["designs"][design])
            rows += [{"paid_by": source, "design": design, "income_fifth": q, "received": a, "paid": b, "net": a - b}
                     for q, a, b in zip(FIFTHS, got, share * 5 * d)]
    return pd.DataFrame(rows)


def monthly_payments(amount: float, years: float, rate: float) -> float:
    """Present value of a payment at the start of every month."""
    return amount * sum(growth(rate, -m / 12) for m in range(round(12 * years)))


def budget(cfg: dict) -> pd.DataFrame:
    b, r, years = cfg["budget"], cfg["discount_rates"][cfg["main_rate"]], cfg["unlock_age"]
    cost = cfg["deposit"] * cfg["births"] / 1e9
    benefit_cut = 100 * cost / b["cost_of_100_kroner_child_benefit_billion"]
    facts = {
        "cost of one year of births, NOK billion": cost,
        "same cost as payments at 25, NOK billion, 25 years later": cost * growth(r, years),
        "as % of planned use of the oil fund in 2027": 100 * cost / b["planned_fund_use_billion"],
        "as % of the oil fund": 100 * cost / b["fund_value_billion"],
        "planned use, % of the fund": 100 * b["planned_fund_use_billion"] / b["fund_value_billion"],
        "planned use with the deposit, % of the fund": 100 * (b["planned_fund_use_billion"] + cost) / b["fund_value_billion"],
        "fund income given up every year per year of births, NOK million": 1000 * cost * r,
        "cut in child benefit that pays for it, NOK a month per child": benefit_cut,
        "same, % of child benefit": 100 * benefit_cut / b["child_benefit_month"],
        "child benefit a newborn's family gives up over 18 years, present value, NOK": monthly_payments(benefit_cut, 18, r),
        "child benefit given up for a child aged ten, present value, NOK": monthly_payments(benefit_cut, 8, r),
        "rise in personal taxes that pays for it, %": 100 * cost / b["personal_taxes_billion"],
        "in children's accounts after 25 years of births, NOK billion": cost * sum(growth(cfg["account"]["real_return"], a) for a in range(years)),
        "deposit at 25 if gains are taxed": after_gains_tax(cfg)[0],
        "tax on gains at 25": after_gains_tax(cfg)[1]}
    return pd.DataFrame([{"item": k, "value": v} for k, v in facts.items()])


def ownership(cfg: dict) -> pd.DataFrame:
    """Public and private assets of one year of births, compared with no program, NOK billion, expected return."""
    years, g, cost = cfg["unlock_age"], cfg["account"]["real_return"], cfg["deposit"] * cfg["births"] / 1e9
    rows = []
    for age in range(years + 1):
        value = cost * growth(g, age)
        reached = age == years
        for design, source, fund, children, families in (
                ("birth deposit", "oil fund", -value, value, 0.0),
                ("birth deposit", "taxes or child benefit", 0.0, value, -value),
                ("payment at 25", "oil fund", -value * reached, value * reached, 0.0)):
            rows.append({"age": age, "design": design, "paid_by": source, "oil_fund": fund, "young_people": children,
                         "other_families_if_they_would_have_saved_it": families})
    return pd.DataFrame(rows)


def run() -> dict[str, pd.DataFrame]:
    cfg = load_config()
    return {"baseline": baseline(cfg), "halves": halves(cfg), "designs": designs(cfg), "discounting": discounting(cfg), "financing": financing(cfg), "budget": budget(cfg), "ownership": ownership(cfg)}


# ---------------------------------------------------------------- tables and figure

def kr(x: float) -> str:
    return "0" if abs(x) < 50 else f"{'−' if x < 0 else ''}{abs(round(x, -2)):,.0f}"


def skr(x: float) -> str:
    return ("+" if x > 50 else "") + kr(x)


def table_designs(t) -> str:
    rows = []
    for d in t["designs"].itertuples():
        amount = kr(d.paid_lowest) + ("" if abs(d.paid_lowest - d.paid_highest) < 1 else f" to {kr(d.paid_highest)}")
        closed = "0%" if abs(d.gap_closed_pct) < 0.5 else f"{d.gap_closed_pct:.0f}% ({d.gap_closed_pct_if_gap_large:.0f}–{d.gap_closed_pct_if_gap_small:.0f}%)"
        rows.append([f"{d.design}, {d.weights}", amount, f"{kr(d.value_at_25_lowest)} / {kr(d.value_at_25_highest)}", skr(d.gap_change), closed, f"{d.ratio_after:.1f}×"])
    before = f"{t['designs'].ratio_before.iloc[0]:.1f}×"
    return markdown(["Same cost per birth, NOK", "Paid per person, lowest to highest fifth", "Worth at 25, lowest / highest fifth", "Change in the gap at 25",
                     "Share of the assumed gap closed (range)", f"Highest ÷ lowest (without: {before})"], rows)


def table_financing(t) -> str:
    d = t["financing"].pivot(index=["paid_by", "design"], columns="income_fifth", values="net")[FIFTHS]
    return markdown(["Net NOK per newborn, paid by", "Deposit", *(q.capitalize() for q in FIFTHS)],
                    [[source.capitalize() if design == "flat" else "", design, *(skr(x) for x in d.loc[(source, design)])]
                     for source in ("oil fund", "child benefit", "personal taxes") for design in ("flat", "progressive")], left=2)


def table_discounting(t) -> str:
    return markdown(["Discount rate, real", "Payment at 25 with the same cost, NOK per person", "Same, if all residents aged 25 are paid"],
                    [[f"{100 * d.discount_rate:.1f}% ({d.basis})", kr(d.equal_cost_payment_at_25), kr(d.same_paid_to_all_residents)] for d in t["discounting"].itertuples()])


def table_ownership(t) -> str:
    d = t["ownership"].set_index(["design", "paid_by", "age"]).sort_index()
    num = lambda x: "0" if abs(x) < 0.05 else f"{'+' if x > 0 else '−'}{abs(x):.1f}"
    rows = []
    for design, source in (("birth deposit", "oil fund"), ("birth deposit", "taxes or child benefit"), ("payment at 25", "oil fund")):
        x = d.loc[(design, source)]
        for col, who in (("oil_fund", "Oil fund (public)"), ("young_people", "Young people (private)"), ("other_families_if_they_would_have_saved_it", "Families who paid, if they would have saved it (private)")):
            if (x[col] != 0).any():
                rows.append([f"{design.capitalize()}, paid by {'the ' if source == 'oil fund' else ''}{source}", who, *(num(x[col][a]) for a in (0, 10, 24, 25))])
    return markdown(["Design and payer", "NOK billion held by", "At birth", "Age 10", "Age 24", "Age 25"], rows, left=2)


TABLES = {"designs": table_designs, "discounting": table_discounting, "financing": table_financing, "ownership": table_ownership}


def draw(t: dict[str, pd.DataFrame]) -> None:
    b = t["baseline"].pivot(index="case", columns="income_fifth", values="liquid_savings_at_25") / 1000
    gap = b.highest - b.lowest
    number = lambda x, _=None: f"{x:,.0f}".replace("-", "−")
    with plt.rc_context(STYLE):
        fig, (ax, own) = plt.subplots(1, 2, figsize=(7.4, 3.9), width_ratios=[1.3, 1])
        d = t["designs"][~t["designs"].design.str.contains("residents")].reset_index(drop=True)
        y, top = np.arange(len(d))[::-1], len(d) + 0.35
        ax.axvspan(-gap["high"], -gap["low"], color="#f0f0f0", zorder=0)
        ax.vlines(-gap["central"], -0.6, len(d) - 0.35, color=MUTED, lw=1, ls=(0, (4, 3)), zorder=1)
        ax.axvline(0, color=MUTED, lw=1, zorder=1)
        ax.hlines(y, d.gap_change_market_p10 / 1000, d.gap_change_market_p90 / 1000, color="#a6a6a6", lw=3, zorder=2)
        ax.plot(d.gap_change / 1000, y, "o", color=INK, ms=6, mec="white", mew=1.2, zorder=3)
        for v, at in zip(d.gap_change / 1000, y):
            ax.annotate("0" if abs(v) < 0.5 else number(v), (v, at), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=7.5, bbox=CLEAR)
        ax.set_yticks(y, [f"{n},\n{w}" for n, w in zip(d.design, d.weights)], color=INK)
        ax.set_ylim(-0.6, top)
        ax.annotate("Whole gap closed\n(assumed, with range)", (-gap["central"], top - 0.05), ha="center", va="top", fontsize=7, color=MUTED)
        ax.set_xlabel("Change in the gap at 25, NOK thousand")
        ax.set_title("a  Highest minus lowest fifth")
        ax.xaxis.set_major_formatter(number)
        o = t["ownership"][t["ownership"].paid_by == "oil fund"]
        dots = (0, (1.5, 1.8))
        for col, color, start in (("young_people", BLUE, 0), ("oil_fund", ORANGE, 3.3)):  # dots of the two colors alternate where the lines coincide
            now = o[o.design == "birth deposit"]
            own.plot(now.age, now[col], color=color, lw=2)
            own.plot([0, 25, 25], [0, 0, now[col].iloc[-1]], color=color, lw=2, ls=(start, (1.5, 5.1)))
        own.set_title("b  Who holds the money")
        own.set_xlabel("Age of the young people born in one year")
        own.set_ylabel("NOK billion, against no program")
        own.set_xlim(0, 25.6)
        own.yaxis.set_major_formatter(number)
        own.grid(axis="y")
        legend = [Line2D([], [], color=BLUE, lw=2, label="Young people (private)"), Line2D([], [], color=ORANGE, lw=2, label="Oil fund (public)"),
                  Line2D([], [], color=INK, lw=2, label="Birth deposit"), Line2D([], [], color=INK, lw=2, ls=dots, label="Payment at 25")]
        save(fig, "figure", "Equal amounts leave the gap in kroner unchanged, progressive ones narrow it",
             "Calculated, prices of November 2026, 3% real return and discount rate. Panel a: dots are the expected return, lines the 10th to 90th percentile of market "
             "outcomes. A payment at 25 is a promised amount, so the state carries that risk. Panel b: paid for by the oil fund.",
             legend, "Panel b:", out=HERE)
