"""Numbers in config.yaml that were derived by hand from published tables, derived again."""
import numpy as np
import pytest

from ta_sim.baseline import scf_children
from ta_sim.engine import Assets
from ta_sim.setup import contribution_pattern, education_pattern, load_config, make_assets

CFG = load_config()
PATTERNS = CFG["contributions"]["patterns"]


def into_fifths(groups):
    """Average of a group-level value within each fifth of children; groups are (children, value), poorest first."""
    size = np.array([g[0] for g in groups], float)
    edges = np.concatenate([[0], np.cumsum(size) / size.sum()])
    return [5 * sum(max(0, min((k + 1) / 5, edges[i + 1]) - max(k / 5, edges[i])) * v for i, (_, v) in enumerate(groups)) for k in range(5)]


def test_uk_pattern():
    # HMRC, Child Trust Funds: Detailed Distributional Analysis (Feb 2013), Table 2: thousand accounts, GBP million paid in
    assert into_fifths([(2228, 52 / 2.228), (3913, 355 / 3.913)]) == pytest.approx(PATTERNS["uk_trust_fund"], abs=0.06)


def test_pennsylvania_pattern():
    # Keystone Scholars 2024-2025 Annual Report, p. 14: accounts and 2024-25 contributions, WIC families and all families
    n, money, n_low, money_low = 793_886, 60_365_408, 217_262, 1_076_465
    groups = [(n_low, money_low / n_low), (n - n_low, (money - money_low) / (n - n_low))]
    assert into_fifths(groups) == pytest.approx(PATTERNS["pennsylvania"], abs=0.06)


def test_sign_up_pattern():
    # 91 FR 61705 (30 Sep 2026), Table 1: thousand Forms 4547 and thousand eligible children by adjusted gross income
    table = [(10, 8610), (390, 4070), (710, 10340), (840, 11070), (780, 8770), (620, 6320), (1480, 14570), (660, 7540), (100, 2070)]
    assert into_fifths([(children, 100 * forms / children) for forms, children in table]) == pytest.approx(PATTERNS["signups"], abs=0.006)


def test_contribution_pace_lies_between_its_anchors():
    c, births = CFG["contributions"], CFG["official_payments"]["births_per_year"]
    years, dollars = 170 / 365.25, 1.5e9  # family and friends' money, 4 July to 21 December 2026
    per_child, per_claimed = dollars / years / 73.37e6, dollars / years / 9.2e6 * np.mean(CFG["receipt"]["scenarios"]["central"])
    assert per_child == pytest.approx(c["pace_all_children"], rel=0.05) and per_child < c["pace_per_child"] < per_claimed
    assert CFG["program"]["eligible_children"] == 4 * births


def test_equity_paths():
    ages = (np.arange(216) + 0.5) / 12
    assert Assets(0, 0, 0.8, 0.66).edu_equity(np.array([0, 9, 18.0])) == pytest.approx([0.8, 0.73, 0.66])
    for path in CFG["assets"]["education_equity_alternatives"].values():
        assert len(path) == 18
        assert Assets(0, 0, 0, 0, tuple(path)).edu_equity(ages).mean() == pytest.approx(np.mean(path))


def test_the_narrower_spread_equals_pennsylvania():
    # config: "At 0.3 the highest fifth gives as many dollars more than the lowest as in Pennsylvania's program"
    education = education_pattern(scf_children(make_assets(CFG)))
    spread = lambda pattern: np.ptp(contribution_pattern(CFG, pattern, education)[[0, -1]])
    assert spread(0.3) == pytest.approx(spread("pennsylvania"), rel=0.03)
