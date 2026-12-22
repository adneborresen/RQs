"""Checks of the two follow-up modules: hand-computable cases, accounting identities, and text against outputs."""
import re

import numpy as np
import pytest

from followups import MODELS
from ta_sim import pipeline, report
from ta_sim.setup import load_config

T = {name: pipeline.read(m.HERE / "outputs") for name, m in MODELS.items()}
NEW = {name: m.run() for name, m in MODELS.items()}
README = {name: (m.HERE / "README.md").read_text() for name, m in MODELS.items()}
no, us = MODELS["norway"], MODELS["us_equity_demand"]
NO, US, MAIN = no.load_config(), us.load_config(), load_config()
SEEN = "observed by parents' wealth"  # a row of the Norwegian table of halves


@pytest.mark.parametrize("name", MODELS)
def test_committed_outputs_come_from_this_code(name):
    assert NEW[name].keys() == T[name].keys()
    for key, d in NEW[name].items():
        a, b = (x.select_dtypes("number").to_numpy(float) for x in (d, T[name][key]))
        assert a.shape == b.shape and np.allclose(a, b, rtol=1e-4, atol=1e-6, equal_nan=True), key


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
    none, some, nearly_all = (no.mean_by_group(persons, mean, r) for r in (0.0, 0.2, 0.9999))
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
    rate, prices = NO["account"]["gains_tax"], (1 + NO["account"]["inflation"]) ** 25
    assert tax == pytest.approx(50000 * rate * (1.03**25 * prices - 1.036**25) / prices)  # 3.6% a year on the 50,000 is tax-free


def test_norway_by_hand():
    d = no.designs(NO).set_index(["design", "weights"])
    progressive, flat = d.loc[("Birth deposit", "progressive")], d.loc[("Birth deposit", "flat")]
    assert progressive.gap_change_market_p10 == pytest.approx(-104688.9 * np.exp(1.28155 * 0.0844 * 5), rel=1e-4)  # 25 years, so 5 = its root
    gap = progressive.gap_change / progressive.gap_closed_pct * -100
    assert progressive.gap_closed_pct_if_savings_grow == pytest.approx(100 * 104688.9 / (gap * 1.01**28), rel=1e-4)
    spent = no.spent_by_fifth(NO, 0.2)
    assert spent.mean() == pytest.approx(np.mean(NO["spent_within_a_year"]), rel=1e-3) and (np.diff(spent) < 0).all()  # fifths by parents' income spend less as it rises
    assert flat.gap_change_one_year_later == pytest.approx(104688.9 * (spent[0] - spent[-1]), rel=1e-4)
    o = no.ownership(NO).query("design == 'birth deposit' and paid_by == 'oil fund'").set_index("age").young_people
    assert o[10] == pytest.approx(2.821 * 1.03**10) and o[25] == pytest.approx(2.821 * 1.03**25)
    f = no.financing(NO)
    assert np.allclose(f[f.paid_by == "child benefit"].paid, 50000)
    assert no.tax_shares()[[0, -1]] == pytest.approx([0.060, 0.464], abs=0.001)
    assert no.monthly_payments(100, 1, 0.0) == pytest.approx(1200) and no.monthly_payments(100, 18, 0.03) < 100 * 12 * 18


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


def test_family_pace_by_hand():
    d = us.family_pace(US)
    assert d.dollars_per_child_a_year.iloc[0] == pytest.approx(0.6e9 / 73.4e6 * 365 / 95, rel=1e-3)  # $600 million from 4 July to 7 October
    assert d.dollars_per_child_a_year.iloc[-1] == pytest.approx(1.5e9 / 73.4e6 * 365 / 170, rel=1e-3)


def test_timing_of_purchases_and_sales_by_hand():
    assert us.replaced(US).loc["family", "middle"] == pytest.approx(0.5 * 0.60 * 0.8)
    r = np.zeros((1, 240))
    whole, part = us.yearly_growth({"r_equity": r}, 0.012)
    assert whole[0, 0] == pytest.approx(0.999**12) and part[0, 0] == pytest.approx(np.mean(0.999 ** np.arange(1, 13)))  # a fee lowers growth
    r[0, 12 * 5] = 0.5  # January 2030 only
    whole, _ = us.yearly_growth({"r_equity": r}, 0.0)
    assert list(whole[:, 0]).index(1.5) == 2030 - 2027
    d, ones = us.flows(US, MAIN), np.ones((len(us.YEARS) - 1, 1))
    a, b = (us.holdings(US, x, (ones, ones), 0.3) for x in (d, d.assign(federal=0.0)))
    assert np.allclose(a["sold"], 0.3 * a["left"])
    gone = (a["left"] - b["left"])[:, 0]
    assert np.allclose(gone[us.YEARS < 2043], 0) and gone[us.YEARS == 2043] > 0  # only births from 2025 received federal money


def test_periods_are_averages_of_the_years():
    p, d, h = (NEW["us_equity_demand"][k] for k in ("periods", "flows", "holdings"))
    row = p.query("case == 'middle' and period == '2027–30'").iloc[0]
    years = lambda x: x[(x.case == "middle") & x.year.between(2027, 2030)]
    assert row.bought == pytest.approx(years(d).bought.mean()) and row.sold_at_18 == pytest.approx(years(h).sold_at_18.mean())
    assert np.allclose(p.after_transfers_and_sales, p.after_transfers - p.sold_at_18)
    assert row.after_transfers_and_additional_sales == pytest.approx(row.after_transfers - years(h).sold_at_18_additional.mean())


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


def test_halves_are_ranked_like_fifths():
    whole = no.savings_at_25(NO, 0.2, groups=10).reshape(2, 5).mean(axis=1)
    assert np.allclose(no.savings_at_25(NO, 0.2, groups=2), whole)  # a half is the mean of its five tenths
    even = no.savings_at_25(NO, 0.0, groups=2)
    assert even[0] == pytest.approx(even[1])
    table = NEW["norway"]["halves"].set_index("case").upper_half_over_lower_half
    assert table["central"] == pytest.approx(whole[1] / whole[0]) and table[SEEN] == pytest.approx(27 / 14)


def test_spending_by_fifth_lies_within_the_observed_shares():
    d, seen = NEW["norway"]["designs"].iloc[0], NO["spent_within_a_year"]
    assert max(seen) > d.spent_lowest > np.mean(seen) > d.spent_highest > min(seen)  # those with little in the bank spend most
    keep = d.value_at_25_lowest * (d.spent_lowest - d.spent_highest)
    assert d.gap_change_one_year_later == pytest.approx(keep)  # a flat payment: the gap moves by the difference in spending


def test_additional_sales_leave_out_what_only_replaces_other_stocks():
    d, ones = us.flows(US, MAIN), np.ones((len(us.YEARS) - 1, 1))
    full, part = us.holdings(US, d, (ones, ones), 0.5, "low")["sold"][:, 0], us.additional_sales(US, d, (ones, ones), "low")[:, 0]
    assert part[0] == full[0] == 0 and (part[1:] < full[1:]).all()
    assert np.allclose(us.additional_sales(US, d, (ones, ones), "high"), us.holdings(US, d, (ones, ones), 0.5, "high")["sold"])  # no transfers: all of it is additional
    zero = d.assign(federal=0.0)
    federal = [x - y for x, y in ((full, us.holdings(US, zero, (ones, ones), 0.5, "low")["sold"][:, 0]), (part, us.additional_sales(US, zero, (ones, ones), "low")[:, 0]))]
    assert np.allclose(federal[1], federal[0] * (1 - us.replaced(US).loc["federal", "most"]))  # each source with its own share
    none = {**US, "transfers": {**US["transfers"], "gifts": {k: 1.0 for k in US["transfers"]["gifts"]}, "federal": {k: 1.0 / US["us_share_of_equities"] for k in US["transfers"]["federal"]},
                                "family": {k: {"from_portfolios": 1.0, "equity_share": 1.0 / US["us_share_of_equities"]} for k in US["transfers"]["family"]}}}
    only_gifted_shares = us.additional_sales(none, d, (ones, ones), "low")[:, 0]
    gifted = US["so_far"]["gifts_new_shares"] + US["so_far"]["gifts_existing_shares"]
    sizes = np.array([us.cohort_size(US, b) for b in range(2009, 2027)])
    assert np.allclose(only_gifted_shares[1:18], 0.5 * gifted * sizes[:17] / sizes.sum())  # everything else only replaces other stocks


# ---------------------------------------------------------------- text and tables

def norway_statements(t) -> list[str]:
    d, kr = t["designs"].set_index(["design", "weights"]), no.kr
    flat, progressive = d.loc[("Birth deposit", "flat")], d.loc[("Birth deposit", "progressive")]
    b, disc = t["budget"].set_index("item")["value"], t["discounting"].set_index("discount_rate")
    base = t["baseline"].pivot(index="case", columns="income_fifth", values="liquid_savings_at_25")
    gap, spent, half = (base.highest - base.lowest)["central"], NO["spent_within_a_year"], t["halves"].set_index("case").upper_half_over_lower_half
    assert half["central"] < half["high"] < half[SEEN]  # "a cross-check points to a larger gap"
    return [
        f"An equally costly progressive deposit narrows the gap by NOK {kr(-progressive.gap_change)}.",
        f"The assumed gap is NOK {round(gap, -4):,.0f},",
        f"The progressive deposit closes {progressive.gap_closed_pct:.0f}% of it. Across the range tested, the share runs from {progressive.gap_closed_pct_if_gap_large:.0f}% to {progressive.gap_closed_pct_if_gap_small:.0f}%",
        f"The highest fifth would hold {flat.ratio_after:.1f} times the savings of the lowest instead of {flat.ratio_before:.1f} times",
        f"the flat deposit narrows the gap by {kr(-flat.gap_change_if_parents_cut)}, because higher-income parents save more often. "
        f"The progressive deposit then narrows it by {kr(-progressive.gap_change_if_parents_cut)}",
        f"with little in the bank spent {100 * spent[0]:.0f}% of the prize within a year, those with most {100 * spent[-1]:.0f}%",
        f"the lowest fifth would spend {100 * flat.spent_lowest:.0f}% and the highest {100 * flat.spent_highest:.0f}%. A year after the payout, the flat deposit has widened the gap by about "
        f"{kr(flat.gap_change_one_year_later)}. The progressive deposit narrows it by {kr(-progressive.gap_change_one_year_later)} instead of {kr(-progressive.gap_change)}",
        f"held {half[SEEN]:.1f} times as much themselves as the others", f"the half with higher-income parents would hold {half['central']:.1f} times as much as the other half",
        f"nearer the top of the range used here, where the progressive deposit closes {progressive.gap_closed_pct_if_gap_large:.0f}%",
        f"the highest fifth of taxpayers pays {100 * no.tax_shares()[-1]:.0f}% of the bill and the lowest {100 * no.tax_shares()[0]:.0f}%",
        f"the gap would be NOK {round(-100 * progressive.gap_change / progressive.gap_closed_pct_if_savings_grow, -3):,.0f}, and the progressive deposit would close {progressive.gap_closed_pct_if_savings_grow:.0f}% of it",
        f"A deposit for one year of births costs NOK {b['cost of one year of births, NOK billion']:.2f} billion",
        f"{b['as % of planned use of the oil fund in 2027']:.2f}% more than the planned use in 2027, which would rise from {b['planned use, % of the fund']:.3f}% to "
        f"{b['planned use with the deposit, % of the fund']:.3f}% of the fund. The fund then gives up about NOK {b['fund income given up every year per year of births, NOK million']:.0f} million of income every year",
        f"NOK {b['cut in child benefit that pays for it, NOK a month per child']:.0f} less a month per child, a cut of {b['same, % of child benefit']:.0f}%",
        f"{b['rise in personal taxes that pays for it, %']:.2f}% more in income, bracket and wealth taxes",
        f"gives up child benefit over 18 years with a present value of {kr(b['child benefit a newborn' + chr(39) + 's family gives up over 18 years, present value, NOK'])}. "
        f"A family with a ten-year-old only pays, about {kr(b['child benefit given up for a child aged ten, present value, NOK'])}",
        f"a promise that falls due 25 years later, as NOK {b['same cost as payments at 25, NOK billion, 25 years later']:.2f} billion",
        f"With returns of 1.5% or 4.5%, the birth deposit would be worth NOK {kr(disc.birth_deposit_at_25_low_return[0.03])} or {kr(disc.birth_deposit_at_25_high_return[0.03])} at 25",
        f"less than half as much, NOK {kr(disc.present_value_of_50000_paid_at_25[0.03])} in present value",
        f"the accounts would hold about NOK {b['in children' + chr(39) + 's accounts after 25 years of births, NOK billion']:.0f} billion",
        f"the deposit would be worth NOK {kr(b['deposit at 25 if gains are taxed'])} at 25 instead of {kr(flat.value_at_25_lowest)}",
        f"{100 * (NO['residents_at_unlock'] / NO['births'] - 1):.0f}% more residents aged 25 in 2053 than births in 2027",
    ]


def equity_statements(t) -> list[str]:
    first, y = t["so_far"].set_index("source"), t["yardsticks"].set_index("flow")
    ahead = lambda what, case: y.loc[f"a year, 2027-30, {what}: {case}"]
    h = t["holdings"].query("case == 'middle' and year > 2026").set_index("year")
    additional = t["flows"].query("case == 'middle'").set_index("year").after_transfers.reindex(h.index)
    starts = lambda x: h.index[x < 0][0]
    in_kind, moved = first.deposited[["gifts_new_shares", "gifts_existing_shares"]].sum(), first.bought["total"] - first.loc["total", ["net_middle", "net_most"]]
    pace, most = t["family_pace"].dollars_per_child_a_year.round().astype(int), ahead("bought", "high, with Treasury's projected payments")
    assert 0.38 < h.change_in_value[2040] / h.value[2040] < 0.42  # "two fifths"
    assert t["flows"].query("case == 'middle' and year > 2029").federal.max() < 0.35  # "fade out after 2029"
    bought, cuts = first.bought["total"], max(pipeline.read()[k].cut_per_dollar_of_deposit.max() for k in ("saving_grid", "combinations", "saving_summary"))
    price, inflow, debt = (US["quoted"][k] for k in ("fund_price", "fund_inflow", "new_treasury_debt"))
    assert round(inflow["since_launch"] / bought - 1) == 3 and inflow["half_year_before"] > inflow["since_launch"]  # "three times as much", "more still"
    held, notice, gift = US["quoted"]["foundation_dell_shares"], US["quoted"]["foundation_prices"], 6.25
    sold = ((held["March"] - held["June"]) * notice["June"] + (held["June"] - held["September"]) * notice["September"]) / 1e9
    assert round(sold / gift, 2) == US["transfers"]["gifts"]["middle"] and US["quoted"]["foundation_securities"] < gift  # "less than the gift"
    below, share = lambda k: f"{100 * (1 - price['latest'] / price[k]):.1f}%", lambda k: f"{100 * debt[k] / debt['total']:.0f}%"
    later = t["periods"].query("period == '2031–44'").set_index("case")
    return [
        f"the accounts bought about ${bought:.1f} billion of US stocks, {y.pct_of_us_equities['first 24 weeks, bought']:.3f}% of what those stocks are worth. "
        f"Under the assumptions here, ${first.net_most['total']:.1f} to ${first.net_fewest['total']:.1f} billion of that was additional demand, ${first.net_middle['total']:.1f} billion in the middle case",
        f"the accounts might buy ${ahead('bought', 'low').billion:.1f} to ${ahead('bought', 'high').billion:.1f} billion a year. "
        f"Of that, ${ahead('after transfers', 'low').billion:.1f} to ${ahead('after transfers', 'high').billion:.1f} billion would be additional: "
        f"between {ahead('after transfers', 'low').pct_of_us_equities:.3f}% and {ahead('after transfers', 'high').pct_of_us_equities:.3f}% of the market each year",
        f"So far that is $0, ${moved.net_middle:.1f} or ${moved.net_most:.1f} billion of the ${bought:.1f} billion",
        f"${in_kind:.1f} billion was never a purchase",
        f"disposed of about ${sold:.2f} billion of Dell shares in 2026", f"were worth ${US['quoted']['foundation_securities']:.1f} billion, less than the gift",
        f"{held['March'] / 1e6:.2f} million in March, {held['June'] / 1e6:.2f} million in June and none in September 2026, worth ${sold:.2f} billion at the prices in its two sale notices",
        f"stood {below('launch')} lower than at launch and {below('october_average')} below its October average",
        f"${price['launch']:.2f} on 2 July, ${price['october_average']:.2f} on average in October, ${price['latest']:.2f} on 18 December 2026",
        f"${inflow['since_launch']:.1f} billion since 2 July, ${inflow['half_year_before']:.1f} billion in the half-year before",
        f"foreign investors bought {share('foreign investors')} of the new marketable debt, the Federal Reserve {share('Federal Reserve')}, money market funds {share('money market funds')} "
        f"and households directly {share('households')}",
        f"on average ${later.after_transfers_and_sales['middle']:.1f} billion a year in the middle case, "
        f"and between −${-later.after_transfers_and_sales['low']:.1f} and +${later.after_transfers_and_sales['high']:.1f} billion across the cases",
        f"it shows {us.bn(later.after_transfers_and_additional_sales['low'])} instead of {us.bn(later.after_transfers_and_sales['low'])} for 2031–44 in the low case, "
        f"and {us.bn(later.after_transfers_and_additional_sales['middle'])} instead of {us.bn(later.after_transfers_and_sales['middle'])} in the middle case",
        f"about {y.pct_of_one_trading_day['first 24 weeks, bought']:.0f}% of one day's trading in US shares and funds [E8], and about {y.pct_of_buybacks['first 24 weeks, bought']:.0f}% of what the companies",
        f"With 16% instead of half, the middle case for 2027–30 would be ${ahead('after transfers', 'middle, with the survey' + chr(39) + 's share').billion:.1f} billion a year instead of ${ahead('after transfers', 'middle').billion:.1f} billion",
        f"the high case would be about ${most.billion:.0f} billion a year, {most.pct_of_us_equities:.3f}% of the market",
        f"imply ${pace[0]} a year per child until 7 October, ${pace[1]} from then to 24 November, and ${pace[2]} in the last four weeks",
        f"family money stays at its average pace since launch, ${pace[3]} a year per child",
        f"The main study tests cuts of up to ${cuts:.2f} per $1 on average",
        f"sales at 18 exceed additional demand from {starts(additional - h.sold_at_18)} and all purchases from {starts(h.bought_less_sold)}. "
        f"If every account were sold in full at 18, they would do so from {starts(additional - h.turned_18)} and {starts(h.bought_less_all_leaving)}",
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
