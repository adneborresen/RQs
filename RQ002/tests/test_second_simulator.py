"""The second simulator for real logs (tests/second_simulator.cpp) against the engine, on random traffic."""
import importlib.util
import random

import pytest

from rq2 import engine, final, followup, traces
from test_relatives import workload

spec = importlib.util.spec_from_file_location("second_simulator", engine.ROOT / "scripts" / "second_simulator.py")
second = importlib.util.module_from_spec(spec)
spec.loader.exec_module(second)


@pytest.fixture(scope="module")
def program():
    return second.build()


def test_same_counts_as_the_engine(tmp_path, program):
    policies = {n: p for n, p in (final.policies("extension") | followup.published()).items() if n in second.NAMES.values()}
    assert len(policies) == 4
    evicted = 0
    for number in range(90):
        rng = random.Random(number)
        requests = workload(rng)
        if number >= 60:  # sizes near 4 GB, as in the Meta CDN logs: sums do not fit into 32 bits
            huge = {k: 2**32 - 1 - rng.choice((0, rng.randrange(100))) for k in dict.fromkeys(k for k, _ in requests) if rng.random() < 0.2}
            requests = [(k, huge.get(k, s)) for k, s in requests]
        label = {k: i for i, k in enumerate(dict.fromkeys(k for k, _ in requests))}
        path = traces.write(tmp_path / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
        budgets = [64 + 60 + int(rng.choice((4, 10, 30)) * (sum(s for _, s in requests) / len(requests) + 40)) for _ in range(2)]
        found = second.replay(program, path, budgets, warmup=0)
        for name, policy in policies.items():
            for budget, row in zip(budgets, found[name]):
                counters, log = engine.decision_log(str(path), policy, budget)
                assert counters["misses"] == row[0], (number, name, budget)
                evicted += len(log)
    assert evicted > 10_000
