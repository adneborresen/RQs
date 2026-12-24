"""Slow reference simulator for the policies `greedydual` and `lncr`.

This file was written by an AI agent from docs/SIMULATOR_SPEC.md and docs/RELATIVES.md alone,
without seeing any other file of the project, to check src/relatives.hpp eviction by eviction.
"""

from types import SimpleNamespace

HEADER = 64  # `F`. The specification did not state it at first; filled in by hand afterwards.


def simulate(requests, kind, args, budget, metadata, seed):
    """Replay the requests and return (evictions, misses).

    requests: list of (key, size); kind: "greedydual" or "lncr"; args: the argument string,
    fields separated by "|"; budget: bytes; metadata: if False, F, R and G are 0; seed: for the
    random numbers, which only `lncr` uses.
    evictions: list of (request number, key) in order; misses: count over all requests.
    """
    F = HEADER if metadata else 0
    if budget <= F:
        raise ValueError(f"a budget of {budget} bytes leaves nothing after the header of {F}")
    C = budget - F
    if kind == "greedydual":
        return greedydual(requests, args, C, metadata)
    if kind == "lncr":
        return lncr(requests, args, C, metadata, seed)
    raise ValueError(f"unknown policy: {kind}")


def greedydual(requests, args, C, metadata):
    *numbers, drop = args.split("|")
    alpha, beta, offset, first, half_life, ghosts_per_resident = map(float, numbers)
    if drop not in ("oldest", "least"):
        raise ValueError(f"unknown rule for dropping ghosts: {drop}")
    R = (44 if half_life > 0 else 40) if metadata else 0
    G = 8 if metadata else 0

    L = 0.0
    residents = {}  # key -> size, w, last, H
    ghosts = {}  # key -> w, last; a dict keeps the order of insertion, here of eviction
    evictions = []
    misses = 0

    def credit(w, size):
        return 1000000.0 * w**alpha / (size + offset) ** beta

    def faded(w, d):
        return w if half_life == 0 else w * 2.0 ** (-d / half_life)

    def used():
        return sum(x.size + R for x in residents.values()) + G * len(ghosts)

    def drop_ghost():
        if drop == "oldest":
            dropped = next(iter(ghosts))
        else:
            dropped = min(ghosts, key=lambda k: ghosts[k].w)  # the first one among equals
        del ghosts[dropped]

    def evict(t):
        nonlocal L
        # Every request of an object sets its H, so among equal H the smallest `last` was set first.
        victim = min(residents, key=lambda k: (residents[k].H, residents[k].last))
        x = residents.pop(victim)
        evictions.append((t, victim))
        L = x.H
        if ghosts_per_resident > 0:
            ghosts[victim] = SimpleNamespace(w=x.w, last=x.last)
        while len(ghosts) > ghosts_per_resident * len(residents):
            drop_ghost()

    for t, (key, size) in enumerate(requests, start=1):
        if key in residents:
            x = residents[key]
            x.w = faded(x.w, t - x.last) + 1
            x.last = t
            x.H = L + credit(x.w, size)
        else:
            misses += 1
            if size + R <= C:  # otherwise it can never fit: bypassed, no state changes
                if key in ghosts:
                    ghost = ghosts.pop(key)
                    w = faded(ghost.w, t - ghost.last) + 1
                else:
                    w = first
                while used() + size + R > C:
                    if residents:
                        evict(t)
                    else:
                        drop_ghost()
                residents[key] = SimpleNamespace(size=size, w=w, last=t, H=L + credit(w, size))
        assert used() <= C, f"over budget after request {t}"
    return evictions, misses


def lncr(requests, args, C, metadata, seed):
    K, b, offset, samples, ghosts_per_resident = args.split("|")
    K, samples = int(K), int(samples)
    b, offset, ghosts_per_resident = float(b), float(offset), float(ghosts_per_resident)
    if not 1 <= K <= 4:
        raise ValueError(f"K must be between 1 and 4, not {K}")
    R = 20 + 4 * K if metadata else 0
    G = 4 + 4 * K if metadata else 0

    numbers = random_numbers(seed)
    slots = []  # the key of the resident in each slot
    residents = {}  # key -> size, times (its latest K requests, the oldest first)
    ghosts = {}  # key -> times; a dict keeps the order of insertion, here of eviction
    evictions = []
    misses = 0

    def draw(n):
        return ((next(numbers) >> 32) * n) >> 32

    def used():
        return sum(x.size + R for x in residents.values()) + G * len(ghosts)

    def candidates():
        n = len(slots)
        if n <= samples:
            return list(range(n))
        drawn = []
        while len(drawn) < samples:
            i = draw(n)
            if i not in drawn:
                drawn.append(i)
        return drawn

    def rank(i, t):
        """Number of kept times and profit of the resident in slot i; the lowest rank leaves."""
        x = residents[slots[i]]
        k = len(x.times)
        return k, k / ((t - x.times[0]) * (x.size + offset) ** (1 + b))

    def drop_ghost():
        del ghosts[next(iter(ghosts))]  # the one evicted first

    def evict(t):
        """Evict one resident and return its slot, which the caller refills."""
        i = min(candidates(), key=lambda i: rank(i, t))  # the earlier candidate among equals
        victim = slots[i]
        x = residents.pop(victim)
        evictions.append((t, victim))
        if ghosts_per_resident > 0:
            ghosts[victim] = x.times
        while len(ghosts) > ghosts_per_resident * len(residents):
            drop_ghost()
        return i

    for t, (key, size) in enumerate(requests, start=1):
        if key in residents:
            x = residents[key]
            x.times = (x.times + [t])[-K:]
        else:
            misses += 1
            if size + R <= C:  # otherwise it can never fit: bypassed, no state changes
                if key in ghosts:
                    times = (ghosts.pop(key) + [t])[-K:]
                else:
                    times = [t]
                slot = len(slots)  # appended, unless it takes the slot of a victim
                while used() + size + R > C:
                    if residents:
                        slot = evict(t)
                        if used() + size + R > C:  # still does not fit: the last slot moves
                            moved = slots.pop()
                            if slot < len(slots):
                                slots[slot] = moved
                            slot = len(slots)
                    else:
                        drop_ghost()
                if slot == len(slots):
                    slots.append(key)
                else:
                    slots[slot] = key
                residents[key] = SimpleNamespace(size=size, times=times)
        assert used() <= C, f"over budget after request {t}"
    return evictions, misses


def random_numbers(seed):
    """Yield the results of next() in SIMULATOR_SPEC.md, section 4."""
    s = seed
    while True:
        s = (s + 0x9E3779B97F4A7C15) % 2**64
        z = s
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 % 2**64
        z = (z ^ (z >> 27)) * 0x94D049BB133111EB % 2**64
        yield z ^ (z >> 31)
