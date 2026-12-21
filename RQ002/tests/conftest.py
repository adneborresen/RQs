import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from rq2 import engine, traces  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _build():
    engine.build()


@pytest.fixture
def trace(tmp_path):
    """Write a small trace: trace("ABAC", {"A": 3}) or trace([(key, size), ...])."""
    counter = iter(range(10**6))

    def make(seq, sizes=None):
        reqs = [(k, (sizes or {}).get(k, 1)) for k in seq] if not isinstance(seq[0], tuple) else seq
        label = {}
        for k, _ in reqs:
            label.setdefault(k, len(label))
        path = traces.write(tmp_path / f"t{next(counter)}.rqt", [label[k] for k, _ in reqs], [s for _, s in reqs])
        return str(path), {v: k for k, v in label.items()}

    return make
