"""The other readings of the Meta CDN logs (scripts/partial_requests.py), on ten requests that can be checked by hand."""
import importlib.util
import sys

import numpy as np
import pytest

from rq2 import engine

spec = importlib.util.spec_from_file_location("partial_requests", engine.ROOT / "scripts" / "partial_requests.py")
partial = importlib.util.module_from_spec(spec)
sys.modules["partial_requests"] = partial
spec.loader.exec_module(partial)

#            file, size, start, end; -1 is "not given"
REQUESTS = [(0, 25, 0, 9),     # the first ten bytes
            (0, 25, 10, 99),   # the rest; the range is longer than the file
            (0, 25, -1, -1),   # the whole file
            (0, 25, 0, 99),    # the whole file, asked for with a range
            (1, 8, 8, 15),     # starts behind the end
            (1, 8, 0, 3),      # half of a small file
            (2, -1, 0, 3),     # size unknown ...
            (2, 5, -1, -1),    # ... until here
            (3, -1, -1, -1),   # size never known
            (0, 25, 3, -1)]    # from byte 3 to the end


def test_ten_requests():
    found, facts = partial.read_as(*np.array(REQUESTS).T, piece=10)
    names = lambda keys: [list(dict.fromkeys(keys.tolist())).index(k) for k in keys.tolist()]  # noqa: E731
    keys, sizes = found["parts"]
    assert names(keys) == [0, 1, 2, 2, 3, 4] and sizes.tolist() == [10, 15, 25, 25, 4, 22]
    keys, sizes = found["pieces"]
    assert names(keys) == [0, 1, 2, 0, 1, 2, 0, 1, 2, 3, 0, 1, 2] and sizes.tolist() == [10, 10, 5] * 3 + [8, 10, 10, 5]
    keys, sizes = found["later"]
    assert keys.tolist() == [0, 0, 0, 0, 1, 1, 2, 2, 0] and sizes.tolist() == [25, 25, 25, 25, 8, 8, 5, 5, 25]
    assert facts == {"requests": 10, "for less than the whole file": 4 / 7, "start behind the end": pytest.approx(1 / 7), "bytes counted": 133, "bytes counted for parts": 83, "bytes asked for by parts": 51,
                     "repeated requests that touch a new piece": 1 / 4, "files without a size at first": 2, "of these with a size later": 1 / 2, "requests left out that carry a size": pytest.approx(1 / 3)}
