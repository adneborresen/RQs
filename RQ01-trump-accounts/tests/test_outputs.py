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
README = report.README.read_text()
DOCS = [report.README, ROOT / "HYPOTHESES.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / "followups").glob("*/README.md"))]
money, signed, pct = report.money, report.signed, report.pct
hundreds = lambda x: money(round(x, -2))


def scenario(table: str, **where) -> pd.DataFrame:
    d = T[table]
    for col, value in where.items():
        d = d[d[col] == value]
    return d.set_index("scenario")


def total_order(table: str, start: str) -> float:
    d = T[table].query("output == 'gap_change'").set_index("input").total_order
    return d[[k for k in d.index if k.startswith(start)][0]]


def furthest_offset() -> float:
    """Receipt gap in points at which the break-even cut meets the largest feasible one."""
    d = T["break_even"].query("private_money == 'none'")
    short = (d.break_even_cut - d.largest_feasible_cut).values
    i = np.flatnonzero((short[:-1] < 0) & (short[1:] >= 0))[-1]
    gap = d.receipt_gap.values
    return 100 * (gap[i] - short[i] * (gap[i + 1] - gap[i]) / (short[i + 1] - short[i]))


def followup_statements() -> list[str]:
    norway, stocks = (pipeline.read(ROOT / "followups" / name / "outputs") for name in ("norway", "us_equity_demand"))
    progressive = norway["designs"].query("design == 'Birth deposit' and weights == 'progressive'").gap_change.iloc[0]
    first, share = stocks["so_far"].set_index("source").loc["total"], stocks["yardsticks"].set_index("flow").pct_of_us_equities["first 24 weeks, bought"]
    return [f"An equally costly progressive deposit narrows it by NOK {round(-progressive, -2):,.0f}.",
            f"in 24 weeks they bought about ${first.bought:.1f} billion, {share:.3f}% of what US stocks are worth. Between ${first.net_most:.1f} billion and all of it is additional demand"]


def statements() -> list[str]:
    """Phrases of the README that contain results, rebuilt from outputs/."""
    reach, saving, market = scenario("reach_summary"), scenario("saving_summary"), report._main_market(T)
    now = reach.loc["current: central"]
    late = T["reach_cost_of_delay"].query("scenario == 'current: central' and income_fifth == 'lowest'").iloc[0]
    kids, highest = (T["child_distribution"].query(f"income_fifth == '{q}' and measure == 'with program'").set_index("scenario").p50 for q in ("lowest", "highest"))
    family = lambda pattern, source: saving.gap_change[f"contributions {pattern}, {source}"]
    top = T["saving_by_fifth"].query("income_fifth == 'highest'").set_index("scenario")
    moved, new = top.loc["contributions education, all moved"], top.loc["contributions education, new"]
    grid, robust = T["saving_grid"], T["robustness"]
    big = grid[grid.gap_change.abs() > 500]
    error = (big.rule_of_thumb / big.gap_change - 1).abs()
    d = T["designs_summary"].query("receipt == 'central' and behavior == 'deposit only'").set_index("scenario")
    errors = pd.read_csv(ROOT / "data/processed/scf_baseline_errors.csv").set_index("statistic")
    ratio = robust[robust.scenario == "federal deposit only"].ratio_no_program
    target = robust[robust.baseline == "529s in age-based target portfolios"].set_index("scenario").gap_change
    share_moved = lambda g: (g["contributions education, all moved"] - g["federal deposit only"]) / (g["contributions education, new"] - g["federal deposit only"])
    paces = [k for k in saving.index if k.startswith("contributions")]
    elections = [f"current: {k}" for k in CFG["receipt"]["scenarios"]]
    paid, births = CFG["official_payments"]["fit"][21], CFG["official_payments"]["births_per_year"] * 21 / 12
    assert ratio.min() < 10.5 and ratio.max() > 1000 and share_moved(saving.gap_change) == pytest.approx(0.2, abs=0.01)
    return [
        f"If {pct(now.receipt_lowest)} of the lowest fifth and {pct(now.receipt_highest)} of the highest receive it, the gap at 18 grows by {money(now.gap_change)}. "
        f"That is {now.gap_change_pct:.1f}% of the {money(now.gap_no_program)} gap without the program.",
        f"a receipt gap of about {furthest_offset():.0f} percentage points at most",
        f"the gap widens by {hundreds(family('uk_trust_fund', 'new'))} to {hundreds(family('pennsylvania', 'new'))}.",
        f"it widens by {hundreds(family('education', 'new'))}, or by {hundreds(family('education', 'all moved'))} if the money is only moved",
        f"{reach.ratio_after['automatic']:.0f} times as much as the lowest instead of {now.ratio_no_program:.0f} times",
        f"involved in {pct(total_order('sensitivity_indices', 'family money'))} of the variation in the result and the deposit in {pct(total_order('sensitivity_indices', 'federal'))}",
        f"the median child would have about {hundreds(highest['federal deposit only'])} in the highest fifth and still nothing in the lowest",
        f"With automatic payment both would have about {hundreds(kids['automatic'])} to {hundreds(highest['automatic'])}",
        f"costs an average of {money(late.lost_never_received)} per child and receiving it late costs {money(late.lost_to_delay)}",
        f"the gap would still widen by {money(reach.gap_change['current: equal, lowest fifths later'])}",
        f"Treasury had paid {paid:,} deposits by 30 September 2026, about {pct(paid / births)} of children born",
        f"{pct(reach.receipt_mean['current: low'])} of parents ever ask for the deposit as well as one in which {pct(reach.receipt_mean['current: high'])} do",
        f"balance is about {money(round(moved.trump_account_balance, -3))} but its gain about {hundreds(moved.gain_in_child_assets)}",
        f"balance and gain are both about {hundreds(new.gain_in_child_assets)}",
        f"the {len(grid)} combinations tested",
        f"the typical error is {pct(error.median())}, and nine in ten are within {pct(error.quantile(0.9))}",
        f"by {-d.gap_change_pct['progressive']:.1f}% or {-d.gap_change_pct['steep']:.1f}% of the starting gap",
        f"cost {money(d.extra_deposit_per_child['universal_1000'])} more per child than the central case, or about ${d.extra_cost_billion['universal_1000']:.1f} billion",
        f"Effect on the central result, {signed(now.gap_change)}",
        f"{signed(market.gap_change_p10['current: central'])} to {signed(market.gap_change_p90['current: central'])} between the 10th and 90th percentile",
        f"{signed(saving.gap_change[paces].min())} to {signed(saving.gap_change[paces].max())} across the scenarios with $100 a year of family money",
        f"{signed(reach.gap_change[elections].min())} to {signed(reach.gap_change[elections].max())} across receipt scenarios",
        f"has a standard error of {money(errors.se['gap_at_18'])}",
        f"its share falls from {pct(total_order('sensitivity_indices', 'family money'))} to {pct(total_order('sensitivity_low_pace_indices', 'family money'))} and the deposit's rises from "
        f"{pct(total_order('sensitivity_indices', 'federal'))} to {pct(total_order('sensitivity_low_pace_indices', 'federal'))}",
        f"{pct(errors.estimate['own_edu_q1'], 1)} in the lowest fifth, {pct(errors.estimate['own_edu_q5'], 1)} in the highest",
        f"({money(now.gain_highest)} against {money(now.gain_lowest)} on average)",
        f"the difference between nothing and about {hundreds(kids['automatic'])}",
        f"a 55-cent cut there would add about {hundreds(0.55 * now.gain_lowest)} to the gap",
        f"the gap would grow by {money(saving.gap_change['displacement high'])} instead of {money(now.gap_change)}. On {pct(market.share_of_paths_narrowing['displacement high'])} of market paths",
        f"the central change is {money(robust.query("baseline == 'equity return 3 points lower' and scenario == 'federal deposit only'").gap_change.iloc[0])} instead of",
        f"by about {hundreds(T['saving_first_coding'].gap_change.iloc[0])} instead of {money(family('education', 'all moved'))}",
        f"moved money would have {pct(share_moved(target))} of the effect of new money",
        *followup_statements(),
    ]


@pytest.mark.parametrize("phrase", statements())
def test_results_quoted_in_the_readme(phrase):
    assert phrase in re.sub(r"\*\*", "", README)


def test_readme_tables_match_the_outputs():
    assert report.fill(README, T) == README


def test_claims_without_a_number():
    saving, reach, grid = scenario("saving_summary"), scenario("reach_summary"), T["saving_grid"]
    kids = T["child_distribution"].query("scenario == 'federal deposit only'").set_index(["measure", "income_fifth"]).p50
    deposit = T["robustness"].query("scenario == 'federal deposit only'").gap_change
    elections = reach.loc[[f"current: {k}" for k in CFG["receipt"]["scenarios"]]]
    assert (kids["without program"] == 0).all() and kids["with program", "lowest"] == 0  # the median child starts with nothing
    assert abs(saving.gap_change["contributions equal, new"] - reach.gap_change["current: central"]) < 1  # equal giving changes nothing
    assert (elections.gap_change_pct.abs() < 5).all() and (elections.gain_lowest > 0).all()
    assert (deposit.round() == round(reach.gap_change["current: central"])).sum() >= len(deposit) - 2  # "almost all" data choices
    assert (grid.ratio_after < grid.ratio_no_program).all()
    moves = grid[grid.gap_change.abs() > 50]
    assert (np.sign(moves.gap_change) == np.sign(moves.rule_of_thumb)).all()
    donors = scf_children(make_assets(CFG))
    held = donors[(donors.quintile == 0) & (donors.plan_edu > 0)]
    assert len(held[["wave", "family"]].drop_duplicates()) == 5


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
    added = scenario("saving_summary").contributions_per_child_year["contributions equal, new"]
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
    shown = set(re.findall(r"\]\(figures/(\w+)\.png\)", README))
    assert shown == {p.stem for p in figures.OUT.glob("*.png")} and len(shown) == len(figures.ALL)
