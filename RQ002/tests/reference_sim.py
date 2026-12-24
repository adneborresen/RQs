"""Reference cache simulator, for differential testing of the native engine.

Written from two documents and nothing else:

    docs/SIMULATOR_SPEC.md   the semantics; "section N" below always means this file
    docs/MEMORY.md           the constants F, R and G of every policy

Its only purpose is to disagree with the native engine wherever one of the two departs
from that text, so it must never be repaired by copying from the engine. Clarity comes
before speed: "the smallest" and "the highest" are found by a linear scan, the size of a
list is added up whenever it is needed, and after every request the state of the policy is
compared with an independent tally. The entry point is `simulate`, at the end.
"""

import math
import operator
from collections import OrderedDict, deque


# ------------------------------------------------------------------------------------------
# docs/MEMORY.md: the constants F, R and G
# ------------------------------------------------------------------------------------------

HEADER_BYTES = 64  # F, the same for every policy

RESIDENT_BYTES = {  # R; for sampled rules see rule_bytes
    "random": 20,
    "fifo": 20,
    "clock": 20,
    "s3fifo": 20,
    "sieve": 28,
    "lru": 28,
    "arc": 28,
    "lfu": 32,
    "gdsf": 40,
}

GHOST_BYTES = {"s3fifo": 8, "arc": 8}  # G; the other policies remember no evicted keys

STORED_FIELDS = {  # the 4-byte fields a sampled rule has to keep in order to read a feature
    "age": {"last"},
    "res": {"ins"},
    "hits": {"hits"},
    "gap": {"gap", "last"},  # `last` is shared with age
    "size": set(),  # every policy already keeps the size
}


def rule_bytes(rule):
    """MEMORY.md, last table: R of a sampled rule, 20 plus 4 for each field it reads."""
    fields = set()
    for node in rule:
        fields |= STORED_FIELDS.get(node, set())
    return 20 + 4 * len(fields)


# ------------------------------------------------------------------------------------------
# Section 4: random numbers
# ------------------------------------------------------------------------------------------


class RandomNumbers:
    """Section 4: one 64-bit state per simulation, consumed only by `draw`."""

    def __init__(self, seed):
        self.s = seed % 2**64

    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) % 2**64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) % 2**64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) % 2**64
        return z ^ (z >> 31)

    def draw(self, n):
        """An integer in [0, n)."""
        return ((self.next() >> 32) * n) >> 32


# ------------------------------------------------------------------------------------------
# Section 6: the rule language
# ------------------------------------------------------------------------------------------

BINARY = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": lambda a, b: a if b == 0 else a / b,  # safe division
    "<": lambda a, b: 1.0 if a < b else 0.0,
    ">": lambda a, b: 1.0 if a > b else 0.0,
    "min": lambda a, b: b if b < a else a,  # a if one of the two is NaN
    "max": lambda a, b: b if a < b else a,  # likewise
}


def parse_rule(args):
    """Section 6: split "K|<rpn>" into the sample size K and the list of nodes of the rule.

    Constants become floats, feature names and operators stay strings. The limits of the
    language (constants up to 1e9 in magnitude, at most 31 nodes) are enforced.
    """
    sample_size, bar, rpn = args.partition("|")
    if not bar:
        raise ValueError(f"a rule looks like 'K|<rpn>', not {args!r}")
    K = int(sample_size)
    if K < 1:
        raise ValueError(f"the sample size must be positive, not {K}")

    rule = []
    depth = 0  # number of values on the stack after the nodes read so far
    for token in rpn.split():
        if token in BINARY or token == "if":
            operands = 3 if token == "if" else 2
            if depth < operands:
                raise ValueError(f"operator {token!r} lacks operands in {rpn!r}")
            depth -= operands - 1
            rule.append(token)
        else:
            if token not in STORED_FIELDS:
                token = float(token)  # raises ValueError if it is not a number either
                if not abs(token) <= 1e9:
                    raise ValueError(f"constant {token!r} exceeds 1e9 in magnitude")
            depth += 1
            rule.append(token)
    if depth != 1:
        raise ValueError(f"{rpn!r} leaves {depth} values instead of 1")
    if len(rule) > 31:
        raise ValueError(f"a rule has at most 31 nodes, not {len(rule)}")
    return K, rule


def evaluate(rule, features):
    """Section 6: the value of a rule for one object, in double precision."""
    stack = []
    for node in rule:
        if node == "if":
            b, a, c = stack.pop(), stack.pop(), stack.pop()
            stack.append(a if c > 0 else b)
        elif node in BINARY:
            b, a = stack.pop(), stack.pop()
            stack.append(BINARY[node](a, b))
        elif node in features:
            stack.append(features[node])
        else:
            stack.append(node)  # a constant
    return stack.pop()


# ------------------------------------------------------------------------------------------
# Section 3: what the request loop needs from a policy
# ------------------------------------------------------------------------------------------


class Policy:
    """Section 3: the calls made by the request loop in `simulate`.

    A hit is one call of `hit`. A miss that can fit is, in this order: one call of `miss`;
    `evict` as long as the object does not fit and a resident is left; `drop_ghost` as long
    as it does not fit although no resident is left; one call of `admit`. A bypassed object
    causes no call at all, so it cannot change any state.
    """

    def __init__(self, C, R):
        self.C = C  # usable capacity, section 2
        self.R = R  # bytes charged for each resident on top of its payload, section 2

    def hit(self, t, key):
        raise NotImplementedError

    def miss(self, key, footprint):
        """Look the key up among the ghosts. Only S3-FIFO and ARC have any."""

    def evict(self, t, footprint):
        """Remove one resident to make room for an object with this footprint; return its key."""
        raise NotImplementedError

    def drop_ghost(self):
        raise AssertionError("an object with f(x) <= C must fit once nothing else is left")

    def admit(self, t, key, size):
        raise NotImplementedError

    def residents(self):
        """The resident keys according to the data structures of the policy itself."""
        raise NotImplementedError

    def ghosts(self):
        return []


# ------------------------------------------------------------------------------------------
# Section 7: baselines without sampling and without ghosts
# ------------------------------------------------------------------------------------------


class Fifo(Policy):
    """Section 7, FIFO: evict the resident inserted earliest."""

    def __init__(self, C, R):
        super().__init__(C, R)
        self.ins = {}

    def hit(self, t, key):
        pass

    def evict(self, t, footprint):
        victim = min(self.ins, key=lambda key: self.ins[key])
        del self.ins[victim]
        return victim

    def admit(self, t, key, size):
        self.ins[key] = t

    def residents(self):
        return list(self.ins)


class Lru(Policy):
    """Section 7, LRU: evict the resident with the smallest `last`."""

    def __init__(self, C, R):
        super().__init__(C, R)
        self.last = {}

    def hit(self, t, key):
        self.last[key] = t

    def evict(self, t, footprint):
        victim = min(self.last, key=lambda key: self.last[key])
        del self.last[victim]
        return victim

    def admit(self, t, key, size):
        self.last[key] = t

    def residents(self):
        return list(self.last)


class Lfu(Policy):
    """Section 7, LFU: evict the smallest `hits`; among equals, the smallest `last`."""

    def __init__(self, C, R):
        super().__init__(C, R)
        self.hits = {}
        self.last = {}

    def hit(self, t, key):
        self.hits[key] += 1
        self.last[key] = t

    def evict(self, t, footprint):
        victim = min(self.hits, key=lambda key: (self.hits[key], self.last[key]))
        del self.hits[victim], self.last[victim]
        return victim

    def admit(self, t, key, size):
        self.hits[key] = 0  # counts restart when an object is admitted again
        self.last[key] = t

    def residents(self):
        return list(self.hits)


class Clock(Policy):
    """Section 7, CLOCK: a FIFO queue with one reference bit per object."""

    def __init__(self, C, R):
        super().__init__(C, R)
        self.queue = deque()  # head on the left, tail on the right
        self.bit = {}

    def hit(self, t, key):
        self.bit[key] = 1

    def evict(self, t, footprint):
        while True:
            key = self.queue.pop()  # look at the tail
            if self.bit[key] == 0:
                del self.bit[key]
                return key
            self.bit[key] = 0
            self.queue.appendleft(key)  # second chance at the head

    def admit(self, t, key, size):
        self.queue.appendleft(key)
        self.bit[key] = 0

    def residents(self):
        return list(self.queue)


class Sieve(Policy):
    """Section 7, SIEVE: a queue with one visited bit per object and a hand."""

    UNSET = object()  # not None, which could be a key

    def __init__(self, C, R):
        super().__init__(C, R)
        self.queue = []  # tail first, head last: a step towards the head is +1
        self.bit = {}
        self.hand = self.UNSET  # the key of a resident, or UNSET

    def hit(self, t, key):
        self.bit[key] = 1  # the object does not move

    def evict(self, t, footprint):
        at = 0 if self.hand is self.UNSET else self.queue.index(self.hand)
        while self.bit[self.queue[at]] == 1:
            self.bit[self.queue[at]] = 0
            at += 1
            if at == len(self.queue):
                at = 0  # wrap from the head to the tail
        victim = self.queue[at]
        was_head = at == len(self.queue) - 1
        self.hand = self.UNSET if was_head else self.queue[at + 1]
        del self.queue[at], self.bit[victim]
        return victim

    def admit(self, t, key, size):
        self.queue.append(key)
        self.bit[key] = 0

    def residents(self):
        return list(self.queue)


class Gdsf(Policy):
    """Section 7, GDSF: evict the smallest priority H; among equals, the smallest `last`.

    H = L + (1 + hits) * 1000000.0 / size, evaluated from left to right with L added last.
    GDSF-footprint replaces `size` by f(x) = size + R. The hit being processed is already
    part of `hits` when H is computed, as in section 6, where `hits` counts every hit since
    insertion.
    """

    def __init__(self, C, R, by_footprint):
        super().__init__(C, R)
        self.extra = R if by_footprint else 0
        self.L = 0.0
        self.size = {}
        self.hits = {}
        self.last = {}
        self.H = {}

    def set_priority(self, key):
        weight = self.size[key] + self.extra
        self.H[key] = self.L + (1 + self.hits[key]) * 1000000.0 / weight

    def hit(self, t, key):
        self.hits[key] += 1
        self.last[key] = t
        self.set_priority(key)

    def evict(self, t, footprint):
        victim = min(self.H, key=lambda key: (self.H[key], self.last[key]))
        self.L = self.H[victim]
        del self.size[victim], self.hits[victim], self.last[victim], self.H[victim]
        return victim

    def admit(self, t, key, size):
        self.size[key] = size
        self.hits[key] = 0
        self.last[key] = t
        self.set_priority(key)

    def residents(self):
        return list(self.H)


# ------------------------------------------------------------------------------------------
# Section 7: baselines with ghosts
# ------------------------------------------------------------------------------------------


class ByteList:
    """Section 7: a list of keys from head to tail whose size is the sum of footprints.

    Used for the queues of S3-FIFO and the lists of ARC. New keys always enter at the head.
    `len` is the number of keys, so an empty list is false.
    """

    def __init__(self):
        self.footprint = OrderedDict()  # the first item is the tail, the last item the head

    def __len__(self):
        return len(self.footprint)

    def __contains__(self, key):
        return key in self.footprint

    def __iter__(self):
        return iter(self.footprint)

    def size(self):
        return sum(self.footprint.values())

    def push_head(self, key, footprint):
        assert key not in self.footprint
        self.footprint[key] = footprint

    def pop_tail(self):
        """Remove the tail and return (key, footprint)."""
        return self.footprint.popitem(last=False)

    def remove(self, key):
        """Remove a key anywhere in the list and return its footprint."""
        return self.footprint.pop(key)


class S3Fifo(Policy):
    """Section 7, S3-FIFO: small queue S, main queue M, ghost queue Q, all FIFO."""

    def __init__(self, C, R):
        super().__init__(C, R)
        self.S, self.M, self.Q = ByteList(), ByteList(), ByteList()
        self.capS = math.floor(0.10 * C)
        self.capM = C - self.capS
        self.capQ = math.floor(0.90 * C)
        self.counter = {}  # of every resident
        self.ghost_hit = False  # was the current miss found in Q?
        self.ever_evicted = False

    def hit(self, t, key):
        self.counter[key] += 1

    def miss(self, key, footprint):
        self.ghost_hit = key in self.Q
        if self.ghost_hit:
            self.Q.remove(key)

    def evict(self, t, footprint):
        """One eviction. The choice of the queue is repeated if that queue ran empty."""
        evicted = []
        while not evicted:
            if self.M.size() > self.capM or not self.S:
                evicted = self.evict_from_M()
            else:
                evicted = self.evict_from_S()
        self.ever_evicted = True
        return evicted[0]

    def evict_from_S(self):
        """Return [victim], or [] if the queue ran empty."""
        while self.S:
            key, footprint = self.S.pop_tail()
            if self.counter[key] >= 2:
                self.counter[key] = 0
                self.M.push_head(key, footprint)
            else:
                del self.counter[key]
                self.insert_ghost(key, footprint)
                return [key]
        return []

    def evict_from_M(self):
        """Return [victim], or [] if the queue ran empty. The victim does not enter Q."""
        while self.M:
            key, footprint = self.M.pop_tail()
            if self.counter[key] >= 1:
                self.counter[key] = min(self.counter[key], 3) - 1
                self.M.push_head(key, footprint)
            else:
                del self.counter[key]
                return [key]
        return []

    def insert_ghost(self, key, footprint):
        if footprint > self.capQ:
            return
        while self.Q.size() + footprint > self.capQ:
            self.Q.pop_tail()
        self.Q.push_head(key, footprint)

    def drop_ghost(self):
        self.Q.pop_tail()

    def admit(self, t, key, size):
        if self.ghost_hit:
            queue = self.M
        elif not self.ever_evicted and self.S.size() >= self.capS:
            queue = self.M
        else:
            queue = self.S
        queue.push_head(key, size + self.R)
        self.counter[key] = 0

    def residents(self):
        return list(self.S) + list(self.M)

    def ghosts(self):
        return list(self.Q)


class Arc(Policy):
    """Section 7, ARC: resident lists T1 and T2, ghost lists B1 and B2, target p.

    variant ""             the main version
            "unscaled"     the target moves in steps of 1 instead of f(x)
            "libcachesim"  like "unscaled", but TRIM is never used and the eviction path drops
                           at most one ghost per eviction
    """

    def __init__(self, C, R, variant):
        super().__init__(C, R)
        self.variant = variant
        self.T1, self.T2 = ByteList(), ByteList()
        self.B1, self.B2 = ByteList(), ByteList()
        self.p = 0.0
        self.ghost_hit = ""  # where the current miss was found: "B1", "B2" or nowhere

    def hit(self, t, key):
        source = self.T1 if key in self.T1 else self.T2
        self.T2.push_head(key, source.remove(key))

    def miss(self, key, footprint):
        """Ghost hit: adapt p with the list sizes before removal, then forget the ghost.
        Any other miss: TRIM(f(x)) before the evictions."""
        step = footprint if self.variant == "" else 1
        self.ghost_hit = ""
        if key in self.B1:
            ratio = max(self.B2.size() / self.B1.size(), 1.0)
            self.p = min(self.p + ratio * step, float(self.C))
            self.B1.remove(key)
            self.ghost_hit = "B1"
        elif key in self.B2:
            ratio = max(self.B1.size() / self.B2.size(), 1.0)
            self.p = max(self.p - ratio * step, 0.0)
            self.B2.remove(key)
            self.ghost_hit = "B2"
        elif self.variant != "libcachesim":
            self.trim(footprint)

    def trim(self, incoming):
        """TRIM(i): drop ghosts until the two limits of the published algorithm hold, with i
        more bytes in T1. What T1 has above C cannot stay, so L1 counts as C at most when the
        second limit is checked."""

        def L1():
            return self.T1.size() + self.B1.size() + incoming

        while L1() > self.C and self.B1:
            self.B1.pop_tail()
        while min(L1(), self.C) + self.T2.size() + self.B2.size() > 2 * self.C and self.B2:
            self.B2.pop_tail()

    def replace(self):
        """REPLACE: the tail of T1 or of T2 becomes a ghost."""
        size = self.T1.size()
        over_target = size > self.p or (size == self.p and self.ghost_hit == "B2")
        if (self.T1 and over_target) or not self.T2:
            victim, footprint = self.T1.pop_tail()
            self.B1.push_head(victim, footprint)
        else:
            victim, footprint = self.T2.pop_tail()
            self.B2.push_head(victim, footprint)
        return victim

    def evict(self, t, footprint):
        if self.variant == "libcachesim" and not self.ghost_hit:
            return self.evict_like_libcachesim(footprint)
        return self.replace()

    def evict_like_libcachesim(self, footprint):
        """One eviction on a miss without ghost hit. Dropping a ghost and evicting is one step:
        the eviction happens even if the dropped ghost alone made enough room."""
        if self.T1.size() + self.B1.size() + footprint > self.C:
            if self.B1:
                self.B1.pop_tail()
                return self.replace()
            victim, _ = self.T1.pop_tail()  # not remembered
            return victim
        all_lists = self.T1.size() + self.B1.size() + self.T2.size() + self.B2.size()
        if all_lists >= 2 * self.C and self.B2:
            self.B2.pop_tail()
        return self.replace()

    def drop_ghost(self):
        if self.B2:
            self.B2.pop_tail()
        else:
            self.B1.pop_tail()

    def admit(self, t, key, size):
        target = self.T2 if self.ghost_hit else self.T1
        target.push_head(key, size + self.R)
        if self.variant != "libcachesim":
            self.trim(0)

    def residents(self):
        return list(self.T1) + list(self.T2)

    def ghosts(self):
        return list(self.B1) + list(self.B2)


# ------------------------------------------------------------------------------------------
# Sections 5 to 7: Random and the sampled rules
# ------------------------------------------------------------------------------------------


class SlotPolicy(Policy):
    """Section 5: residents occupy slots 0 .. n-1 of a dense array.

    An eviction leaves a hole in slot i. The next call from the request loop tells whether
    the incoming object fits now: `admit` puts it into the hole and nothing else moves;
    another `evict` means it still does not fit, so the last resident first moves into the
    hole and n decreases by one.
    """

    def __init__(self, C, R):
        super().__init__(C, R)
        self.slots = []  # the key in every slot
        self.hole = None  # the slot emptied by the latest eviction for the current request

    def choose_slot(self, t):
        """The slot of the next victim."""
        raise NotImplementedError

    def evict(self, t, footprint):
        if self.hole is not None:
            last = len(self.slots) - 1
            if self.hole != last:
                self.slots[self.hole] = self.slots[last]
            del self.slots[last]
        self.hole = self.choose_slot(t)
        return self.slots[self.hole]

    def admit(self, t, key, size):
        if self.hole is None:
            self.slots.append(key)
        else:
            self.slots[self.hole] = key
            self.hole = None

    def residents(self):
        return list(self.slots)


class Random(SlotPolicy):
    """Section 7, Random: evict slot draw(n), with a draw even when n = 1."""

    def __init__(self, C, R, seed):
        super().__init__(C, R)
        self.random = RandomNumbers(seed)

    def hit(self, t, key):
        pass

    def choose_slot(self, t):
        return self.random.draw(len(self.slots))


class SampledRule(SlotPolicy):
    """Section 6: evict the candidate with the highest score among K sampled residents."""

    def __init__(self, C, R, K, rule, seed):
        super().__init__(C, R)
        self.K = K
        self.rule = rule
        self.random = RandomNumbers(seed)
        self.size = {}
        self.ins = {}
        self.last = {}
        self.hits = {}
        self.gap = {}

    def hit(self, t, key):
        self.gap[key] = t - self.last[key]
        self.last[key] = t
        self.hits[key] += 1

    def candidates(self):
        """Step 1: all slots in order if n <= K, otherwise K distinct slots as drawn."""
        n = len(self.slots)
        if n <= self.K:
            return list(range(n))
        chosen = []
        while len(chosen) < self.K:
            slot = self.random.draw(n)
            if slot not in chosen:
                chosen.append(slot)
        return chosen

    def features(self, t, key):
        """Step 2: the features as doubles; `gap` defaults to `age` before the first hit."""
        age = t - self.last[key]
        return {
            "age": float(age),
            "res": float(t - self.ins[key]),
            "hits": float(self.hits[key]),
            "size": float(self.size[key]),
            "gap": float(self.gap[key] if self.hits[key] > 0 else age),
        }

    def choose_slot(self, t):
        """Step 3: the highest score wins, ties go to the earlier candidate."""
        best_slot, best_score = None, None
        for slot in self.candidates():
            score = evaluate(self.rule, self.features(t, self.slots[slot]))
            if math.isnan(score):
                score = -math.inf
            if best_slot is None or score > best_score:
                best_slot, best_score = slot, score
        return best_slot

    def evict(self, t, footprint):
        victim = super().evict(t, footprint)
        for field in (self.size, self.ins, self.last, self.hits, self.gap):
            field.pop(victim, None)  # an object that was never hit has no gap
        return victim

    def admit(self, t, key, size):
        super().admit(t, key, size)
        self.size[key] = size
        self.ins[key] = t
        self.last[key] = t
        self.hits[key] = 0


# ------------------------------------------------------------------------------------------
# Sections 2 and 3: the request loop
# ------------------------------------------------------------------------------------------


VARIANTS = {"gdsf": ("", "footprint"), "arc": ("", "unscaled", "libcachesim")}


def build(policy, args, budget, metadata, seed):
    """Section 2 and MEMORY.md: return the policy object and its constants (C, R, G)."""
    if policy not in RESIDENT_BYTES and policy != "rule":
        raise ValueError(f"unknown policy {policy!r}")
    if policy != "rule" and args not in VARIANTS.get(policy, ("",)):
        raise ValueError(f"{policy} takes one of {VARIANTS.get(policy, ('',))}, not {args!r}")
    K, rule = parse_rule(args) if policy == "rule" else (None, None)

    F = R = G = 0
    if metadata:
        F = HEADER_BYTES
        R = rule_bytes(rule) if policy == "rule" else RESIDENT_BYTES[policy]
        G = GHOST_BYTES.get(policy, 0)
    C = budget - F
    if C < 0:
        raise ValueError(f"budget {budget} is smaller than the fixed header F = {F}")

    if policy == "random":
        cache = Random(C, R, seed)
    elif policy == "rule":
        cache = SampledRule(C, R, K, rule, seed)
    elif policy == "gdsf":
        cache = Gdsf(C, R, by_footprint=args == "footprint")
    elif policy == "arc":
        cache = Arc(C, R, variant=args)
    else:
        plain = {"fifo": Fifo, "lru": Lru, "lfu": Lfu, "clock": Clock, "sieve": Sieve}
        cache = {**plain, "s3fifo": S3Fifo}[policy](C, R)
    return cache, C, R, G


def simulate(requests, policy, args="", budget=0, metadata=True, seed=1, warmup=0):
    """Sections 2 and 3: run one policy over a list of (key, size) requests.

    policy    "random", "fifo", "lru", "lfu", "clock", "sieve", "gdsf", "s3fifo", "arc" or
              "rule"
    args      "" or "footprint" for "gdsf"; "", "unscaled" or "libcachesim" for "arc";
              "K|<rule in reverse Polish notation>" for "rule", for example
              "8|age size * hits 1.0 + /"; "" for every other policy
    metadata  False sets F = R = G = 0

    Returns a dictionary. "requests", "misses", "bytes" and "missed_bytes" leave out the first
    `warmup` requests; the rest covers the whole trace: "evictions" lists (t, key) in the order
    the evictions happened, "peak_used" is the maximum of `used` (section 2, so without F)
    after any request, "oversized" counts the bypassed requests.
    """
    cache, C, R, G = build(policy, args, budget, metadata, seed)
    tally = {}  # key -> size of every resident, kept from admissions and evictions alone
    known_sizes = {}

    def used():
        """Section 2: residents with their footprint, plus G for each ghost."""
        return sum(size + R for size in tally.values()) + G * len(cache.ghosts())

    counted = missed = counted_bytes = missed_bytes = oversized = peak_used = 0
    evictions = []

    for t, (key, size) in enumerate(requests, start=1):
        size = operator.index(size)  # an exact integer, whatever its type was
        if size <= 0 or known_sizes.setdefault(key, size) != size:
            raise ValueError(f"request {t}: size {size} of {key!r} is not positive and constant")
        footprint = size + R

        is_miss = key not in tally
        if not is_miss:
            cache.hit(t, key)
        elif footprint > C:
            oversized += 1  # bypassed: no policy state changes
        else:
            cache.miss(key, footprint)
            while used() + footprint > C:
                if tally:
                    victim = cache.evict(t, footprint)
                    del tally[victim]
                    evictions.append((t, victim))
                else:
                    cache.drop_ghost()  # the ghosts alone keep the object from fitting
            cache.admit(t, key, size)
            tally[key] = size

        if t > warmup:
            counted += 1
            counted_bytes += size
            if is_miss:
                missed += 1
                missed_bytes += size

        residents, ghosts, now_used = cache.residents(), cache.ghosts(), used()
        assert now_used <= C, f"request {t}: used {now_used} exceeds C = {C}"
        assert len(residents) == len(tally) and set(residents) == set(tally), (
            f"request {t}: the residents of the policy differ from the tally"
        )
        assert len(set(ghosts)) == len(ghosts) and tally.keys().isdisjoint(ghosts), (
            f"request {t}: a ghost is remembered twice or is resident"
        )
        peak_used = max(peak_used, now_used)

    return {
        "requests": counted,
        "misses": missed,
        "bytes": counted_bytes,
        "missed_bytes": missed_bytes,
        "evictions": evictions,
        "peak_used": peak_used,
        "oversized": oversized,
    }
