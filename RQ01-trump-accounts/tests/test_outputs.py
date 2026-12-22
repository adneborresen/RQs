"""Checks on the committed results: tables agree with each other, and the text agrees with the tables."""
import re

import numpy as np
import pandas as pd
import pytest

from ta_sim import figures, pipeline, report
from ta_sim.baseline import scf_children, sipp_children
from ta_sim.engine import AGES, factor_tables
from ta_sim.fetch import ROOT
from ta_sim.hypotheses import verdicts
from ta_sim.markets import annualized, load_history
from ta_sim.setup import central_path, load_config, make_assets
from ta_sim.uncertainty import redraw_results

CFG, T = load_config(), pipeline.read()
README, RESULTS = report.README.read_text(), report.RESULTS.read_text()
METHODS, EVIDENCE = ((ROOT / "docs" / name).read_text() for name in ("METHODS.md", "EVIDENCE.md"))
DOCS = [report.README, ROOT / "HYPOTHESES.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / "followups").glob("*/README.md"))]
money, signed, pct = report.money, report.signed, report.pct
hundreds, signed_hundreds = lambda x: money(round(x, -2)), lambda x: signed(round(x, -2))


# the results the texts draw on, by name
REACH, SAVING, MARKET = T["reach_summary"].set_index("scenario"), T["saving_summary"].set_index("scenario"), report._main_market(T)
NOW, ROBUST, GRID = REACH.loc["current: central"], T["robustness"].set_index(["scenario", "baseline"]), T["saving_grid"]
KIDS = T["child_distribution"].set_index(["scenario", "income_fifth", "measure"]).sort_index()
DESIGNS = T["designs_summary"].query("receipt == 'central' and behavior == 'deposit only'").set_index("scenario")
BY_SOURCE = T["designs_patterns"].set_index(["source", "pace", "pattern", "scenario"]).gap_change.unstack()
PATTERNS = BY_SOURCE.loc["as assumed"]
AT_45 = T["combinations"].query("pace == 45 and receipt == 'central'").set_index("scenario").gap_change
ERRORS = pd.read_csv(ROOT / "data/processed/scf_baseline_errors.csv").set_index("statistic")
GRID_CHECK, LIMITS = T["grid_checks"].set_index("baseline"), T["break_even_limits"].set_index(["highest_fifth_savers_cut", "saver_odds"])
UNSEEN = T["unseen_cuts"].set_index(["fifth_that_cuts", "savings_would_have_grown"])
FIRST = "combined, child's accounts first"
OFFSET, EAGER = ([100 * LIMITS.receipt_gap_offset[rule, odds] for rule in ("$1 per $1, right after the deposit", "$1 per $1, in equal steps to age 18", "until the child has no more at 18")] for odds in (1, 5))
GAPS, DEPOSIT = ROBUST.gap_no_program["federal deposit only"], ROBUST.gap_change["federal deposit only"]
LIMITED = [money(GAPS[f"529 saving stops at ${limit:,} per child"]) for limit in CFG["assets"]["education_balance_limits"]]
REDRAWS = T["redraws"].set_index("scenario")
PAID, BIRTHS = CFG["official_payments"]["fit"][21], CFG["official_payments"]["births_per_year"] * 21 / 12
BY_DECEMBER = T["payments"].query("months_since_jan_2025 == 23.67").model / 1e6


def importance(table: str) -> tuple[str, str]:
    """Total-order indices of family money and of the federal deposit, percent without the sign."""
    d = T[table].query("output == 'gap_change'").set_index("input").total_order
    return tuple(pct(d[next(k for k in d.index if k.startswith(start))]).strip("%") for start in ("family money", "federal"))


IMPORTANCE = [importance(f"sensitivity{k}_indices") for k in ("", "_low_pace", "_low_pace_and_spread")]


def held_by_largest(families: int) -> float:
    """Share of the highest fifth's average assets at 18, without the program, that comes from the surveyed families with most."""
    assets = make_assets(CFG)
    table, d = factor_tables(central_path(CFG), assets), scf_children(assets).query("quintile == 4")
    at_18 = sum(d[f"plan_{x}"] * table[f"C_{x}"][0, :, AGES].mean() for x in ("edu", "dep"))
    by_family = (d.weight * at_18).groupby([d.wave, d.family]).sum().sort_values(ascending=False)
    return by_family.iloc[:families].sum() / by_family.sum()


def followup_statements() -> list[str]:
    norway, stocks = (pipeline.read(ROOT / "followups" / name / "outputs") for name in ("norway", "us_equity_demand"))
    progressive = norway["designs"].query("design == 'Birth deposit' and weights == 'progressive'").gap_change.iloc[0]
    first, share = stocks["so_far"].set_index("source").loc["total"], stocks["yardsticks"].set_index("flow").pct_of_us_equities["first 24 weeks, bought"]
    return [f"An equally costly progressive deposit narrows it by about NOK {round(-progressive, -2):,.0f}.",
            f"in 24 weeks they bought about ${first.bought:.1f} billion, {share:.3f}% of what US stocks are worth. Between ${first.net_most:.1f} billion and all of it was additional demand"]


def readme_statements() -> list[str]:
    """Phrases of the README that contain results, rebuilt from outputs/."""
    late = T["reach_cost_of_delay"].query("scenario == 'current: central' and income_fifth == 'lowest'").iloc[0]
    reversed_receipt = T["break_even"].query("receipt_gap == -0.2").set_index("private_money").gap_change_without_cut
    top = T["saving_by_fifth"].query("income_fifth == 'highest'").set_index("scenario")
    moved, new = top.loc["contributions education, all moved"], top.loc["contributions education, new"]
    share, ratios, ratio_automatic = ROBUST.gap_change_pct["federal deposit only"], ROBUST.loc["federal deposit only"], ROBUST.ratio_after["automatic"]
    extreme, small = 100 * ROBUST.gain_highest["automatic"] / ROBUST.gap_no_program["automatic"], GAPS.min()  # all of the highest fifth and none of the lowest
    few_points, steep = T["combinations"].query("receipt == 'high' and scenario == 'savers cut other saving'").iloc[0], [BY_SOURCE.steep[:, pace, "education"] for pace in (45, 100)]
    levers, highest = T["levers"].set_index("lever").change_in_gap, KIDS.loc["federal deposit only", "highest"]
    opt_in = [f"current: {k}" for k in CFG["receipt"]["scenarios"]]
    at_100 = [k for k in SAVING.index if k.startswith("contributions") and k.endswith("new")]
    stays_out = T["saving_patterns"].query("pattern == 'top_stays_out'").set_index("pace_per_child").gap_change
    other = SAVING.gap_change[[k for k in SAVING.index if k.startswith(("employer", "share gifts"))]] - NOW.gap_change
    drawn_in = AT_45[[f"deposit draws in money, {who}" for who in ("lowest fifth", "every fifth")]]
    receipts, by_hand = np.array(list(CFG["receipt"]["scenarios"].values())), T["illustration"].set_index("quantity").dollars
    bank, plan = UNSEEN.loc["lowest", "as in a bank account"], UNSEEN.loc["lowest", "as in a 529 plan"]
    middle, with_cuts = SAVING.loc["combined central"], T["designs_summary"].query("receipt == 'central' and behavior == 'with displacement'").set_index("scenario")
    new_share = 1 - np.sum([CFG["contributions"][k] for k in ("shifted_central", "from_parents_central")], axis=0)
    assert ratios.ratio_no_program.min() < 10.5 and ratios.ratio_no_program.max() > 1000 and (DEPOSIT.round() == round(NOW.gap_change)).sum() >= len(DEPOSIT) - 2
    return [
        f"If {pct(NOW.receipt_lowest)} of the lowest fifth and {pct(NOW.receipt_highest)} of the highest receive it, an assumption based on similar programs, the gap at 18 grows by {money(NOW.gap_change)}. "
        f"That is {share.min():.0f}% to {share.max():.0f}%, depending on the starting data.",
        f"received it soon after birth and nobody in the lowest did, the gap would grow by about {hundreds(REACH.gain_highest['automatic'])}, or {extreme.min():.0f}% to {extreme.max():.0f}%",
        f"cut $1 per $1 of deposit, the gap would still grow, by {money(AT_45['savers cut other saving'])} instead of {money(NOW.gap_change)}. "
        f"With a smaller difference in receipt, such as {pct(few_points.receipt_lowest)} against {pct(few_points.receipt_highest)}, it would {'narrow' if few_points.gap_change < -50 else 'widen'}",
        f"US stocks go on earning {100 * annualized(load_history()['r_equity'].values):.2f}% a year above inflation",
        f"giving as in Pennsylvania would add about {hundreds(AT_45['pennsylvania, new'] - NOW.gap_change)} to the gap if the money is new, more than twice the {money(NOW.gap_change)} from the deposit, "
        f"but only about {hundreds(AT_45['pennsylvania, moved'] - NOW.gap_change)} if it is moved",
        "in the narrowest range tested: family money of ${} to ${} a year, no more uneven than in Pennsylvania".format(*CFG["sensitivity"]["repeats"]["runs"]["sensitivity_low_pace_and_spread"]["contribution_pace"]),
        f"suppose all of it is new. The total change is then {signed_hundreds(AT_45['top_stays_out, new'])} if the highest fifth adds nothing and {signed_hundreds(AT_45['equal, new'])} if every fifth adds the same. "
        f"It is {signed_hundreds(AT_45['uk_trust_fund, new'])} to {signed_hundreds(AT_45['pennsylvania, new'])} if giving follows similar programs in the UK and Pennsylvania, "
        f"and {signed_hundreds(AT_45['education, new'])} if it follows today's education saving. If the money is only moved from other savings, the last three become "
        + "{}, {} and {}.".format(*(signed_hundreds(AT_45[f"{k}, moved"]) for k in ("uk_trust_fund", "pennsylvania", "education"))),
        f"narrow the gap by {hundreds(-DESIGNS.gap_change['progressive'])} to {hundreds(-DESIGNS.gap_change['steep'])} before any family money",
        f"One child in ten holds {pct(highest.held_by_top_10pct['without program'])} of the highest fifth's savings. In the main case the median child goes from nothing to about {hundreds(highest.p50['with program'])} in the highest fifth",
        f"receives the deposit {100 * (NOW.receipt_highest - NOW.receipt_lowest):.0f} points more often. The gap would stay the same if children in the lowest fifth received about "
        f"${10 * NOW.gap_change / -levers['new family money, lowest fifth']:.0f} a year more in new family money",
        f"A grid of {len(GRID)} combinations varies receipt as above, cuts of ${GRID.displacement.min():.0f} to ${GRID.displacement.max():.0f} per $1, and family money of ${GRID.pace.min():.0f} to ${GRID.pace.max():.0f} a year",
        f"Of these, {(GRID.gap_change < -50).sum()} narrow the gap by more than $50 and {(GRID.gap_change > 50).sum()} widen it by more than $50",
        f"The average gain is {money(by_hand['mean gain, 60% receive $1,000'])} and {money(by_hand['mean gain, 90% receive $1,000'])}, so the gap widens by {money(by_hand['change in the gap'])}",
        f"had saved {money(by_hand['cut in other saving per recipient that restores the gap'])} less elsewhere",
        f"{100 * NOW.receipt_lowest:.0f} against {100 * NOW.receipt_highest:.0f} is {NOW.receipt_lowest / NOW.receipt_highest:.2f}",
        f"In the highest fifth {pct(highest.share_with_nothing['without program'])} of children have no such savings, and two surveyed families supply {pct(held_by_largest(2))} of the average. "
        f"The gap has a standard error of {money(ERRORS.se['gap_at_18'])}, and other data and settings give {hundreds(GAPS.min())} to {hundreds(GAPS.max())}",
        f"With central receipt it ends with {ratios.ratio_after.min():.0f} to {ratios.ratio_after.max():.0f} times as much, and with automatic payment {ratio_automatic.min():.0f} to {ratio_automatic.max():.0f} times",
        f"average {money(late.automatic_gain - late.current_gain)} less than with automatic payment: {money(late.lost_never_received)} from children who never receive the deposit and {money(late.lost_to_delay)} from receiving it late",
        f"the central {signed(NOW.gap_change)} becomes {signed(REACH.gap_change['current: central, lowest fifths later'])}",
        f"payments equal to {PAID:,} deposits, about {pct(PAID / BIRTHS)} of children born since January 2025",
        f"{pct(REACH.receipt_mean['current: low'])} of parents ever ask as well as one in which {pct(REACH.receipt_mean['current: high'])} do",
        f"balance is about {money(round(moved.trump_account_balance, -3))} but its gain about {hundreds(moved.gain_in_child_assets)}",
        f"balance and gain are both about {hundreds(new.gain_in_child_assets)}",
        f"change the gap by {money(round(other.min()))} to {money(other.max())} in the cases tested",
        f"they offset {OFFSET[0]:.0f} points, or {EAGER[0]:.0f} if savers are likelier to claim. Spread evenly over the years to 18, they offset {OFFSET[1]:.0f} to {EAGER[1]:.0f}. "
        f"Only if these families cut until the child is no better off do they offset more, {OFFSET[2]:.0f} to {EAGER[2]:.0f}.",
        f"With all responses at once the gap widens by {money(middle.gap_change)}, or {middle.gap_change_pct:.0f}%: cuts of ${middle.displacement:.2f} per $1, and ${middle.pace:.0f} a year spread like planned education saving, "
        f"the most uneven pattern. Of that money {pct(new_share[0])} is new in the lowest fifth and {pct(new_share[-1])} in the highest. The rest comes half from the child's other accounts and half from the parents' own savings. "
        f"If it came from the child's accounts first, the gap would widen by {money(SAVING.gap_change[FIRST])}",
        f"if savers in every fifth cut $1 per $1, the gap narrows on {pct(MARKET.share_of_paths_narrowing['displacement high'])} of the simulated market paths",
        "the weights are {} in the progressive design and {} in the steeper one".format(*(" and ".join((", ".join(f"{x:g}" for x in w[:-1]), f"{w[-1]:g}")) for w in CFG["designs"]["progressive_weights"].values())),
        f"savers also cut ${middle.displacement:.2f} per $1 of deposit, and the share of the money that is new falls from {pct(new_share[0])} in the lowest fifth to {pct(new_share[-1])} in the highest. "
        "The rest comes half from the child's other accounts and half from the parents' own savings",
        f"It narrows the gap by {money(-with_cuts.gap_change['uniform'])} if savers cut ${middle.displacement:.2f} per $1",
        f"one dollar per dollar at about {OFFSET[0]:.0f} points",
        f"received the deposit 20 points more often. The gap would narrow by {money(-reversed_receipt['none'])}, but widen by {money(reversed_receipt['new money, like early sign-ups'])} with new family money",
        f"makes them {100 * (DESIGNS.pv_deposit_per_child['uniform'] / DESIGNS.pv_deposit_per_child['current'] - 1):.0f}% more expensive in present value",
        f"by {-DESIGNS.gap_change_pct['progressive']:.1f}% or {-DESIGNS.gap_change_pct['steep']:.1f}% of the starting gap, "
        f"and by {-100 * DESIGNS.gap_change['progressive'] / small:.1f}% or {-100 * DESIGNS.gap_change['steep'] / small:.1f}% of the smallest one tested",
        "the change runs from {} to {} at $45 a year and from {} to {} at $100".format(*(signed(x) for s in steep for x in (s.min(), s.max()))),
        f"cost {money(DESIGNS.extra_deposit_per_child['universal_1000'])} more per child than the central case, or about ${DESIGNS.extra_cost_billion['universal_1000']:.1f} billion",
        f"Effect on the central result, {signed(NOW.gap_change)}",
        f"{signed(MARKET.gap_change_p10['current: central'])} to {signed(MARKET.gap_change_p90['current: central'])} between the 10th and 90th percentile, "
        f"with a median of {money(MARKET.gap_change_p50['current: central'])} and a mean of {money(MARKET.gap_change_mean['current: central'])}",
        f"{signed(REACH.gap_change[opt_in].min())} to {signed(REACH.gap_change[opt_in].max())} across receipt scenarios; "
        f"{signed(stays_out[100])} to {signed(SAVING.gap_change[at_100].max())} across giving patterns at $100 a year",
        f"None on the {money(NOW.gap_change)} itself", f"so {signed(SAVING.gap_change['contributions signups, all moved'])} for sign-up giving, all moved, is about zero",
        f"{pct(ERRORS.estimate['own_edu_q1'], 1)} in the lowest fifth, {pct(ERRORS.estimate['own_edu_q5'], 1)} in the highest",
        f"{100 * receipts[:, 0].min():.0f}–{100 * receipts[:, 0].max():.0f}% of the lowest fifth, {100 * receipts[:, -1].min():.0f}–{100 * receipts[:, -1].max():.0f}% of the highest",
        f"what each would do to the central {signed(NOW.gap_change)}",
        f"{signed(drawn_in.iloc[0])} if only the lowest fifth responds; {signed(drawn_in.iloc[1])} if every fifth does",
        f"{signed(AT_45['top_stays_out, new'])} at $45 a year",
        f"$0 if the highest fifth's recipients cut {100 * UNSEEN.cut_per_dollar_that_gives_zero['highest', 'as in a 529 plan']:.0f} cents per $1 on average and those savings would have grown like a 529. "
        f"Still {signed(UNSEEN.gap_change['highest', 'as in a bank account'])} at {100 * UNSEEN.cut_per_dollar['highest', 'as in a bank account']:.0f} cents if they would have grown like a bank account",
        f"{signed(bank.gap_change)} to {signed(plan.gap_change)} if they cut {100 * plan.cut_per_dollar:.0f} cents per $1",
        f"Still {signed(DEPOSIT['income rank persists for 70%'])}. If 30% change rank, the starting gap falls to {money(GAPS['income rank persists for 70%'])}",
        f"by about {hundreds(T['saving_first_coding'].gap_change.iloc[0])} instead of {money(SAVING.gap_change['contributions education, all moved'])}",
        f"(commit `d0e8c0f`) to {money(NOW.gap_no_program)}",
        f"the central change is {money(DEPOSIT['equity return 3 points lower'])} instead of {money(NOW.gap_change)}",
        *followup_statements(),
    ]


def results_statements() -> list[str]:
    """The same for docs/RESULTS.md."""
    big = GRID[GRID.gap_change.abs() > 500]
    error = (big.rule_of_thumb / big.gap_change - 1).abs()
    market = T["market_summary"].query("scenario == 'current: central'").set_index("market_model")
    band = lambda name: f"{money(market.gap_change_p10[name])} to {money(market.gap_change_p90[name])}"
    paid = T["payments"].groupby("scenario").model.last() / 1e6
    without, gains = KIDS["mean"].loc["automatic", :, "without program"], T["saving_by_fifth"].pivot(index="scenario", columns="income_fifth", values="gain_in_child_assets")
    highest_share = (gains.highest / gains.sum(axis=1)).map(pct)
    lowest_2025 = ROBUST.loc["automatic", "2025 survey only"]
    ever = {k: f"{100 * REACH.receipt_mean[f'current: {k}']:.0f}" for k in ("low", "central", "high")}
    wait, moved = [signed(REACH.gap_change[f"current: central, late electors wait {years} years"]) for years in (2, 8)], ["contributions education, all moved", "contributions signups, all moved"]
    return [
        f"every one of the {len(GRID)} combinations",
        f"the typical error is {pct(error.median())}, and nine in ten are within {pct(error.quantile(0.9))}",
        "Three assumed shares of parents who ever ask for the deposit, {low}, {central} and {high} percent".format(**ever),
        f"between {paid.min():.1f} and {paid.max():.1f} million children by January 2029",
        f"It gives {BY_DECEMBER.min():.2f} to {BY_DECEMBER.max():.2f} million payments by 21 December 2026",
        f"The central change then grows from {signed(NOW.gap_change)} to {signed(REACH.gap_change['current: central, lowest fifths later'])}. "
        f"Even if every fifth received the deposit equally often, the gap would widen by {money(REACH.gap_change['current: equal, lowest fifths later'])}",
        f"with 2 or 8 years instead of 5 on average, the central change is {wait[0]} or {wait[1]}",
        f"{band('12-month blocks')} with blocks of 12 months, {band('120-month blocks')} with blocks of 120 months, {band('history since 1952 only')} with history since 1952, "
        f"and {band('equity return 3 points lower')} with stock returns 3 points lower",
        "in {} percent of the variation and the deposit in {} percent. With at most 50 dollars, the shares are {} and {} percent. With at most 50 dollars and no more unevenness than in Pennsylvania, "
        "they are {} and {} percent".format(*(x for pair in IMPORTANCE for x in pair)),
        "the deposit's share in panel a would be {1} percent, because the receipt gap would then also decide who gets family money. "
        "Family money would still be involved in {0} percent".format(*importance("sensitivity_money_follows_accounts_indices")),
        f"The central case under {len(GAPS) - 1} other readings",
        f"is {money(NOW.gap_change)} in all but two rows",
        f"The lowest fifth averages {money(without['lowest'])} per child in the main case but {money(lowest_2025.gap_no_program / (lowest_2025.ratio_no_program - 1))} with the 2025 survey alone. "
        f"That its average is above the second fifth's ({money(without['second'])})",
        f"Two surveyed families supply {pct(held_by_largest(2))} of the highest fifth's average",
        f"with those limits the starting gap is {LIMITED[0]} or {LIMITED[1]}",
        f"Over {REDRAWS.redraws.iloc[0]} new draws the {money(NOW.gap_change)} varies",
        "The draw used here gives {} for moved money that follows education saving and {} for sign-up giving. ".format(*(signed(SAVING.gap_change[k]) for k in moved))
        + "The average draw gives {} and {}".format(signed(round(REDRAWS.gap_change_mean[moved[0]], -1)), signed(REDRAWS.gap_change_mean[moved[1]])),
        f"the ratio rises in {GRID_CHECK.ratio_rises['income rank persists for 70%']} of the {len(GRID)} combinations, all of them with giving that follows education saving",
        f"but {highest_share['federal deposit only']} of the total. If families add $100 a year the way they now save for education, it gains {highest_share['contributions education, new']} "
        f"if that money is new and {highest_share['contributions education, all moved']} if it is only moved",
        f"the gap narrows by {money(-AT_45['top_stays_out, new'])} at the pace of giving seen so far ($45 a year per child)",
        f"the difference between nothing and about {hundreds(NOW.gain_lowest / NOW.receipt_lowest)}",
    ]


def methods_statements() -> list[str]:
    """The same for docs/METHODS.md, with the counts and averages of the inputs."""
    donors, history, sens = scf_children(make_assets(CFG)), load_history(), CFG["sensitivity"]
    yearly = [f"{100 * annualized(history[k].values):.2f}%" for k in ("r_equity", "r_bond", "r_bill", "infl")]
    runs = [n * (2 + len(sens["ranges"]) + 2) for n in (sens["base_samples"], sens["repeats"]["base_samples"])]
    return [
        f"{5 * CFG['simulation']['children_per_fifth']:,} simulated children",
        f"That is {len(donors[['wave', 'family']].drop_duplicates()):,} sampled families",
        "{} for stocks, {} for bonds, {} for bills, with {} inflation".format(*yearly),
        f"$100 a year is therefore {money(SAVING.contributions_per_child_year['contributions equal, new'])}.",
        f"they cost {money(DESIGNS.pv_deposit_per_child['uniform'])} per child instead of {money(DESIGNS.pv_deposit_per_child['current'])}",
        f"plus {len(GAPS) - 1} alternative baselines", f"Spread over {REDRAWS.redraws.iloc[0]} new draws",
        f"ten inputs, {runs[0]:,} model runs", f"512 base samples and {runs[1]:,} runs each",
        f"the model gives {BY_DECEMBER.min():.2f} to {BY_DECEMBER.max():.2f} million payments by 21 December 2026",
        f"two families supply {pct(held_by_largest(2))} of average savings and twelve supply {pct(held_by_largest(12))}",
        f"Applying these limits lowers the starting gap to {LIMITED[0]} or {LIMITED[1]}",
        f"from {signed(SAVING.gap_change['existing balances moved in'])} to +$915",  # the second number: scratch calculation, see the sentence
    ]


@pytest.mark.parametrize("phrase", readme_statements())
def test_results_quoted_in_the_readme(phrase):
    assert phrase in re.sub(r"\*\*", "", README)


@pytest.mark.parametrize("phrase", results_statements())
def test_results_quoted_in_the_results_document(phrase):
    assert phrase in re.sub(r"\*", "", RESULTS)


@pytest.mark.parametrize("phrase", methods_statements())
def test_numbers_quoted_in_the_methods(phrase):
    assert phrase in re.sub(r"\*", "", METHODS)


def test_tables_in_the_texts_match_the_outputs():
    assert report.fill(README, T, report.TABLES) == README and report.fill(RESULTS, T, report.MORE) == RESULTS


def test_claims_without_a_number():
    p50, share = KIDS.p50.loc["federal deposit only"].unstack(), SAVING.gap_change
    assert (p50["without program"] == 0).all() and p50["with program"]["lowest"] == 0  # the median child starts with nothing
    assert (KIDS.p50.loc["federal deposit only", "highest", "with program"]) > 3000
    assert abs(share["contributions equal, new"] - NOW.gap_change) < 1  # equal giving changes nothing
    assert (T["reach_by_fifth"].query("scenario != 'no program'").gain_in_child_assets > 0).all()  # every fifth gains
    assert (GRID.ratio_after < GRID.ratio_no_program).all()  # "in relative terms the gap narrows"
    assert GRID_CHECK.ratio_rises_only_with["income rank persists for 70%"] == "education" and (GRID_CHECK.ratio_rises.drop("income rank persists for 70%") == 0).all()
    moves = GRID[GRID.gap_change.abs() > 50]
    assert (np.sign(moves.gap_change) == np.sign(moves.rule_of_thumb)).all()
    education = lambda source: share[f"contributions education, {source}"] - NOW.gap_change
    assert education("all moved") / education("new") == pytest.approx(0.2, abs=0.01)  # "about a fifth"
    donors = scf_children(make_assets(CFG))
    held = donors[(donors.quintile == 0) & (donors.plan_edu > 0)]
    assert len(held[["wave", "family"]].drop_duplicates()) == 5
    step = T["levers"].set_index("lever").change_in_gap
    assert step["receipt gap"] == pytest.approx(step["new family money, highest fifth"], rel=0.05)  # one point of receipt counts as much as $1 a year
    assert max(OFFSET[:2] + EAGER[:2]) < 100 * (NOW.receipt_highest - NOW.receipt_lowest) < OFFSET[2] < EAGER[2]  # "do not offset the 25 points assumed"
    assert AT_45["pennsylvania, new"] > 3 * NOW.gap_change  # it adds "more than twice" what the deposit does
    money_first = [float(a) > float(b) for a, b in IMPORTANCE]
    assert money_first == [True, True, False]  # which assumption matters most depends on the range


def test_claims_about_family_responses():
    cuts = T["combinations"].query("pace == 45 and scenario == 'savers cut other saving'").set_index("receipt")
    apart = cuts.receipt_highest - cuts.receipt_lowest
    assert (cuts.gap_change[apart < 0.11] < 0).all() and (cuts.gap_change[apart > 0.24] > 0).all()  # "with a smaller difference ... it would narrow"
    given = {k: np.array(CFG["contributions"]["patterns"][k]) for k in ("uk_trust_fund", "pennsylvania")}
    education = T["saving_patterns"].query("pattern == 'education' and pace_per_child == 45").iloc[0]
    assert all(w[0] / w[-1] > 3 * education.dollars_lowest / education.dollars_highest for w in given.values())  # "recorded giving elsewhere was less uneven"


def test_claims_about_designs():
    assert (PATTERNS.loc[45].steep < 0).all()  # the figure's description
    others = BY_SOURCE.drop("education", level="pattern")
    assert len(others) == 5 * 2 * 3 and (others.steep < 0).all()  # "under five of the six giving patterns, whatever the amount and source tested"
    ordered = BY_SOURCE[["current", "uniform", "universal_1000", "progressive", "steep"]].values
    assert (np.diff(ordered, axis=1) < 0).all()  # "the order of the designs is the same in every row", whatever the source


def test_strongest_results_against_the_hypotheses():
    against = T["market_summary"][T["market_summary"].gap_change_p50.abs() > 50].set_index(["market_model", "scenario"])[["share_of_paths_widening", "share_of_paths_narrowing"]].min(axis=1)
    assert set(against.groupby("market_model").idxmax().map(lambda x: x[1])) == {"displacement high"}  # H9 names the case whose direction is least stable
    narrowing = -T["designs_summary"].query("behavior == 'deposit only' and scenario in ['progressive', 'steep']").set_index(["scenario", "receipt"]).gap_change_pct
    assert narrowing.groupby("scenario").idxmax().map(lambda x: x[1]).eq("high").all() and narrowing["progressive", "high"] > 5  # H8
    assert -100 * DESIGNS.gap_change["progressive"] / GAPS.min() > 5


def test_claims_about_random_draws():
    spread = 1.96 * REDRAWS.gap_change_sd  # 95% ranges
    new, moved = (spread[[k for k in REDRAWS.index if k.endswith(what)]] for what in (", new", ", all moved"))
    assert spread["federal deposit only"] < 1 and 40 < new.max() < 47 and 55 < moved.max() < 65  # "±$1", "up to about ±$45", "up to about ±$60"
    main = redraw_results(CFG, CFG["seed"])  # the main results are one of these draws
    assert all(value == pytest.approx(SAVING.gap_change[name], rel=1e-4, abs=0.01) for name, value in main.items() if name in SAVING.index)


def test_tables_agree_with_each_other():
    for by_fifth, summary, keys in (("reach_by_fifth", "reach_summary", ["scenario"]), ("saving_by_fifth", "saving_summary", ["scenario"]),
                                    ("designs_by_fifth", "designs_summary", ["receipt", "behavior", "scenario"])):
        wide = T[by_fifth].pivot(index=keys, columns="income_fifth", values=["gain_in_child_assets", "trump_account_balance", "expected_federal_deposit"])
        s = T[summary].set_index(keys)
        for col, total in (("gain_in_child_assets", "gap_change"), ("trump_account_balance", "account_gap")):
            assert np.allclose(wide[col]["highest"] - wide[col]["lowest"], s[total].reindex(wide.index), atol=0.2)
        assert np.allclose(wide["expected_federal_deposit"].mean(axis=1), s.federal_deposit_per_child.reindex(wide.index), rtol=1e-4)
    d = T["designs_summary"][T["designs_summary"].scenario != "universal_1000"]
    assert (d.groupby("receipt").federal_deposit_per_child.agg(np.ptp) < 0.01).all()  # equal federal deposits
    late = T["reach_cost_of_delay"]
    assert np.allclose(late.lost_never_received + late.lost_to_delay, late.automatic_gain - late.current_gain, atol=0.1)
    m = T["market_summary"]
    assert (m.gap_change_p10 <= m.gap_change_p50).all() and (m.gap_change_p50 <= m.gap_change_p90).all()


@pytest.mark.parametrize("row, statistic, scale, rounding", [("Has an invested 529 or Coverdell account", "own_edu", 100, 0.051), ("Has that or an account titled to a child", "own_any", 100, 0.051),
                                                             ("Implied saving per child per year", "plan_total", 1, 0.51)])
def test_survey_table_in_the_evidence_notes(row, statistic, scale, rounding):
    e = pd.read_csv(ROOT / "data/processed/scf_baseline_errors.csv").set_index("statistic")
    line = next(x for x in EVIDENCE.splitlines() if x.startswith(f"| {row}"))
    shown = np.array([float(x.replace(",", "")) for x in re.findall(r"[\d,]*\.?\d+", line.split("|", 2)[2])]).reshape(5, 2)
    exact = e.loc[[f"{statistic}_q{q}" for q in range(1, 6)], ["estimate", "se"]].values * scale
    assert np.abs(shown - exact).max() <= rounding


def test_sipp_table_in_the_evidence_notes():
    d = sipp_children(make_assets(CFG))
    own = lambda x: np.average(x.edu_balance > 0, weights=x.weight)
    by_fifth = d.groupby("quintile")
    shares, means = by_fifth.apply(own).map(lambda x: f"{100 * x:.1f}"), by_fifth.apply(lambda x: np.average(x.edu_balance, weights=x.weight)).map(money)
    count = (d.edu_balance > 0).groupby(d.quintile).sum()
    assert f"{', '.join(shares[:4])} and {shares[4]}% of children aged 7–17 have a 529 or Coverdell account, with mean balances of {', '.join(means[:4])} and {means[4]}" in EVIDENCE
    assert f"The first two shares rest on {count[0]} and {count[1]} children" in EVIDENCE


# one value just beyond each registered limit must make its part of the rule fail
@pytest.mark.parametrize("table, where, column, value, part", [
    ("reach_cost_of_delay", "scenario == 'current: central' and income_fifth == 'lowest'", "delay_share_of_shortfall", 0.26, "delay is under 25%"),
    ("reach_summary", "scenario == 'automatic'", "gap_change", 51.0, "unchanged in automatic"),
    ("designs_summary", "scenario == 'progressive'", "gap_change_pct", -5.1, "progressive grant narrows"),
    ("break_even", "private_money == 'none' and receipt_gap < -0.15", "feasible", False, "within reach where it is above 0.7"),
    ("saving_summary", "scenario == 'contributions education, all moved'", "gap_change", 0.74 * NOW.gap_change + 0.26 * SAVING.gap_change["contributions education, new"], "less than a quarter as much if moved")])
def test_rules_fail_just_beyond_the_registered_limit(table, where, column, value, part):
    t = {k: d.copy() for k, d in T.items()}
    t[table].loc[t[table].eval(where), column] = value
    v = verdicts(t)
    assert not v[v.part.str.contains(part, regex=False) & v.hypothesis.str.fullmatch(r"H\d")].holds.any()


def test_the_first_coding_of_moved_money_fails_its_rule():
    assert not verdicts(T).set_index("hypothesis").holds["H6 as first coded"]


def test_source_keys_in_the_configuration_are_documented():
    used = set(re.findall(r"\[(S\d+(?:, S\d+)*)\]", (ROOT / "config.yaml").read_text()))
    listed = (ROOT / "docs/SOURCES.md").read_text()
    for key in {k for group in used for k in group.split(", ")}:
        assert f"| {key} |" in listed, key


def anchor(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


@pytest.mark.parametrize("path", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_between_files(path):
    for target in re.findall(r"\]\((?!https?:)([^)]+)\)", path.read_text()):
        name, _, section = target.partition("#")
        file = (path.parent / name).resolve() if name else path
        assert file.exists() or file.name == "run_log.md", target
        if section:
            assert section in {anchor(h) for h in re.findall(r"^#+ (.+)$", file.read_text(), flags=re.M)}, target


def test_every_figure_is_shown():
    shown = [name for text in (README, RESULTS) for name in re.findall(r"figures/(\w+)\.png\)", text)]
    assert sorted(shown) == sorted(p.stem for p in figures.OUT.glob("*.png")) and len(shown) == len(figures.ALL)
