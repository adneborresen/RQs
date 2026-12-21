# Simulator specification

This document is normative. Two implementations follow it: the native engine in
`src/` (used for every reported number) and the reference in
`tests/reference_sim.py`, written independently from this text alone. The test
suite requires both to make identical eviction decisions.

## 1. Requests

A trace is a sequence of requests `(key, size)`. `key` is opaque. `size` is a
positive integer number of bytes and is constant for a given key within a trace.
Every request is a read. Request number `t` starts at 1 and is the only clock.

## 2. Memory

A policy is given a budget of `B` bytes. Three constants describe its overhead.

| symbol | meaning |
|---|---|
| `F` | fixed header, charged once |
| `R` | bytes charged for each resident object in addition to its payload |
| `G` | bytes charged for each remembered evicted key ("ghost") |

`C = B - F` is the usable capacity. A budget of `F` bytes or less is an error. At any moment

    used = sum over residents of (size + R) + G * (number of ghosts)

must satisfy `used <= C` after every request. With metadata switched off
(hand checks and cross-checks against other simulators), `F = R = G = 0`.
The constants per policy are listed in `docs/MEMORY.md`. `f(x) = size(x) + R` is
called the footprint of object `x`.

## 3. Processing one request

1. If the key is resident, the request is a **hit**. The policy updates its state.
2. Otherwise it is a **miss**.
   1. If `f(x) > C` the object can never fit. It is counted as a miss and
      bypassed. No policy state changes, ghosts included.
   2. Otherwise the policy evicts residents one at a time, by its own rule,
      until `used + f(x) <= C`, and then admits the object. Admission is
      unconditional. The incoming object is never itself a candidate.

Counters exclude the first `W` requests (warm-up); state does not.

* object miss ratio (OMR) = misses / requests
* byte miss ratio (BMR) = bytes of missed requests / bytes of all requests

## 4. Random numbers

Each simulation owns one 64-bit state `s`, initialised to `seed`.

    next():  s += 0x9E3779B97F4A7C15 (mod 2^64)
             z = s
             z = (z xor (z >> 30)) * 0xBF58476D1CE4E5B9 (mod 2^64)
             z = (z xor (z >> 27)) * 0x94D049BB133111EB (mod 2^64)
             return z xor (z >> 31)
    draw(n): return ((next() >> 32) * n) >> 32          # integer in [0, n)

Random numbers are consumed only where the text below says `draw`.

## 5. Slots (Random and all sampled policies)

Residents occupy slots `0 .. n-1` of a dense array.

* If a new object fits without any eviction, it is appended at slot `n`.
* When the resident in slot `i` is evicted and the incoming object **now fits**,
  the incoming object takes slot `i` and nothing else moves.
* When the resident in slot `i` is evicted and the incoming object **still does
  not fit**, the resident in the last slot moves into slot `i` (unless `i` is the
  last slot), `n` decreases by one, and another eviction follows.

## 6. Sampled rules

For every resident keep: `ins` (request number at insertion), `last` (request
number of the latest hit, or of insertion), `hits` (hits since insertion, starting
at 0) and `gap` (distance between the latest two accesses). On a hit at request
`t`: `gap = t - last`, then `last = t`, then `hits += 1`.

To choose a victim during request `t`:

1. **Candidates.** With sample size `K = 8`: if `n <= K`, the candidates are slots
   `0, 1, .., n-1` in that order, and no random number is consumed. Otherwise call
   `draw(n)` repeatedly, skipping a slot that was already drawn for this eviction,
   until `K` distinct slots are collected. Candidates stay in the order drawn.
2. **Features**, as IEEE-754 doubles:

   | name | value | if the object was never hit |
   |---|---|---|
   | `age` | `t - last` | time since insertion |
   | `res` | `t - ins` | equals `age` |
   | `hits` | hits since insertion | 0 |
   | `size` | payload bytes | same |
   | `gap` | distance between the last two accesses | equals `age` |

   The missing-history default for `gap` is `age`: the next gap is not known yet,
   but it is already at least this long.
3. **Score** every candidate with the rule and evict the one with the highest
   score. Ties go to the earlier candidate in the order of step 1. A NaN score
   counts as minus infinity.

### Rule language

Operands: the five features and numeric constants with magnitude at most 1e9.
Operators, each evaluated in double precision without fused operations:

| form | meaning |
|---|---|
| `a + b`, `a - b`, `a * b` | arithmetic |
| `a / b` | safe division: if `b` is exactly 0 the result is `a`, otherwise `a / b` |
| `a < b`, `a > b` | 1 if true, otherwise 0 |
| `min(a, b)`, `max(a, b)` | `b` if `b < a`, otherwise `a`; `b` if `a < b`, otherwise `a` |
| `if(c, a, b)` | `a` when `c > 0`, otherwise `b` |

Every operand and operator counts as one node. A rule has at most 31 nodes.

## 7. Baselines

* **Random**: evict slot `draw(n)`. Uses the slot rules of section 5. `draw` is
  called even when `n = 1`.
* **FIFO**: evict the resident inserted earliest.
* **LRU**: evict the resident with the smallest `last`.
* **LFU**: evict the smallest `hits`; among equals, the smallest `last`. Counts
  restart at 0 when an object is admitted again.
* **CLOCK**: FIFO queue with one reference bit. Insert at the head with bit 0. A
  hit sets the bit. To evict, look at the tail: if its bit is 1, clear it, move the
  object to the head and repeat; otherwise evict it.
* **SIEVE**: queue with one visited bit and a hand. Insert at the head with bit 0.
  A hit sets the bit without moving the object. To evict, start at the hand, or at
  the tail if the hand is unset. While the object there has its bit set, clear it
  and step towards the head, wrapping from the head to the tail. Evict the first
  object found with bit 0. The hand is then set to that object's neighbour towards
  the head, or unset if it was the head.
* **GDSF**: every resident has priority `H = L + (1 + hits) / size`, computed when
  it is inserted or hit, with the value of `L` at that time (`L` starts at 0).
  Evict the smallest `H`; among equals, the smallest `last`. On every eviction set
  `L` to the priority of the victim. `H` is computed as
  `L + (1 + hits) * 1000000.0 / size` in double precision (multiply first, then
  divide, then add). On a hit, `hits` is increased first, so the current hit counts.
  Evictions happen before the incoming object's priority is computed.
* **GDSF-footprint**: identical, with `size` replaced by `f(x) = size + R`.
* **S3-FIFO**: small queue `S`, main queue `M`, ghost queue `Q`, all FIFO.
  `capS = floor(0.10 * C)`, `capM = C - capS`, `capQ = floor(0.90 * C)`. Queue
  sizes are sums of footprints; the size of `Q` is the sum of the footprints its
  keys had while resident.
  * A hit increments the object's counter (starts at 0).
  * On a miss: if the key is in `Q`, remove it from `Q` and mark the request as a
    ghost hit. Then evict until the object fits. Then insert with counter 0: at the
    head of `M` on a ghost hit; otherwise at the head of `S`, except that if nothing
    has ever been evicted, during this request included, and `size(S) >= capS`, it goes
    to the head of `M`.
  * One eviction: if `size(M) > capM` or `S` is empty, evict from `M`, else from
    `S`. If that call ends without evicting anything because its queue ran empty,
    the choice is made again.
    * From `S`: take the tail. If its counter is at least 2, move it to the head of
      `M` with counter 0 and continue with the next tail. Otherwise it leaves the
      cache, its key is inserted into `Q`, and the call ends.
    * From `M`: take the tail. If its counter is at least 1, reinsert it at the head
      of `M` with counter `min(counter, 3) - 1` and continue. Otherwise it leaves
      the cache without entering `Q`, and the call ends.
  * Inserting `x` into `Q`: if `f(x) > capQ`, skip it. Otherwise drop the oldest
    ghosts until `size(Q) + f(x) <= capQ`, then insert it.
  * If no resident is left and the ghosts alone keep the object from fitting, drop
    the oldest ghosts until it fits.
* **ARC**: lists `T1`, `T2` (resident) and `B1`, `B2` (ghosts), each ordered from
  most to least recent. List sizes are sums of footprints. The target `p` is a real
  number starting at 0.
  * Hit in `T1` or `T2`: move the object to the head of `T2`.
  * Miss with the key in `B1`: `p = min(p + max(size(B2) / size(B1), 1) * f(x), C)`,
    using the list sizes before removal; then remove the key from `B1`. The request
    is a *ghost hit*.
  * Miss with the key in `B2`: `p = max(p - max(size(B1) / size(B2), 1) * f(x), 0)`,
    likewise; then remove the key from `B2`. The request is a *ghost hit*, "from B2".
  * REPLACE: if `T1` is not empty and (`size(T1) > p`, or `size(T1) = p` and the
    ghost hit is from `B2`), or if `T2` is empty: move the tail of `T1` to the head
    of `B1`. Otherwise move the tail of `T2` to the head of `B2`.
  * TRIM(i), which restores the two limits of the published algorithm. With
    `L1 = size(T1) + size(B1) + i`: while `L1 > C` and `B1` is not empty, drop the tail
    of `B1`. Then, while `min(L1, C) + size(T2) + size(B2) > 2 * C` and `B2` is not
    empty, drop the tail of `B2`. (`L1` is recomputed after every drop.)
  * On a miss that is not a ghost hit, first TRIM(f(x)).
  * Evict with REPLACE until the object fits. If no resident is left and the ghosts
    alone keep the object from fitting, drop tails of `B2`, then of `B1`, until it
    fits.
  * Insert at the head of `T2` on a ghost hit, otherwise at the head of `T1`. Then
    TRIM(0). An object that is evicted and dropped from `B1` within the same request
    was simply not remembered.

  With objects of size 1 and metadata off this is the published algorithm, decision for
  decision. All steps on `p` are rounded one by one, without fused operations.
  Two variants exist for cross-checks only. `unscaled` replaces `f(x)` in the target
  update by 1. `libcachesim` also uses 1, and follows libCacheSim's eviction path,
  which drops at most one ghost per eviction whatever its size: on a miss without
  ghost hit, if `size(T1) + size(B1) + f(x) > C`, drop the tail of `B1` and REPLACE,
  or evict the tail of `T1` without remembering it if `B1` is empty; otherwise drop the
  tail of `B2` (if any) when the four lists add up to at least `2 * C`, and REPLACE in
  either case. "Drop and REPLACE" is one step: the eviction happens even if the dropped
  ghost alone made enough room. TRIM is never used. With objects of different sizes that
  version does not keep the published limits (see docs/REFERENCE_CHECKS.md).
* **Sampled LRU**: the sampled rule `age`.

## 8. Prefix property

The eviction made during request `t` is a function of requests `1..t`, the budget
and the seed. Replaying any prefix with any continuation must reproduce the same
decisions. The offline oracles in the engine violate this on purpose; they are
labelled `oracle` and never enter a comparison as a competitor.
