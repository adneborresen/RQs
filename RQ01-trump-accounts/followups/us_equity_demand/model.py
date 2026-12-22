"""Follow-up question: how much additional demand for US equities might Trump Accounts create?

An accounting model of dollar flows. It separates shares the accounts buy, purchases that only replace other
purchases, and changes in value. It says nothing about share prices or motives.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from ta_sim.calibrate import paid_by
from ta_sim.figures import AQUA, BLUE, INK, ORANGE, STYLE, save
from ta_sim.markets import bootstrap, deterministic, load_history
from ta_sim.report import markdown
from ta_sim.setup import current_design
from ta_sim.setup import load_config as load_main

HERE = Path(__file__).resolve().parent
CASES = ("low", "middle", "high")
TRANSFERS = {"low": "most", "middle": "middle", "high": "fewest"}  # few purchases go with most transfers, and the reverse
YEARS = np.arange(2026, 2045)
SOURCES = ("federal", "family", "gifts")


def load_config() -> dict:
    return yaml.safe_load((HERE / "config.yaml").read_text())


# ---------------------------------------------------------------- transfers from other investments

def replaced(cfg: dict) -> pd.DataFrame:
    """Share of each deposited dollar that would have gone into US stocks anyway, by source and case."""
    t, us = cfg["transfers"], cfg["us_share_of_equities"]
    rows = {case: {"federal": t["federal"][case] * us, "family": family_replaced(cfg, case), "gifts": t["gifts"][case]} for case in ("fewest", "middle", "most")}
    return pd.DataFrame(rows).loc[list(SOURCES)]


def family_replaced(cfg: dict, case: str) -> float:
    f = cfg["transfers"]["family"][case]
    return f["from_portfolios"] * f["equity_share"] * cfg["us_share_of_equities"]


def family_pace(cfg: dict) -> pd.DataFrame:
    """Dollars of family money per child under 18, as a yearly rate, between the dates of the official totals."""
    totals = sorted(cfg["so_far"]["family_total_by_date"].items())
    spans = [*zip(totals, totals[1:]), (totals[0], totals[-1])]
    return pd.DataFrame([{"from": a, "to": b, "dollars_per_child_a_year": 1000 * (y - x) / cfg["children"]["under_18_million"] * 365 / (b - a).days} for (a, x), (b, y) in spans])


def so_far(cfg: dict) -> pd.DataFrame:
    """The first 24 weeks: what came in, what the accounts bought, and what is left after transfers."""
    s, out = cfg["so_far"], replaced(cfg)
    rows = [{"source": k, "deposited": s[key], "bought": s[key], **{f"net_{c}": s[key] * (1 - out.loc[k, c]) for c in out}}
            for k, key in (("federal", "federal"), ("family", "family"), ("gifts", "gifts_cash"))]
    rows += [{"source": k, "deposited": s[k], "bought": 0.0, "net_fewest": 0.0, "net_middle": 0.0, "net_most": 0.0} for k in ("gifts_new_shares", "gifts_existing_shares")]
    d = pd.DataFrame(rows)
    return pd.concat([d, pd.DataFrame([{"source": "total", **d.drop(columns="source").sum()}])], ignore_index=True)


# ---------------------------------------------------------------- purchases ahead

def children_paid(main: dict, receipt: str, month: float) -> float:
    """Children whose $1,000 has been paid, `month` months after 1 January 2025, with the main study's timing."""
    sc = current_design(main, receipt)
    prompt = float(np.mean(sc.receipt * sc.prompt))
    return paid_by(month, prompt, sc.prompt_delay_years, float(np.mean(sc.receipt)) - prompt, float(np.mean(sc.late_delay_years)),
                   main["official_payments"]["births_per_year"], sc.processing_months)


def federal_by_year(main: dict, receipt: str) -> np.ndarray:
    """Federal deposits per calendar year from 2027, billion July 2026 dollars."""
    paid = np.diff([children_paid(main, receipt, 12 * (y - 2025)) for y in range(YEARS[1], YEARS[-1] + 2)])
    prices = deterministic(load_history())["price"][0].reshape(-1, 12).mean(axis=1)[YEARS[1:] - 2025]
    return main["program"]["federal_deposit"] / prices * paid / 1e9


def cohort_size(cfg: dict, birth_year: int) -> float:
    """Children of one birth year, million. Those under 18 in 2026 are spread evenly over earlier years."""
    c = cfg["children"]
    return c["births_million"] if birth_year >= 2025 else (c["under_18_million"] - 2 * c["births_million"]) / 16


def flows(cfg: dict, main: dict) -> pd.DataFrame:
    """Purchases by year, source and case, before and after transfers from other investments."""
    out = replaced(cfg)
    rows = []
    for case in CASES:
        a = cfg["ahead"][case]
        federal = np.append(cfg["so_far"]["federal"], federal_by_year(main, a["receipt"]))
        for i, year in enumerate(YEARS):
            children = sum(cohort_size(cfg, b) for b in range(year - 17, year + 1))
            family = cfg["so_far"]["family"] if year == 2026 else children * a["family_per_child"] / 1000
            gifts = cfg["so_far"]["gifts_cash"] if year == 2026 else 0.0
            bought = {"federal": federal[i], "family": family, "gifts": gifts}
            rows.append({"case": case, "year": year, **bought, "bought": sum(bought.values()),
                         "after_transfers": sum(v * (1 - out.loc[k, TRANSFERS[case]]) for k, v in bought.items()),
                         "after_middle_transfers": sum(v * (1 - out.loc[k, "middle"]) for k, v in bought.items())})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- holdings: money put in against changes in value

def yearly_growth(paths: dict, fee: float) -> tuple[np.ndarray, np.ndarray]:
    """Growth of the accounts over each calendar year from 2027, and of a dollar added evenly during that year."""
    monthly = 1 + paths["r_equity"] - fee / 12
    m = np.stack([monthly[:, 12 * (y - 2025): 12 * (y - 2025) + 12] for y in YEARS[1:]])
    from_month = np.cumprod(m[:, :, ::-1], axis=2)[:, :, ::-1]
    return from_month[:, :, 0], from_month.mean(axis=2)


def holdings(cfg: dict, d: pd.DataFrame, growth: tuple[np.ndarray, np.ndarray], sold_at_18: float, case: str = "middle") -> dict[str, np.ndarray]:
    """Accounts of children under 18 by year end, from the money put in, sales in the year a child turns 18, and returns.

    Arrays of year x market path, billion dollars. What is kept after 18 leaves the count at its value.
    """
    x = d[d.case == case].set_index("year")
    whole, part = growth
    n = whole.shape[1]
    births = np.arange(YEARS[0] - 17, YEARS[-1] + 1)
    size = np.array([cohort_size(cfg, b) for b in births])
    pilot = (births >= 2025) & (births <= 2028)
    value, put_in = np.zeros((len(births), n)), np.zeros(len(births))
    out = {k: [] for k in ("value", "put_in", "sold", "left")}
    given = cfg["so_far"]
    for i, year in enumerate(YEARS):
        child = (births <= year) & (births > year - 18)
        new = size * child / (size * child).sum() * x.family[year]
        eligible = pilot & child
        if eligible.any():
            new = new + size * eligible / (size * eligible).sum() * x.federal[year]
        if year == 2026:  # cash gifts went to births from 2016 to 2024; the value at 21 December 2026 is taken as the sum paid in
            dell = (births >= 2016) & (births <= 2024)
            new = new + size * dell / (size * dell).sum() * given["gifts_cash"]
            new = new + size * child / (size * child).sum() * (given["gifts_new_shares"] + given["gifts_existing_shares"])
            value += new[:, None]
            leaving = np.zeros(n)
        else:
            turned_18 = births == year - 18
            leaving = value[turned_18].sum(axis=0)
            value[turned_18], put_in[turned_18] = 0, 0
            value = value * whole[i - 1] + new[:, None] * part[i - 1]
        put_in = put_in + new
        for k, v in (("value", value.sum(axis=0)), ("put_in", np.full(n, put_in.sum())), ("sold", sold_at_18 * leaving), ("left", leaving)):
            out[k].append(v)
    return {k: np.array(v) for k, v in out.items()}


def additional_sales(cfg: dict, d: pd.DataFrame, growth: tuple[np.ndarray, np.ndarray], case: str) -> np.ndarray:
    """Sales at 18 of the additional part of the accounts only, as if the investments they replace would have been sold then too.

    Gifted shares were never counted as purchases, so their sale counts in full.
    """
    left = 1 - replaced(cfg)[TRANSFERS[case]]
    given = {**cfg["so_far"], "gifts_cash": cfg["so_far"]["gifts_cash"] * left.gifts}
    return holdings({**cfg, "so_far": given}, d.assign(federal=d.federal * left.federal, family=d.family * left.family), growth, cfg["ahead"]["sold_at_18"], case)["sold"]


def balance_sheet(cfg: dict, main: dict, d: pd.DataFrame) -> pd.DataFrame:
    """Money put in, changes in value and sales, on the central path and across market paths."""
    hist, fee = load_history(), main["assets"]["fee_trump_account"]
    central = yearly_growth(deterministic(hist), fee)
    many = yearly_growth(bootstrap(hist, main["simulation"]["market_paths"], main["simulation"]["block_months"], main["seed"]), fee)
    rows = []
    for case in CASES:
        h, m = (holdings(cfg, d, g, cfg["ahead"]["sold_at_18"], case) for g in (central, many))
        additional = additional_sales(cfg, d, central, case)
        x = d[d.case == case].set_index("year")
        for i, year in enumerate(YEARS):
            lo, hi = np.percentile(m["value"][i], [10, 90])
            rows.append({"case": case, "year": year, "value": h["value"][i, 0], "money_put_in": h["put_in"][i, 0], "change_in_value": h["value"][i, 0] - h["put_in"][i, 0],
                         "value_p10": lo, "value_p90": hi, "turned_18": h["left"][i, 0], "sold_at_18": h["sold"][i, 0], "sold_at_18_additional": additional[i, 0],
                         "bought_less_sold": x.bought[year] - h["sold"][i, 0], "bought_less_all_leaving": x.bought[year] - h["left"][i, 0]})
    return pd.DataFrame(rows)


def yardsticks(cfg: dict, d: pd.DataFrame) -> pd.DataFrame:
    """The flows against the size of the market."""
    m, first = cfg["market"], so_far(cfg).set_index("source").loc["total"]
    ahead = d[(d.year >= 2027) & (d.year <= 2030)].groupby("case")[["federal", "family", "bought", "after_transfers"]].mean()
    projected = cfg["ahead"]["treasury_projection"]["billion"] / cfg["ahead"]["treasury_projection"]["years"]
    family_middle = ahead.family["middle"] * (family_replaced(cfg, "middle") - family_replaced(cfg, "survey"))
    rows = [("first 24 weeks, bought", first.bought), ("first 24 weeks, after transfers: most", first.net_most), ("first 24 weeks, after transfers: middle", first.net_middle),
            *[(f"a year, 2027-30, bought: {c}", ahead.bought[c]) for c in CASES], *[(f"a year, 2027-30, after transfers: {c}", ahead.after_transfers[c]) for c in CASES],
            ("a year, 2027-30, bought: high, with Treasury's projected payments", ahead.bought["high"] - ahead.federal["high"] + projected),
            ("a year, 2027-30, after transfers: middle, with the survey's share", ahead.after_transfers["middle"] + family_middle)]
    return pd.DataFrame([{"flow": k, "billion": v, "pct_of_us_equities": 100 * v / m["us_equities"], "pct_of_one_trading_day": 100 * v / m["trading_per_day"],
                          "pct_of_household_net_purchases_2025": 100 * v / m["household_net_purchases"], "pct_of_buybacks": 100 * v / m["buybacks"]} for k, v in rows])


def periods(d: pd.DataFrame, h: pd.DataFrame) -> pd.DataFrame:
    """Yearly averages by case and period: what the accounts buy, what is left after transfers, and after sales at 18."""
    x = d.merge(h[["case", "year", "sold_at_18", "sold_at_18_additional"]], on=["case", "year"])
    x["after_transfers_and_sales"] = x.after_transfers - x.sold_at_18
    x["after_transfers_and_additional_sales"] = x.after_transfers - x.sold_at_18_additional
    x["period"] = np.select([x.year < 2027, x.year <= 2030], ["2026", "2027–30"], "2031–44")
    cols = ["federal", "family", "bought", "after_transfers", "sold_at_18", "after_transfers_and_sales", "after_transfers_and_additional_sales"]
    return x[x.year >= 2027].groupby(["case", "period"], sort=False)[cols].mean().reset_index()


def run() -> dict[str, pd.DataFrame]:
    cfg, main = load_config(), load_main()
    d = flows(cfg, main)
    h = balance_sheet(cfg, main, d)
    return {"so_far": so_far(cfg), "transfers": replaced(cfg).reset_index(names="source"), "flows": d, "holdings": h, "periods": periods(d, h), "yardsticks": yardsticks(cfg, d),
            "family_pace": family_pace(cfg)}


# ---------------------------------------------------------------- tables and figure

bn = lambda x: "0" if abs(x) < 0.05 else f"{'−' if x < 0 else ''}{abs(x):,.1f}"

NAMES = {"federal": "Federal $1,000 deposits", "family": "Families and friends", "gifts": "Large cash gifts", "gifts_new_shares": "SpaceX: new shares given",
         "gifts_existing_shares": "Musk and Shotwell: existing shares given", "total": "**Total**"}


def table_so_far(t) -> str:
    return markdown(["Source, 4 July to 21 December 2026, $ billion", "Paid in", "Shares bought by the accounts", "Additional if transfers are largest", "middle case", "no transfers"],
                    [[NAMES[r.source], bn(r.deposited), bn(r.bought), bn(r.net_most), bn(r.net_middle), bn(r.net_fewest)] for r in t["so_far"].itertuples()])


BASIS = {"federal": "Someone has to buy the Treasury debt that pays for the deposits. They give up no stocks, half as many as households and nonprofits hold on average (48.6% of their financial assets), or that full share",
         "family": "None, half or all of the money would have gone into another investment account; new money there goes 0%, 60% or 71% into equities",
         "gifts": "Donors sold no US stocks to raise the cash, only the Dell shares that the foundation disposed of in 2026, or enough for the whole gift"}


def table_transfers(t) -> str:
    share = lambda x: f"{100 * x:.0f}%"
    return markdown(["Share of each dollar that only replaces other holdings of US stocks", "Assumption for no, middle and most transfers", "None", "Middle", "Most"],
                    [[NAMES[r.source], BASIS[r.source], share(r.fewest), share(r.middle), share(r.most)] for r in t["transfers"].itertuples()], left=2)


def table_ahead(t) -> str:
    rows = [[r.case.capitalize() if i % 2 == 0 else "", r.period, bn(r.federal), bn(r.family), bn(r.bought), bn(r.after_transfers), bn(r.sold_at_18), bn(r.after_transfers_and_sales)]
            for i, r in enumerate(t["periods"].itertuples())]
    return markdown(["Case", "Average per year, $ billion", "Federal", "Families", "Bought", "Left after transfers", "Sold at 18", "Left after transfers and sales"], rows, left=2)


def table_holdings(t) -> str:
    d = t["holdings"][t["holdings"].case == "middle"].set_index("year")
    return markdown(["End of year, middle case, $ billion", "Money put in", "Change in value", "Accounts of children under 18", "10th–90th percentile of markets", "Leaving at 18 that year"],
                    [[str(y), bn(d.money_put_in[y]), bn(d.change_in_value[y]), bn(d.value[y]), f"{bn(d.value_p10[y])} to {bn(d.value_p90[y])}", bn(d.turned_18[y])] for y in (2030, 2035, 2040, 2044)])


TABLES = {"so_far": table_so_far, "transfers": table_transfers, "ahead": table_ahead, "holdings": table_holdings}


def draw(t: dict[str, pd.DataFrame]) -> None:
    d, h = t["flows"], t["holdings"]
    with plt.rc_context(STYLE):
        fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.9))
        mid = d[d.case == "middle"].set_index("year")
        bottom = np.zeros(len(YEARS))
        for col, color in (("federal", BLUE), ("family", ORANGE), ("gifts", AQUA)):
            a.bar(YEARS, mid[col], 0.72, bottom=bottom, color=color, edgecolor="white", lw=0.6, zorder=2)
            bottom += mid[col].values
        net, some = {c: d[d.case == c].set_index("year").after_transfers for c in CASES}, [2026, 2027, 2030, 2035, 2040, 2044]
        a.vlines(some, net["low"][some], net["high"][some], color=INK, lw=0.9, zorder=3)
        a.plot(some, net["middle"][some], "o", color=INK, ms=4.5, mec="white", mew=0.9, zorder=4)
        a.set_title("a  Yearly purchases of US stocks")
        a.set_ylabel("$ billion a year")
        a.set_ylim(0)
        a.grid(axis="y")
        m = h[h.case == "middle"].set_index("year")
        b.fill_between(YEARS, 0, m.money_put_in, color=BLUE, lw=0, zorder=2)
        b.fill_between(YEARS, m.money_put_in, m.value, color="#a9cdf5", lw=0, zorder=2)
        b.vlines(YEARS[4::5], m.value_p10[YEARS[4::5]], m.value_p90[YEARS[4::5]], color=INK, lw=0.9, zorder=3)
        b.annotate("Change\nin value", (2037.5, 0.5 * (m.money_put_in[2037] + m.value[2037])), ha="center", va="center", fontsize=7.5)
        b.annotate("Money\nput in", (2037.5, 0.5 * m.money_put_in[2037]), ha="center", va="center", fontsize=7.5, color="white")
        b.set_title("b  What the accounts hold, middle case")
        b.set_ylabel("$ billion")
        b.set_ylim(0)
        b.grid(axis="y")
        for ax in (a, b):
            ax.set_xticks([2026, 2030, 2035, 2040, 2044])
        legend = [Patch(color=BLUE, label="Federal deposits"), Patch(color=ORANGE, label="Families"), Patch(color=AQUA, label="Cash gifts"),
                  Line2D([], [], color=INK, lw=0.9, marker="o", ms=4.5, mfc=INK, mec="white", label="Left after transfers: middle case and range")]
        save(fig, "figure", "The purchases are small next to the market, and part of the growth is change in value",
             "Calculated, July 2026 dollars. US stocks were worth $78,288 billion on 30 September 2026. Panel a: bars are purchases in the middle case (2026: 4 July to 21 December); the range "
             "runs from low purchases with most transfers to high purchases with none, by assumption. Sales by 18-year-olds are not deducted. Panel b: children under 18; lines show the 10th "
             "to 90th percentile of markets.",
             legend, "Panel a:", out=HERE)
