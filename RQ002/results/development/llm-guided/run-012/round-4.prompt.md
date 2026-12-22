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

Reads from 9 production key-value caches, 2,000,000 requests each, replayed at three cache sizes.
The score is the mean miss ratio over all 27 replays, counted after a warm-up. First-time reads miss
under every rule.

| trace | distinct objects | first-time reads | objects read once | reads to top 1% of objects | requests between reads of the same object (median / 90%) | object size in bytes (10% / 50% / 90% / 99%) | objects that fit (three cache sizes) |
|---|---|---|---|---|---|---|---|
| A | 1,410,132 | 70% | 75% | 6% | 259 / 1,230 | 50 / 50 / 5,576 / 23,292 | 3,514 / 17,569 / 35,137 |
| B | 1,070,263 | 47% | 65% | 9% | 166,491 / 573,816 | 89 / 143 / 170 / 185 | 3,031 / 15,156 / 30,312 |
| C | 39,151 | 2% | 80% | 98% | 1 / 16 | 84 / 94 / 94 / 94 | 86 / 430 / 861 |
| D | 220,835 | 11% | 3% | 20% | 954 / 1,208 | 221 / 342 / 1,728 / 12,565 | 619 / 3,097 / 6,193 |
| E | 232,362 | 10% | 52% | 46% | 183 / 96,356 | 95 / 262 / 1,381 / 3,307 | 838 / 4,188 / 8,376 |
| F | 85,272 | 3% | 48% | 79% | 146 / 13,323 | 23 / 723 / 3,020 / 7,605 | 331 / 1,653 / 3,306 |
| G | 446,357 | 15% | 45% | 47% | 1,738 / 567,453 | 34 / 44 / 132 / 7,288 | 1,382 / 6,912 / 13,825 |
| H | 106,599 | 3% | 16% | 20% | 2,121 / 120,189 | 44 / 110 / 15,703 / 55,787 | 692 / 3,461 / 6,923 |
| I | 40,064 | 1% | 20% | 70% | 180 / 17,820 | 44 / 136 / 520 / 711 | 200 / 998 / 1,995 |


## The four best rules so far (miss ratio in percent, lower is better)

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 39.58 | 70.44 | 86.77 | 2.34 | 19.82 | 30.14 | 15.54 | 51.11 | 53.69 | 26.38 | `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)` |
| 31 | 39.60 | 70.41 | 86.69 | 2.34 | 20.20 | 30.22 | 15.64 | 50.94 | 53.48 | 26.43 | `age * (size + 100) / (min(hits, 4 * (res - age) / age) + 0.1)` |
| 28 | 39.63 | 70.49 | 87.08 | 2.33 | 19.89 | 30.50 | 15.63 | 50.72 | 53.50 | 26.55 | `age * (size + 30) / (min(hits, res * res / (age * age)) + 0.1)` |
| 27 | 39.68 | 70.49 | 87.08 | 2.33 | 20.34 | 30.72 | 15.75 | 50.60 | 53.15 | 26.67 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.68 | 70.51 | 87.08 | 2.33 | 20.16 | 30.65 | 15.64 | 50.66 | 53.46 | 26.64 | `age * (size + 30) / (min(hits, 3 * res / age) + 0.1)` |
| 26 | 39.69 | 70.43 | 86.95 | 2.34 | 19.84 | 30.32 | 15.40 | 51.40 | 54.10 | 26.40 | `age * (size + 30) / (min(hits * (res - age) / res, 3 * res / age) + 0.1)` |
| 29 | 39.69 | 70.48 | 87.14 | 2.33 | 19.46 | 30.73 | 15.61 | 51.12 | 53.55 | 26.80 | `age * (size + 30) * min(age / gap, 2) / (min(hits, 3 * res / age) + 0.1)` |
| 17 | 39.70 | 70.47 | 87.24 | 2.35 | 18.57 | 31.13 | 15.82 | 51.29 | 53.48 | 26.94 | `age * (size + 30) / (min(hits, res / age) + 0.2)` |
| 32 | 39.72 | 70.55 | 87.20 | 2.33 | 20.55 | 30.71 | 15.80 | 50.43 | 53.26 | 26.69 | `age * (size + 30) / (min(hits, 2 * res / age) + 0.05)` |
| 30 | 39.77 | 70.54 | 87.01 | 2.33 | 21.22 | 30.46 | 15.61 | 50.51 | 53.70 | 26.55 | `age * (size + 30) / (min(hits * hits, 6 * res / age) + 0.1)` |
| 19 | 39.80 | 70.44 | 87.15 | 2.34 | 19.41 | 30.62 | 15.39 | 51.66 | 54.60 | 26.56 | `age * (size + 30) / (hits * (res - age) / res + 0.2)` |
| 24 | 39.81 | 70.46 | 86.99 | 2.33 | 20.27 | 31.29 | 15.59 | 50.85 | 53.90 | 26.61 | `age * (size + 100) / (hits + 0.2)` |
| 13 | 39.82 | 70.49 | 87.01 | 2.33 | 20.15 | 31.21 | 15.49 | 50.89 | 54.20 | 26.56 | `age * (size + 30) / (hits + 0.2)` |
| 18 | 39.83 | 70.45 | 87.31 | 2.35 | 18.50 | 31.34 | 15.57 | 51.79 | 54.26 | 26.88 | `age * (size + 30) * min(age / gap, 4) / (hits + 0.2)` |
| 22 | 39.83 | 70.47 | 87.21 | 2.35 | 18.46 | 31.62 | 15.82 | 51.38 | 53.92 | 27.21 | `age * age * (size + 30) * (size + 30) / (hits + 0.05)` |
| 20 | 39.90 | 70.48 | 87.09 | 2.34 | 19.18 | 31.70 | 15.99 | 51.08 | 53.65 | 27.56 | `age * (size + 30) / (min(hits, 4) + 0.2)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.35 | 31.65 | 15.53 | 51.85 | 54.57 | 26.97 | `age * (size + 30) / (hits + 1)` |
| 21 | 39.94 | 70.44 | 86.96 | 2.36 | 19.46 | 31.52 | 15.93 | 51.66 | 54.05 | 27.09 | `age * (size + 30) / (hits * min(1, 4 * gap / age) + 0.2)` |
| 16 | 40.18 | 70.49 | 87.43 | 2.35 | 19.92 | 32.02 | 15.57 | 51.69 | 54.91 | 27.23 | `(age + gap) * (size + 30) / (hits + 1)` |
| 11 | 40.28 | 70.35 | 87.35 | 2.34 | 20.10 | 32.17 | 15.89 | 51.91 | 55.29 | 27.13 | `age * age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 15 | 40.62 | 70.48 | 87.01 | 2.33 | 23.00 | 31.58 | 15.37 | 51.01 | 58.31 | 26.45 | `age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 9 | 40.92 | 70.45 | 87.94 | 2.39 | 16.49 | 34.10 | 17.20 | 53.03 | 55.80 | 30.90 | `age * (size + 30)` |
| 14 | 40.93 | 70.47 | 88.02 | 2.38 | 16.74 | 33.97 | 17.06 | 53.05 | 55.92 | 30.78 | `(age + res / (hits + 1)) * (size + 30)` |
| 12 | 41.04 | 70.49 | 87.94 | 2.36 | 18.65 | 34.31 | 16.74 | 52.71 | 56.08 | 30.13 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.09 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.87 | 24.63 | 37.71 | 20.88 | 53.90 | 58.68 | 40.51 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.71 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.35 | 39.23 | 22.73 | 56.60 | 63.03 | 35.39 | `0` |
| 3 | 45.34 | 73.45 | 87.62 | 2.34 | 39.79 | 34.66 | 17.05 | 51.23 | 74.23 | 27.73 | `0 - hits` |
| 5 | 48.27 | 72.37 | 89.49 | 2.46 | 38.36 | 43.10 | 24.76 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.78 | 75.67 | 89.39 | 2.40 | 42.32 | 39.34 | 22.69 | 54.53 | 76.97 | 35.75 | `0 - res` |
| 6 | 53.96 | 75.74 | 90.24 | 3.37 | 42.66 | 47.76 | 39.05 | 61.26 | 73.70 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)` | mean 39.60; better on E, D, H | mean 39.58 | A -0.08, B -0.31, C +0.01, D -0.33, E -0.51, F -0.10, G +0.45, H +0.24, I -0.25 |
| 26 | `age * (size + 30) / (min(hits * (res - age) / res, 3 * res / age) + 0.1)` | mean 39.63; better on E, F, D | mean 39.69 | A -0.08, B -0.13, C +0.01, D -0.31, E -0.33, F -0.25, G +0.74, H +0.64, I -0.24 |
| 27 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.1)` | mean 39.66; better on H, G, B | mean 39.68 | A -0.02, B -0.00, C -0.00, D +0.18, E +0.07, F +0.11, G -0.06, H -0.31, I +0.03 |
| 28 | `age * (size + 30) / (min(hits, res * res / (age * age)) + 0.1)` | mean 39.64; better on D, H, E | mean 39.63 | A -0.02, B -0.00, C +0.00, D -0.27, E -0.15, F -0.02, G +0.06, H +0.04, I -0.09 |
| 29 | `age * (size + 30) * min(age / gap, 2) / (min(hits, 3 * res / age) + 0.1)` | mean 39.68; better on D, H | mean 39.69 | A -0.03, B +0.06, C +0.00, D -0.69, E +0.08, F -0.04, G +0.45, H +0.09, I +0.16 |
| 30 | `age * (size + 30) / (min(hits * hits, 6 * res / age) + 0.1)` | mean 39.75; better on I, F, B | mean 39.77 | A +0.02, B -0.07, C -0.00, D +1.07, E -0.19, F -0.03, G -0.15, H +0.24, I -0.08 |
| 31 | `age * (size + 100) / (min(hits, 4 * (res - age) / age) + 0.1)` | mean 39.60; better on H, E, D | mean 39.60 | A -0.10, B -0.39, C +0.01, D +0.05, E -0.43, F -0.00, G +0.28, H +0.03, I -0.20 |
| 32 | `age * (size + 30) / (min(hits, 2 * res / age) + 0.05)` | mean 39.70; better on G, E, H | mean 39.72 | A +0.03, B +0.12, C -0.00, D +0.39, E +0.06, F +0.16, G -0.23, H -0.20, I +0.06 |

## Where rule 25 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 129,105, res 129,421, hits 0, size 50, gap 39,385 | age 41,715, res 42,133, hits 0, size 86, gap 20,773 |
| B | 86.17% | 36% | 24% | age 13,965, res 13,965, hits 0, size 139, gap 13,470 | age 5,982, res 6,088, hits 0, size 160, gap 5,464 |
| C | 2.32% | 10% | 9% | age 14,693, res 14,694, hits 0, size 94, gap 13,788 | age 6,403, res 6,445, hits 0, size 94, gap 5,842 |
| D | 11.25% | 3% | 1% | age 6,090, res 6,183, hits 0, size 700, gap 3,422 | age 8,284, res 14,348, hits 5, size 1,052, gap 1,018 |
| E | 28.11% | 56% | 15% | age 11,680, res 11,706, hits 0, size 190, gap 9,366 | age 3,040, res 3,230, hits 0, size 324, gap 994 |
| F | 12.04% | 62% | 10% | age 12,552, res 13,178, hits 0, size 588, gap 4,478 | age 3,005, res 3,649, hits 0, size 841, gap 1,142 |
| G | 50.88% | 52% | 24% | age 59,319, res 59,319, hits 0, size 43, gap 58,136 | age 18,604, res 18,904, hits 0, size 62, gap 17,008 |
| H | 49.45% | 87% | 15% | age 11,726, res 11,740, hits 0, size 44, gap 11,396 | age 6,680, res 9,542, hits 1, size 89, gap 2,889 |
| I | 21.85% | 89% | 6% | age 1,700, res 1,712, hits 0, size 136, gap 1,362 | age 601, res 718, hits 0, size 241, gap 264 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,345, res 13,345, hits 0, size 138, gap 13,345; it was requested again 178,166 requests later. Also in the sample, never requested again: age 2,347, res 2,347, hits 0, size 172, gap 2,347.
* evicted: age 10,525, res 10,525, hits 0, size 145, gap 10,525; it was requested again 539,729 requests later. Also in the sample, never requested again: age 5,167, res 5,184, hits 1, size 163, gap 17.
* evicted: age 13,332, res 13,332, hits 0, size 139, gap 13,332; it was requested again 291,052 requests later. Also in the sample, never requested again: age 1,174, res 1,174, hits 0, size 158, gap 1,174.
* evicted: age 14,677, res 14,677, hits 0, size 131, gap 14,677; it was requested again 31,424 requests later. Also in the sample, never requested again: age 7,832, res 7,832, hits 0, size 166, gap 7,832.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
