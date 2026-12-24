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
| 24 | 39.70 | 70.56 | 87.26 | 2.35 | 18.12 | 30.96 | 15.52 | 50.66 | 54.76 | 27.10 | `age / (age + 20000) * (size + 40) / (min(hits, 3 * res / age) + 1)` |
| 22 | 39.83 | 70.41 | 87.37 | 2.35 | 18.47 | 31.78 | 15.61 | 51.69 | 53.82 | 26.99 | `age * (size + 150) / (hits + 1)` |
| 17 | 39.88 | 70.45 | 87.50 | 2.36 | 17.60 | 31.71 | 15.76 | 51.98 | 54.23 | 27.33 | `age * (size + 40) / (min(hits, 2 * res / age) + 1)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.38 | 31.67 | 15.54 | 51.83 | 54.50 | 27.01 | `age * (size + 40) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.95 | 70.43 | 87.63 | 2.36 | 17.78 | 31.49 | 15.61 | 52.24 | 54.80 | 27.24 | `age * (size + 40) / (hits * (res - age) / res + 1)` |
| 9 | 39.99 | 70.48 | 87.39 | 2.35 | 18.41 | 31.66 | 15.63 | 51.98 | 54.99 | 27.03 | `age * size / (hits + 1)` |
| 23 | 40.01 | 70.48 | 87.51 | 2.35 | 18.89 | 31.61 | 15.68 | 51.76 | 54.38 | 27.40 | `(age + gap) * (size + 40) / (min(hits, 3 * res / age) + 1)` |
| 20 | 40.02 | 70.56 | 87.25 | 2.35 | 19.72 | 32.16 | 15.39 | 50.47 | 55.35 | 26.95 | `age / (age + 20000) * (size + 40) / (hits + 1)` |
| 21 | 40.03 | 70.57 | 87.34 | 2.36 | 19.76 | 31.35 | 15.41 | 51.76 | 55.29 | 26.47 | `(age + 1000) * (size + 40) / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.93 | 32.01 | 15.59 | 51.64 | 54.80 | 27.23 | `(age + gap) * (size + 40) / (hits + 1)` |
| 19 | 40.22 | 70.45 | 87.52 | 2.36 | 17.65 | 32.53 | 16.32 | 52.19 | 54.35 | 28.58 | `age * (size + 40) / (if(age > 8 * gap, min(hits, 2), hits) + 1)` |
| 12 | 40.25 | 70.45 | 87.53 | 2.36 | 17.29 | 32.72 | 16.37 | 52.18 | 54.50 | 28.83 | `age * (size + 40) / (min(hits, 3) + 1)` |
| 15 | 40.29 | 70.45 | 87.49 | 2.36 | 17.30 | 32.92 | 16.72 | 51.99 | 54.30 | 29.09 | `age * (size + 40) * if(hits, 1, 4)` |
| 16 | 40.44 | 70.34 | 87.69 | 2.35 | 18.39 | 33.31 | 16.53 | 52.46 | 54.45 | 28.41 | `age * age * (size + 40) / (hits + 1)` |
| 13 | 40.56 | 70.36 | 87.64 | 2.35 | 19.95 | 33.19 | 16.22 | 52.24 | 55.02 | 28.04 | `age * res * (size + 40) / ((hits + 1) * (hits + 1))` |
| 11 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.25 | 56.28 | 31.03 | `age * size` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `size` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - hits` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `gap` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - res` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 40) / (min(hits, 2 * res / age) + 1)` | mean 39.70; better on D, E, H | mean 39.88 | A +0.00, B +0.13, C +0.00, D -0.79, E +0.04, F +0.21, G +0.15, H -0.27, I +0.32 |
| 18 | `age * (size + 40) / (hits * (res - age) / res + 1)` | mean 39.75; better on D, E | mean 39.95 | A -0.01, B +0.25, C +0.01, D -0.60, E -0.18, F +0.07, G +0.41, H +0.30, I +0.23 |
| 19 | `age * (size + 40) / (if(age > 8 * gap, min(hits, 2), hits) + 1)` | mean 39.85; better on D, E | mean 40.22 | A +0.00, B +0.15, C +0.01, D -0.74, E +0.86, F +0.77, G +0.35, H -0.15, I +1.57 |
| 20 | `age / (age + 20000) * (size + 40) / (hits + 1)` | mean 39.80; better on G, B, E | mean 40.02 | A +0.12, B -0.13, C -0.00, D +1.34, E +0.49, F -0.15, G -1.36, H +0.85, I -0.06 |
| 21 | `(age + 1000) * (size + 40) / (hits + 1)` | mean 39.90; better on I, F, E | mean 40.03 | A +0.12, B -0.03, C +0.01, D +1.37, E -0.33, F -0.13, G -0.07, H +0.79, I -0.53 |
| 22 | `age * (size + 150) / (hits + 1)` | mean 39.95; better on H, G | mean 39.83 | A -0.04, B -0.01, C -0.01, D +0.08, E +0.10, F +0.07, G -0.14, H -0.68, I -0.02 |
| 23 | `(age + gap) * (size + 40) / (min(hits, 3 * res / age) + 1)` | mean 39.90; better on D, E | mean 40.01 | A +0.00, B +0.09, C +0.00, D -1.04, E -0.40, F +0.09, G +0.12, H -0.42, I +0.17 |
| 24 | `age / (age + 20000) * (size + 40) / (min(hits, 3 * res / age) + 1)` | mean 39.65; better on G, E, D | mean 39.70 | A +0.11, B -0.12, C -0.00, D -0.26, E -0.72, F -0.02, G -1.17, H +0.26, I +0.10 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.40% | 0% | 0% | age 38,968, res 38,968, hits 0, size 50, gap 32,620 | age 212,492, res 215,026, hits 2, size 50, gap 300 |
| B | 86.84% | 36% | 22% | age 12,052, res 12,052, hits 0, size 138, gap 11,198 | age 5,584, res 5,662, hits 0, size 159, gap 3,705 |
| C | 2.31% | 10% | 9% | age 12,786, res 12,786, hits 0, size 94, gap 11,903 | age 5,906, res 5,959, hits 0, size 94, gap 4,156 |
| D | 11.47% | 5% | 0% | age 6,074, res 6,696, hits 0, size 696, gap 4,029 | age 5,826, res 12,662, hits 5, size 878, gap 1,016 |
| E | 28.86% | 57% | 13% | age 13,046, res 13,212, hits 0, size 186, gap 9,980 | age 4,427, res 4,709, hits 1, size 281, gap 188 |
| F | 12.15% | 62% | 8% | age 13,522, res 14,518, hits 0, size 596, gap 6,294 | age 2,844, res 3,346, hits 0, size 823, gap 1,134 |
| G | 50.50% | 52% | 20% | age 57,366, res 57,366, hits 0, size 43, gap 56,560 | age 20,563, res 21,374, hits 0, size 44, gap 11,752 |
| H | 51.33% | 88% | 15% | age 17,936, res 17,938, hits 0, size 44, gap 17,468 | age 17,512, res 35,856, hits 3, size 71, gap 3,937 |
| I | 22.42% | 90% | 7% | age 2,272, res 2,306, hits 0, size 102, gap 1,798 | age 692, res 794, hits 0, size 205, gap 252 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,183, res 10,183, hits 0, size 156, gap 10,183; it was requested again 622,486 requests later. Also in the sample, never requested again: age 955, res 955, hits 0, size 163, gap 955.
* evicted: age 40,362, res 40,363, hits 1, size 130, gap 1; it was requested again 259,465 requests later. Also in the sample, never requested again: age 22,524, res 22,526, hits 2, size 153, gap 1.
* evicted: age 11,955, res 11,955, hits 0, size 156, gap 11,955; it was requested again 383,341 requests later. Also in the sample, never requested again: age 6,425, res 6,425, hits 0, size 156, gap 6,425.
* evicted: age 12,999, res 12,999, hits 0, size 151, gap 12,999; it was requested again 586,174 requests later. Also in the sample, never requested again: age 204,398, res 1,031,500, hits 28, size 151, gap 6,290.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
