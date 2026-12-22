"""Do the experiments do what their labels say? Most of these errors would otherwise only show up as other numbers in a table."""
from dataclasses import replace

import numpy as np
import pytest
from conftest import children

from ta_sim import experiments as ex
from ta_sim import uncertainty as un
from ta_sim.engine import Assets, factor_tables
from ta_sim.evaluate import gain_after_cuts, with_top
from ta_sim.setup import World, central_path, current_design, load_config, make_world

CFG = load_config()
NOW = current_design(CFG)


@pytest.fixture(scope="module")
def world():
    return make_world(CFG, 960)


def test_reaching_children(world):
    late = ex.experiment_reach(CFG, world)[2]
    assert np.allclose(late.lost_never_received, (1 - late.receipt) * late.automatic_gain)
    for name in ("equal", "central"):
        slow = late[late.scenario == f"current: {name}, lowest fifths later"].mean_age_at_deposit.values
        assert (np.diff(slow) < 0).all() and slow.max() < 18  # the lowest fifth waits longest; ages in years


def test_family_saving(world):
    ways = ex.experiment_sources(world).set_index("source_of_500_a_year")
    same_fee = replace(world, tables=factor_tables(central_path(CFG), replace(world.assets, fee_edu=world.assets.fee_ta)))
    gain = [ex.experiment_sources(w).change_in_child_assets[0] for w in (world, same_fee)]
    assert 0.7 < gain[1] / gain[0] < 0.9  # the README: most of the gain from moving money is payment for market risk, the rest is lower cost
    parents = ways.change_in_family_wealth
    assert abs(parents["moved from the parents' own saving"]) < 0.01
    s = ex.experiment_saving(CFG, world)[1].set_index("scenario")
    half = s.loc["contributions education, half moved"]
    assert half.of_which_moved_from_child_accounts == pytest.approx(half.contributions_per_child_year / 2, rel=0.02)
    both = s.loc["combined central"]
    assert both.of_which_from_parents_saving > 0 and both.cut_per_dollar_of_deposit > 0.04
    moved = s.of_which_moved_from_child_accounts
    assert moved["combined, all new"] == 0 and moved["combined, child's accounts first"] == pytest.approx(2 * moved["combined central"], rel=0.05)
    assert np.allclose(s.gap_change_pct, 100 * s.gap_change / s.gap_no_program)


def test_family_responses_are_what_they_are_called(world):
    r = ex.family_responses(CFG, world, NOW, 45)
    assert r["nothing else changes"] is NOW and (np.asarray(r["savers cut other saving"].displacement) == 1).all()
    assert list(r["deposit draws in money, lowest fifth"].contrib_share > 0) == [True, False, False, False, False]
    assert (r["deposit draws in money, every fifth"].contrib_share > 0).all()
    money = {name: ex.run(world, sc).ledger for name, sc in r.items() if name.endswith((", new", ", moved"))}
    for name, flows in money.items():  # new money is all new; moved money leaves the child's accounts, or the parents' where these are too small
        new = flows["family_new"].sum() / flows["family_total"].sum()
        assert new == pytest.approx(1 if name.endswith("new") else 0, abs=1e-3), name
    assert money["top_stays_out, new"]["family_total"][-1] == 0


def test_sources_of_family_money_in_the_combined_case(world):
    new, child, parents = (np.array(x) for x in ([.7, .5, .35, .25, .1], CFG["contributions"]["shifted_central"], CFG["contributions"]["from_parents_central"]))
    r = {source: ex.run(world, ex.combined(CFG, world, NOW, source=source)) for source in ex.SOURCES}
    share = lambda source, flow, fifths=slice(None): (r[source].ledger[flow] / r[source].ledger["family_total"])[fifths]
    enough = slice(2, None)  # children in the three highest fifths have enough other saving to move what is asked
    assert np.allclose(share("as assumed", "family_new"), new, atol=0.03) and np.allclose(share("child's accounts first", "family_new"), new, atol=0.03)
    assert np.allclose(share("as assumed", "family_redirected", enough), child[enough], atol=0.02)
    assert np.allclose(share("child's accounts first", "family_redirected", enough), (child + parents)[enough], atol=0.02)
    assert np.allclose(share("all new", "family_new"), 1) and all((x.displacement == 0.5) for x in (ex.combined(CFG, world, NOW, source=s) for s in ex.SOURCES))
    assert r["all new"].gap_change[0] > r["as assumed"].gap_change[0] > r["child's accounts first"].gap_change[0]  # the more is new to the highest fifth's children, the wider
    few = CFG | {"contributions": CFG["contributions"] | {"pace_all_children": 45, "pace_per_child": 100}}
    t = ex.design_patterns(few, world).set_index(["source", "pace", "pattern", "scenario"]).gap_change
    for source in ex.SOURCES:
        assert t[source, 100, "education", "current"] == pytest.approx(r[source].gap_change[0])
        assert t[source, 45, "signups", "current"] == pytest.approx(ex.run(world, ex.combined(CFG, world, NOW, "signups", 45, source)).gap_change[0])


def test_the_main_table_runs_every_response_under_every_receipt_scenario(world):
    names, pace = ("reversed", "wide"), CFG["contributions"]["pace_all_children"]
    few = CFG | {"receipt": CFG["receipt"] | {"scenarios": {k: CFG["receipt"]["scenarios"][k] for k in names}}}
    t = ex.combinations(few, world).set_index(["receipt", "pace", "scenario"]).gap_change
    for name in names:
        for response, sc in ex.family_responses(CFG, world, current_design(CFG, name), pace).items():
            assert t[name, pace, response] == pytest.approx(ex.run(world, sc).gap_change[0]), (name, response)


def test_designs(world):
    d = ex.experiment_designs(CFG, world)[1].query("receipt == 'central'").set_index(["behavior", "scenario"])
    cut = ex.run(world, NOW.but(displacement=0.5)).ledger["displaced"][-1] / NOW.receipt[-1]
    assert d.cut_per_top_recipient["with displacement", "current"] == pytest.approx(cut)
    paid = np.maximum(np.arange(48) + 2, 18)  # two months after birth, not before July 2026
    assert d.pv_deposit_per_child["deposit only", "universal_1000"] == pytest.approx((1000 / world.price[paid] / 1.016 ** ((paid - 18) / 12)).mean())
    assert d.extra_cost_billion["deposit only", "universal_1000"] == pytest.approx(0.41 * 14.4256, rel=1e-3)
    assert list(ex.receipt_from_gap(0.2, 0.7)) == pytest.approx([.5, .55, .6, .65, .7])


def test_levers_are_per_unit_and_the_rule_of_thumb_uses_them(world):
    lever, start = ex.levers(CFG, world), ex.run(world, NOW).gap_change[0]
    step = lever.set_index("lever").change_in_gap
    wider = ex.run(world, NOW.but(receipt=with_top(NOW.receipt, 0.8))).gap_change[0]
    cut = ex.summary_row("", ex.run(world, NOW.but(displacement=with_top(0.0, 0.5))))
    assert step["receipt gap"] == pytest.approx(wider - start)
    assert step["other child saving, highest fifth"] == pytest.approx(100 * (cut["gap_change"] - start) / cut["cut_per_top_recipient"])
    rule = lambda *differences: ex.rule_of_thumb(lever, *differences, 0.7)
    assert [rule(.1, 0, 0, 0), rule(0, 10, 0, 0), rule(0, 0, 10, 0), rule(0, 0, 0, 70)] == pytest.approx(list(step.iloc[[0, 1, 3, 4]]))


def test_break_even_table_holds_the_cut_that_closes_the_gap(world):
    cfg = CFG | {"break_even": CFG["break_even"] | {"gap_min": 0.1, "gap_max": 0.1}}
    t = ex.break_even_curves(cfg, world).set_index("private_money")
    sc = current_design(CFG, tuple(ex.receipt_from_gap(0.1, 0.7))).but(displacement=with_top(0.0, t.displacement_per_saver["none"]))
    r = ex.run(world, sc)
    assert r.gap_change[0] == pytest.approx(0, abs=0.01) and t.break_even_cut["none"] == pytest.approx(r.ledger["displaced"][-1] / 0.7)
    moved, new = (t.gap_change_without_cut[f"like education saving, all {k}"] for k in ("shifted", "new"))
    assert moved < new / 2


@pytest.fixture
def simple(same_returns):
    """4% real everywhere, one waiting time, and half of the children saving a lot."""
    ch = children(per_fifth=96)
    ch = replace(ch, plan_edu=np.where(np.arange(len(ch)) // 48 % 2, 0, 120_000.0), u_lag=np.full(len(ch), 0.5))
    return World(ch, None, np.ones(5), same_returns, np.ones(264), Assets(0, 0, 1, 1))


def test_how_far_cuts_can_go_in_a_case_with_a_known_answer(simple):
    t = ex.break_even_limits(CFG, simple).set_index(["highest_fifth_savers_cut", "saver_odds"])
    right_away, steps, until = (t.loc[k] for k in ("$1 per $1, right after the deposit", "$1 per $1, in equal steps to age 18", "until the child has no more at 18"))
    share = right_away.savers_among_highest_fifth_recipients
    assert share[1] == pytest.approx(0.5) and share[5] > 0.55
    # a full cut cancels the savers' gain, so the gap closes when the lowest fifth receives as often as the highest fifth's other families
    assert right_away.receipt_gap_offset.values == pytest.approx(0.70 * share.values, abs=1e-3)
    assert until.receipt_gap_offset.values == pytest.approx(0.70 * share.values, abs=1e-3)
    assert (steps.receipt_gap_offset < right_away.receipt_gap_offset).all()  # later dollars have less time to grow
    for rule, no_better_off in ((steps, False), (until, True)):
        highest = gain_after_cuts(simple.children, NOW, simple.tables, simple.price, no_better_off)[-1]
        assert rule.gap_change_central[1] == pytest.approx(highest - ex.run(simple, NOW).gain[0, 0])


def test_cuts_in_savings_the_survey_does_not_show(simple):
    t, now = ex.unseen_cuts(CFG, simple).set_index(["fifth_that_cuts", "savings_would_have_grown"]), ex.run(simple, NOW)
    for kind in ("as in a 529 plan", "as in a bank account"):  # equal returns: a dollar cut undoes a dollar received
        assert t.added_to_gap_change["lowest", kind] == pytest.approx(0.5 * now.gain[0, 0])
        assert t.added_to_gap_change["highest", kind] == pytest.approx(-0.5 * now.gain[0, -1])
        assert t.cut_per_dollar_that_gives_zero["highest", kind] == pytest.approx(now.gap_change[0] / now.gain[0, -1])


def test_unseen_savings_grow_like_the_account_they_are_in(world):
    t, n = ex.unseen_cuts(CFG, world).set_index(["fifth_that_cuts", "savings_would_have_grown"]).added_to_gap_change, len(world.children)
    for kind, plan in (("as in a 529 plan", "plan_edu"), ("as in a bank account", "plan_dep")):  # by the model's own route: every child has plenty to cut
        rich = replace(world, children=replace(world.children, **({"plan_edu": np.zeros(n), "plan_dep": np.zeros(n)} | {plan: np.full(n, 240_000.0)})))
        lost = ex.run(rich, NOW).gain[0] - ex.run(rich, NOW.but(displacement=1)).gain[0]
        assert t["lowest", kind] == pytest.approx(0.5 * lost[0], rel=1e-3) and t["highest", kind] == pytest.approx(-0.5 * lost[-1], rel=1e-3)


def test_tables_about_children_and_payments(world):
    mean = ex.child_distribution(CFG, world).set_index(["scenario", "income_fifth", "measure"])["mean"]
    assert mean["automatic", "highest", "with program"] - mean["automatic", "highest", "without program"] == pytest.approx(3232.6, abs=5)
    paths = un.draw_paths(CFG, 100)
    v, born_2027 = ex.value_by_deposit_age(world, paths), 1000 * factor_tables(paths, world.assets)["N_ta"][:, 24, 0]
    assert list(v.loc[0, ["p10", "p50", "p90"]]) == pytest.approx(list(np.percentile(born_2027, [10, 50, 90])))
    assert v.central_path[0] == pytest.approx(1000 * world.tables["N_ta"][0, 24, 0])
    assert ex.payments(CFG).groupby("scenario").official.count().eq(4).all()  # three fitted months and the December check
