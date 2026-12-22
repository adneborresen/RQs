import numpy as np
import pytest
from conftest import children, flat_paths

from ta_sim.engine import (AGES, CALENDAR, NO_PROGRAM, PROGRAM_START, TRUMP_ACCOUNT, Assets, Children, Scenario, apply, baseline_terms, child_values,
                           claim_age, factor_tables, family_flows, family_total, group_loadings, group_means, mean_by_fifth, split_by_saver, total)
from ta_sim.evaluate import child_level, evaluate

AT_BIRTH = Scenario(processing_months=0)  # with birth >= PROGRAM_START the deposit lands on the birth month
JANUARY_2026, JULY_2026 = 12, 18  # calendar months counted from January 2025, written out on purpose


def gains(ch, sc, tables, path=0):
    return child_values(ch, apply(ch, sc).terms, tables, path)


def by_fifth(ch, x):
    return np.array([x[ch.quintile == q].mean() for q in range(5)])


# ---- the hand-checkable example, now through the policy engine

def test_engine_reproduces_the_hand_example(same_returns):
    ch = children(birth=20, plan=(0, 0, 0, 0, 6000))
    sc = AT_BIRTH.but(receipt=[0.6, 0.6, 0.6, 0.6, 0.9])
    g = by_fifth(ch, total(gains(ch, sc, same_returns)))
    assert g[0] == pytest.approx(1215.49, abs=0.01) and g[4] == pytest.approx(1823.24, abs=0.01)
    assert round(g[4] - g[0]) == 608


def test_engine_reproduces_the_offsetting_reduction(same_returns):
    ch = children(birth=20, plan=(0, 0, 0, 0, 12 * 5000))  # enough saving to make the whole cut in the deposit month
    sc = AT_BIRTH.but(receipt=[0.6, 0.6, 0.6, 0.6, 0.9], displacement=[0, 0, 0, 0, 1 / 3])
    g = by_fifth(ch, total(gains(ch, sc, same_returns)))
    assert g[4] - g[0] == pytest.approx(0, abs=1e-6)


def test_uniform_grant_leaves_the_dollar_gap_unchanged(same_returns):
    ch = children(plan=(100, 300, 500, 2000, 6000))
    g = by_fifth(ch, total(gains(ch, Scenario(), same_returns)))
    assert np.ptp(g) == pytest.approx(0, abs=1e-8)
    base = by_fifth(ch, total(child_values(ch, baseline_terms(ch), same_returns)))
    assert (base[4] + g[4]) / (base[0] + g[0]) < base[4] / base[0]


# ---- where the money comes from

def test_moving_500_adds_nothing_and_saving_500_more_does(same_returns):
    ch = children(per_fifth=1, birth=20, plan=(500,) * 5)
    moved = gains(ch, AT_BIRTH.but(grant=0, redirect=1), same_returns)
    new = gains(ch, AT_BIRTH.but(grant=0, contrib_share=1, contrib_amount=500), same_returns)
    assert np.allclose(total(moved), 0, atol=1e-8)
    assert np.allclose(total(moved, TRUMP_ACCOUNT), total(new, TRUMP_ACCOUNT))  # the account balance is the same either way
    assert np.allclose(total(new), new["family"]) and (total(new) > 0).all()


def test_money_from_parents_own_saving_raises_child_assets_but_not_family_wealth(same_returns):
    ch = children(per_fifth=1, birth=20, plan=(500,) * 5)
    sc = AT_BIRTH.but(grant=0, contrib_share=1, contrib_amount=500)
    new, own = gains(ch, sc, same_returns), gains(ch, sc.but(from_parents=1), same_returns)
    assert np.allclose(total(own), total(new)) and np.allclose(family_total(own), 0, atol=1e-8)
    grant = gains(ch, AT_BIRTH.but(parent_offset=1), same_returns)
    assert (total(grant) > 0).all() and np.allclose(family_total(grant), 0, atol=1e-8)


def test_redirected_saving_is_a_share_of_the_plan_and_respects_the_annual_limit():
    ch = children(per_fifth=1, birth=20, plan=(0, 150, 1000, 9000, 40_000))
    o = apply(ch, AT_BIRTH.but(grant=0, redirect=0.6))
    span = ch.growth_end - o.claim_age
    assert np.allclose(o.ledger["family_redirected"] / span * 12, [0, 90, 600, 5000, 5000])
    both = apply(ch, AT_BIRTH.but(grant=0, redirect=0.6, contrib_share=1, contrib_amount=4500))
    assert np.allclose(both.ledger["family_redirected"] / span * 12, [0, 90, 500, 500, 500])
    assert (both.ledger["family_total"] / span * 12 <= 5000 + 1e-9).all()


def test_only_account_holders_redirect_saving(same_returns):
    ch = children(plan=(900,) * 5)
    half, full = (gains(ch, AT_BIRTH.but(grant=0, redirect=.5, receipt=r), same_returns)["moved_in"] for r in (.4, 1))
    assert np.allclose(half, .4 * full)
    assert np.allclose(gains(ch, NO_PROGRAM.but(redirect=1), same_returns)["moved_in"], 0)


def test_moving_existing_balances_respects_the_annual_limit(same_returns):
    ch = children(per_fifth=1, birth=0, plan=(100, 1000, 5000, 20_000, 50_000))  # deposit at 18 months
    moved = apply(ch, Scenario(grant=0, stock_transfer=1)).ledger["stock_moved"]
    assert np.allclose(moved, [150, 1500, 5000, 5000, 5000])


def test_parents_cannot_finance_more_than_the_contribution():
    with pytest.raises(ValueError):
        apply(children(), Scenario(contrib_share=1, contrib_amount=100, from_parents=1.2))


def test_employer_match_respects_both_annual_limits():
    ch = children(birth=20)
    for own, offered, paid in ((0, 1000, 1000), (0, 4000, 2500), (4000, 2500, 1000), (6000, 2500, 0)):
        o = apply(ch, AT_BIRTH.but(contrib_share=1, contrib_amount=own, employer_share=1, employer_match=offered))
        coef = [c for name, _, c, _ in o.terms.items if name == "employer"]
        assert np.allclose(coef[0], paid)
        assert np.allclose(o.ledger["family_total"], min(own, 5000) / 12 * (ch.growth_end - o.deposit_age))


def test_donor_gift_reaches_only_the_stated_births_and_dates(same_returns):
    ch = children()
    sc = Scenario(donor_share=1, donor_gift=300, donor_births=(0, 24), donor_from=23)
    age, coef = next((a, c) for name, _, c, a in apply(ch, sc).terms.items if name == "donor")
    assert np.allclose(coef, np.where(ch.birth < 24, 300, 0))
    assert (ch.birth + age >= 23).all()
    assert (gains(ch, sc, same_returns)["donor"][ch.birth >= 24] == 0).all()
    late = sc.but(prompt=0, late_delay_years=5, donor_claim_by=47)
    o = apply(ch, late)
    coef = next(c for name, _, c, _ in o.terms.items if name == "donor")
    claimed = ch.birth + o.claim_age - 2  # money follows the claim by two months; the deadline is for the claim
    assert np.array_equal(coef > 0, (ch.birth < 24) & (claimed <= 47)) and 0 < (coef > 0).sum() < (ch.birth < 24).sum()


def test_transfer_of_existing_assets_is_neutral_at_equal_returns(same_returns):
    ch = children(per_fifth=1, birth=3, plan=(1200,) * 5)
    g = gains(ch, Scenario(grant=0, stock_transfer=1), same_returns)
    assert (g["stock_in"] > 0).all() and np.allclose(total(g), 0, atol=1e-8)


def test_transfer_gains_only_the_return_difference():
    tables = factor_tables(flat_paths(real=0.06, bond=0.01), Assets(0, 0, 0, 0))  # education account all in bonds
    ch = children(per_fifth=1, birth=20, plan=(500,) * 5)
    g = gains(ch, AT_BIRTH.but(grant=0, redirect=1), tables)
    assert (total(g) > 0).all()


@pytest.mark.parametrize("plan,displacement", [(0, 1.0), (10, 1.0), (30, 0.5), (6000, 1.0)])
def test_reduction_never_exceeds_planned_saving(plan, displacement, same_returns):
    ch = children(plan=(plan,) * 5, dep=plan / 10)
    sc = Scenario(displacement=displacement, contrib_share=.4, contrib_amount=plan / 2, redirect=.5)
    o = apply(ch, sc)
    left = (ch.plan_edu + ch.plan_dep) / 12 * (AGES - o.deposit_age)
    assert (o.ledger["displaced"] + o.ledger["family_redirected"] <= left + 1e-9).all()
    base = child_values(ch, baseline_terms(ch), same_returns)
    g = child_values(ch, o.terms, same_returns)
    other = total(base) + g["moved_out"] + g["displaced"] + g["stock_out"]
    assert (other >= -1e-8).all()


def test_nothing_to_displace_without_planned_saving(same_returns):
    ch = children(plan=(0,) * 5)
    g = gains(ch, Scenario(displacement=1.0), same_returns)
    assert np.allclose(g["displaced"], 0)


# ---- independent month-by-month ledger

def ledger_simulation(plan, birth, sc, q, paths, assets, d):
    """Balances of one recipient who also contributes, recomputed without factor tables."""
    pick = lambda x: float(np.broadcast_to(np.asarray(x, float), (5,))[q])
    glide = assets.edu_equity((np.arange(AGES) + 0.5) / 12)
    ta = edu = base = 0.0
    redirect = min(pick(sc.redirect) * plan, sc.contribution_limit - pick(sc.contrib_amount)) / 12
    to_cut = min(pick(sc.displacement) * pick(sc.grant), (plan / 12 - redirect) * (AGES - d))
    end = AGES - birth % 12
    for a in range(AGES):
        t = birth + a
        if a == d:
            moved = pick(sc.stock_transfer) * edu
            ta, edu = ta + moved + pick(sc.grant) / paths["price"][0, t], edu - moved
        flow = plan / 12
        if d <= a < end:
            ta, flow = ta + pick(sc.contrib_amount) / 12 + redirect, flow - redirect
        if a >= d and to_cut > 1e-12:
            cut = min(to_cut, plan / 12 - redirect)
            flow, to_cut = flow - cut, to_cut - cut
        ta *= 1 + paths["r_equity"][0, t] - assets.fee_ta / 12
        r = glide[a] * paths["r_equity"][0, t] + (1 - glide[a]) * paths["r_bond"][0, t] - assets.fee_edu / 12
        edu, base = (edu + flow) * (1 + r), (base + plan / 12) * (1 + r)
    return ta, edu, base


def test_engine_matches_an_independent_monthly_ledger():
    rng = np.random.default_rng(5)
    paths = {k: rng.normal(m, s, (1, CALENDAR)) for k, m, s in (("r_equity", .006, .045), ("r_bond", .002, .02), ("r_bill", 0, .003))}
    paths["price"] = np.exp(np.cumsum(rng.normal(.002, .003, (1, CALENDAR)), axis=1))
    paths["price"] /= paths["price"][:, [PROGRAM_START]]
    assets = Assets(0.001, 0.005, 0.8, 0.6)
    tables = factor_tables(paths, assets)
    for _ in range(25):
        q, birth, plan = rng.integers(5), rng.integers(48), rng.choice([0, 60, 900, 7000])
        sc = Scenario(grant=1000, prompt=rng.uniform(0, 1), prompt_delay_years=rng.uniform(0, 1),
                      late_delay_years=rng.uniform(1, 6), displacement=rng.uniform(0, 1), contrib_share=1,
                      contrib_amount=rng.uniform(0, 3000), redirect=rng.uniform(0, 1), stock_transfer=rng.uniform(0, .5), contribution_limit=1e9)
        ch = Children(np.array([q]), np.array([birth]), np.array([float(plan)]), np.zeros(1), np.array([rng.uniform()]))
        o = apply(ch, sc)  # families respond to the nominal grant here, as in the ledger
        g = child_values(ch, o.terms, tables)
        ta, edu, base = ledger_simulation(plan, birth, sc, q, paths, assets, int(o.deposit_age[0]))
        assert total(g, TRUMP_ACCOUNT)[0] == pytest.approx(ta, rel=1e-9)
        assert total(child_values(ch, baseline_terms(ch), tables))[0] == pytest.approx(base, rel=1e-9, abs=1e-9)
        assert total(g)[0] == pytest.approx(ta + edu - base, rel=1e-7, abs=1e-6)


# ---- pairing, timing, aggregation

def test_no_program_changes_nothing(same_returns):
    ch = children()
    assert np.allclose(total(gains(ch, NO_PROGRAM, same_returns)), 0)


def test_no_deposit_before_july_2026_and_none_after_the_growth_period():
    ch = children()
    for delay in (0, 2, 60):
        d = claim_age(ch, Scenario(prompt=0.5, prompt_delay_years=delay / 10, late_delay_years=delay))
        assert (ch.birth + d >= JULY_2026).all() and (d >= 2).all() and (d < ch.growth_end).all()
    auto = apply(ch, Scenario(automatic=True, prompt=0, late_delay_years=5))
    assert (ch.birth + auto.deposit_age == np.maximum(ch.birth + 2, JULY_2026)).all()


def test_waiting_starts_at_birth_or_in_january_2026():
    ch = Children(np.zeros(2, int), np.array([0, 20]), np.zeros(2), np.zeros(2), np.full(2, 0.6))
    d = claim_age(ch, Scenario(prompt=1, prompt_delay_years=1))  # these parents wait -12 ln(0.4) = 10.995 months
    assert list(ch.birth + d) == [JANUARY_2026 + 10 + 2, 20 + 11 + 2]  # from 1 January, and from the middle of the birth month


def test_who_receives_does_not_depend_on_how_long_they_wait(same_returns):
    ch, sc = children(per_fifth=4800), Scenario(receipt=0.5, prompt=0.5, late_delay_years=5)
    drawn = np.mean([child_level(ch, sc, same_returns, seed=k)[1].mean() for k in range(4)])
    assert drawn == pytest.approx(evaluate(ch, sc, same_returns).gain.mean(), rel=0.02)


def test_prompt_and_late_electors_have_the_stated_shares_and_waits():
    ch = children(per_fifth=48_000, birth=20)
    d = claim_age(ch, Scenario(prompt=[.2, .4, .6, .8, 1], prompt_delay_years=0, late_delay_years=3)) - 2
    for q, share in enumerate((.2, .4, .6, .8, 1)):
        wait = d[ch.quintile == q]
        assert (wait == 0).mean() == pytest.approx(share + (1 - share) * (1 - np.exp(-0.5 / 36)), abs=2e-3)
        if share < 1:
            assert wait[wait > 0].mean() == pytest.approx(36, rel=0.05)


def test_automatic_payment_changes_the_deposit_and_nothing_else(same_returns):
    ch = children(dep=40)
    claim = Scenario(receipt=[.5, .55, .6, .65, .7], prompt=.6, prompt_delay_years=.2, late_delay_years=4, contrib_share=.2,
                     contrib_amount=700, redirect=.3, stock_transfer=.1, employer_share=.05, employer_match=1000, donor_share=.4, donor_gift=300)
    now, auto = apply(ch, claim), apply(ch, claim.but(automatic=True))
    assert np.allclose(auto.receives, 1) and (auto.deposit_age <= now.deposit_age).all()
    a, b = (child_values(ch, o.terms, same_returns) for o in (now, auto))
    for name in a:
        if name != "federal":
            assert np.allclose(a[name], b[name]), name
    assert (b["federal"] >= a["federal"]).all()


def test_family_contributions_stop_when_the_growth_period_ends():
    ch = children()
    january = (ch.birth + ch.growth_end) % 12
    assert (january == 0).all() and (ch.growth_end <= AGES).all() and (ch.growth_end > AGES - 12).all()


def test_same_birth_month_means_same_growth_in_every_design():
    rng = np.random.default_rng(1)
    paths = flat_paths(n=3)
    paths["r_equity"] = rng.normal(.005, .04, paths["r_equity"].shape)
    tables = factor_tables(paths, Assets(0.001, 0.005, .8, .6))
    ch = children(plan=(0,) * 5)
    one = gains(ch, Scenario(), tables, path=2)["federal"]
    two = gains(ch, Scenario(grant=2000), tables, path=2)["federal"]
    assert np.allclose(two, 2 * one)
    for b in range(48):
        assert np.ptp(one[ch.birth == b]) == pytest.approx(0, abs=1e-9)


def test_group_means_equal_average_of_children():
    rng = np.random.default_rng(2)
    paths = flat_paths(n=4)
    paths["r_equity"] = rng.normal(.005, .04, paths["r_equity"].shape)
    tables = factor_tables(paths, Assets(0.001, 0.005, .8, .6))
    ch = children(dep=50)
    sc = Scenario(receipt=[.4, .5, .6, .7, .8], prompt=.6, prompt_delay_years=.2, late_delay_years=3, displacement=.3, contrib_share=.2, contrib_amount=900, redirect=.5,
                  stock_transfer=.1, saver_odds=2)
    terms = apply(ch, sc).terms
    fast = group_means(group_loadings(ch, terms), tables)
    for path in range(4):
        slow = child_values(ch, terms, tables, path)
        one = mean_by_fifth(ch, terms, {k: v[path:path + 1] for k, v in tables.items()})
        for k in slow:
            assert np.allclose(fast[k][path], by_fifth(ch, slow[k])) and np.allclose(fast[k][path], one[k][0])


def test_inflation_erodes_the_nominal_grant_once():
    ch = children(per_fifth=1, birth=30, plan=(0,) * 5)  # July 2027 birth, deposit two months later
    tables = factor_tables(flat_paths(real=0.0, infl=0.03), Assets(0, 0, 1, 1))
    g = total(gains(ch, Scenario(), tables))
    assert np.allclose(g, 1000 / 1.03 ** ((30 + 2 - 18) / 12))


def test_expected_values_match_children_drawn_one_by_one(same_returns):
    ch = children(per_fifth=9600, dep=60)
    sc = Scenario(receipt=[.5, .6, .7, .8, .9], displacement=.5, contrib_share=.2, contrib_amount=900, redirect=.3, stock_transfer=.1)
    expected = by_fifth(ch, total(gains(ch, sc, same_returns)))
    drawn = np.mean([by_fifth(ch, child_level(ch, sc, same_returns, seed=k)[1]) for k in range(6)], axis=0)
    assert np.allclose(drawn, expected, rtol=0.02)


def test_saver_odds_keep_the_target_rate():
    rng = np.random.default_rng(4)
    q, saver = np.repeat(np.arange(5), 1000), rng.uniform(size=5000) < 0.3
    target = np.array([.3, .5, .6, .7, .85])
    p = split_by_saver(target, saver, q, odds=3)
    for k in range(5):
        m = q == k
        assert p[m].mean() == pytest.approx(target[k], abs=1e-9)
        a, b = p[m & saver][0], p[m & ~saver][0]
        assert (a / (1 - a)) / (b / (1 - b)) == pytest.approx(3, rel=1e-6)


def test_capped_probabilities_still_reach_the_target():
    q, saver = np.repeat(np.arange(5), 1000), np.tile(np.arange(1000) < 300, 5)
    cap = np.full(5000, .5)
    p = split_by_saver(np.array([.1, .3, .45, .5, .8]), saver, q, odds=8, cap=cap)
    assert np.allclose([p[q == k].mean() for k in range(5)], [.1, .3, .45, .5, .5]) and (p <= .5 + 1e-12).all()
    assert p[(q == 1) & saver][0] > p[(q == 1) & ~saver][0]


def test_only_account_holders_contribute_and_savers_do_so_more_often():
    q, saver = np.repeat(np.arange(5), 1000), np.tile(np.arange(1000) < 300, 5)
    ch = Children(q, np.full(5000, 20), 1000.0 * saver, np.zeros(5000), np.full(5000, 0.5))
    claims, gives, *_ = family_flows(ch, Scenario(receipt=0.5, contrib_share=0.35, contrib_saver_odds=50))
    assert (gives <= claims + 1e-12).all() and gives[saver].min() > gives[~saver].max()


def test_each_account_earns_its_own_return():
    t = factor_tables(flat_paths(real=0.06, bond=0.02, bill=0.005), Assets(0.001, 0.004, 1, 0))
    ch = Children(np.array([0]), np.array([0]), np.zeros(1), np.array([12.0]), np.array([0.5]))  # $1 a month in the bank
    m = 1.005 ** (1 / 12)
    assert child_values(ch, baseline_terms(ch), t)["dep"][0] == pytest.approx(sum(m ** k for k in range(1, AGES + 1)))
