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
| 17 | 30.39 | 20.22 | 28.36 | 20.23 | 35.57 | 11.03 | 66.96 | `if(age > 400, age * size, (age + gap) * size / (hits + 1))` |
| 12 | 30.49 | 20.22 | 28.24 | 20.50 | 36.54 | 11.03 | 66.39 | `(age + gap) * size / (hits + 1)` |
| 22 | 30.55 | 20.25 | 28.26 | 19.82 | 37.05 | 10.72 | 67.19 | `max(age, gap) * size / (hits + 1)` |
| 10 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 15 | 30.79 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 68.07 | `age * size * size / (hits + 1)` |
| 20 | 30.88 | 20.21 | 28.34 | 24.64 | 34.61 | 11.66 | 65.81 | `(age + gap) * size / (min(hits * hits, 30) + 1)` |
| 14 | 30.90 | 20.23 | 28.20 | 23.99 | 35.75 | 10.08 | 67.12 | `(age + 64) * size / (hits + 1)` |
| 18 | 30.90 | 20.28 | 28.40 | 21.33 | 35.44 | 11.92 | 68.01 | `(age + gap) * size / (min(hits, 8) + 1)` |
| 24 | 30.91 | 20.21 | 28.21 | 22.65 | 36.50 | 10.24 | 67.62 | `(age + gap + 32) * size / (hits + 1)` |
| 16 | 30.91 | 20.22 | 28.21 | 25.01 | 37.10 | 10.90 | 64.04 | `age * size / (hits * hits + 1)` |
| 13 | 30.94 | 20.23 | 28.42 | 24.14 | 34.81 | 9.31 | 68.75 | `if(age > 400, age * size, size / (hits + 1))` |
| 21 | 31.12 | 20.24 | 28.26 | 19.98 | 37.45 | 11.74 | 69.07 | `(age + if(hits, gap, 0)) * size / (hits + 1)` |
| 19 | 31.32 | 20.23 | 28.21 | 27.66 | 37.25 | 10.59 | 64.01 | `(age + gap) * size / (hits * hits + 1)` |
| 23 | 31.56 | 20.25 | 28.27 | 20.37 | 36.86 | 15.44 | 68.19 | `(age + gap + res / 8) * size / (hits + 1)` |
| 11 | 31.97 | 20.28 | 28.47 | 18.33 | 37.51 | 15.27 | 71.98 | `age * age * size / (hits + 1)` |
| 9 | 32.12 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 76.09 | `age / (hits + 1)` |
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
| 17 | `if(age > 400, age * size, (age + gap) * size / (hits + 1))` | mean 30.00; better on reversal, bursts | mean 30.39 | hot -0.00, scan +0.12, bursts -0.27, reversal -0.98, loop +0.00, mixed +0.56 |
| 18 | `(age + gap) * size / (min(hits, 8) + 1)` | mean 30.00; better on reversal, bursts | mean 30.90 | hot +0.06, scan +0.16, bursts +0.83, reversal -1.11, loop +0.90, mixed +1.62 |
| 19 | `(age + gap) * size / (hits * hits + 1)` | mean 30.40; better on mixed | mean 31.32 | hot +0.00, scan -0.03, bursts +7.17, reversal +0.71, loop -0.44, mixed -2.38 |
| 20 | `(age + gap) * size / (min(hits * hits, 30) + 1)` | mean 29.70; better on mixed, reversal | mean 30.88 | hot -0.01, scan +0.10, bursts +4.15, reversal -1.93, loop +0.64, mixed -0.58 |
| 21 | `(age + if(hits, gap, 0)) * size / (hits + 1)` | mean 30.30; better on bursts | mean 31.12 | hot +0.02, scan +0.02, bursts -0.51, reversal +0.91, loop +0.72, mixed +2.67 |
| 22 | `max(age, gap) * size / (hits + 1)` | mean 30.60; better on loop | mean 30.55 | hot +0.03, scan +0.02, bursts -0.68, reversal +0.51, loop -0.30, mixed +0.80 |
| 23 | `(age + gap + res / 8) * size / (hits + 1)` | mean 30.30; better on reversal | mean 31.56 | hot +0.02, scan +0.03, bursts -0.12, reversal +0.32, loop +4.42, mixed +1.80 |
| 24 | `(age + gap + 32) * size / (hits + 1)` | mean 30.50; better on loop | mean 30.91 | hot -0.01, scan -0.02, bursts +2.15, reversal -0.04, loop -0.78, mixed +1.22 |

## Where rule 17 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.84% | 9% | 8% | age 150, res 151, hits 0, size 1,024, gap 150 | age 62, res 62, hits 0, size 1,024, gap 62 |
| scan | 28.20% | 6% | 5% | age 158, res 158, hits 0, size 1,024, gap 141 | age 51, res 51, hits 0, size 1,024, gap 51 |
| bursts | 19.75% | 22% | 21% | age 40, res 55, hits 0, size 1,024, gap 37 | age 123, res 434, hits 10, size 1,024, gap 21 |
| reversal | 35.70% | 95% | 7% | age 87, res 88, hits 0, size 1,024, gap 79 | age 37, res 41, hits 0, size 1,024, gap 36 |
| loop | 11.03% | 100% | 0% | age 44, res 76, hits 0, size 1,024, gap 64 | age 20, res 19,910, hits 306, size 1,024, gap 65 |
| mixed | 67.22% | 95% | 7% | age 102, res 102, hits 0, size 128, gap 97 | age 43, res 46, hits 0, size 128, gap 40 |

Examples from mixed, the traffic with the most avoidable mistakes per request:

* evicted: age 151, res 151, hits 0, size 128, gap 151; it was requested again 3,296 requests later. Also in the sample, never requested again: age 36, res 36, hits 0, size 128, gap 36.
* evicted: age 169, res 169, hits 0, size 128, gap 169; it was requested again 87 requests later. Also in the sample, never requested again: age 36, res 36, hits 0, size 128, gap 36.
* evicted: age 100, res 100, hits 0, size 128, gap 100; it was requested again 272 requests later. Also in the sample, never requested again: age 87, res 87, hits 0, size 128, gap 87.
* evicted: age 402, res 407, hits 1, size 128, gap 5; it was requested again 458 requests later. Also in the sample, never requested again: age 111, res 111, hits 0, size 128, gap 111.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
