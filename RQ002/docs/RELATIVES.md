# Published relatives of the evolved programs

The best programs of the extension combine GDSF with a bounded count, a memory of evicted
objects and a smaller credit for the first request. Each of these ideas has been published.
The closest policies cannot be written as priority programs, so they have their own simulator,
`src/relatives.hpp`. The last section covers the rule that the PolicySmith paper prints. They are tuned like the other control grids (`rq2/tuned.py`), replayed on
the same traffic and used for no decision.

| policy | source | here |
|---|---|---|
| GDSP | [Jin and Bestavros 2000](https://www.cs.bu.edu/faculty/best/res/papers/icdcs00.pdf) | `greedydual` with a half-life |
| GreedyDual* | [Jin and Bestavros 2000](https://open.bu.edu/items/bcc5800f-ce12-4518-80ee-b502bda24162) | `greedydual`, both exponents 1/β |
| GDSF with exponents | [Cherkasova and Ciardo 2001](https://shiftleft.com/mirrors/www.hpl.hp.com/personal/Lucy_Cherkasova/projects/papers/taxonomy-gdfs.pdf) | `greedydual` without ghosts |
| LNC-R, LNC-R-W3 | [Scheuermann et al. 1996](https://www.vldb.org/conf/1996/P051.PDF), [1997](https://archives.iw3c2.org/www6/proceedings/Technical/Paper020/Paper20.html) | `lncr` |
| GDSF with a capped count | [Tang et al. 2015](https://www.usenix.org/system/files/conference/fast15/fast15-paper-tang.pdf) (RIPQ) | a priority program |

The harness is that of `docs/SIMULATOR_SPEC.md`: sections 1-3 for requests, time and budget, 4 for
random numbers, 5 for slots. Requests are numbered `t = 1, 2, ...`. An object that cannot fit even
into an empty cache is not admitted and the policy is not told about it. Ghosts are paid from the
budget: a request may only end with `F + sum(size + R) + G * ghosts <= B`, where `F = 64` as for every
policy. All arithmetic is in double precision.

## `greedydual`: popularity with aging

Arguments: `alpha|beta|offset|first|half_life|ghosts|drop`.

State: a clock `L`, at first 0. Per resident its size, a weight `w`, the time `last` of its latest
request, and a priority `H`.

    credit(w, size) = 1000000 * w^alpha / (size + offset)^beta
    faded(w, d)     = w * 2^(-d / half_life)      or w if half_life is 0

* **Hit** at time `t`: `w = faded(w, t - last) + 1`, `last = t`, `H = L + credit(w, size)`.
* **Miss**: if the key has a ghost, `w = faded(ghost w, t - ghost last) + 1` and the ghost is
  removed. Otherwise `w = first`. Then, as long as the object does not fit (the remaining
  ghosts count), evict a resident; if no resident is left, drop a ghost. Finally insert the
  object with `last = t` and `H = L + credit(w, size)`, using the `L` that the evictions left.
* **Eviction**: the resident with the lowest `H` leaves; among equal `H` the one whose `H` was set
  first. `L` becomes its `H`. If `ghosts > 0`, its `w` and `last` are kept as a ghost. After that,
  while there are more ghosts than `ghosts` times the number of residents (the victim and the
  incoming object do not count), a ghost is dropped. Only then is it judged whether the incoming object fits.
* **Which ghost is dropped**: with `drop = oldest` the one evicted first, with `drop = least` the one
  with the smallest stored `w`, among equals the one evicted first.
* **Memory**: `R = 40` as for GDSF, 44 if `half_life > 0` (time of the last request); `G = 8`.

Weights have no upper limit, while a priority program remembers a count of at most 255. That is a
real difference: on development cluster 26 unlimited remembered counts do much worse than plain GDSF.

With `1|1|0|1|0|0|oldest` this is GDSF.

The papers count the first request as 1/3 (GDSP) or 1 (GreedyDual*), use a half-life of two days
(GDSP), estimate β online and find 0.3 to 0.7 (GreedyDual*), and drop the ghost with the lowest
count. They bound the ghosts by 1% of the cache. The grids are built around these values, with one
mistake: they have 1/2 in place of GDSP's 1/3. The missed settings were replayed later. The selection
would not have changed, but on the test traffic GDSP with 1/3 is better than the setting from the grid
(`results/extension/gdsp-first-request.md`).

## `lncr`: rate over the last K requests

Arguments: `K|b|offset|samples|ghosts`, with `1 <= K <= 4`.

State: residents in slots (section 5). Per resident its size and the times of its latest `K`
requests, the insertion included, or of all `k < K` if there were fewer.

    profit at time t = k / ((t - oldest kept time) * (size + offset)^(1 + b))

* **Hit**: the time is added; if there are more than `K` times, the oldest is forgotten.
* **Miss**: if the key has a ghost, its times are taken over, the present time is added as for a hit,
  and the ghost is removed. Otherwise the only time is `t`. Then residents are evicted until the
  object fits (the remaining ghosts count); if no resident is left, a ghost is dropped instead.
* **Eviction**: candidates are `samples` residents, drawn as for sampled rules (section 6, step 1, with
  `K` replaced by `samples`). The one with the fewest kept times leaves; among those the one with
  the lowest profit; ties go to the earlier candidate. Slots are refilled as in section 5. If
  `ghosts > 0`, its times are kept as a ghost, and while there are more ghosts than `ghosts` times the
  number of residents (the victim and the incoming object do not count), the one evicted first
  is dropped. "Now fits" in section 5 is judged after that.
* **Memory**: `R = 20 + 4 * K`, `G = 4 + 4 * K`.

`b = 0` is LNC-R, `b = 1.3` the value in the paper on LNC-R-W3. The papers rank all residents.
Because profits change at different speeds, that needs a full scan; 64 samples stand in for it.
They drop a ghost when its profit falls below the least profit in the cache; here the number of
ghosts is part of the grid.

## `policysmith`: the rule printed in the PolicySmith paper

"Heuristic A", listing 1 of [Dwivedula et al. 2025](https://arxiv.org/abs/2510.08803), is the best of 500
proposals by a language model for one CloudPhysics trace (w89) at a cache of 10% of its footprint. In the paper only
GDSF does better on the average of all 105 CloudPhysics traces. It is rebuilt here from the paper alone, in
`src/policysmith.hpp`. This was done after both tests had been opened. It decides nothing.

Arguments: `first|born|keep|history`, three switches (0 or 1) and a number.

State: per resident its size, a `count`, the time `last` of its latest request, the time of its insertion, and a
`score`. A list of evicted objects, the history, holds for each its `count` and an `age`.

    score  = 20 * count
    score -= A / 300                      A = t - last
    score -= size / 500
    if the key is in the history:  score += 15 * (its count there) + (its age there) / 150
    otherwise:                     score -= 40
    if last < P(ages, 0.75):       score -= 30
    if size > P(sizes, 0.75):      score -= 25      otherwise  score += 10
    if count > P(counts, 0.7):     score += 50      otherwise  score -= 5
    if A < 1000:                   score += 25
    if count < 3:                  score -= 15

All numbers are integers and all divisions round down. `P(x, q)` is the element with index `floor(q * n)`, counted from
0, of the ascending list of `x` over the `n` residents, and 0 if there are none. The index is exact, without rounding errors: 63
for `q = 0.7` and `n = 90`. `size` is the payload. The ages are `t - last`. A score is computed for the requested object only; all others keep theirs.
As in the paper, `last < P(ages, 0.75)` compares a point in time with a duration.

* **Hit** at time `t`: `count` rises by one. With `first = 1` `last` is set to `t` and then the score is computed. With
  `first = 0` the score is computed with the old `last`, and then `last` is set. The object is one of the `n`
  residents, with the new `count` and with the `last` that its score uses.
* **Miss**: if the key is in the history, its entry is read, and with `keep = 0` it is removed. Then, as long as the object does not
  fit (the remaining entries of the history count), evict a resident; if no resident is left, drop the oldest entry of the
  history. Then the score is computed with `count = 1`, `last = t` and the entry that was read, even if that has been
  dropped by now. The new object is not yet one of the residents. Finally it is inserted.
* **Eviction**: the resident with the lowest score leaves; among equal scores the one whose score was last computed longest ago.
  Its `count` and its age go to the history as the newest entry. "Oldest" and "newest" refer to the order of eviction. The age is `t - last`, or with `born = 1` the time since its
  insertion. An older entry of the same key is replaced. After that, while there are more
  entries than `history` times the number of residents (the victim and the incoming object do not count), the oldest is dropped.
* **Hits of a returned object**: with `keep = 1` its entry stays in the history, and every later score still finds it there, until
  it is dropped. With `keep = 0` only the score at insertion sees it.
* **Memory**: `R = 44` in all (40 as for GDSF, and 4 for `last` or for the insertion time), `48` with `first = 0` and `born = 1`, which need
  both. `G = 8`. The percentiles are free of charge, and so is the count in the history. Both favour the rule.

**What the paper leaves open** are the three switches and the length of the history. An
[audit of the released code](https://arxiv.org/abs/2612.15939) reports that the time since the last access was always 0 there, which is
`first = 1`. The time unit is open as well; here it is one request. `scripts/policysmith.py` tries all 8 readings with 5 lengths, 40 settings
as for the other grids, on development traffic, and validation picks one of the best three.

## `pooled`: a sampled rule that remembers good candidates

Not a published formula but the pool that Redis uses, for the rules of the main study (`src/pool.hpp`, arguments `new|remembered|rule`). As in section 6 of
`docs/SIMULATOR_SPEC.md`, with these differences. If there are at most `new + remembered` residents, all are candidates, in the order of their slots.
Otherwise the candidates are the remembered objects, best first, and then `new` different slots drawn at random that are not among them. All are scored anew. The best is
evicted, and the next best `remembered` candidates are kept for the next eviction. The cache pays 4 bytes per remembered place, once. `tests/test_pool.py` compares it with
a second implementation.
