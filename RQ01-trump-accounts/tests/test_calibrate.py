import numpy as np
import pytest

from ta_sim.calibrate import fit_prompt, paid_by, prompt_by_fifth
from ta_sim.engine import apply
from ta_sim.setup import current_design, load_config, make_world

BIRTHS = 3_606_400


def test_everyone_paid_when_all_elect_at_once():
    assert paid_by(24, 1, 0, 0, 1, 1200, processing=0) == pytest.approx(2400, rel=0.01)


def test_nobody_is_paid_before_elections_open():
    assert paid_by(12, 1, 0, 0, 1, BIRTHS) == 0


def test_fit_recovers_known_parameters():
    targets = {m: paid_by(m, 0.4, 0.3, 0.2, 5, BIRTHS) for m in (19, 20, 21, 23.7)}
    rate, delay = fit_prompt(targets, 0.6, 5, BIRTHS)
    assert rate == pytest.approx(0.4, abs=1e-3) and delay == pytest.approx(0.3, abs=1e-3)


def test_prompt_shares_average_to_the_national_rate():
    ever = np.array([.5, .55, .6, .65, .7])
    assert (ever * prompt_by_fifth(ever, 0.4)).mean() == pytest.approx(0.4)


def test_prompt_electors_have_the_same_odds_in_every_fifth_and_may_be_very_fast():
    assert np.ptp(prompt_by_fifth(np.array([.45, .54, .60, .66, .70]), 0.4)) == 0
    targets = {m: paid_by(m, 0.4, 0.05, 0.2, 5, BIRTHS) for m in (19, 20, 21)}
    assert fit_prompt(targets, 0.6, 5, BIRTHS)[1] == pytest.approx(0.05, abs=2e-3)


def test_payment_formula_matches_children_simulated_one_by_one():
    rng, n = np.random.default_rng(0), 2_000_000
    birth, u = rng.uniform(0, 48, n), rng.uniform(size=n)
    wait = rng.exponential(size=n) * 12 * np.where(u < 0.4, 0.3, 5)
    paid = np.where(u < 0.6, np.maximum(birth, 12) + wait + 2, np.inf)
    for month in (19, 21, 40):
        assert paid_by(month, 0.4, 0.3, 0.2, 5, births=1) / 4 == pytest.approx((paid <= month).mean(), rel=0.005)


def test_the_engine_pays_as_many_children_as_the_treasury():
    cfg = load_config()
    ch = make_world(cfg).children
    for name in cfg["receipt"]["scenarios"]:
        o = apply(ch, current_design(cfg, name))
        for month, paid in cfg["official_payments"]["fit"].items():
            model = o.receives[ch.birth + o.deposit_age < month].sum() / len(ch) * cfg["program"]["eligible_children"]
            assert model == pytest.approx(paid, rel=0.02), (name, month)
