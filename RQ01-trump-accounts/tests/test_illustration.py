"""The three hand-checkable results given in the assignment."""
import pytest

from ta_sim.illustration import Group, break_even_reduction, gap_change, growth, mean_gain, ratio

BOTTOM, TOP = Group(receipt=0.6), Group(receipt=0.9)


def test_growth_factor():
    assert growth() == pytest.approx(2.02582, abs=1e-5)


def test_unequal_receipt_widens_gap_by_608():
    assert round(mean_gain(BOTTOM)) == 1215
    assert round(mean_gain(TOP)) == 1823
    assert round(gap_change(TOP, BOTTOM)) == 608


def test_one_third_displacement_at_the_top_equalises_gains():
    cut = break_even_reduction(0.9, 0.6)
    assert cut == pytest.approx(1000 / 3)
    assert gap_change(Group(0.9, reduction=cut), BOTTOM) == pytest.approx(0, abs=1e-9)
    assert gap_change(Group(0.9, reduction=cut + 100), BOTTOM) < 0 < gap_change(Group(0.9, reduction=cut - 100), BOTTOM)


def test_same_grant_for_everyone_keeps_dollar_gap_and_lowers_ratio():
    bottom, top = Group(1.0, start=500), Group(1.0, start=30_000)
    assert gap_change(top, bottom) == pytest.approx(0)
    before, after = ratio(top, bottom)
    assert after < before


def test_ratio_does_not_fall_when_bottom_group_starts_ahead():
    before, after = ratio(Group(1.0, start=500), Group(1.0, start=30_000))
    assert after > before
