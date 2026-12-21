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
| 29 | 29.97 | 20.23 | 28.37 | 19.11 | 35.18 | 11.12 | 65.83 | `size * age * max(1, age * hits / res) / if(hits, hits * min(hits, 4) + 3, 1)` |
| 28 | 30.11 | 20.22 | 28.22 | 20.27 | 36.25 | 10.95 | 64.78 | `size * age * max(1, age * hits / res) / if(hits, hits * hits + 3, 1)` |
| 17 | 30.14 | 20.23 | 28.25 | 19.27 | 36.32 | 9.71 | 67.07 | `size * max(age, gap - age) / if(hits, hits + 3, 1)` |
| 22 | 30.16 | 20.21 | 28.23 | 20.12 | 36.10 | 10.60 | 65.72 | `size * (age + gap) / if(hits, hits + 3, 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 19 | 30.17 | 20.23 | 28.22 | 20.64 | 36.56 | 10.90 | 64.47 | `size * age * max(1, age * hits / res) / (hits * hits + 1)` |
| 30 | 30.18 | 20.22 | 28.23 | 19.75 | 36.22 | 10.89 | 65.77 | `size * (age + res / (hits + 1)) / if(hits, hits + 3, 1)` |
| 26 | 30.21 | 20.21 | 28.21 | 22.18 | 35.85 | 10.15 | 64.69 | `size * (age + gap) / if(hits, hits * min(hits, 3) + 3, 1)` |
| 27 | 30.28 | 20.21 | 28.20 | 21.90 | 36.24 | 9.40 | 65.75 | `size * max(age, gap + gap - age) / if(hits, hits * min(hits, 3) + 3, 1)` |
| 16 | 30.32 | 20.23 | 28.24 | 18.98 | 36.12 | 12.21 | 66.14 | `size * age / if(hits, hits + 3, 1)` |
| 23 | 30.34 | 20.23 | 28.24 | 18.98 | 36.12 | 12.21 | 66.29 | `(size + 200) * age / if(hits, hits + 3, 1)` |
| 21 | 30.35 | 20.24 | 28.36 | 19.26 | 35.38 | 12.37 | 66.51 | `size * age / if(hits, hits * min(1, 2000 / res) + 3, 1)` |
| 18 | 30.43 | 20.23 | 28.36 | 18.32 | 35.90 | 12.21 | 67.58 | `size * age * if(age * hits > 3 * res, 4, 1) / if(hits, hits + 3, 1)` |
| 31 | 30.45 | 20.23 | 28.21 | 22.93 | 36.45 | 10.95 | 63.95 | `size * age * max(1, age / 300) / if(hits, hits * hits + 3, 1)` |
| 14 | 30.45 | 20.23 | 28.26 | 19.75 | 36.73 | 10.14 | 67.60 | `size * max(age, gap - age) / (hits + 1)` |
| 20 | 30.51 | 20.23 | 28.19 | 19.41 | 37.59 | 11.74 | 65.89 | `size * age / if(hits, hits * max(1, hits / 8) + 3, 1)` |
| 32 | 30.57 | 20.22 | 28.20 | 22.14 | 35.36 | 10.34 | 67.15 | `size * (age + 40) / if(hits, hits + 3, 1)` |
| 25 | 30.57 | 20.23 | 28.23 | 19.89 | 37.08 | 9.51 | 68.50 | `size * max(age, gap + gap - age) / if(hits, hits + 3, 1)` |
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
| 25 | `size * max(age, gap + gap - age) / if(hits, hits + 3, 1)` | mean 29.95; better on loop, mixed | mean 30.57 | hot -0.00, scan -0.02, bursts +0.62, reversal +0.76, loop -0.21, mixed +1.43 |
| 26 | `size * (age + gap) / if(hits, hits * min(hits, 3) + 3, 1)` | mean 29.95; better on mixed | mean 30.21 | hot +0.00, scan -0.02, bursts +2.06, reversal -0.25, loop -0.45, mixed -1.04 |
| 27 | `size * max(age, gap + gap - age) / if(hits, hits * min(hits, 3) + 3, 1)` | mean 29.85; better on loop, mixed | mean 30.28 | hot -0.03, scan -0.04, bursts +2.62, reversal -0.08, loop -0.31, mixed -1.32 |
| 28 | `size * age * max(1, age * hits / res) / if(hits, hits * hits + 3, 1)` | mean 30.00; better on loop, reversal | mean 30.11 | hot -0.01, scan -0.01, bursts -0.37, reversal -0.30, loop +0.05, mixed +0.32 |
| 29 | `size * age * max(1, age * hits / res) / if(hits, hits * min(hits, 4) + 3, 1)` | mean 29.95; better on bursts, reversal | mean 29.97 | hot -0.00, scan +0.15, bursts -1.52, reversal -1.38, loop +0.22, mixed +1.36 |
| 30 | `size * (age + res / (hits + 1)) / if(hits, hits + 3, 1)` | mean 30.10; better on mixed | mean 30.18 | hot +0.01, scan +0.00, bursts -0.36, reversal +0.12, loop +0.29, mixed +0.05 |
| 31 | `size * age * max(1, age / 300) / if(hits, hits * hits + 3, 1)` | mean 30.10; better on bursts, loop | mean 30.45 | hot -0.00, scan -0.01, bursts +2.29, reversal -0.11, loop +0.05, mixed -0.52 |
| 32 | `size * (age + 40) / if(hits, hits + 3, 1)` | mean 30.15; better on loop, mixed | mean 30.57 | hot -0.01, scan -0.04, bursts +3.16, reversal -0.75, loop -1.87, mixed +1.00 |

## Where rule 29 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.91% | 9% | 8% | age 145, res 145, hits 0, size 1,024, gap 145 | age 58, res 58, hits 0, size 1,024, gap 58 |
| scan | 28.24% | 6% | 6% | age 157, res 157, hits 0, size 1,024, gap 139 | age 48, res 48, hits 0, size 1,024, gap 48 |
| bursts | 18.86% | 18% | 17% | age 40, res 41, hits 0, size 1,024, gap 33 | age 96, res 407, hits 9, size 1,024, gap 23 |
| reversal | 35.30% | 95% | 6% | age 83, res 83, hits 0, size 1,024, gap 74 | age 30, res 34, hits 0, size 1,024, gap 28 |
| loop | 11.12% | 100% | 0% | age 55, res 189, hits 2, size 1,024, gap 65 | age 8, res 19,613, hits 302, size 1,024, gap 65 |
| mixed | 65.87% | 95% | 6% | age 87, res 87, hits 0, size 128, gap 82 | age 37, res 38, hits 0, size 128, gap 34 |

Examples from mixed, the traffic with the most avoidable mistakes per request:

* evicted: age 90, res 90, hits 0, size 128, gap 90; it was requested again 1,461 requests later. Also in the sample, never requested again: age 2, res 2, hits 0, size 128, gap 2.
* evicted: age 136, res 136, hits 0, size 128, gap 136; it was requested again 3,311 requests later. Also in the sample, never requested again: age 21, res 21, hits 0, size 128, gap 21.
* evicted: age 84, res 84, hits 0, size 128, gap 84; it was requested again 258 requests later. Also in the sample, never requested again: age 26, res 26, hits 0, size 128, gap 26.
* evicted: age 94, res 94, hits 0, size 128, gap 94; it was requested again 178 requests later. Also in the sample, never requested again: age 58, res 58, hits 0, size 128, gap 58.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
