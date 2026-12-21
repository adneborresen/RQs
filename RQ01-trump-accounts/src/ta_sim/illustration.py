"""The hand-checkable example. Kept apart from the policy simulation on purpose.

Identical timing, one constant real return, no fees, no other behaviour. Every number can be
reproduced with a calculator: 1.04**18 = 2.02582.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Group:
    receipt: float  # share of children who receive the grant
    grant: float = 1000.0
    reduction: float = 0.0  # cut in existing saving per recipient, in deposit-date dollars
    start: float = 0.0  # mean child assets at age 18 without the program


def growth(real_return: float = 0.04, years: float = 18) -> float:
    return (1 + real_return) ** years


def mean_gain(g: Group, real_return: float = 0.04, years: float = 18) -> float:
    """Average gain at 18 per child, counting children who receive nothing."""
    return g.receipt * (g.grant - g.reduction) * growth(real_return, years)


def gap_change(top: Group, bottom: Group, **kw) -> float:
    """Change in the top-minus-bottom gap. Positive means the program widens it."""
    return mean_gain(top, **kw) - mean_gain(bottom, **kw)


def ratio(top: Group, bottom: Group, **kw) -> tuple[float, float]:
    """Top/bottom ratio of mean assets without and with the program."""
    return top.start / bottom.start, (top.start + mean_gain(top, **kw)) / (bottom.start + mean_gain(bottom, **kw))


def break_even_reduction(p_top: float, p_bottom: float, grant: float = 1000.0, bottom_reduction: float = 0.0) -> float:
    """Cut in other saving per top-group recipient that leaves the dollar gap unchanged."""
    return grant - (p_bottom / p_top) * (grant - bottom_reduction)
