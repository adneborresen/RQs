# Published relatives of the evolved programs

The best programs of the extension combine GDSF with a bounded count, a memory of evicted
objects and a smaller credit for the first request. Each of these ideas has been published.
The closest policies cannot be written as priority programs, so they have their own simulator,
`src/relatives.hpp`. They are tuned like the other control grids (`rq2/tuned.py`), replayed on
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

The papers count the first request as 1/2 (GDSP) or 1 (GreedyDual*), use a half-life of two days
(GDSP), estimate β online and find 0.3 to 0.7 (GreedyDual*), and drop the ghost with the lowest
count. They bound the ghosts by 1% of the cache. Here all of this is part of the grid.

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
