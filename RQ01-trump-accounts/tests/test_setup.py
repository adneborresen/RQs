import numpy as np
import pandas as pd
import pytest
from conftest import children

from ta_sim.engine import Assets, Scenario, apply
from ta_sim.evaluate import evaluate
from ta_sim.setup import (World, current_design, education_pattern, equal_budget_designs, load_config, with_contributions, with_employer,
                          with_share_gift)

CFG = load_config()
NOW = Scenario(receipt=[.5, .55, .6, .65, .7])


@pytest.fixture
def world(same_returns):
    ch = children(plan=(0, 40, 400, 2000, 6000))
    donors = pd.DataFrame({"quintile": np.arange(5), "plan_edu": [1, 2, 7, 40, 400], "weight": 1.0})
    return World(ch, donors, education_pattern(donors), same_returns, np.ones(264), Assets(0, 0, 1, 1))


def per_year(world, sc):
    """Dollars a year per eligible child while accounts are open, by fifth and source."""
    ch, o = world.children, apply(world.children, sc)
    span = (ch.growth_end - o.claim_age) / 12
    mean = lambda x: np.bincount(ch.quintile, weights=x / span, minlength=5) / np.bincount(ch.quintile)
    return {k: mean(o.ledger[k]) for k in ("family_total", "family_new", "family_from_parents", "family_redirected")}


@pytest.mark.parametrize("pattern", ["equal", "signups", "education", 0.4])
@pytest.mark.parametrize("shifted", [0, 0.5, 1])
def test_contributions_reach_the_target_and_every_dollar_has_a_source(world, pattern, shifted):
    y = per_year(world, with_contributions(NOW, CFG, world, 100, pattern, shifted=shifted, from_parents=.0))
    assert y["family_total"].mean() == pytest.approx(100, rel=0.005)
    assert np.allclose(y["family_new"] + y["family_from_parents"] + y["family_redirected"], y["family_total"])
    assert np.allclose(y["family_new"], (1 - shifted) * y["family_total"], rtol=0.005, atol=1e-6)


def test_a_shift_beyond_the_child_plans_comes_from_the_parents(world):
    y = per_year(world, with_contributions(NOW, CFG, world, 100, "equal", shifted=1))
    assert np.allclose(y["family_redirected"][:3], [0, .55 * 40, 100], rtol=0.01, atol=1e-9)
    assert np.allclose(y["family_from_parents"][:3], [100, 100 - .55 * 40, 0], rtol=0.02, atol=1e-6)


def test_the_account_balance_does_not_depend_on_where_the_money_comes_from(world):
    out = [evaluate(world.children, with_contributions(NOW, CFG, world, 100, "education", shifted=s, from_parents=p), world.tables).account
           for s, p in ((0, 0), (1, 0), (0, 1), (.3, .4))]
    for o in out[1:]:
        assert np.allclose(o, out[0], rtol=0.01)


def test_sources_cannot_add_up_to_more_than_one(world):
    with pytest.raises(ValueError):
        with_contributions(NOW, CFG, world, 100, shifted=.6, from_parents=.6)


def test_scenarios_in_the_configuration_are_valid():
    for name, receipt in CFG["receipt"]["scenarios"].items():
        sc = current_design(CFG, name)
        assert np.allclose(sc.receipt, receipt) and (0 <= sc.prompt).all() and (sc.prompt <= 1).all()
    for s, p in zip(CFG["contributions"]["shifted_central"], CFG["contributions"]["from_parents_central"]):
        assert s + p <= 1


def test_equal_budget_designs_spend_the_same_and_the_full_grant_spends_more():
    designs = equal_budget_designs(CFG, current_design(CFG))
    ch = children()
    spent = {k: np.bincount(ch.quintile, weights=apply(ch, sc).federal_nominal).sum() / len(ch) for k, sc in designs.items()}
    budget = 1000 * np.mean(CFG["receipt"]["scenarios"]["central"])
    for name in ("current", "uniform", "progressive", "steep"):
        assert spent[name] == pytest.approx(budget)
    assert spent["universal_1000"] == pytest.approx(1000)


def test_employer_and_share_gift_need_a_claimed_account(world):
    low = Scenario(receipt=0.02)
    assert (apply(world.children, with_employer(low, CFG, 0.10)).terms.items[2][2] <= 0.02 * 1000 + 1e-9).all()
    gift = next(c for n, _, c, _ in apply(world.children, with_share_gift(low, CFG)).terms.items if n == "donor")
    assert gift.max() == pytest.approx(0.02 * CFG["share_gift"]["value"]) and (gift[world.children.birth >= 24] == 0).all()
