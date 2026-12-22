"""Slow reference simulator for the policy `policysmith`.

This file was written by an AI agent from docs/RELATIVES.md alone (and sections 1-3 of
docs/SIMULATOR_SPEC.md, to which it refers), without knowledge of the C++ code, to check that code.
"""

from types import SimpleNamespace


def simulate(requests, args, budget, metadata):
    """Replay the requests and return (evictions, misses).

    requests: list of (key, size); args: "first|born|keep|history", for example "1|0|1|0.5";
    budget: bytes; metadata: if False, F, R and G are 0.
    evictions: list of (request number, key) in order; misses: too large objects count as well.
    """
    *switches, length = args.split("|")
    first, born, keep = ({"0": False, "1": True}[switch] for switch in switches)
    length = float(length)  # of the history, in entries per resident
    F = 64 if metadata else 0
    R = (48 if born and not first else 44) if metadata else 0
    G = 8 if metadata else 0
    if budget <= F:
        raise ValueError(f"a budget of {budget} bytes leaves nothing after the header of {F}")
    C = budget - F

    residents = {}  # key -> size, count, last, inserted, score
    history = {}  # key -> count, age; a dict keeps the order of insertion, here of eviction
    evictions = []
    misses = 0

    def percentile(values, tenths):
        """P(x, q) with q = tenths / 10, in whole numbers."""
        return sorted(values)[int(tenths * 10) * len(values) // 100] if values else 0

    def score_of(x, entry, t):
        """The score of x at time t; entry: what the history holds for its key, or None."""
        ages = [t - y.last for y in residents.values()]
        sizes = [y.size for y in residents.values()]
        counts = [y.count for y in residents.values()]
        A = t - x.last
        score = 20 * x.count
        score -= A // 300
        score -= x.size // 500
        if entry is not None:
            score += 15 * entry.count + entry.age // 150
        else:
            score -= 40
        if x.last < percentile(ages, 7.5):  # a point in time and a duration, as in the paper
            score -= 30
        score += -25 if x.size > percentile(sizes, 7.5) else 10
        score += 50 if x.count > percentile(counts, 7) else -5
        if A < 1000:
            score += 25
        if x.count < 3:
            score -= 15
        return score

    def used():
        return sum(x.size + R for x in residents.values()) + G * len(history)

    def drop_oldest():
        del history[next(iter(history))]  # the entry that was added first, whatever its age says

    def evict(t):
        # Each request of an object computes its score, so the smallest `last` is the first.
        victim = min(residents, key=lambda k: (residents[k].score, residents[k].last))
        x = residents.pop(victim)
        evictions.append((t, victim))
        history.pop(victim, None)  # an older entry must not keep its place in the order
        history[victim] = SimpleNamespace(count=x.count, age=t - (x.inserted if born else x.last))
        while len(history) > length * len(residents):
            drop_oldest()

    for t, (key, size) in enumerate(requests, start=1):
        if key in residents:
            x = residents[key]
            x.count += 1
            if first:
                x.last = t
            x.score = score_of(x, history.get(key), t)
            x.last = t
        else:
            misses += 1
            if size + R <= C:  # otherwise it can never fit: bypassed, no state changes
                entry = history.get(key)  # serves the score below even if it is dropped meanwhile
                if not keep:
                    history.pop(key, None)
                while used() + size + R > C:
                    if residents:
                        evict(t)
                    else:
                        drop_oldest()
                x = SimpleNamespace(size=size, count=1, last=t, inserted=t)
                x.score = score_of(x, entry, t)
                residents[key] = x  # only now: its score must not see it among the residents
        assert used() <= C, f"over budget after request {t}"
    return evictions, misses
