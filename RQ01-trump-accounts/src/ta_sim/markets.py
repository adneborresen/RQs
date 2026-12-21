"""Market paths by calendar month from January 2025.

Months already observed at the research date use realized returns on every path. Later months are either
constant (deterministic model) or drawn as historical blocks, taking equity, bond, bill and inflation
from the same months so that their joint history is preserved.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .engine import CALENDAR, PROGRAM_START
from .fetch import ROOT

START = "2025-01"
SERIES = ("r_equity", "r_bond", "r_bill", "infl")


def load_history() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "processed" / "market_monthly.csv", index_col=0)


def annualized(monthly: np.ndarray) -> float:
    return float(np.exp(12 * np.log1p(monthly).mean()) - 1)


def _finish(sim: dict[str, np.ndarray], equity_shift: float) -> dict[str, np.ndarray]:
    """Add the price level at the start of each month (July 2026 = 1) and any equity-premium shift."""
    if equity_shift:
        known = np.arange(CALENDAR) < sim.pop("n_known")
        eq = sim["r_equity"]
        sim["r_equity"] = np.where(known, eq, (1 + eq) * np.exp(equity_shift / 12) - 1)
    else:
        sim.pop("n_known")
    log_price = np.concatenate([np.zeros((len(sim["infl"]), 1)), np.cumsum(np.log1p(sim["infl"]), axis=1)[:, :-1]], axis=1)
    sim["price"] = np.exp(log_price - log_price[:, [PROGRAM_START]])
    return sim


def deterministic(hist: pd.DataFrame, equity_shift: float = 0.0, use_realized: bool = True,
                  annual: dict[str, float] | None = None) -> dict[str, np.ndarray]:
    """One path with constant monthly returns: historical geometric means, or the annual rates given."""
    known = hist.loc[START:] if use_realized else hist.iloc[:0]
    sim = {"n_known": len(known)}
    for s in SERIES:
        rate = annual[s] if annual else annualized(hist[s].values)
        x = np.full((1, CALENDAR), (1 + rate) ** (1 / 12) - 1)
        x[0, : len(known)] = known[s].values
        sim[s] = x
    return _finish(sim, equity_shift)


def bootstrap(hist: pd.DataFrame, n_paths: int, block_months: int, seed: int, equity_shift: float = 0.0,
              since: str | None = None) -> dict[str, np.ndarray]:
    """Circular moving-block bootstrap of whole historical months."""
    pool = hist.loc[since:] if since else hist
    known = hist.loc[START:]
    rng = np.random.default_rng(seed)
    n_new = CALENDAR - len(known)
    n_blocks = -(-n_new // block_months)
    start = rng.integers(0, len(pool), size=(n_paths, n_blocks))
    rows = (start[:, :, None] + np.arange(block_months)).reshape(n_paths, -1)[:, :n_new] % len(pool)
    sim = {"n_known": len(known)}
    for s in SERIES:
        sim[s] = np.concatenate([np.broadcast_to(known[s].values, (n_paths, len(known))), pool[s].values[rows]], axis=1)
    return _finish(sim, equity_shift)
