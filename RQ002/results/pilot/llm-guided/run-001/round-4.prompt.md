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
| 28 | 30.33 | 20.33 | 28.44 | 22.02 | 35.72 | 10.59 | 64.88 | `if(age > 8 * gap + 100, age * size, (age + gap) * size / (hits * hits + 1))` |
| 29 | 30.34 | 20.23 | 28.39 | 18.89 | 36.42 | 11.03 | 67.06 | `(age + gap) * size / (hits + 1) * max(1, age / (gap + 50))` |
| 17 | 30.39 | 20.22 | 28.36 | 20.23 | 35.57 | 11.03 | 66.96 | `if(age > 400, age * size, (age + gap) * size / (hits + 1))` |
| 25 | 30.43 | 20.21 | 28.37 | 20.10 | 35.51 | 11.03 | 67.38 | `if(age * size > 400000, age * size, (age + gap) * size / (hits + 1))` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 12 | 30.49 | 20.22 | 28.24 | 20.50 | 36.54 | 11.03 | 66.39 | `(age + gap) * size / (hits + 1)` |
| 27 | 30.50 | 20.34 | 28.48 | 19.84 | 36.01 | 11.03 | 67.32 | `if(age > 8 * gap + 100, age * size, (age + gap) * size / (hits + 1))` |
| 26 | 30.54 | 20.35 | 28.49 | 20.60 | 36.93 | 10.59 | 66.29 | `if(age * size > 200000, age * size, (age + gap) * size / (hits * hits + 1))` |
| 22 | 30.55 | 20.25 | 28.26 | 19.82 | 37.05 | 10.72 | 67.19 | `max(age, gap) * size / (hits + 1)` |
| 30 | 30.55 | 20.25 | 28.38 | 19.77 | 36.08 | 10.72 | 68.12 | `if(age > 400, age * size, max(age, gap) * size / (hits + 1))` |
| 10 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `age * size / (hits + 1)` |
| 31 | 30.75 | 20.22 | 28.24 | 20.50 | 36.54 | 11.03 | 67.99 | `(age + gap) * (size + 1000) / (hits + 1)` |
| 15 | 30.79 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 68.07 | `age * size * size / (hits + 1)` |
| 32 | 30.82 | 20.22 | 28.21 | 22.68 | 37.44 | 10.90 | 65.48 | `(age + gap) * size / (hits + hits * hits / 8 + 1)` |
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
| 25 | `if(age * size > 400000, age * size, (age + gap) * size / (hits + 1))` | mean 30.10; better on mixed | mean 30.43 | hot -0.01, scan +0.00, bursts -0.13, reversal -0.05, loop +0.00, mixed +0.43 |
| 26 | `if(age * size > 200000, age * size, (age + gap) * size / (hits * hits + 1))` | mean 29.80; better on mixed, bursts | mean 30.54 | hot +0.13, scan +0.13, bursts +0.37, reversal +1.37, loop -0.44, mixed -0.67 |
| 27 | `if(age > 8 * gap + 100, age * size, (age + gap) * size / (hits + 1))` | mean 30.00; better on bursts, mixed | mean 30.50 | hot +0.12, scan +0.11, bursts -0.39, reversal +0.45, loop +0.00, mixed +0.37 |
| 28 | `if(age > 8 * gap + 100, age * size, (age + gap) * size / (hits * hits + 1))` | mean 29.80; better on mixed, bursts | mean 30.33 | hot +0.11, scan +0.08, bursts +1.79, reversal +0.15, loop -0.44, mixed -2.08 |
| 29 | `(age + gap) * size / (hits + 1) * max(1, age / (gap + 50))` | mean 30.00; better on bursts, reversal | mean 30.34 | hot +0.00, scan +0.15, bursts -1.60, reversal -0.12, loop +0.00, mixed +0.67 |
| 30 | `if(age > 400, age * size, max(age, gap) * size / (hits + 1))` | mean 30.30; better on reversal | mean 30.55 | hot +0.03, scan +0.02, bursts -0.46, reversal +0.51, loop -0.30, mixed +1.16 |
| 31 | `(age + gap) * (size + 1000) / (hits + 1)` | mean 30.40; better on mixed | mean 30.75 | hot +0.00, scan +0.00, bursts +0.00, reversal +0.00, loop +0.00, mixed +1.60 |
| 32 | `(age + gap) * size / (hits + hits * hits / 8 + 1)` | mean 30.40; better on mixed | mean 30.82 | hot -0.00, scan -0.03, bursts +2.18, reversal +0.90, loop -0.13, mixed -0.91 |

## Where rule 28 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.98% | 10% | 9% | age 148, res 153, hits 0, size 1,024, gap 141 | age 57, res 57, hits 0, size 1,024, gap 57 |
| scan | 28.31% | 6% | 6% | age 159, res 162, hits 0, size 1,024, gap 137 | age 56, res 56, hits 0, size 1,024, gap 56 |
| bursts | 21.57% | 28% | 28% | age 33, res 42, hits 0, size 1,024, gap 28 | age 119, res 424, hits 9, size 1,024, gap 33 |
| reversal | 35.77% | 95% | 8% | age 76, res 77, hits 0, size 1,024, gap 67 | age 44, res 47, hits 0, size 1,024, gap 41 |
| loop | 10.59% | 100% | 0% | age 38, res 103, hits 1, size 1,024, gap 65 | age 24, res 9,644, hits 148, size 1,024, gap 65 |
| mixed | 64.28% | 95% | 7% | age 77, res 77, hits 0, size 128, gap 72 | age 31, res 32, hits 0, size 128, gap 29 |

Examples from bursts, the traffic with the most avoidable mistakes per request:

* evicted: age 140, res 140, hits 0, size 1,024, gap 140; it was requested again 17,294 requests later. Also in the sample, never requested again: age 26, res 26, hits 0, size 1,024, gap 26.
* evicted: age 188, res 188, hits 0, size 1,024, gap 188; it was requested again 2,887 requests later. Also in the sample, never requested again: age 173, res 173, hits 0, size 1,024, gap 173.
* evicted: age 172, res 196, hits 2, size 1,024, gap 6; it was requested again 27 requests later. Also in the sample, never requested again: age 81, res 81, hits 0, size 1,024, gap 81.
* evicted: age 58, res 202, hits 2, size 1,024, gap 88; it was requested again 12 requests later. Also in the sample, never requested again: age 14, res 14, hits 0, size 1,024, gap 14.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
