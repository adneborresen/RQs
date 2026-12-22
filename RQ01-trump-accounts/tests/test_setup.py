import numpy as np
import pandas as pd
import pytest
from conftest import children

from ta_sim.baseline import scf_children
from ta_sim.engine import AGES, Assets, Scenario, apply
from ta_sim.evaluate import evaluate, fifth_means
from ta_sim.experiments import run
from ta_sim.markets import load_history
from ta_sim.setup import (World, contribution_pattern, current_design, education_pattern, equal_budget_designs, load_config, make_assets, make_world,
                          stop_at_balance, with_contributions, with_drawn_in, with_employer, with_share_gift)
from ta_sim.uncertainty import baseline_variants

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


# ---- from the survey to children

def test_starting_point_matches_a_separate_program():
    # Computed by a reviewing agent from the public SCF files with its own code: assets at 18 by fifth, and three headline results
    w, now = make_world(CFG), current_design(CFG)
    r = run(w, now)
    assert r.base[0] == pytest.approx([461.0, 414.2, 1310.4, 6279.4, 49562.1], rel=2e-3)
    assert r.invested_before == pytest.approx([.005, .011, .045, .158, .328], abs=2e-3)
    assert r.gap_change[0] == pytest.approx(707.1, abs=2)
    assert run(w, now.but(automatic=True)).gain[0] == pytest.approx(3232.6, abs=2)
    assert run(w, now.but(displacement=1)).gap_change[0] == pytest.approx(215.5, abs=1)


def test_saving_is_recovered_from_a_balance_built_month_by_month(tmp_path):
    # $100 real a month in a 529 and $50 in the bank for one child of 15.5 years, survey month September 2025
    hist = load_history()
    end, edu, dep = hist.index.get_loc("2025-09"), 0.0, 0.0
    for k in range(185, -1, -1):  # months before the survey
        m = hist.iloc[end - k]
        stocks = 0.80 - 0.14 * (15.5 - (k + 0.5) / 12) / 18
        edu = (edu + 100) * (1 + stocks * m.r_equity + (1 - stocks) * m.r_bond - 0.0043 / 12)
        dep = (dep + 50) * (1 + m.r_bill)
    to_survey = hist.cpi["2025-09"] / hist.cpi["2026-07"]
    row = dict(wave=2025, implicate=1, family=1, wgt=1.0, income=1.0, k0_3=0, k4_6=0, k7_12=0, k13_17=1, k18_25=0, childjoint=0,
               edu_inv=edu * to_survey, childsav=dep * to_survey)
    pd.DataFrame([row]).to_csv(tmp_path / "one.csv", index=False)
    d = scf_children(make_assets(CFG), path=tmp_path / "one.csv")
    assert d.plan_edu[0] == pytest.approx(1200) and d.plan_dep[0] == pytest.approx(600)


def test_every_alternative_baseline_changes_something():
    main = make_world(CFG, 960)
    see = lambda w: np.concatenate([w.children.plan_edu, w.children.plan_dep, w.tables["V_ta"][0, 0], w.tables["V_edu"][0, 0]])
    for name, kw in baseline_variants(CFG).items():
        assert name == "main" or not np.allclose(see(make_world(CFG, 960, **kw)), see(main)), name
    low = make_world(CFG, 960, **baseline_variants(CFG)["equity return 3 points lower"])
    assert np.log(low.tables["V_ta"][0, 47, 0] / main.tables["V_ta"][0, 47, 0]) == pytest.approx(-0.03 * 18, abs=1e-4)
    assert np.allclose(np.unique(main.children.birth), np.arange(48))


def test_saving_stops_when_the_balance_reaches_the_limit(same_returns):
    ch = children(per_fifth=1, birth=20, plan=(0, 300, 1200, 6000, 24_000))
    limited, month = stop_at_balance(ch, same_returns, 50_000), 1.04 ** (1 / 12)
    for q, plan in enumerate(ch.plan_edu):
        balance = 0.0
        for _ in range(AGES):
            balance = (balance + plan / 12 * (balance < 50_000)) * month
        assert limited.plan_edu[q] / 12 * same_returns["C_edu"][0, 20, AGES] == pytest.approx(balance)
    assert np.allclose(limited.plan_edu[:3], ch.plan_edu[:3]) and (limited.plan_edu[3:] < ch.plan_edu[3:]).all()


# ---- family money

def test_giving_patterns():
    d = pd.DataFrame({"quintile": np.repeat(np.arange(5), 2), "plan_edu": [0, 100, 0, 100, 0, 100, 0, 100, 0, 400], "weight": [3, 1, 1, 1, 1, 3, 1, 1, 1, 1]})
    edu = education_pattern(d)
    assert edu == pytest.approx(np.array([25, 50, 75, 50, 200]) / 80)
    assert np.allclose(contribution_pattern(CFG, 0.0, edu), 1) and np.allclose(contribution_pattern(CFG, 1.0, edu), edu)


def test_family_money_keeps_its_source_and_its_ceiling():
    w, now = make_world(CFG, 960), current_design(CFG)
    flows = run(w, with_contributions(now, CFG, w, 100, "equal", from_parents=0.3)).ledger
    assert np.allclose(flows["family_from_parents"], 0.3 * flows["family_total"])
    assert np.allclose(with_contributions(now, CFG, w, 2000, "equal").contrib_share, 0.6 * now.receipt)
    given, top = apply(w.children, with_contributions(now, CFG, w, 100, "equal")).contributes, w.children.quintile == 4
    assert given[top & w.children.saver].min() > 1.2 * given[top & ~w.children.saver].max()


def test_money_drawn_in_is_a_fixed_amount_per_dollar_received(world):
    sc = with_drawn_in(NOW, CFG, world, [1, 0, 0, 0, 1])
    flows = {k: fifth_means(world.children, v) for k, v in apply(world.children, sc, world.price).ledger.items()}
    assert flows["family_new"][[0, 4]] == pytest.approx(1.12 * flows["federal_real"][[0, 4]])
    assert np.allclose(flows["family_total"][1:4], 0) and np.allclose(flows["family_new"], flows["family_total"])


def test_share_gift_ends_with_claims_in_december_2028():
    ch, sc = make_world(CFG, 960).children, with_share_gift(current_design(CFG), CFG)
    o = apply(ch, sc)
    gift = next(c for n, _, c, _ in o.terms.items if n == "donor")
    claimed = ch.birth + o.claim_age - 2  # money follows two months after the claim
    assert ((gift > 0) == ((ch.birth < 24) & (claimed <= 47))).all()
