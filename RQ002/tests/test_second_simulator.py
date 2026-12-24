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
    assert len(policies) == 5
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


def test_reads_are_counted_apart(tmp_path, program):
    rng = random.Random(5)
    requests = [(rng.randrange(60) if rng.random() < 0.7 else 60 + i % 90, 100) for i in range(4000)]
    label = {k: i for i, k in enumerate(dict.fromkeys(k for k, _ in requests))}
    path = traces.write(tmp_path / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
    letters = "".join(rng.choices("rw?", (5, 4, 1), k=len(requests)))
    warmup, budget = 400, 64 + 30 * (100 + 28)  # LRU holds 30 objects
    (tmp_path / "operations").write_text(letters)
    (tmp_path / "others").write_text(letters.translate(str.maketrans("rw?", "wrr")))
    plain = second.replay(program, path, [budget], warmup)
    reads, others = (second.replay(program, path, [budget], warmup, operations=tmp_path / f) for f in ("operations", "others"))
    for name in plain:
        assert (plain[name][0] == reads[name][0, :4]).all() and (reads[name][0, 4:] + others[name][0, 4:] == plain[name][0]).all()
        assert 0 < reads[name][0, 4] < reads[name][0, 6] == letters[warmup:].count("r")
    cached, missed = [], [0, 0]  # the least recently used object first
    for i, ((k, _), op) in enumerate(zip(requests, letters)):
        miss = k not in cached
        cached = [x for x in cached if x != k][-29 if miss else -30:] + [k]
        if i >= warmup:
            missed[0] += miss
            missed[1] += miss and op == "r"
    assert missed == [reads["LRU"][0, 0], reads["LRU"][0, 4]]
