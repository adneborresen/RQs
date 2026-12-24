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
| 14 | 39.99 | 70.48 | 87.39 | 2.35 | 18.38 | 31.65 | 15.62 | 51.99 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 10 | 41.04 | 70.48 | 87.94 | 2.40 | 16.52 | 34.07 | 17.39 | 53.20 | 56.30 | 31.03 | `age * size` |
| 16 | 41.72 | 70.62 | 88.10 | 2.53 | 16.95 | 34.55 | 18.43 | 53.90 | 57.55 | 32.83 | `age * size * size` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.83 | 33.61 | 16.79 | 53.49 | 62.45 | 27.48 | `age / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 43.40 | 70.54 | 87.91 | 2.35 | 29.37 | 35.97 | 18.01 | 54.57 | 61.82 | 30.08 | `min(age, res / (hits + 1))` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 13 | 43.76 | 70.48 | 87.89 | 2.34 | 29.57 | 34.48 | 17.29 | 54.39 | 70.13 | 27.27 | `age - 1000 * hits` |
| 4 | 44.40 | 71.01 | 89.53 | 2.85 | 24.58 | 37.70 | 20.86 | 53.90 | 58.68 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.71 | 38.86 | 21.75 | 56.63 | 60.88 | 34.99 | `res` |
| 11 | 44.87 | 70.93 | 89.17 | 2.36 | 31.56 | 40.19 | 19.81 | 54.52 | 61.46 | 33.86 | `age * gap` |
| 12 | 44.90 | 73.26 | 88.53 | 2.36 | 31.10 | 37.29 | 20.49 | 52.17 | 66.64 | 32.25 | `if(hits, 0, age)` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.36 | 39.19 | 22.74 | 56.62 | 63.05 | 35.38 | `0` |
| 3 | 45.36 | 73.44 | 87.61 | 2.34 | 39.75 | 34.72 | 17.06 | 51.24 | 74.34 | 27.72 | `0 - hits` |
| 5 | 48.27 | 72.37 | 89.48 | 2.46 | 38.31 | 43.10 | 24.75 | 54.97 | 68.31 | 40.65 | `gap` |
| 7 | 48.75 | 75.66 | 89.38 | 2.39 | 42.43 | 39.26 | 22.61 | 54.62 | 76.70 | 35.66 | `0 - res` |
| 6 | 54.05 | 75.78 | 90.25 | 3.35 | 43.20 | 47.69 | 39.03 | 61.32 | 73.84 | 51.98 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (hits + 1)` | mean 43.00; better on D, E, F, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.13, E -2.98, F -2.09, G -1.62, H +2.10, I -3.40 |
| 10 | `age * size` | mean 43.40; better on A, D | mean 41.04 | A -0.01, B +0.02, C +0.04, D -13.44, E -2.52, F -1.50, G -1.91, H -4.06, I +0.15 |
| 11 | `age * gap` | mean 43.60; better on E, F, I | mean 44.87 | A +0.44, B +1.26, C +0.00, D +1.60, E +3.60, F +0.93, G -0.58, H +1.10, I +2.97 |
| 12 | `if(hits, 0, age)` | mean 44.30; better on D, E | mean 44.90 | A +2.77, B +0.61, C +0.01, D +1.13, E +0.70, F +1.60, G -2.93, H +6.29, I +1.37 |
| 13 | `age - 1000 * hits` | mean 43.40; better on D, E, F | mean 43.76 | A -0.02, B -0.02, C -0.01, D -0.39, E -2.11, F -1.59, G -0.72, H +9.77, I -3.62 |
| 14 | `age * size / (hits + 1)` | mean 42.90; better on A, D, E | mean 39.99 | A -0.01, B -0.52, C -0.00, D -11.59, E -4.94, F -3.26, G -3.11, H -5.35, I -3.87 |
| 15 | `min(age, res / (hits + 1))` | mean 43.20; better on D, E, F | mean 43.40 | A +0.05, B -0.00, C -0.01, D -0.59, E -0.62, F -0.87, G -0.53, H +1.46, I -0.80 |
| 16 | `age * size * size` | mean 43.80; better on A, D | mean 41.72 | A +0.13, B +0.19, C +0.17, D -13.01, E -2.04, F -0.46, G -1.20, H -2.80, I +1.95 |

## Where rule 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 123,514, res 123,514, hits 0, size 50, gap 74,058 | age 45,902, res 45,902, hits 0, size 50, gap 8,595 |
| B | 87.02% | 36% | 24% | age 15,266, res 15,266, hits 0, size 139, gap 14,263 | age 6,164, res 6,283, hits 0, size 159, gap 4,699 |
| C | 2.32% | 10% | 9% | age 15,347, res 15,355, hits 0, size 94, gap 14,190 | age 6,464, res 6,524, hits 0, size 94, gap 5,768 |
| D | 11.37% | 4% | 1% | age 7,246, res 7,610, hits 0, size 700, gap 4,474 | age 7,126, res 13,577, hits 6, size 957, gap 977 |
| E | 29.73% | 59% | 19% | age 14,454, res 14,754, hits 0, size 190, gap 10,704 | age 7,131, res 7,888, hits 2, size 285, gap 108 |
| F | 12.28% | 63% | 10% | age 14,784, res 16,232, hits 0, size 574, gap 6,644 | age 3,206, res 3,712, hits 0, size 824, gap 1,383 |
| G | 51.62% | 53% | 23% | age 75,020, res 75,190, hits 0, size 43, gap 73,639 | age 20,706, res 21,321, hits 0, size 51, gap 18,632 |
| H | 51.21% | 88% | 14% | age 21,702, res 21,711, hits 0, size 44, gap 21,282 | age 10,746, res 12,518, hits 0, size 44, gap 4,611 |
| I | 22.32% | 90% | 7% | age 2,552, res 2,612, hits 0, size 102, gap 2,004 | age 759, res 860, hits 0, size 205, gap 263 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 20,784, res 20,784, hits 0, size 145, gap 20,784; it was requested again 62,488 requests later. Also in the sample, never requested again: age 9,105, res 9,189, hits 1, size 159, gap 84.
* evicted: age 13,272, res 13,272, hits 0, size 135, gap 13,272; it was requested again 125,648 requests later. Also in the sample, never requested again: age 15,719, res 68,647, hits 5, size 175, gap 25,890.
* evicted: age 12,505, res 12,505, hits 0, size 154, gap 12,505; it was requested again 166,337 requests later. Also in the sample, never requested again: age 11,836, res 11,836, hits 0, size 157, gap 11,836.
* evicted: age 19,051, res 19,051, hits 0, size 116, gap 19,051; it was requested again 362,003 requests later. Also in the sample, never requested again: age 2,884, res 2,884, hits 0, size 147, gap 2,884.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
