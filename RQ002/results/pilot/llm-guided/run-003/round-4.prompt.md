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
| 30 | 30.23 | 20.22 | 28.24 | 20.13 | 36.12 | 11.29 | 65.40 | `(size + 200) * age / (2 * hits + 1)` |
| 27 | 30.27 | 20.21 | 28.37 | 21.16 | 35.41 | 9.86 | 66.62 | `(size + 200) * max(age, 40) / (min(hits, 4000 / age) + 1)` |
| 29 | 30.42 | 20.22 | 28.20 | 21.80 | 36.47 | 10.29 | 65.55 | `(size + 200) * (age + 30) / (hits + 1)` |
| 25 | 30.43 | 20.23 | 28.23 | 21.58 | 36.44 | 9.91 | 66.21 | `(size + 200) * max(age, 40) / (hits + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 28 | 30.44 | 20.22 | 28.24 | 20.50 | 36.54 | 11.03 | 66.10 | `(size + 200) * (age + gap) / (hits + 1)` |
| 32 | 30.44 | 20.22 | 28.24 | 20.32 | 36.73 | 11.12 | 66.02 | `(size + 200) * (age + res / (hits + 1)) / (hits + 1)` |
| 26 | 30.52 | 20.22 | 28.37 | 21.53 | 35.31 | 9.98 | 67.73 | `(size + 200) * max(age, 40) / (min(hits, 20) + 1)` |
| 19 | 30.55 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.65 | `(size + 200) * age / (hits + 1)` |
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 15 | 30.70 | 20.23 | 28.36 | 21.33 | 35.48 | 10.14 | 68.64 | `size * max(age, (3 * res + 300) / (hits + 1))` |
| 22 | 30.73 | 20.22 | 28.37 | 20.41 | 35.79 | 10.94 | 68.62 | `size * max(age, size / 25) / (min(hits, 6) + 1)` |
| 11 | 30.75 | 20.22 | 28.37 | 21.30 | 36.26 | 9.31 | 69.04 | `size * max(age, 100) * max(age, 100) / (hits + 1)` |
| 31 | 30.76 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 67.88 | `(size + 600) * age / (hits + 1)` |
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
| 25 | `(size + 200) * max(age, 40) / (hits + 1)` | mean 30.40; better on loop, reversal | mean 30.43 | hot -0.01, scan -0.02, bursts +2.21, reversal -0.36, loop -2.09, mixed -0.44 |
| 26 | `(size + 200) * max(age, 40) / (min(hits, 20) + 1)` | mean 30.35; better on reversal, loop | mean 30.52 | hot -0.01, scan +0.12, bursts +2.16, reversal -1.49, loop -2.02, mixed +1.08 |
| 27 | `(size + 200) * max(age, 40) / (min(hits, 4000 / age) + 1)` | mean 30.40; better on reversal, loop | mean 30.27 | hot -0.02, scan +0.11, bursts +1.79, reversal -1.39, loop -2.14, mixed -0.03 |
| 28 | `(size + 200) * (age + gap) / (hits + 1)` | mean 30.50; better on loop, reversal | mean 30.44 | hot -0.01, scan -0.01, bursts +1.13, reversal -0.26, loop -0.97, mixed -0.55 |
| 29 | `(size + 200) * (age + 30) / (hits + 1)` | mean 30.42; better on loop, reversal | mean 30.42 | hot -0.01, scan -0.06, bursts +2.43, reversal -0.33, loop -1.70, mixed -1.11 |
| 30 | `(size + 200) * age / (2 * hits + 1)` | mean 30.55; better on mixed, loop | mean 30.23 | hot -0.01, scan -0.02, bursts +0.76, reversal -0.68, loop -0.71, mixed -1.26 |
| 31 | `(size + 600) * age / (hits + 1)` | mean 30.53; better on mixed | mean 30.76 | hot +0.00, scan +0.00, bursts +0.00, reversal +0.00, loop +0.00, mixed +1.23 |
| 32 | `(size + 200) * (age + res / (hits + 1)) / (hits + 1)` | mean 30.60; better on loop, reversal | mean 30.44 | hot -0.01, scan -0.01, bursts +0.96, reversal -0.07, loop -0.87, mixed -0.64 |

## Where rule 30 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.87% | 9% | 8% | age 146, res 146, hits 0, size 1,024, gap 146 | age 55, res 55, hits 0, size 1,024, gap 55 |
| scan | 28.11% | 6% | 5% | age 148, res 148, hits 0, size 1,024, gap 144 | age 52, res 52, hits 0, size 1,024, gap 52 |
| bursts | 19.96% | 23% | 21% | age 40, res 42, hits 0, size 1,024, gap 31 | age 123, res 436, hits 10, size 1,024, gap 24 |
| reversal | 36.34% | 95% | 12% | age 70, res 71, hits 0, size 1,024, gap 64 | age 313, res 13,962, hits 232, size 1,024, gap 895 |
| loop | 11.29% | 100% | 0% | age 50, res 152, hits 2, size 1,024, gap 65 | age 12, res 15,898, hits 244, size 1,024, gap 65 |
| mixed | 65.39% | 95% | 6% | age 74, res 74, hits 0, size 128, gap 71 | age 29, res 31, hits 0, size 128, gap 29 |

Examples from bursts, the traffic with the most avoidable mistakes per request:

* evicted: age 140, res 140, hits 0, size 1,024, gap 140; it was requested again 17,294 requests later. Also in the sample, never requested again: age 26, res 26, hits 0, size 1,024, gap 26.
* evicted: age 188, res 188, hits 0, size 1,024, gap 188; it was requested again 2,887 requests later. Also in the sample, never requested again: age 173, res 173, hits 0, size 1,024, gap 173.
* evicted: age 13, res 13, hits 0, size 1,024, gap 13; it was requested again 60 requests later. Also in the sample, never requested again: age 77, res 311, hits 3, size 1,024, gap 44.
* evicted: age 59, res 203, hits 2, size 1,024, gap 88; it was requested again 11 requests later. Also in the sample, never requested again: age 38, res 334, hits 5, size 1,024, gap 186.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
