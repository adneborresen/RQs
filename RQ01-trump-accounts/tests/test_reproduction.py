"""The comparison of new with committed tables must notice every kind of difference."""
import numpy as np
import pandas as pd
import pytest

from run_all import compare

OLD = {"t": pd.DataFrame({"name": ["a", "b"], "x": [708.0, 5.0], "n": [3, 4]})}


def change(**columns):
    return {"t": OLD["t"].assign(**columns)}


def test_equal_tables_are_reproduced():
    assert compare(OLD, {"t": OLD["t"].copy()})[0]
    assert compare(OLD, change(x=[708.0001, 5.0]))[0]  # rounding


@pytest.mark.parametrize("new", [change(x=[709.0, 5.0]), change(x=[708.0, np.nan]), change(name=["a", "c"]), change(n=[3, 5]), change(extra=[1, 2]),
                                 {"t": OLD["t"].iloc[:1]}, {}, OLD | {"u": OLD["t"]}])
def test_any_difference_is_reported(new):
    same, lines = compare(OLD, new)
    assert not same and len(lines) >= 1
