"""Sampled eviction with a pool of remembered candidates (src/pool.hpp) against a second implementation, which remembers keys, not places."""
import math
import random

import reference_sim
from rq2 import engine, traces
from test_relatives import workload


class PooledRule(reference_sim.SampledRule):
    def __init__(self, C, R, K, M, rule, seed):
        super().__init__(C, R, K, rule, seed)
        self.M, self.pool = M, []

    def candidates(self):
        n = len(self.slots)
        if n <= self.K + self.M:
            return list(range(n))
        chosen = [self.slots.index(key) for key in self.pool]
        for _ in range(self.K):
            while (slot := self.random.draw(n)) in chosen:
                pass
            chosen.append(slot)
        return chosen

    def choose_slot(self, t):
        scored = [(reference_sim.evaluate(self.rule, self.features(t, self.slots[slot])), slot) for slot in self.candidates()]
        ranked = sorted(scored, key=lambda x: math.inf if math.isnan(x[0]) else -x[0])  # stable: ties keep their order
        self.pool = [self.slots[slot] for _, slot in ranked[1:self.M + 1]]
        return ranked[0][1]


def test_same_evictions_as_a_second_implementation(tmp_path, monkeypatch):
    def build(policy, args, budget, metadata, seed):
        K, M, text = args.split("|")
        rule = reference_sim.parse_rule(f"{K}|{text}")[1]
        R, F = (reference_sim.rule_bytes(rule), 64 + 4 * int(M)) if metadata else (0, 0)
        return PooledRule(budget - F, R, int(K), int(M), rule, seed), budget - F, R, 0
    monkeypatch.setattr(reference_sim, "build", build)
    moved = 0
    for number in range(150):
        rng = random.Random(number)
        requests, metadata, seed = workload(rng), rng.random() < 0.7, rng.randrange(1000)
        label = {k: i for i, k in enumerate(dict.fromkeys(k for k, _ in requests))}
        args = f"{rng.choice((1, 2, 4, 8))}|{rng.choice((0, 1, 3, 8))}|" + rng.choice(("age", "age size * hits 1.0 + /", "age size 30.0 + * hits 3.0 res age - * age / min 0.1 + /", "gap res hits - /"))
        budget = 64 + 32 + int(rng.choice((4, 10, 30)) * (sum(s for _, s in requests) / len(requests) + 36 * metadata))
        path = traces.write(tmp_path / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
        counters, log = engine.decision_log(str(path), engine.Policy("", "pooled", args), budget, metadata=metadata, seed=seed)
        reference = reference_sim.simulate(requests, "pooled", args, budget, metadata, seed)
        assert ([(t, i) for t, i in log], counters["misses"]) == ([(t, label[k]) for t, k in reference["evictions"]], reference["misses"]), (number, args)
        moved += len(log) - len({t for t, _ in log})  # several evictions for one request: entries change their place
    assert moved > 100
