"""Checks of the market data and the path generator against numbers published elsewhere."""
import numpy as np
import pytest

from ta_sim.engine import CALENDAR, PROGRAM_START
from ta_sim.markets import SERIES, annualized, bootstrap, deterministic, load_history

HIST = load_history()

# Proposed regulations on section 6434, 91 FR 11203 (9 March 2026), Table 1: nominal value at 18 of $1,000
# invested in US equities at a given age, birth cohorts 1926-2006, 10th/50th/90th percentile.
TREASURY = {0: (2980, 6180, 13800), 1: (2860, 5690, 11990), 5: (2020, 3990, 7110), 10: (1350, 2460, 3560), 15: (990, 1400, 1810)}


@pytest.mark.parametrize("age", TREASURY)
def test_history_reproduces_the_treasury_table(age):
    nominal = ((1 + HIST.r_equity) * (1 + HIST.infl)).values
    start = [HIST.index.get_loc(f"{year + age}-01") for year in range(1927, 2007)]
    values = [1000 * np.prod(nominal[i:i + 12 * (18 - age)]) for i in start]
    assert np.allclose(np.percentile(values, [10, 50, 90]), TREASURY[age], rtol=0.03)


def test_no_missing_months():
    months = np.array([12 * int(m[:4]) + int(m[5:]) for m in HIST.index])
    assert (np.diff(months) == 1).all() and HIST[list(SERIES)].notna().all().all()


def test_paths_share_observed_months_and_the_price_base():
    known = len(HIST.loc["2025-01":])
    paths = bootstrap(HIST, 50, 60, seed=1)
    for s in SERIES:
        assert paths[s].shape == (50, CALENDAR) and np.allclose(paths[s][:, :known], HIST[s].values[-known:])
    assert np.allclose(paths["price"][:, PROGRAM_START], 1)


def test_blocks_keep_assets_and_inflation_from_the_same_month():
    rows = {tuple(np.round(r, 12)) for r in HIST[list(SERIES)].values}
    paths = bootstrap(HIST, 5, 60, seed=2)
    drawn = np.stack([paths[s] for s in SERIES], axis=-1).reshape(-1, len(SERIES))
    assert all(tuple(np.round(r, 12)) in rows for r in drawn)


def test_seed_fixes_the_paths():
    a, b, c = (bootstrap(HIST, 5, 60, seed=s)["r_equity"] for s in (3, 3, 4))
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_bootstrap_is_centered_on_history():
    paths = bootstrap(HIST, 4000, 60, seed=5)
    known = len(HIST.loc["2025-01":])
    for s in SERIES:
        assert paths[s][:, known:].mean() == pytest.approx(HIST[s].mean(), abs=2e-4)


def test_deterministic_path_uses_geometric_means():
    path = deterministic(HIST)
    assert annualized(path["r_equity"][0, 100:112]) == pytest.approx(annualized(HIST.r_equity.values))
    low = deterministic(HIST, equity_shift=-0.03)
    assert np.log1p(annualized(path["r_equity"][0, 100:112])) - np.log1p(annualized(low["r_equity"][0, 100:112])) == pytest.approx(0.03)
