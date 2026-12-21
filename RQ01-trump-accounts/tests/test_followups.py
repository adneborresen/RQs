"""Checks of the two follow-up modules: hand-computable cases, accounting identities, and text against outputs."""
import re

import numpy as np
import pytest

from followups import MODELS
from ta_sim import pipeline, report
from ta_sim.setup import load_config

T = {name: pipeline.read(m.HERE / "outputs") for name, m in MODELS.items()}
README = {name: (m.HERE / "README.md").read_text() for name, m in MODELS.items()}
no, us = MODELS["norway"], MODELS["us_equity_demand"]
NO, US, MAIN = no.load_config(), us.load_config(), load_config()


# ---------------------------------------------------------------- Norway

def test_every_design_costs_the_same_in_present_value():
    d = no.designs(NO)
    assert np.allclose(d.present_value_per_birth, 50000)
    assert all(np.mean(w) == 1 for w in NO["designs"].values())


def test_the_deposit_grows_as_by_hand():
    d = no.designs(NO).set_index(["design", "weights"])
    assert 50000 * 1.03**25 == pytest.approx(104688.9, abs=0.1)
    assert d.gap_change["Birth deposit", "flat"] == d.gap_change["Payment at 25", "flat"] == 0
    assert d.gap_change["Birth deposit", "progressive"] == pytest.approx((0.5 - 1.5) * 104688.9, abs=0.1)
    assert d.gap_change["Payment at 25", "progressive"] == pytest.approx(d.gap_change["Birth deposit", "progressive"])
    assert d.value_at_25_lowest["Payment at 25, all residents", "flat"] == pytest.approx(104688.9 * 56420 / 66453, abs=0.1)


def test_savings_by_parents_income_follow_the_assumed_correlation():
    persons, mean = np.array([50.0, 30.0, 20.0]), np.array([0.0, 100.0, 400.0])
    average = persons @ mean / persons.sum()
    none, some, nearly_all = (no.mean_by_fifth(persons, mean, r) for r in (0.0, 0.2, 0.9999))
    assert np.allclose(none, average) and some.mean() == pytest.approx(average, rel=1e-3)
    assert (np.diff(some) > 0).all()
    assert np.allclose(nearly_all, [0, 0, 50, 100, 400], atol=3)  # sorted: the top fifth holds the largest deposits


def test_public_and_private_assets_add_up_to_no_change():
    d = no.ownership(NO)
    assert np.allclose(d.oil_fund + d.young_people + d.other_families_if_they_would_have_saved_it, 0)
    first = d[(d.age == 0) & (d.design == "birth deposit") & (d.paid_by == "oil fund")].iloc[0]
    assert first.young_people == pytest.approx(50000 * 56420 / 1e9)


def test_who_pays_in_norway():
    share = no.tax_shares()
    assert share.sum() == pytest.approx(1) and (np.diff(share) > 0).all()
    d = no.financing(NO).groupby(["paid_by", "design"])[["received", "paid"]].sum()
    assert np.allclose(d.received, 250000)
    assert np.allclose(d.paid.drop("oil fund"), 250000) and (d.paid.loc["oil fund"] == 0).all()
    net, tax = no.after_gains_tax(NO)
    assert net + tax == pytest.approx(50000 * 1.03**25)


# ---------------------------------------------------------------- US equity demand

def test_gifts_of_shares_are_not_purchases():
    d = us.so_far(US).set_index("source")
    assert (d.loc[["gifts_new_shares", "gifts_existing_shares"], ["bought", "net_most", "net_middle", "net_fewest"]] == 0).all(axis=None)
    assert d.deposited["total"] > 13  # official: more than $13 billion
    assert d.bought["total"] == pytest.approx(d.deposited["total"] - 1.40 - 1.71)
    assert (d.net_most <= d.net_middle).all() and (d.net_middle <= d.net_fewest).all() and np.allclose(d.net_fewest, d.bought)


def test_transfers_by_hand():
    out = us.replaced(US)
    assert out.loc["family", "most"] == pytest.approx(0.71 * 0.8) and out.loc["federal", "most"] == pytest.approx(0.486 * 0.8)
    assert (out["fewest"] == 0).all()


def test_federal_flows_reproduce_official_payments_and_end():
    paid = [us.children_paid(MAIN, "central", m) for m in (21, 48, 12 * 80)]
    assert paid[0] == pytest.approx(1985037, rel=0.02)
    assert paid[2] == pytest.approx(4 * 3606400 * 0.59, rel=1e-3)  # births of four years x mean receipt
    late = us.federal_by_year(MAIN, "central")
    assert late[-1] < 0.05 < late[0] and late.sum() * 1e9 < 1000 * paid[2]


def test_children_under_18_add_up():
    assert sum(us.cohort_size(US, b) for b in range(2009, 2027)) == pytest.approx(73.4)


def test_balances_without_returns_are_the_money_put_in():
    d = us.flows(US, MAIN)
    ones = np.ones((len(us.YEARS) - 1, 1))
    h = us.holdings(US, d, (ones, ones), 0.5)
    assert np.allclose(h["value"][:, 0], h["put_in"][:, 0])
    paid = d[d.case == "middle"].bought.to_numpy(copy=True)
    paid[0] += US["so_far"]["gifts_new_shares"] + US["so_far"]["gifts_existing_shares"]
    assert np.allclose(np.cumsum(paid), h["value"][:, 0] + np.cumsum(h["left"][:, 0]))  # everything paid in is held or has left
    assert np.allclose(h["sold"], 0.5 * h["left"])


# ---------------------------------------------------------------- text and tables

def norway_statements(t) -> list[str]:
    d, kr = t["designs"].set_index(["design", "weights"]), no.kr
    flat, progressive = d.loc[("Birth deposit", "flat")], d.loc[("Birth deposit", "progressive")]
    b, disc = t["budget"].set_index("item")["value"], t["discounting"].set_index("discount_rate")
    base = t["baseline"].pivot(index="case", columns="income_fifth", values="liquid_savings_at_25")
    gap = (base.highest - base.lowest)["central"]
    return [
        f"An equally costly progressive deposit narrows the gap by NOK {kr(-progressive.gap_change)}.",
        f"That is {progressive.gap_closed_pct:.0f}% of the gap if the gap is NOK {round(gap, -4):,.0f}",
        f"the share runs from {progressive.gap_closed_pct_if_gap_large:.0f}% to {progressive.gap_closed_pct_if_gap_small:.0f}%",
        f"the flat deposit narrows the gap by {kr(-flat.gap_change_if_parents_cut)}",
        f"The progressive deposit then narrows it by {round(-progressive.gap_change_if_parents_cut, -3):,.0f}",
        f"the flat deposit has widened the gap by {round(flat.gap_change_one_year_later, -3):,.0f} a year after the payout",
        f"The progressive deposit still narrows it by {kr(-progressive.gap_change_one_year_later)}",
        f"A deposit for one year of births costs NOK {b['cost of one year of births, NOK billion']:.2f} billion",
        f"a promise that falls due 25 years later, as NOK {b['same cost as payments at 25, NOK billion, 25 years later']:.2f} billion",
        f"less than half as much, NOK {kr(disc.present_value_of_50000_paid_at_25[0.03])} in present value",
        f"{b['as % of planned use of the oil fund in 2027']:.2f}% more than the planned use in 2027, which would rise from {b['planned use, % of the fund']:.3f}% to "
        f"{b['planned use with the deposit, % of the fund']:.3f}% of the fund",
        f"about NOK {b['fund income given up every year per year of births, NOK million']:.0f} million of income every year",
        f"NOK {b['cut in child benefit that pays for it, NOK a month per child']:.0f} less a month per child, a cut of {b['same, % of child benefit']:.0f}%",
        f"{b['rise in personal taxes that pays for it, %']:.2f}% more in income, bracket and wealth taxes",
        f"With returns of 1.5% or 4.5%, the birth deposit would be worth NOK {kr(disc.birth_deposit_at_25_low_return[0.03])} or {kr(disc.birth_deposit_at_25_high_return[0.03])} at 25",
        f"the accounts would hold about NOK {b["in children's accounts after 25 years of births, NOK billion"]:.0f} billion",
        f"the deposit would be worth NOK {kr(b['deposit at 25 if gains are taxed'])} at 25 instead of {kr(flat.value_at_25_lowest)}",
        f"{100 * (NO['residents_at_unlock'] / NO['births'] - 1):.0f}% more residents aged 25 in 2053 than births in 2027",
    ]


def equity_statements(t) -> list[str]:
    first, y = t["so_far"].set_index("source"), t["yardsticks"].set_index("flow")
    ahead = lambda what, case: y.loc[f"a year, 2027-30, {what}: {case}"]
    h = t["holdings"].query("case == 'middle' and year > 2026").set_index("year")
    negative = lambda col: h.index[h[col] < 0][0]
    in_kind = first.deposited[["gifts_new_shares", "gifts_existing_shares"]].sum()
    assert 0.38 < h.change_in_value[2040] / h.value[2040] < 0.42  # "two fifths"
    assert t["flows"].query("case == 'middle' and year > 2029").federal.max() < 0.35  # "fade out after 2029"
    return [
        f"the accounts bought about ${first.bought['total']:.1f} billion of US stocks, {y.pct_of_us_equities['first 24 weeks, bought']:.3f}% of what those stocks are worth",
        f"Between ${first.net_most['total']:.1f} billion and all of it is additional demand",
        f"might buy ${ahead('bought', 'low').billion:.1f} to ${ahead('bought', 'high').billion:.1f} billion a year",
        f"${ahead('after transfers', 'low').billion:.1f} to ${ahead('after transfers', 'high').billion:.1f} billion would be additional",
        f"between {ahead('after transfers', 'low').pct_of_us_equities:.3f}% and {ahead('after transfers', 'high').pct_of_us_equities:.3f}% of the market each year",
        f"${in_kind:.1f} billion was never a purchase",
        f"sales exceed purchases from {negative('bought_less_sold')} in the middle case",
        f"If all of it is sold, they do from {negative('bought_less_all_leaving')}",
    ]


CASES = [("norway", s) for s in norway_statements(T["norway"])] + [("us_equity_demand", s) for s in equity_statements(T["us_equity_demand"])]


@pytest.mark.parametrize("name, phrase", CASES)
def test_results_quoted_in_the_followups(name, phrase):
    assert phrase in re.sub(r"[*]", "", README[name])


@pytest.mark.parametrize("name", MODELS)
def test_followup_tables_match_their_outputs(name):
    assert report.fill(README[name], T[name], MODELS[name].TABLES) == README[name]


@pytest.mark.parametrize("name, letter", [("norway", "N"), ("us_equity_demand", "E")])
def test_followup_sources_are_listed(name, letter):
    text = README[name] + (MODELS[name].HERE / "config.yaml").read_text()
    used = set(re.findall(rf"\b{letter}\d+\b", " ".join(re.findall(r"\[([^\]]*)\]", text))))
    assert used and all(f"| {key} |" in README[name] for key in used)
    main = set(re.findall(r"\[(S\d+)[ \]]", text))
    assert all(f"| {key} |" in (report.ROOT / "docs/SOURCES.md").read_text() for key in main)
