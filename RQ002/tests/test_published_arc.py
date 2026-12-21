"""With objects of one size, the engine's ARC must be the published algorithm.

`paper_arc` is a transcription of Figure 4 of Megiddo and Modha, "ARC: A Self-Tuning,
Low Overhead Replacement Cache" (FAST 2003). It knows nothing about bytes.
"""

import random

import pytest

from rq2 import engine


def paper_arc(requests, c):
    t1, t2, b1, b2 = [], [], [], []  # index 0 is the least recently used page
    p = 0.0
    evicted = []

    def replace(t, x_in_b2):
        if t1 and (len(t1) > p or (x_in_b2 and len(t1) == p)):
            victim = t1.pop(0)
            b1.append(victim)
        else:
            victim = t2.pop(0)
            b2.append(victim)
        evicted.append((t, victim))

    for t, x in enumerate(requests, 1):
        if x in t1 or x in t2:  # case I
            (t1 if x in t1 else t2).remove(x)
            t2.append(x)
        elif x in b1:  # case II
            p = min(p + max(len(b2) / len(b1), 1), c)
            if len(t1) + len(t2) == c:
                replace(t, False)
            b1.remove(x)
            t2.append(x)
        elif x in b2:  # case III
            p = max(p - max(len(b1) / len(b2), 1), 0)
            if len(t1) + len(t2) == c:
                replace(t, True)
            b2.remove(x)
            t2.append(x)
        else:  # case IV
            if len(t1) + len(b1) == c:
                if len(t1) < c:
                    b1.pop(0)
                    replace(t, False)
                else:
                    evicted.append((t, t1.pop(0)))
            elif len(t1) + len(t2) + len(b1) + len(b2) >= c:
                if len(t1) + len(t2) + len(b1) + len(b2) == 2 * c:
                    b2.pop(0)
                if len(t1) + len(t2) == c:
                    replace(t, False)
            t1.append(x)
        assert len(t1) + len(b1) <= c and len(t1) + len(t2) + len(b1) + len(b2) <= 2 * c
    return evicted


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("args", ["", "libcachesim"])
def test_unit_size_arc_is_the_published_algorithm(trace, seed, args):
    rng = random.Random(seed)
    c = rng.choice([3, 8, 20, 50])
    keys = c * rng.choice([2, 4])
    # Popular keys, one-time scans and loops, so that all four lists are in use.
    requests = []
    while len(requests) < 6000:
        kind = rng.random()
        if kind < 0.5:
            requests += [int(keys * rng.random() ** 3) for _ in range(200)]
        elif kind < 0.75:
            start = keys + len(requests)
            requests += range(start, start + rng.randrange(1, 2 * c))
        else:
            requests += list(range(c + 2)) * 3
    path, names = trace([(k, 1) for k in requests])
    _, log = engine.decision_log(path, engine.Policy("ARC", "arc", args), c, metadata=False)
    want = paper_arc(requests, c)
    assert len(want) > 500
    assert [(t, names[k]) for t, k in log] == want
