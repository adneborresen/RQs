"""The variance decomposition, checked where the answer is known."""
import numpy as np
import pytest
from scipy.stats import qmc

from ta_sim.baseline import scf_children
from ta_sim.setup import load_config, make_world
from ta_sim.uncertainty import GROUPS, evaluate_rows, jansen, sobol_design

CFG = load_config()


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


def test_equity_shift_between_grid_steps_is_an_average_of_the_two():
    d = sobol_design(CFG, base_samples=2)
    row, shift = d.rows[0].copy(), d.names.index("equity_return_shift")
    rows = np.array([[*row]] * 3)
    rows[:, shift] = -0.03, -0.02, -0.025
    f = evaluate_rows(CFG, d.names, rows)
    assert f[2, 0] == pytest.approx((f[0, 0] + f[1, 0]) / 2, rel=1e-3)


def test_simulated_children_save_exactly_as_much_as_the_survey_says():
    world = make_world(CFG, 960)
    d, ch = scf_children(world.assets), world.children
    for plan in ("plan_edu", "plan_dep"):
        for q in range(5):
            x = d[d.quintile == q]
            assert getattr(ch, plan)[ch.quintile == q].mean() == pytest.approx(np.average(x[plan], weights=x.weight), rel=1e-9)
