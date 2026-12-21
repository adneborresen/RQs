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
| 9 | 30.57 | 20.23 | 28.25 | 19.37 | 36.80 | 12.00 | 66.79 | `size * age / (hits + 1)` |
| 15 | 30.70 | 20.23 | 28.36 | 21.33 | 35.48 | 10.14 | 68.64 | `size * max(age, (3 * res + 300) / (hits + 1))` |
| 11 | 30.75 | 20.22 | 28.37 | 21.30 | 36.26 | 9.31 | 69.04 | `size * max(age, 100) * max(age, 100) / (hits + 1)` |
| 12 | 30.79 | 20.22 | 28.35 | 24.62 | 34.36 | 9.15 | 68.07 | `size * max(age, 100) / (min(hits, 6) + 1)` |

## All other distinct rules tried

| id | mean | hot | scan | bursts | reversal | loop | mixed | rule |
|---|---|---|---|---|---|---|---|---|
| 10 | 31.13 | 20.22 | 28.21 | 25.99 | 35.69 | 9.31 | 67.36 | `size * max(age, 100) / (hits + 1)` |
| 13 | 31.22 | 20.50 | 28.62 | 22.02 | 37.17 | 9.31 | 69.71 | `if(age > 200, size * age, size * 100 / (hits + 1))` |
| 14 | 31.36 | 20.21 | 28.19 | 27.85 | 35.47 | 9.31 | 67.11 | `size * max(age + gap, 150) / (hits + 1)` |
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
| 9 | `size * age / (hits + 1)` | mean 33.00; better on bursts, mixed | mean 30.57 | hot +0.00, scan +0.02, bursts -17.76, reversal -1.77, loop +2.69, mixed -6.96 |
| 10 | `size * max(age, 100) / (hits + 1)` | mean 30.50; better on bursts, mixed | mean 31.13 | hot -0.01, scan -0.02, bursts -11.13, reversal -2.88, loop +0.00, mixed -6.39 |
| 11 | `size * max(age, 100) * max(age, 100) / (hits + 1)` | mean 29.90; better on bursts, reversal | mean 30.75 | hot -0.01, scan +0.14, bursts -15.83, reversal -2.31, loop +0.00, mixed -4.71 |
| 12 | `size * max(age, 100) / (min(hits, 6) + 1)` | mean 30.30; better on bursts, reversal | mean 30.79 | hot -0.01, scan +0.11, bursts -12.50, reversal -4.22, loop -0.16, mixed -5.68 |
| 13 | `if(age > 200, size * age, size * 100 / (hits + 1))` | mean 30.60; better on bursts, mixed | mean 31.22 | hot +0.27, scan +0.39, bursts -15.10, reversal -1.40, loop +0.00, mixed -4.04 |
| 14 | `size * max(age + gap, 150) / (hits + 1)` | mean 30.70; better on bursts, mixed | mean 31.36 | hot -0.02, scan -0.04, bursts -9.27, reversal -3.10, loop +0.00, mixed -6.64 |
| 15 | `size * max(age, (3 * res + 300) / (hits + 1))` | mean 30.20; better on bursts, reversal | mean 30.70 | hot +0.00, scan +0.12, bursts -15.80, reversal -3.10, loop +0.83, mixed -5.11 |
| 16 | `size * size * max(age, 100) / (hits + 1)` | mean 30.60; better on mixed, bursts | wasted: same decisions as #10 | - |

## Where rule 9 still fails

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| hot | 19.87% | 9% | 8% | age 146, res 146, hits 0, size 1,024, gap 146 | age 55, res 55, hits 0, size 1,024, gap 55 |
| scan | 28.11% | 6% | 5% | age 146, res 147, hits 0, size 1,024, gap 144 | age 53, res 53, hits 0, size 1,024, gap 53 |
| bursts | 19.16% | 19% | 18% | age 47, res 52, hits 0, size 1,024, gap 35 | age 102, res 418, hits 10, size 1,024, gap 22 |
| reversal | 36.96% | 95% | 11% | age 77, res 79, hits 0, size 1,024, gap 69 | age 94, res 13,119, hits 126, size 1,024, gap 895 |
| loop | 12.00% | 100% | 0% | age 44, res 109, hits 1, size 1,024, gap 65 | age 17, res 9,114, hits 140, size 1,024, gap 65 |
| mixed | 67.73% | 96% | 6% | age 102, res 102, hits 0, size 128, gap 96 | age 43, res 44, hits 0, size 128, gap 42 |

Examples from mixed, the traffic with the most avoidable mistakes per request:

* evicted: age 83, res 83, hits 0, size 128, gap 83; it was requested again 4,165 requests later. Also in the sample, never requested again: age 26, res 26, hits 0, size 128, gap 26.
* evicted: age 187, res 187, hits 0, size 128, gap 187; it was requested again 1,975 requests later. Also in the sample, never requested again: age 43, res 43, hits 0, size 128, gap 43.
* evicted: age 108, res 108, hits 0, size 128, gap 108; it was requested again 71 requests later. Also in the sample, never requested again: age 2, res 2, hits 0, size 128, gap 2.
* evicted: age 101, res 101, hits 0, size 128, gap 101; it was requested again 5,178 requests later. Also in the sample, never requested again: age 28, res 28, hits 0, size 128, gap 28.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
