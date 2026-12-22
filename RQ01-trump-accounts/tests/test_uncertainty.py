"""The variance decomposition, checked where the answer is known, and the runs across market paths."""
import numpy as np
import pytest
from scipy.stats import qmc

from ta_sim import uncertainty as un
from ta_sim.baseline import scf_children
from ta_sim.engine import factor_tables
from ta_sim.evaluate import evaluate
from ta_sim.experiments import saving_scenarios
from ta_sim.setup import load_config, make_world
from ta_sim.uncertainty import GROUPS, evaluate_rows, jansen, sobol_design

CFG = load_config()


@pytest.fixture(scope="module")
def world():
    return make_world(CFG, 960)


def test_jansen_recovers_the_ishigami_indices():
    # Standard test function with known answers (a = 7, b = 0.1)
    f = lambda x: np.sin(x[:, 0]) + 7 * np.sin(x[:, 1]) ** 2 + 0.1 * x[:, 2] ** 4 * np.sin(x[:, 0])
    u = -np.pi + 2 * np.pi * qmc.Sobol(6, scramble=True, rng=np.random.default_rng(1)).random(2 ** 14)
    a, b = u[:, :3], u[:, 3:]
    found = []
    for i in range(3):
        ab = a.copy()
        ab[:, i] = b[:, i]
        found.append(jansen(f(a), f(b), f(ab)))
    assert np.array(found) == pytest.approx(np.array([(0.3139, 0.5576), (0.4424, 0.4424), (0.0, 0.2437)]), abs=0.02)


def test_sobol_design_changes_only_the_inputs_it_names():
    d = sobol_design(CFG, base_samples=8)
    x = d.rows.reshape(8, 2 + len(d.subsets), len(d.names))
    a, b = x[:, 0], x[:, 1]
    lo, hi = np.array(list(CFG["sensitivity"]["ranges"].values()), float).T
    assert ((x >= lo) & (x <= hi)).all() and (a != b).all()
    for k, members in enumerate(d.subsets.values()):
        swapped = np.isin(d.names, members)
        assert (x[:, 2 + k][:, swapped] == b[:, swapped]).all() and (x[:, 2 + k][:, ~swapped] == a[:, ~swapped]).all()
    assert set(sum(GROUPS.values(), ())) <= set(d.names)


def test_the_two_sobol_samples_are_independent():
    x = sobol_design(CFG, base_samples=64).rows.reshape(64, -1, len(CFG["sensitivity"]["ranges"]))
    assert not np.isin(x[:, 0], x[:, 1]).any()


def test_equity_shift_is_interpolated_with_the_right_weights():
    d = sobol_design(CFG, base_samples=2)
    rows = np.array([d.rows[0]] * 3)
    rows[:, d.names.index("equity_return_shift")] = -0.03, -0.02, -0.0275
    f = evaluate_rows(CFG, d.names, rows)[:, 0]
    assert abs(f[0] - f[1]) > 1 and f[2] == pytest.approx(0.75 * f[0] + 0.25 * f[1], rel=1e-6)


def test_sobol_inputs_reach_the_scenario(world):
    x = {k: float(np.mean(v)) for k, v in CFG["sensitivity"]["ranges"].items()}
    x |= dict(receipt_mean=0.6, receipt_gap=0.2, late_delay_years=3, contribution_shifted=1, share_gift=0.5)
    sc = un.scenario_from_inputs(CFG, world, x)
    assert sc.receipt == pytest.approx([.5, .55, .6, .65, .7]) and (sc.late_delay_years == 3).all() and (sc.redirect > 0).any()
    assert sc.donor_gift == pytest.approx(0.5 * CFG["share_gift"]["value"])
    assert un.scenario_from_inputs(CFG, world, x | dict(receipt_mean=0.82, receipt_gap=0.45)).receipt.max() == 1
    assert GROUPS["federal deposit (receipt level and gap, delay, displacement)"] == ("receipt_mean", "receipt_gap", "late_delay_years", "displacement_per_saver")


def test_family_money_can_rise_and_fall_with_the_share_of_children_who_have_an_account(world):
    central = np.array(CFG["receipt"]["scenarios"]["central"])
    x = {k: float(np.mean(v)) for k, v in CFG["sensitivity"]["ranges"].items()} | dict(receipt_mean=0.45, receipt_gap=0.3, contribution_concentration=0, contribution_shifted=0, contribution_pace=50)
    fixed, follows = (un.scenario_from_inputs(CFG, world, x, flag) for flag in (False, True))
    given = lambda sc: sc.contrib_share * sc.contrib_amount  # dollars per eligible child, by fifth
    assert given(fixed) == pytest.approx([50] * 5) and given(follows) == pytest.approx(50 * np.array([.3, .375, .45, .525, .6]) / central)
    repeats = CFG["sensitivity"]["repeats"]["runs"]
    assert [sobol_design(CFG, 2, **settings).money_follows_accounts for settings in repeats.values()] == [False, False, True]


def test_sobol_intervals_are_95_percent_bootstrap_intervals():
    d, name = sobol_design(CFG, base_samples=128), "contribution_pace"
    x = d.rows[:, d.names.index(name)] + 100 * d.rows[:, d.names.index("contribution_concentration")]
    row = un.sobol_indices(CFG, d, np.stack([x] * 3, axis=1))[0].query("input == @name and output == 'gap_change'").iloc[0]
    f = x.reshape(128, -1)[:, [0, 1, 2 + list(d.subsets).index(name)]].T
    boot = [jansen(*f[:, p])[1] for p in np.random.default_rng(9).integers(0, 128, size=(4000, 128))]
    low, high = np.percentile(boot, [2.5, 97.5])
    assert (row.total_low, row.total_high) == pytest.approx((low, high), abs=0.1 * (high - low))


def test_market_summary_on_known_numbers():
    gain, base = np.zeros((101, 5)), np.ones((101, 5))
    gain[:, -1], base[:, -1] = np.arange(-10, 91), 100
    s = un.market_summary({"x": {"gain": gain, "base": base}}).iloc[0]
    assert (s.gap_change_p5, s.gap_change_p10, s.gap_change_p50, s.gap_change_p90, s.gap_change_p95) == (-5, 0, 40, 80, 85)
    assert s.share_of_paths_narrowing == pytest.approx(10 / 101) and s.share_of_paths_widening == pytest.approx(90 / 101)


def test_market_runs_agree_with_the_single_path_model(world):
    a, b = un.market_scenarios(CFG, world), {k: sc for k, (_, sc) in saving_scenarios(CFG, world).items()}
    assert len(a.keys() & b.keys()) >= 6
    for name in a.keys() & b.keys():
        assert all(np.array_equal(v, vars(b[name])[k]) for k, v in vars(a[name]).items()), name
    paths = un.draw_paths(CFG, 3)
    out = un.across_markets(world, a, paths, batch=2)["combined central"]
    for i in range(3):
        one = evaluate(world.children, a["combined central"], factor_tables({k: v[i:i + 1] for k, v in paths.items()}, world.assets), world.price)
        assert np.allclose(out["base"][i], one.base[0]) and np.allclose(out["gain"][i], one.gain[0])


def test_every_redraw_is_another_sample():
    few = CFG | {"simulation": CFG["simulation"] | {"redraws": 3, "children_per_fifth": 960}}
    d = un.redraws(few).set_index("scenario")
    assert (d.redraws == 3).all() and (d.gap_change_sd > 0).all() and d.gap_change_mean["federal deposit only"] == pytest.approx(708, abs=10)


def test_simulated_children_save_exactly_as_much_as_the_survey_says(world):
    d, ch = scf_children(world.assets), world.children
    for plan in ("plan_edu", "plan_dep"):
        for q in range(5):
            x = d[d.quintile == q]
            assert getattr(ch, plan)[ch.quintile == q].mean() == pytest.approx(np.average(x[plan], weights=x.weight), rel=1e-9)
