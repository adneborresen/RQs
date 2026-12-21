You design the eviction rule of an in-memory object cache.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The cache

* Read-only cache with a fixed memory budget in bytes. A request for a resident object is
  a hit. A miss loads the object and always stores it.
* When memory is short, 8 distinct residents are drawn at random. Your rule gives each
  one a score and the one with the HIGHEST score is evicted. This repeats until the new
  object fits.
* Goal: the lowest object miss ratio, misses divided by requests. Every miss counts the
  same, whatever the size of the object.

## What a rule can use

Values describe the candidate at the moment of the eviction. Time is counted in requests.

| name | meaning | before the first hit |
|---|---|---|
| `age` | requests since its last hit, or since insertion | time since insertion |
| `res` | requests since insertion | |
| `hits` | hits since insertion | 0 |
| `size` | payload in bytes | |
| `gap` | requests between its last two accesses | equals `age` |

Nothing is remembered about an object once it is evicted. Metadata is paid from the same
memory budget: 20 bytes per resident, plus 4 bytes for each value a rule needs stored
(`age` 4, `res` 4, `hits` 4, `gap` 4 on top of `age`; `size` is free). Rules that use
fewer values hold slightly more objects.

## Language

* Numbers, the five names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most 31 nodes. Every name, number and operator is one node; `min`, `max` and
  `if` are one node each. `max(size, 3) - gap * gap` has 7. Constants up to 1e9.
* Only the order of the scores matters.
* A rule that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development traffic

Synthetic traces of 20,000 requests. The cache has 64 KiB; objects have 1 KiB unless stated.
The score is the mean miss ratio over 6 patterns with 3 seeds each.

* `hot`: a stable hot set of 32 objects takes 80% of requests, the rest goes to a cold tail of 20,000.
* `scan`: the same hot set, interrupted once by a scan over 2,000 new objects.
* `bursts`: groups of 24 new objects are popular for about 400 requests and then never again; 16 steady objects underneath.
* `reversal`: Zipf popularity over 400 objects; halfway through, the ranking is reversed.
* `loop`: a loop over 65 objects.
* `mixed`: half of the requests go to 600 small objects (128 B), half to 60 large ones (8 KiB), both Zipf.


## The four best rules so far (miss ratio in percent, lower is better)

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 16 | 30.34 | 20.23 | 28.34 | 20.89 | 34.84 | 9.36 | 68.40 | `size * max(age, 100) * if(hits, 1, 4)` |
| 20 | 30.39 | 20.20 | 28.42 | 24.67 | 34.41 | 7.13 | 67.53 | `size * max(age, 130 - age) / min(hits + 0.4, 3)` |
| 23 | 30.40 | 20.22 | 28.42 | 23.90 | 34.11 | 8.55 | 67.20 | `size * max(age, 130 - age) / if(age * hits > 4 * res, 2, hits + 0.5)` |
| 18 | 30.50 | 20.21 | 28.40 | 23.54 | 35.16 | 7.09 | 68.58 | `size * max(age, 130 - age) / min(hits + 1, 4)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 24 | 30.51 | 20.32 | 28.45 | 20.88 | 36.97 | 6.89 | 69.56 | `size * max(age, if(hits, 130 - age, 60)) / min(hits + 1, 3)` |
| 17 | 30.54 | 20.38 | 28.54 | 21.43 | 36.69 | 6.56 | 69.63 | `size * max(age, 130 - age) * if(hits, 1, 2)` |
| 11 | 30.55 | 20.25 | 28.26 | 19.82 | 37.05 | 10.72 | 67.19 | `size * max(age, gap) / (hits + 1)` |
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 19 | 30.69 | 21.33 | 29.30 | 20.84 | 35.60 | 8.52 | 68.54 | `size * max(age, 130 - age) / if(age * hits > 3 * res, 1, hits + 1)` |
| 12 | 30.82 | 20.20 | 28.35 | 24.93 | 34.26 | 9.17 | 68.01 | `size * max(age, 100) / min(hits + 1, 8)` |
| 22 | 30.84 | 20.23 | 28.44 | 23.39 | 35.77 | 8.52 | 68.71 | `size * max(age, 130 - age) / if(age > 250, min(hits + 1, 3), hits + 1)` |
| 21 | 30.87 | 20.24 | 28.35 | 24.83 | 35.48 | 7.51 | 68.79 | `size * max(max(age, 70), 2 * gap - age) / min(hits + 0.5, 4)` |
| 13 | 31.08 | 20.23 | 28.46 | 23.66 | 35.79 | 9.31 | 69.05 | `size * if(age > 300, age, 100 / (hits + 1))` |
| 10 | 31.13 | 20.22 | 28.21 | 25.99 | 35.69 | 9.31 | 67.36 | `size * max(age, 100) / (hits + 1)` |
| 15 | 31.65 | 20.27 | 28.31 | 18.83 | 37.50 | 14.54 | 70.46 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 14 | 32.78 | 23.73 | 31.58 | 19.82 | 41.17 | 9.36 | 71.01 | `size * max(age, 100)` |
| 3 | 34.54 | 20.23 | 28.23 | 37.12 | 38.58 | 9.31 | 73.75 | `0 - hits` |
| 2 | 38.67 | 22.99 | 30.91 | 18.91 | 40.20 | 36.98 | 82.04 | `age` |
| 4 | 38.79 | 34.56 | 41.04 | 29.12 | 45.80 | 9.36 | 72.87 | `size` |
| 5 | 39.07 | 23.26 | 31.26 | 46.11 | 41.97 | 9.36 | 82.48 | `gap` |
| 1 | 39.87 | 34.31 | 41.01 | 25.38 | 45.71 | 9.54 | 83.29 | `res` |
| 8 | 40.53 | 34.56 | 41.04 | 29.12 | 45.80 | 9.36 | 83.29 | `0` |
| 7 | 41.95 | 28.06 | 34.25 | 50.12 | 48.52 | 8.79 | 81.94 | `0 - res` |
| 6 | 59.37 | 67.36 | 70.55 | 64.19 | 63.78 | 5.49 | 84.83 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `size * max(age, 130 - age) * if(hits, 1, 2)` | mean 29.70; better on loop, bursts | mean 30.54 | hot +0.15, scan +0.19, bursts +0.54, reversal +1.86, loop -2.80, mixed +1.23 |
| 18 | `size * max(age, 130 - age) / min(hits + 1, 4)` | mean 29.60; better on loop, bursts | mean 30.50 | hot +0.02, scan +0.05, bursts -1.39, reversal +0.91, loop -2.08, mixed +0.56 |
| 19 | `size * max(age, 130 - age) / if(age * hits > 3 * res, 1, hits + 1)` | mean 29.30; better on loop, reversal | mean 30.69 | hot +1.10, scan +1.05, bursts +1.47, reversal -1.20, loop -3.48, mixed +1.75 |
| 20 | `size * max(age, 130 - age) / min(hits + 0.4, 3)` | mean 29.60; better on loop, mixed | mean 30.39 | hot -0.03, scan +0.07, bursts +3.78, reversal -0.43, loop -2.23, mixed -0.87 |
| 21 | `size * max(max(age, 70), 2 * gap - age) / min(hits + 0.5, 4)` | mean 30.00; better on loop, reversal | mean 30.87 | hot -0.02, scan +0.09, bursts +5.01, reversal -1.57, loop -3.21, mixed +1.59 |
| 22 | `size * max(age, 130 - age) / if(age > 250, min(hits + 1, 3), hits + 1)` | mean 29.60; better on loop, reversal | mean 30.84 | hot -0.01, scan +0.19, bursts +4.02, reversal -1.03, loop -3.48, mixed +1.92 |
| 23 | `size * max(age, 130 - age) / if(age * hits > 4 * res, 2, hits + 0.5)` | mean 29.50; better on loop, mixed | mean 30.40 | hot -0.01, scan +0.08, bursts +3.01, reversal -0.73, loop -0.81, mixed -1.20 |
| 24 | `size * max(age, if(hits, 130 - age, 60)) / min(hits + 1, 3)` | mean 29.50; better on bursts, loop | mean 30.51 | hot +0.13, scan +0.11, bursts -4.05, reversal +2.72, loop -2.28, mixed +1.55 |

## Where rule 16 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.89% | 9% | 8% | age 156, res 156, hits 0, size 1,024, gap 155 | age 65, res 65, hits 0, size 1,024, gap 65 |
| scan | 28.20% | 6% | 5% | age 156, res 156, hits 0, size 1,024, gap 144 | age 58, res 58, hits 0, size 1,024, gap 58 |
| bursts | 20.39% | 24% | 23% | age 20, res 20, hits 0, size 1,024, gap 18 | age 100, res 404, hits 9, size 1,024, gap 25 |
| reversal | 34.94% | 95% | 7% | age 56, res 56, hits 0, size 1,024, gap 49 | age 62, res 72, hits 0, size 1,024, gap 49 |
| loop | 9.36% | 100% | 0% | age 39, res 1,144, hits 17, size 1,024, gap 65 | age 10, res 529, hits 8, size 1,024, gap 65 |
| mixed | 68.52% | 96% | 7% | age 121, res 121, hits 0, size 128, gap 113 | age 61, res 68, hits 0, size 128, gap 47 |

Examples from bursts, the traffic with the most avoidable mistakes per request:

* evicted: age 140, res 140, hits 0, size 1,024, gap 140; it was requested again 17,294 requests later. Also in the sample, never requested again: age 26, res 26, hits 0, size 1,024, gap 26.
* evicted: age 188, res 188, hits 0, size 1,024, gap 188; it was requested again 2,887 requests later. Also in the sample, never requested again: age 173, res 173, hits 0, size 1,024, gap 173.
* evicted: age 21, res 21, hits 0, size 1,024, gap 21; it was requested again 74 requests later. Also in the sample, never requested again: age 44, res 367, hits 8, size 1,024, gap 11.
* evicted: age 10, res 10, hits 0, size 1,024, gap 10; it was requested again 32 requests later. Also in the sample, never requested again: age 101, res 335, hits 3, size 1,024, gap 44.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
