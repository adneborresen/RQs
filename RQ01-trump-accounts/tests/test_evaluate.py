import numpy as np
import pytest
from conftest import children, flat_paths

from ta_sim.engine import Assets, Scenario, apply, factor_tables
from ta_sim.evaluate import Result, break_even, child_level, evaluate, gain_after_cuts, share_invested
from ta_sim.experiments import run
from ta_sim.illustration import break_even_reduction
from ta_sim.setup import World
from ta_sim.uncertainty import across_markets

RATES = [0.6, 0.65, 0.7, 0.8, 0.9]


def test_break_even_matches_the_closed_form(same_returns):
    ch = children(birth=20, plan=(0, 0, 0, 0, 60_000))
    be = break_even(ch, Scenario(processing_months=0, receipt=RATES), same_returns)
    assert be.feasible and be.cut_per_recipient == pytest.approx(break_even_reduction(0.9, 0.6), abs=0.01)


def test_break_even_is_flagged_when_families_cannot_cut_enough(same_returns):
    ch = children(birth=20, plan=(0, 0, 0, 0, 0.6))  # $10.80 of planned saving in total
    be = break_even(ch, Scenario(processing_months=0, receipt=RATES), same_returns)
    assert not be.feasible and be.cut_per_recipient > 300


def test_automatic_payment_gives_everyone_the_deposit(same_returns):
    r = evaluate(children(), Scenario(), same_returns)
    assert np.allclose(r.receives, 1) and np.allclose(r.invested, 1) and np.allclose(r.federal_nominal, 1000)
    assert r.gap_change[0] == pytest.approx(0, abs=1e-8)


def test_non_recipients_are_counted(same_returns):
    ch = children(plan=(0,) * 5)
    half, full = evaluate(ch, Scenario(receipt=0.5), same_returns), evaluate(ch, Scenario(), same_returns)
    assert np.allclose(half.account, full.account / 2) and np.allclose(half.invested, 0.5)


def test_equal_budget_grants_cost_the_same(same_returns):
    ch, rates = children(), np.array(RATES)
    budget = 1000 * rates.mean()
    w = np.array([2, 1.5, 1, .75, .5])
    for sc in (Scenario(receipt=rates), Scenario(grant=budget), Scenario(grant=budget * w / w.mean())):
        assert evaluate(ch, sc, same_returns).federal_nominal.mean() == pytest.approx(budget)


def test_break_even_cuts_only_at_the_top_and_at_most_one_dollar_per_dollar(same_returns):
    be = break_even(children(birth=20, plan=(60_000,) * 5), Scenario(processing_months=0, receipt=RATES), same_returns)
    assert be.cut_per_recipient == pytest.approx(1000 / 3, abs=0.01) and be.largest_feasible_cut == pytest.approx(1000)


def test_result_compares_the_highest_with_the_lowest_fifth(same_returns):
    base, gain, none = np.array([[10.0, 20, 30, 40, 110]]), np.array([[10.0, 5, 5, 5, 30]]), np.zeros(5)
    r = Result(base, gain, gain, gain, {}, none, none, none, none, {})
    assert (r.gap_before[0], r.gap_change[0], r.ratio_before[0], r.ratio_after[0]) == (100, 20, 11, 7)
    ch = children(plan=(0,) * 5, dep=100)
    assert (share_invested(ch, apply(ch, Scenario(receipt=0))) == 0).all()  # money in the bank is not invested
    r = evaluate(ch, Scenario(parent_offset=1), same_returns)
    assert np.allclose(r.family, 0, atol=1e-8) and (r.gain > 0).all()


def test_a_full_cut_cancels_the_deposit_on_every_route():
    # equal returns, 3% inflation, and enough planned saving to make the whole cut in the month of the deposit
    paths, assets = flat_paths(infl=0.03), Assets(0, 0, 1, 1)
    w = World(children(plan=(120_000,) * 5), None, np.ones(5), factor_tables(paths, assets), paths["price"][0], assets)
    sc = Scenario(automatic=True, receipt=0.5, prompt=0, late_delay_years=4, displacement=1)
    assert np.allclose(run(w, sc).gain, 0, atol=1e-6)
    assert np.allclose(child_level(w.children, sc, w.tables, w.price)[1], 0, atol=1e-6)
    assert np.allclose(across_markets(w, {"x": sc}, paths)["x"]["gain"], 0, atol=1e-6)
    assert np.allclose(gain_after_cuts(w.children, sc, w.tables, w.price, no_better_off=True), 0, atol=1e-6)


@pytest.mark.parametrize("age", [0, 2])  # years, when the deposit arrives
def test_other_ways_of_cutting_by_hand(same_returns, age):
    ch, sc = children(birth=20, plan=(0, 12, 6000, 6000, 6000)), Scenario(processing_months=12 * age)
    month, left = 1.04 ** (1 / 12), 12 * (18 - age)
    annuity, deposit = sum(month ** k for k in range(1, left + 1)), 1000 * month ** left  # $1 a month until 18, and the deposit
    steps = gain_after_cuts(ch, sc, same_returns)
    assert steps[[0, 2]] == pytest.approx([deposit, deposit - 1000 / left * annuity])
    assert steps[1] == pytest.approx(deposit - annuity)  # $12 a year is all this family can cut
    until = gain_after_cuts(ch, sc, same_returns, no_better_off=True)
    assert until[[0, 1, 2]] == pytest.approx([deposit, deposit - annuity, 0], abs=1e-6)
