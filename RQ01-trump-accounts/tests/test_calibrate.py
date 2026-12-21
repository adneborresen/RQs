import numpy as np
import pytest

from ta_sim.calibrate import fit_prompt, paid_by, prompt_by_fifth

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
