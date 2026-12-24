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
| 12 | 30.49 | 20.22 | 28.24 | 20.50 | 36.54 | 11.03 | 66.39 | `(age + gap) * size / (hits + 1)` |
| 10 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `age * size / (hits + 1)` |
| 15 | 30.79 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 68.07 | `age * size * size / (hits + 1)` |
| 14 | 30.90 | 20.23 | 28.20 | 23.99 | 35.75 | 10.08 | 67.12 | `(age + 64) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 16 | 30.91 | 20.22 | 28.21 | 25.01 | 37.10 | 10.90 | 64.04 | `age * size / (hits * hits + 1)` |
| 13 | 30.94 | 20.23 | 28.42 | 24.14 | 34.81 | 9.31 | 68.75 | `if(age > 400, age * size, size / (hits + 1))` |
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
| 9 | `age / (hits + 1)` | mean 33.50; better on bursts | mean 32.12 | hot +0.00, scan +0.02, bursts -17.76, reversal -1.77, loop +2.69, mixed +2.34 |
| 10 | `age * size / (hits + 1)` | mean 30.70; better on mixed, bursts | mean 30.57 | hot +0.00, scan +0.02, bursts -17.76, reversal -1.77, loop +2.69, mixed -6.96 |
| 11 | `age * age * size / (hits + 1)` | mean 31.50; better on bursts, reversal | mean 31.97 | hot +0.05, scan +0.24, bursts -18.80, reversal -1.06, loop +5.96, mixed -1.77 |
| 12 | `(age + gap) * size / (hits + 1)` | mean 31.00; better on reversal, mixed | mean 30.49 | hot -2.77, scan -2.67, bursts +1.59, reversal -3.66, loop -25.95, mixed -15.65 |
| 13 | `if(age > 400, age * size, size / (hits + 1))` | mean 30.50; better on bursts | mean 30.94 | hot +0.00, scan +0.19, bursts -12.99, reversal -3.76, loop +0.00, mixed -5.00 |
| 14 | `(age + 64) * size / (hits + 1)` | mean 30.20; better on loop, bursts | mean 30.90 | hot +0.00, scan -0.03, bursts -13.13, reversal -2.83, loop +0.78, mixed -6.63 |
| 15 | `age * size * size / (hits + 1)` | mean 31.00; better on mixed | mean 30.79 | hot -14.33, scan -12.79, bursts -9.76, reversal -9.00, loop +2.63, mixed -4.79 |
| 16 | `age * size / (hits * hits + 1)` | mean 31.00; better on hot, scan | mean 30.91 | hot -0.01, scan -0.02, bursts -12.11, reversal -1.48, loop +1.59, mixed -9.71 |

## Where rule 12 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.85% | 9% | 8% | age 148, res 149, hits 0, size 1,024, gap 148 | age 60, res 60, hits 0, size 1,024, gap 60 |
| scan | 28.13% | 6% | 5% | age 154, res 154, hits 0, size 1,024, gap 151 | age 60, res 60, hits 0, size 1,024, gap 60 |
| bursts | 20.14% | 23% | 22% | age 39, res 48, hits 0, size 1,024, gap 35 | age 131, res 442, hits 10, size 1,024, gap 21 |
| reversal | 36.88% | 95% | 13% | age 72, res 74, hits 0, size 1,024, gap 66 | age 444, res 14,258, hits 232, size 1,024, gap 895 |
| loop | 11.03% | 100% | 0% | age 44, res 76, hits 0, size 1,024, gap 64 | age 20, res 19,910, hits 306, size 1,024, gap 65 |
| mixed | 66.70% | 95% | 6% | age 97, res 97, hits 0, size 128, gap 92 | age 39, res 43, hits 0, size 128, gap 39 |

Examples from reversal, the traffic with the most avoidable mistakes per request:

* evicted: age 88, res 88, hits 0, size 1,024, gap 88; it was requested again 2,669 requests later. Also in the sample, never requested again: age 3, res 24, hits 1, size 1,024, gap 21.
* evicted: age 43, res 43, hits 0, size 1,024, gap 43; it was requested again 546 requests later. Also in the sample, never requested again: age 41, res 62, hits 1, size 1,024, gap 21.
* evicted: age 99, res 99, hits 0, size 1,024, gap 99; it was requested again 856 requests later. Also in the sample, never requested again: age 48, res 69, hits 1, size 1,024, gap 21.
* evicted: age 50, res 50, hits 0, size 1,024, gap 50; it was requested again 95 requests later. Also in the sample, never requested again: age 57, res 78, hits 1, size 1,024, gap 21.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
