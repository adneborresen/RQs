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
| 16 | 30.32 | 20.23 | 28.24 | 18.98 | 36.12 | 12.21 | 66.14 | `size * age / if(hits, hits + 3, 1)` |
| 14 | 30.45 | 20.23 | 28.26 | 19.75 | 36.73 | 10.14 | 67.60 | `size * max(age, gap - age) / (hits + 1)` |
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 13 | 30.91 | 20.22 | 28.21 | 25.01 | 37.10 | 10.90 | 64.04 | `size * age / (hits * hits + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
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
| 9 | `size * age / (hits + 1)` | mean 31.00; better on bursts, mixed | mean 30.57 | hot +0.00, scan +0.02, bursts -17.76, reversal -1.77, loop +2.69, mixed -6.96 |
| 10 | `size * res / (hits + 1)` | mean 32.00; better on bursts, mixed | mean 34.69 | hot +0.53, scan +0.66, bursts -15.90, reversal +0.29, loop +18.51, mixed -3.14 |
| 11 | `size * age / (min(hits, 5) + 1)` | mean 31.20; better on mixed, loop | mean 31.32 | hot -2.67, scan -2.43, bursts +0.61, reversal -3.99, loop -22.27, mixed -13.36 |
| 12 | `size * (age + res / (hits + 1))` | mean 31.50; better on mixed, hot | mean 36.09 | hot -1.24, scan -1.22, bursts -0.09, reversal -0.87, loop -1.26, mixed -10.82 |
| 13 | `size * age / (hits * hits + 1)` | mean 31.50; better on mixed, bursts | mean 30.91 | hot -0.01, scan -0.02, bursts -12.11, reversal -1.48, loop +1.59, mixed -9.71 |
| 14 | `size * max(age, gap - age) / (hits + 1)` | mean 31.00; better on mixed, bursts, loop | mean 30.45 | hot -3.03, scan -3.00, bursts -26.37, reversal -5.24, loop +0.78, mixed -14.88 |
| 15 | `size * max(age / 300, 1 / (hits + 1))` | mean 31.80; better on bursts, mixed | mean 30.92 | hot +0.02, scan +0.23, bursts -15.69, reversal -2.78, loop +1.08, mixed -4.57 |
| 16 | `size * age / if(hits, hits + 3, 1)` | mean 30.80; better on mixed, hot, scan | mean 30.32 | hot -2.76, scan -2.67, bursts +0.07, reversal -4.09, loop -24.77, mixed -15.90 |

## Where rule 16 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.89% | 9% | 8% | age 146, res 147, hits 0, size 1,024, gap 146 | age 55, res 55, hits 0, size 1,024, gap 55 |
| scan | 28.12% | 6% | 5% | age 145, res 145, hits 0, size 1,024, gap 140 | age 51, res 51, hits 0, size 1,024, gap 51 |
| bursts | 18.70% | 17% | 16% | age 40, res 41, hits 0, size 1,024, gap 34 | age 98, res 411, hits 9, size 1,024, gap 23 |
| reversal | 36.32% | 95% | 11% | age 74, res 74, hits 0, size 1,024, gap 66 | age 141, res 13,230, hits 232, size 1,024, gap 344 |
| loop | 12.21% | 100% | 0% | age 56, res 88, hits 0, size 1,024, gap 60 | age 4, res 524, hits 8, size 1,024, gap 35 |
| mixed | 66.66% | 95% | 6% | age 91, res 91, hits 0, size 128, gap 88 | age 41, res 42, hits 0, size 128, gap 39 |

Examples from reversal, the traffic with the most avoidable mistakes per request:

* evicted: age 175, res 183, hits 1, size 1,024, gap 8; it was requested again 811 requests later. Also in the sample, never requested again: age 7, res 28, hits 1, size 1,024, gap 21.
* evicted: age 51, res 51, hits 0, size 1,024, gap 51; it was requested again 2,888 requests later. Also in the sample, never requested again: age 60, res 81, hits 1, size 1,024, gap 21.
* evicted: age 117, res 117, hits 0, size 1,024, gap 117; it was requested again 4,938 requests later. Also in the sample, never requested again: age 102, res 123, hits 1, size 1,024, gap 21.
* evicted: age 82, res 82, hits 0, size 1,024, gap 82; it was requested again 427 requests later. Also in the sample, never requested again: age 106, res 127, hits 1, size 1,024, gap 21.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
