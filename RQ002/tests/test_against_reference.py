"""Differential test: the native engine against a second simulator written from the text.

tests/reference_sim.py was written by an AI agent that saw docs/SIMULATOR_SPEC.md and
docs/MEMORY.md but none of the engine's code. Both must evict the same objects at the
same requests.

For a longer run:  python tests/test_against_reference.py 4000 8
"""

import concurrent.futures as cf
import random
import sys
import tempfile
from pathlib import Path

import pytest

if __name__ == "__main__":
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

import reference_sim
from rq2 import dsl, engine, traces

FIXED = [("random", ""), ("fifo", ""), ("lru", ""), ("lfu", ""), ("clock", ""), ("sieve", ""), ("gdsf", ""),
         ("gdsf", "footprint"), ("s3fifo", ""), ("arc", ""), ("arc", "unscaled"), ("arc", "libcachesim")]
RULES = ["age", "res", "0 - hits", "size", "gap", "0", "res * size / (hits + 1)", "age * (size + 28) / (hits + 1)",
         "if(hits > 1, max(age, gap), 2 * age) * size", "min(age, 100) - (size < 200) * gap",
         "0 / 0 - hits / (1000000000 * 1000000000 * size * res - age)"]


def workload(rng):
    keys = rng.randrange(20, 400)
    sizes = rng.choice([(1,), (40, 100, 250, 600), (128, 8192), tuple(range(1, 500, 7))])
    size, out, fresh, skew = {}, [], keys, rng.uniform(0.5, 4)
    while len(out) < 1500:
        kind = rng.random()
        if kind < 0.6:
            out += [int(keys * rng.random() ** skew) for _ in range(rng.randrange(20, 300))]
        elif kind < 0.8:  # objects never seen before, some of them twice
            n = rng.randrange(1, 60)
            out += [fresh + i for i in range(n)] * rng.choice((1, 1, 2))
            fresh += n
        else:
            out += list(range(rng.randrange(2, keys))) * rng.choice((1, 2))
    for k in out:
        size.setdefault(k, rng.choice(sizes))
    return [(k, size[k]) for k in out]


def case(number: int) -> str | None:
    """Returns a description of the first difference, or None."""
    rng = random.Random(number)
    requests = workload(rng)
    metadata = rng.random() < 0.7
    mean = sum(s for _, s in requests) / len(requests)
    budget = 64 + int((mean + 30 * metadata) * rng.choice((2, 6, 9, 20, 60))) + rng.randrange(50)
    seed, warmup = rng.randrange(1, 10**6), rng.randrange(0, 500)
    pick = number % (len(FIXED) + 6)
    if pick < len(FIXED):
        kind, args = FIXED[pick]
    else:
        text = rng.choice(RULES) if rng.random() < 0.4 else dsl.show(dsl.random_rule(rng))
        kind, args = "rule", f"{rng.choice((8, 8, 8, 1, 3, 40))}|{dsl.rpn(dsl.parse(text))}"
    want = reference_sim.simulate(requests, kind, args, budget, metadata, seed, warmup)
    label = {}
    for k, _ in requests:
        label.setdefault(k, len(label))
    with tempfile.TemporaryDirectory() as tmp:
        path = traces.write(Path(tmp) / "t.rqt", [label[k] for k, _ in requests], [s for _, s in requests])
        policy = engine.Policy(kind, kind, args)
        _, log = engine.decision_log(str(path), policy, budget, metadata=metadata, seed=seed)
        r = engine.run([engine.Job(str(path), policy, budget, warmup, metadata=metadata, seed=seed)], 1)[0]
    log_want = [(t, label[k]) for t, k in want["evictions"]]
    if log != log_want:
        at = next((i for i, (a, b) in enumerate(zip(log, log_want)) if a != b), min(len(log), len(log_want)))
        return f"case {number} {kind} {args}: eviction {at}: engine {log[at:at + 2]}, reference {log_want[at:at + 2]}"
    got = {f: getattr(r, f) for f in ("requests", "misses", "bytes", "missed_bytes", "oversized", "peak_used")}
    if any(got[f] != want[f] for f in got):
        return f"case {number} {kind} {args}: engine {got}, reference {want}"
    return None


@pytest.mark.parametrize("first", range(0, 360, 45))
def test_same_evictions_as_the_reference(first):
    with cf.ThreadPoolExecutor(engine.THREADS) as pool:
        differences = [d for d in pool.map(case, range(first, first + 45)) if d]
    assert not differences, "\n".join(differences[:5])


if __name__ == "__main__":
    total, workers = int(sys.argv[1]), int(sys.argv[2])
    engine.build()
    with cf.ProcessPoolExecutor(workers) as pool:
        differences = [d for d in pool.map(case, range(10_000, 10_000 + total), chunksize=20) if d]
    print(f"{total - len(differences)} of {total} random cases agree")
    print("\n".join(differences[:20]))
    sys.exit(bool(differences))
