"""The extension engine: known policies come out exactly, and a plain Python version agrees."""
import math
import random

import pytest

from rq2 import dsl, engine, suite as suites, traces

FEATURES = ("now", "clock", "prev", "hits", "size", "gap", "res", "hit", "past", "away")


def program(priority, renew="-1", start="0", ghosts=0.0):
    return engine.Policy("test", "program", f"{ghosts}|{priority}|{renew}|{start}")


TWINS = {  # reverse Polish notation; metadata charges are equal only for GDSF
    "LRU": ("now", "-1", False), "FIFO": ("hit prev now if", "-1", False), "CLOCK": ("hit prev now if", "0", False),
    "LFU": ("hits", "-1", False), "GDSF": ("clock hits 1 + 1000000 * size / +", "-1", True),
}


@pytest.mark.parametrize("name", TWINS)
def test_known_policies_are_reproduced(name):
    priority, renew, metadata = TWINS[name]
    cells = suites.pilot("validation").cells
    jobs = [engine.Job(str(engine.ROOT / c.path), p, c.budget, 0, 0, metadata)
            for p in (program(priority, renew), engine.BASELINES[name]) for c in cells]
    r = engine.run(jobs)
    for a, b in zip(r[:len(cells)], r[len(cells):]):
        assert (a.misses, a.decisions) == (b.misses, b.decisions)


def rpn_value(rpn, f):
    st = []
    for tok in rpn.split():
        if tok == "if":
            c, a, b = st[-3:]
            st[-3:] = [a if c > 0 else b]
        elif tok in dsl.BINARY:
            a, b = st[-2:]
            st[-2:] = [dsl.evaluate((tok, (a,), (b,)), {})]
        else:
            st.append(f[tok] if tok in f else float(tok))
    return st[0]


def reference(keys, sizes, budget, priority, renew, start, ghosts):
    """docs/EXTENSION.md, written for clarity: every victim is found by a full scan."""
    used_names = set(f"{priority} {renew} {start}".split())
    remembers = ghosts > 0 and used_names & {"past", "away"}
    per_object = 36 + 4 * (("hits" in used_names) or (bool(remembers) and "past" in used_names)) + 4 * ("gap" in used_names) + 4 * ("res" in used_names)
    cap, res, ghost, clock, seq, log = budget - 64, {}, {}, 0.0, 0, []

    def raw(rpn, o, t, hit, past=0, away=0):
        return rpn_value(rpn, dict(now=float(t), clock=clock, prev=o["p"], hits=float(o["hits"]), size=float(o["size"]),
                                   gap=float(t - o["last"]), res=float(t - o["ins"]), hit=float(hit), past=float(past), away=float(away)))

    def value(*a):
        x = raw(*a)
        return -math.inf if math.isnan(x) else x
    for t, (k, s) in enumerate(zip(keys, sizes), 1):
        if k in res:
            o = res[k]
            o["hits"] += 1
            p = value(priority, o, t, True)
            if p != o["p"]:
                seq += 1
                o["p"], o["seq"] = p, seq
            o["last"] = t
            continue
        if s + per_object > cap:
            continue
        when, past = ghost.pop(k, (None, 0))
        while sum(o["size"] + per_object for o in res.values()) + 8 * len(ghost) + s + per_object > cap:
            if not res:
                del ghost[next(iter(ghost))]
                continue
            v = min(res, key=lambda q: (res[q]["p"], res[q]["seq"]))
            o = res[v]
            if o["hits"] >= 1:
                c = raw(renew, o, t, False)
                if c >= 0:
                    o["hits"] = int(min(c, o["hits"] - 1))
                    seq += 1
                    o["p"], o["seq"] = value(priority, o, t, False), seq
                    continue
            if math.isfinite(o["p"]):
                clock = o["p"]
            del res[v]
            log.append((t, v))
            if remembers:
                ghost[v] = (t, min(o["hits"], 255))
                while len(ghost) > ghosts * len(res):
                    del ghost[next(iter(ghost))]
        away = 0 if when is None else t - when
        o = {"size": s, "hits": 0, "ins": t, "last": t - away if away else 0, "p": clock}
        c = raw(start, o, t, False, past, away)
        o["hits"] = int(min(c, 255)) if c > 0 else 0
        seq += 1
        o["p"], o["seq"] = value(priority, o, t, False, past, away), seq
        o["last"] = t
        res[k] = o
    return log


def random_expression(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice(FEATURES) if rng.random() < 0.8 else str(rng.choice((0, 1, 2, 0.5, 100, 1000000)))
    op = rng.choice(dsl.FUNCTIONS)
    return " ".join([random_expression(rng, depth - 1) for _ in range(3 if op == "if" else 2)] + [op])


def test_random_programs_match_the_reference(tmp_path):
    rng = random.Random(11)
    different = set()
    for case in range(150):
        n = rng.randint(5, 60)
        size = [rng.randint(1, 400) for _ in range(n)]
        keys = rng.choices(range(n), weights=[1 / (i + 1) ** rng.uniform(0, 1.2) for i in range(n)], k=300)
        f = traces.write(tmp_path / f"{case}.rqt", keys, [size[k] for k in keys])
        ids = {k: i for i, k in enumerate(dict.fromkeys(keys))}
        p, r, s = random_expression(rng, 3), random_expression(rng, 2), random_expression(rng, 2)
        ghosts, budget = rng.choice((0.0, 0.5, 2.0)), rng.randint(300, 4000)
        _, got = engine.decision_log(str(f), program(p, r, s, ghosts), budget)
        want = [(t, ids[k]) for t, k in reference(keys, [size[k] for k in keys], budget, p, r, s, ghosts)]
        assert got == want, (case, p, r, s, ghosts, budget)
        different.add(tuple(got))
    assert len(different) > 100
