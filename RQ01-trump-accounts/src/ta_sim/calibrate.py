"""Tie receipt scenarios to the payments the Treasury has actually made.

Official outlays give children paid by month. They pin down how many parents have elected so far, not how
many ever will: elections stay open until the year the child turns 17. Recipients are therefore split into
prompt electors, whose number and speed are fitted to the official totals, and late electors, whose number
and speed are assumptions.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from .engine import COHORTS, ELECTIONS_OPEN, by_quintile


def paid_by(month: float, prompt_rate: float, prompt_delay: float, late_rate: float, late_delay: float, births: float,
            processing: float = 2) -> float:
    """Children (all fifths together) whose election has been paid by calendar time `month`.

    Time runs in months from 1 January 2025; `births` is per year; rates are shares of all children.
    Births after December 2028 are not eligible.
    """
    n = min(int(np.ceil(month)), COHORTS)
    birth = np.arange(n) + 0.5  # mid-month births
    size = np.minimum(np.maximum(month - np.arange(n), 0), 1) * births / 12
    waited = np.maximum(month - processing - np.maximum(birth, ELECTIONS_OPEN), 0)
    share = sum(r * (1 - np.exp(-waited / max(12 * d, 1e-9))) for r, d in ((prompt_rate, prompt_delay), (late_rate, late_delay)))
    return float((size * share).sum())


def fit_prompt(targets: dict[float, float], ever_rate: float, late_delay: float, births: float,
               processing: float = 2) -> tuple[float, float]:
    """Prompt share of all children and mean prompt delay (years) that best reproduce the official totals."""
    def miss(x):
        return [paid_by(m, x[0], x[1], max(ever_rate - x[0], 0), late_delay, births, processing) / n - 1 for m, n in targets.items()]
    best = least_squares(miss, x0=[0.8 * min(ever_rate, 0.45), 0.2], bounds=([0.05, 0.01], [ever_rate, 3.0]))
    return float(best.x[0]), float(best.x[1])


def prompt_by_fifth(ever: np.ndarray, prompt_rate: float) -> np.ndarray:
    """Share of recipients who are prompt, the same odds in each fifth, averaging to `prompt_rate` of all children."""
    ever = by_quintile(ever)
    return np.full(5, prompt_rate / ever.mean())
