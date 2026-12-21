import numpy as np
import pytest

from ta_sim.engine import CALENDAR, Assets, Children, factor_tables


def flat_paths(real=0.04, infl=0.0, n=1, bond=None, bill=None):
    m = lambda r: np.full((n, CALENDAR), (1 + r) ** (1 / 12) - 1)
    return {"r_equity": m(real), "r_bond": m(real if bond is None else bond), "r_bill": m(real if bill is None else bill),
            "price": np.broadcast_to((1 + infl) ** ((np.arange(CALENDAR) - 18) / 12), (n, CALENDAR)).copy()}


@pytest.fixture
def same_returns():
    """No fees, no inflation, 4% real in every account."""
    return factor_tables(flat_paths(), Assets(0, 0, 1, 1))


def children(per_fifth=48, birth=None, plan=(0, 0, 500, 2000, 6000), dep=0.0):
    q = np.repeat(np.arange(5), per_fifth)
    b = np.tile(np.arange(per_fifth) % 48, 5) if birth is None else np.full(5 * per_fifth, birth)
    return Children(q, b, np.asarray(plan, float)[q], np.full(len(q), float(dep)), np.tile((np.arange(per_fifth) + 0.5) / per_fifth, 5))
