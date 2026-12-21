"""Checks on the committed results: tables agree with each other, and the text agrees with the tables."""
import re

import numpy as np
import pandas as pd
import pytest

from ta_sim import figures, pipeline, report
from ta_sim.baseline import scf_children
from ta_sim.fetch import ROOT
from ta_sim.setup import load_config, make_assets

CFG, T = load_config(), pipeline.read()
README, RESULTS = report.README.read_text(), report.RESULTS.read_text()
DOCS = [report.README, ROOT / "HYPOTHESES.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / "followups").glob("*/README.md"))]
money, signed, pct = report.money, report.signed, report.pct
hundreds, signed_hundreds = lambda x: money(round(x, -2)), lambda x: signed(round(x, -2))


def total_order(table: str, start: str) -> str:
    d = T[table].query("output == 'gap_change'").set_index("input").total_order
    return pct(d[[k for k in d.index if k.startswith(start)][0]])


def followup_statements() -> list[str]:
    norway, stocks = (pipeline.read(ROOT / "followups" / name / "outputs") for name in ("norway", "us_equity_demand"))
    progressive = norway["designs"].query("design == 'Birth deposit' and weights == 'progressive'").gap_change.iloc[0]
    first, share = stocks["so_far"].set_index("source").loc["total"], stocks["yardsticks"].set_index("flow").pct_of_us_equities["first 24 weeks, bought"]
    return [f"An equally costly progressive deposit narrows it by NOK {round(-progressive, -2):,.0f}.",
            f"in 24 weeks they bought about ${first.bought:.1f} billion, {share:.3f}% of what US stocks are worth. Between ${first.net_most:.1f} billion and all of it is additional demand"]


# the results the texts draw on, by name
REACH, SAVING, MARKET = T["reach_summary"].set_index("scenario"), T["saving_summary"].set_index("scenario"), report._main_market(T)
NOW, ROBUST, GRID = REACH.loc["current: central"], T["robustness"].set_index(["scenario", "baseline"]), T["saving_grid"]
KIDS = T["child_distribution"].set_index(["scenario", "income_fifth", "measure"]).sort_index()
DESIGNS = T["designs_summary"].query("receipt == 'central' and behavior == 'deposit only'").set_index("scenario")
AT_45 = T["combinations"].query("pace == 45 and receipt == 'central'").set_index("scenario").gap_change
ERRORS = pd.read_csv(ROOT / "data/processed/scf_baseline_errors.csv").set_index("statistic")
GRID_CHECK = T["grid_checks"].set_index("baseline")


def readme_statements() -> list[str]:
    """Phrases of the README that contain results, rebuilt from outputs/."""
    late = T["reach_cost_of_delay"].query("scenario == 'current: central' and income_fifth == 'lowest'").iloc[0]
    top = T["saving_by_fifth"].query("income_fifth == 'highest'").set_index("scenario")
    moved, new = top.loc["contributions education, all moved"], top.loc["contributions education, new"]
    share, deposit = ROBUST.gap_change_pct["federal deposit only"], ROBUST.gap_change["federal deposit only"]
    ratios, gaps = ROBUST.loc["federal deposit only"], ROBUST.gap_no_program["federal deposit only"]
    ratio_automatic, levers, unseen, limits = ROBUST.ratio_after["automatic"], T["levers"].set_index("lever").change_in_gap, T["unseen_cuts"], T["break_even_limits"]
    highest = KIDS.loc["federal deposit only", "highest"]
    opt_in = [f"current: {k}" for k in CFG["receipt"]["scenarios"]]
    paid, births = CFG["official_payments"]["fit"][21], CFG["official_payments"]["births_per_year"] * 21 / 12
    at_100 = [k for k in SAVING.index if k.startswith("contributions") and k.endswith("new")]
    stays_out = T["saving_patterns"].query("pattern == 'top_stays_out'").set_index("pace_per_child").gap_change
    other = SAVING.gap_change[[k for k in SAVING.index if k.startswith(("employer", "share gifts"))]] - NOW.gap_change
    drawn_in = AT_45[[f"deposit draws in money, {who}" for who in ("lowest fifth", "every fifth")]]
    assert ratios.ratio_no_program.min() < 10.5 and ratios.ratio_no_program.max() > 1000 and (deposit.round() == round(NOW.gap_change)).sum() >= len(deposit) - 2
    return [
        f"If {pct(NOW.receipt_lowest)} of the lowest fifth and {pct(NOW.receipt_highest)} of the highest receive it, an assumption based on similar programs, the gap at 18 grows by {money(NOW.gap_change)}. "
        f"That is {share.min():.0f}% to {share.max():.0f}%, depending on the starting data.",
        f"the gap would grow by about {hundreds(REACH.gain_highest['automatic'])}, or {100 * REACH.gain_highest['automatic'] / NOW.gap_no_program:.0f}%",
        f"$45 a year per child, the total change is {signed_hundreds(AT_45['top_stays_out, new'])} if the highest fifth adds nothing and {signed_hundreds(AT_45['nothing else changes'])} if every fifth adds the same. "
        f"It is {signed_hundreds(AT_45['uk_trust_fund, new'])} to {signed_hundreds(AT_45['pennsylvania, new'])} if giving follows similar programs in the UK and Pennsylvania. "
        f"It is {signed_hundreds(AT_45['education, new'])} if giving follows today's education saving, or {signed_hundreds(AT_45['education, moved'])} if that money is only moved",
        f"narrow the gap by {hundreds(-DESIGNS.gap_change['progressive'])} to {hundreds(-DESIGNS.gap_change['steep'])} before any family money",
        f"One child in ten holds {pct(highest.held_by_top_10pct['without program'])} of the highest fifth's savings. In the main case the median child goes from nothing to about {hundreds(highest.p50['with program'])} in the highest fifth",
        f"about ${10 * NOW.gap_change / -levers['new family money, lowest fifth']:.0f} a year more in new family money",
        f"{len(GRID)} combinations: {(GRID.gap_change < -50).sum()} narrow the gap by more than $50 and {(GRID.gap_change > 50).sum()} widen it",
        f"In the highest fifth {pct(highest.share_with_nothing['without program'])} have no such savings. The gap has a standard error of {money(ERRORS.se['gap_at_18'])}, and other data choices give {hundreds(gaps.min())} to {hundreds(gaps.max())}",
        f"It ends with {ratios.ratio_after.min():.0f} to {ratios.ratio_after.max():.0f} times as much under the current program, and {ratio_automatic.min():.0f} to {ratio_automatic.max():.0f} times with automatic payment",
        f"average {money(late.automatic_gain - late.current_gain)} less than with automatic payment: {money(late.lost_never_received)} from children who never receive the deposit and {money(late.lost_to_delay)} from receiving it late",
        f"payments equal to {paid:,} deposits, about {pct(paid / births)} of children born since January 2025",
        f"{pct(REACH.receipt_mean['current: low'])} of parents ever ask as well as one in which {pct(REACH.receipt_mean['current: high'])} do",
        f"balance is about {money(round(moved.trump_account_balance, -3))} but its gain about {hundreds(moved.gain_in_child_assets)}",
        f"balance and gain are both about {hundreds(new.gain_in_child_assets)}",
        f"change the gap by {money(round(other.min()))} to {money(other.max())} in the cases tested",
        f"this offsets a receipt gap of {100 * limits.receipt_gap_offset[0]:.0f} points. If they cut until the child is no better off at 18, it offsets {100 * limits.receipt_gap_offset[2]:.0f} points",
        f"makes them {100 * (DESIGNS.pv_deposit_per_child['uniform'] / DESIGNS.pv_deposit_per_child['current'] - 1):.0f}% more expensive in present value",
        f"by {-DESIGNS.gap_change_pct['progressive']:.1f}% or {-DESIGNS.gap_change_pct['steep']:.1f}% of the starting gap",
        f"cost {money(DESIGNS.extra_deposit_per_child['universal_1000'])} more per child than the central case, or about ${DESIGNS.extra_cost_billion['universal_1000']:.1f} billion",
        f"Effect on the central result, {signed(NOW.gap_change)}",
        f"{signed(MARKET.gap_change_p10['current: central'])} to {signed(MARKET.gap_change_p90['current: central'])} between the 10th and 90th percentile, with a mean of {money(MARKET.gap_change_mean['current: central'])}",
        f"{signed(REACH.gap_change[opt_in].min())} to {signed(REACH.gap_change[opt_in].max())} across receipt scenarios; "
        f"{signed(stays_out[100])} to {signed(SAVING.gap_change[at_100].max())} across giving patterns at $100 a year",
        f"{pct(ERRORS.estimate['own_edu_q1'], 1)} in the lowest fifth, {pct(ERRORS.estimate['own_edu_q5'], 1)} in the highest",
        f"{signed(drawn_in.iloc[0])} if only the lowest fifth responds; {signed(drawn_in.iloc[1])} if every fifth does",
        f"{signed(AT_45['top_stays_out, new'])} at $45 a year",
        f"$0 if the highest fifth's recipients cut {100 * unseen.cut_per_dollar_that_gives_zero[1]:.0f} cents per $1 on average",
        f"{signed(unseen.gap_change[2])} to {signed(unseen.gap_change[0])} if they cut {100 * unseen.cut_per_dollar[0]:.0f} cents per $1",
        f"Still {signed(ROBUST.gap_change['federal deposit only', 'income rank persists for 70%'])}. If 30% change rank, the starting gap falls to {money(gaps['income rank persists for 70%'])}",
        f"by about {hundreds(T['saving_first_coding'].gap_change.iloc[0])} instead of {money(SAVING.gap_change['contributions education, all moved'])}",
        f"the central change is {money(deposit['equity return 3 points lower'])} instead of {money(NOW.gap_change)}",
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
    pairs = [(total_order(f"sensitivity{k}_indices", "family money"), total_order(f"sensitivity{k}_indices", "federal")) for k in ("", "_low_pace", "_low_pace_and_spread")]
    return [
        f"every one of the {len(GRID)} combinations",
        f"the typical error is {pct(error.median())}, and nine in ten are within {pct(error.quantile(0.9))}",
        "Three assumed shares of parents who ever ask for the deposit, {}, {} and {} percent".format(*(f"{100 * REACH.receipt_mean[f'current: {k}']:.0f}" for k in ("low", "central", "high"))),
        f"between {paid.min():.1f} and {paid.max():.1f} million children by January 2029",
        f"the gap would still widen by {money(REACH.gap_change['current: equal, lowest fifths later'])}",
        f"{band('12-month blocks')} with blocks of 12 months, {band('120-month blocks')} with blocks of 120 months, {band('history since 1952 only')} with history since 1952, "
        f"and {band('equity return 3 points lower')} with stock returns 3 points lower",
        "in {} percent of the variation and the deposit in {} percent. With at most 50 dollars, the shares are {} and {} percent. With at most 50 dollars and no more unevenness than in Pennsylvania, "
        "they are {} and {} percent".format(*(x.strip("%") for pair in pairs for x in pair)),
        f"is {money(NOW.gap_change)} in all but two rows",
        f"The lowest fifth averages {money(without['lowest'])} per child in the main case but {money(lowest_2025.gap_no_program / (lowest_2025.ratio_no_program - 1))} with the 2025 survey alone. "
        f"That its average is above the second fifth's ({money(without['second'])})",
        f"the ratio rises in {GRID_CHECK.ratio_rises['income rank persists for 70%']} of the {len(GRID)} combinations, all of them with giving that follows education saving",
        f"but {highest_share['federal deposit only']} of the total. If families add $100 a year the way they now save for education, it gains {highest_share['contributions education, new']}",
        f"the gap narrows by {money(-AT_45['top_stays_out, new'])} at today's pace of giving",
        f"the difference between nothing and about {hundreds(NOW.gain_lowest / NOW.receipt_lowest)}",
    ]


@pytest.mark.parametrize("phrase", readme_statements())
def test_results_quoted_in_the_readme(phrase):
    assert phrase in re.sub(r"\*\*", "", README)


@pytest.mark.parametrize("phrase", results_statements())
def test_results_quoted_in_the_results_document(phrase):
    assert phrase in re.sub(r"\*", "", RESULTS)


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


def test_claims_about_designs():
    g = T["designs_patterns"].set_index(["pace", "pattern", "scenario"]).gap_change.unstack()
    assert (g.loc[45].steep < 0).all() and set(g.index[g.steep > 0]) == {(100, "education")}
    ordered = g[["current", "uniform", "universal_1000", "progressive", "steep"]].values
    assert (np.diff(ordered, axis=1) < 0).all()  # "the order of the designs is the same in every row"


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
    line = next(x for x in (ROOT / "docs/EVIDENCE.md").read_text().splitlines() if x.startswith(f"| {row}"))
    shown = np.array([float(x.replace(",", "")) for x in re.findall(r"[\d,]*\.?\d+", line.split("|", 2)[2])]).reshape(5, 2)
    exact = e.loc[[f"{statistic}_q{q}" for q in range(1, 6)], ["estimate", "se"]].values * scale
    assert np.abs(shown - exact).max() <= rounding


def test_family_money_in_the_methods():
    added = SAVING.contributions_per_child_year["contributions equal, new"]
    assert f"$100 a year is therefore {money(added)}." in (ROOT / "docs/METHODS.md").read_text()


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
