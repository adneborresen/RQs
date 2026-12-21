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
| 17 | 30.14 | 20.23 | 28.25 | 19.27 | 36.32 | 9.71 | 67.07 | `size * max(age, gap - age) / if(hits, hits + 3, 1)` |
| 22 | 30.16 | 20.21 | 28.23 | 20.12 | 36.10 | 10.60 | 65.72 | `size * (age + gap) / if(hits, hits + 3, 1)` |
| 19 | 30.17 | 20.23 | 28.22 | 20.64 | 36.56 | 10.90 | 64.47 | `size * age * max(1, age * hits / res) / (hits * hits + 1)` |
| 16 | 30.32 | 20.23 | 28.24 | 18.98 | 36.12 | 12.21 | 66.14 | `size * age / if(hits, hits + 3, 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 23 | 30.34 | 20.23 | 28.24 | 18.98 | 36.12 | 12.21 | 66.29 | `(size + 200) * age / if(hits, hits + 3, 1)` |
| 21 | 30.35 | 20.24 | 28.36 | 19.26 | 35.38 | 12.37 | 66.51 | `size * age / if(hits, hits * min(1, 2000 / res) + 3, 1)` |
| 18 | 30.43 | 20.23 | 28.36 | 18.32 | 35.90 | 12.21 | 67.58 | `size * age * if(age * hits > 3 * res, 4, 1) / if(hits, hits + 3, 1)` |
| 14 | 30.45 | 20.23 | 28.26 | 19.75 | 36.73 | 10.14 | 67.60 | `size * max(age, gap - age) / (hits + 1)` |
| 20 | 30.51 | 20.23 | 28.19 | 19.41 | 37.59 | 11.74 | 65.89 | `size * age / if(hits, hits * max(1, hits / 8) + 3, 1)` |
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 24 | 30.88 | 20.27 | 28.42 | 18.15 | 36.54 | 13.39 | 68.52 | `size * max(age, gap - age) * max(1, age * hits / res) / if(hits, hits + 3, 1)` |
| 13 | 30.91 | 20.22 | 28.21 | 25.01 | 37.10 | 10.90 | 64.04 | `size * age / (hits * hits + 1)` |
| 15 | 30.92 | 20.26 | 28.46 | 21.44 | 35.80 | 10.39 | 69.18 | `size * max(age / 300, 1 / (hits + 1))` |
| 11 | 31.32 | 20.32 | 28.48 | 19.52 | 36.21 | 14.70 | 68.69 | `size * age / (min(hits, 5) + 1)` |
| 3 | 34.54 | 20.23 | 28.23 | 37.12 | 38.58 | 9.31 | 73.75 | `0 - hits` |
| 10 | 34.69 | 20.76 | 28.89 | 21.23 | 38.86 | 27.82 | 70.61 | `size * res / (hits + 1)` |
| 12 | 36.09 | 21.76 | 29.69 | 18.82 | 39.33 | 35.72 | 71.23 | `size * (age + res / (hits + 1))` |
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
| 17 | `size * max(age, gap - age) / if(hits, hits + 3, 1)` | mean 30.15; better on loop | mean 30.14 | hot +0.00, scan +0.01, bursts +0.29, reversal +0.21, loop -2.50, mixed +0.92 |
| 18 | `size * age * if(age * hits > 3 * res, 4, 1) / if(hits, hits + 3, 1)` | mean 30.05; better on bursts, reversal | mean 30.43 | hot +0.00, scan +0.11, bursts -0.66, reversal -0.21, loop +0.00, mixed +1.44 |
| 19 | `size * age * max(1, age * hits / res) / (hits * hits + 1)` | mean 30.00; better on bursts, reversal | mean 30.17 | hot +0.01, scan +0.01, bursts -4.37, reversal -0.54, loop +0.00, mixed +0.42 |
| 20 | `size * age / if(hits, hits * max(1, hits / 8) + 3, 1)` | mean 30.10; better on mixed | mean 30.51 | hot -0.00, scan -0.05, bursts +0.43, reversal +1.48, loop -0.47, mixed -0.25 |
| 21 | `size * age / if(hits, hits * min(1, 2000 / res) + 3, 1)` | mean 30.20; better on reversal | mean 30.35 | hot +0.01, scan +0.12, bursts +0.28, reversal -0.73, loop +0.16, mixed +0.37 |
| 22 | `size * (age + gap) / if(hits, hits + 3, 1)` | mean 30.30; better on reversal, bursts | mean 30.16 | hot -0.02, scan -0.01, bursts +1.14, reversal -0.01, loop -1.61, mixed -0.42 |
| 23 | `(size + 200) * age / if(hits, hits + 3, 1)` | mean 30.20; better on mixed | mean 30.34 | hot +0.00, scan +0.00, bursts +0.00, reversal +0.00, loop +0.00, mixed +0.15 |
| 24 | `size * max(age, gap - age) * max(1, age * hits / res) / if(hits, hits + 3, 1)` | mean 29.95; better on loop, bursts, reversal | mean 30.88 | hot +0.04, scan +0.17, bursts -0.83, reversal +0.43, loop +1.18, mixed +2.38 |

## Where rule 17 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.89% | 9% | 8% | age 146, res 147, hits 0, size 1,024, gap 146 | age 55, res 55, hits 0, size 1,024, gap 55 |
| scan | 28.13% | 6% | 5% | age 155, res 157, hits 0, size 1,024, gap 152 | age 52, res 52, hits 0, size 1,024, gap 52 |
| bursts | 19.07% | 19% | 18% | age 40, res 44, hits 0, size 1,024, gap 34 | age 103, res 411, hits 9, size 1,024, gap 21 |
| reversal | 36.30% | 95% | 11% | age 71, res 72, hits 0, size 1,024, gap 66 | age 106, res 238, hits 2, size 1,024, gap 90 |
| loop | 9.71% | 100% | 0% | age 54, res 54, hits 0, size 1,024, gap 54 | age 29, res 19,919, hits 306, size 1,024, gap 65 |
| mixed | 66.88% | 95% | 6% | age 97, res 97, hits 0, size 128, gap 93 | age 41, res 42, hits 0, size 128, gap 40 |

Examples from mixed, the traffic with the most avoidable mistakes per request:

* evicted: age 97, res 97, hits 0, size 128, gap 97; it was requested again 2,637 requests later. Also in the sample, never requested again: age 12, res 12, hits 0, size 128, gap 12.
* evicted: age 89, res 89, hits 0, size 128, gap 89; it was requested again 253 requests later. Also in the sample, never requested again: age 31, res 31, hits 0, size 128, gap 31.
* evicted: age 142, res 142, hits 0, size 128, gap 142; it was requested again 155 requests later. Also in the sample, never requested again: age 41, res 41, hits 0, size 128, gap 41.
* evicted: age 54, res 54, hits 0, size 128, gap 54; it was requested again 318 requests later. Also in the sample, never requested again: age 41, res 41, hits 0, size 128, gap 41.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
