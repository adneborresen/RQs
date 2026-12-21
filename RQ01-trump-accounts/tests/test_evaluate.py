import numpy as np
import pytest
from conftest import children

from ta_sim.engine import Scenario
from ta_sim.evaluate import break_even, evaluate
from ta_sim.illustration import break_even_reduction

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
