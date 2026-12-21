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
| 19 | 30.55 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.65 | `(size + 200) * age / (hits + 1)` |
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 15 | 30.70 | 20.23 | 28.36 | 21.33 | 35.48 | 10.14 | 68.64 | `size * max(age, (3 * res + 300) / (hits + 1))` |
| 22 | 30.73 | 20.22 | 28.37 | 20.41 | 35.79 | 10.94 | 68.62 | `size * max(age, size / 25) / (min(hits, 6) + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 11 | 30.75 | 20.22 | 28.37 | 21.30 | 36.26 | 9.31 | 69.04 | `size * max(age, 100) * max(age, 100) / (hits + 1)` |
| 20 | 30.79 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 68.07 | `size * size * age / (hits + 1)` |
| 12 | 30.79 | 20.22 | 28.35 | 24.62 | 34.36 | 9.15 | 68.07 | `size * max(age, 100) / (min(hits, 6) + 1)` |
| 10 | 31.13 | 20.22 | 28.21 | 25.99 | 35.69 | 9.31 | 67.36 | `size * max(age, 100) / (hits + 1)` |
| 13 | 31.22 | 20.50 | 28.62 | 22.02 | 37.17 | 9.31 | 69.71 | `if(age > 200, size * age, size * 100 / (hits + 1))` |
| 23 | 31.23 | 20.39 | 28.48 | 19.25 | 36.88 | 13.59 | 68.75 | `size * age / (min(hits, 600 / age) + 1)` |
| 17 | 31.26 | 20.31 | 28.44 | 19.55 | 36.21 | 14.42 | 68.65 | `size * age / (min(hits, 6) + 1)` |
| 14 | 31.36 | 20.21 | 28.19 | 27.85 | 35.47 | 9.31 | 67.11 | `size * max(age + gap, 150) / (hits + 1)` |
| 18 | 31.73 | 20.43 | 28.59 | 18.88 | 36.79 | 16.50 | 69.16 | `size * age / (min(hits, 3) + 1)` |
| 21 | 33.35 | 20.54 | 28.70 | 19.11 | 38.09 | 23.62 | 70.05 | `size * age * (res + 100) / (hits + 1)` |
| 24 | 33.37 | 20.53 | 28.64 | 19.21 | 37.70 | 24.59 | 69.58 | `size * max(age, (2 * res + 60) / (hits + 1))` |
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
| 17 | `size * age / (min(hits, 6) + 1)` | mean 30.25; better on reversal, bursts | mean 31.26 | hot +0.07, scan +0.19, bursts +0.18, reversal -0.59, loop +2.43, mixed +1.86 |
| 18 | `size * age / (min(hits, 3) + 1)` | mean 30.30; better on bursts | mean 31.73 | hot +0.22, scan +0.24, bursts -5.74, reversal +2.43, loop +7.36, mixed +1.09 |
| 19 | `(size + 200) * age / (hits + 1)` | mean 30.55; better on mixed | mean 30.55 | hot +0.00, scan +0.00, bursts +0.00, reversal +0.00, loop +0.00, mixed -0.14 |
| 20 | `size * size * age / (hits + 1)` | mean 30.60; better on mixed | mean 30.79 | hot +0.00, scan +0.00, bursts +0.00, reversal +0.00, loop +0.00, mixed +1.29 |
| 21 | `size * age * (res + 100) / (hits + 1)` | mean 30.45; better on reversal, bursts | mean 33.35 | hot +0.30, scan +0.45, bursts -0.26, reversal +1.29, loop +11.63, mixed +3.26 |
| 22 | `size * max(age, size / 25) / (min(hits, 6) + 1)` | mean 30.15; better on bursts | mean 30.73 | hot -0.00, scan +0.03, bursts -4.21, reversal +1.44, loop +1.79, mixed +0.55 |
| 23 | `size * age / (min(hits, 600 / age) + 1)` | mean 30.35; better on reversal, bursts | mean 31.23 | hot +0.16, scan +0.23, bursts -0.12, reversal +0.08, loop +1.60, mixed +1.97 |
| 24 | `size * max(age, (2 * res + 60) / (hits + 1))` | mean 30.40; better on bursts | mean 33.37 | hot +0.29, scan +0.29, bursts -2.12, reversal +2.22, loop +14.45, mixed +0.94 |

## Where rule 19 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.87% | 9% | 8% | age 146, res 146, hits 0, size 1,024, gap 146 | age 55, res 55, hits 0, size 1,024, gap 55 |
| scan | 28.11% | 6% | 5% | age 146, res 147, hits 0, size 1,024, gap 144 | age 53, res 53, hits 0, size 1,024, gap 53 |
| bursts | 19.16% | 19% | 18% | age 47, res 52, hits 0, size 1,024, gap 35 | age 102, res 418, hits 10, size 1,024, gap 22 |
| reversal | 36.96% | 95% | 11% | age 77, res 79, hits 0, size 1,024, gap 69 | age 94, res 13,119, hits 126, size 1,024, gap 895 |
| loop | 12.00% | 100% | 0% | age 44, res 109, hits 1, size 1,024, gap 65 | age 17, res 9,114, hits 140, size 1,024, gap 65 |
| mixed | 66.55% | 95% | 6% | age 89, res 89, hits 0, size 128, gap 85 | age 38, res 40, hits 0, size 128, gap 37 |

Examples from mixed, the traffic with the most avoidable mistakes per request:

* evicted: age 107, res 107, hits 0, size 128, gap 107; it was requested again 2,627 requests later. Also in the sample, never requested again: age 22, res 22, hits 0, size 128, gap 22.
* evicted: age 110, res 110, hits 0, size 128, gap 110; it was requested again 83 requests later. Also in the sample, never requested again: age 30, res 30, hits 0, size 128, gap 30.
* evicted: age 96, res 96, hits 0, size 128, gap 96; it was requested again 246 requests later. Also in the sample, never requested again: age 38, res 38, hits 0, size 128, gap 38.
* evicted: age 100, res 100, hits 0, size 128, gap 100; it was requested again 2,987 requests later. Also in the sample, never requested again: age 51, res 51, hits 0, size 128, gap 51.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
