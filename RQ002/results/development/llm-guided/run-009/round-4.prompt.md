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
| 30 | 39.71 | 70.47 | 86.92 | 2.34 | 19.51 | 30.91 | 15.67 | 51.10 | 53.73 | 26.72 | `age * (size + 32) * (1 + (gap * 30 < age)) / (min(hits, 5 + hits * 0.3) + 0.2)` |
| 26 | 39.72 | 70.46 | 86.97 | 2.34 | 19.67 | 30.88 | 15.49 | 51.14 | 53.96 | 26.54 | `age * (size + 32) * (1 + ((res - age) * 8 < age * hits)) / (hits + 0.2)` |
| 27 | 39.73 | 70.46 | 86.85 | 2.34 | 19.78 | 30.83 | 15.58 | 51.08 | 54.04 | 26.58 | `age * (size + 32) * (1 + (gap * 30 < age) + (gap * 300 < age)) / (hits + 0.2)` |
| 31 | 39.74 | 70.40 | 86.88 | 2.33 | 19.36 | 31.28 | 15.69 | 50.85 | 53.79 | 27.06 | `age * (size + 100) * (1 + (gap * 30 < age)) / (hits + 0.1 + 300 / (age + 300))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 39.75 | 70.41 | 86.98 | 2.35 | 18.74 | 31.31 | 15.59 | 51.21 | 54.03 | 27.12 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits + 0.2 + 500 / (age + 500))` |
| 21 | 39.76 | 70.47 | 86.91 | 2.33 | 19.91 | 30.95 | 15.57 | 51.06 | 54.07 | 26.61 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits + 0.2)` |
| 19 | 39.78 | 70.43 | 87.06 | 2.34 | 19.02 | 31.51 | 15.50 | 51.03 | 54.11 | 27.04 | `age * (size + 32) / (hits + 0.2 + 500 / (age + 500))` |
| 17 | 39.79 | 70.43 | 87.15 | 2.34 | 19.39 | 30.62 | 15.39 | 51.64 | 54.61 | 26.55 | `age * (size + 32) / (hits * (res - age) / res + 0.2)` |
| 29 | 39.81 | 70.45 | 87.17 | 2.35 | 19.21 | 30.94 | 15.51 | 51.62 | 54.25 | 26.77 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits * max((res - age) / res, 0.4) + 0.2)` |
| 13 | 39.81 | 70.49 | 87.01 | 2.33 | 20.17 | 31.21 | 15.50 | 50.91 | 54.17 | 26.54 | `age * (size + 32) / (hits + 0.2)` |
| 24 | 39.82 | 70.37 | 87.22 | 2.35 | 18.49 | 31.21 | 15.59 | 51.66 | 54.26 | 27.26 | `age * (size + 100) / (hits * (res - age) / res + 0.2 + 500 / (age + 500))` |
| 18 | 39.82 | 70.45 | 86.99 | 2.33 | 20.39 | 31.33 | 15.63 | 50.85 | 53.82 | 26.65 | `age * (size + 150) / (hits + 0.2)` |
| 23 | 39.83 | 70.43 | 87.06 | 2.33 | 20.06 | 31.17 | 15.58 | 51.14 | 53.94 | 26.72 | `age * (size + 150) / (hits * (res - age * 0.5) / res + 0.2)` |
| 28 | 39.83 | 70.47 | 87.20 | 2.34 | 19.47 | 31.09 | 15.43 | 51.45 | 54.35 | 26.67 | `age * (size + 32) / (hits * max((res - age) / res, 0.4) + 0.2)` |
| 32 | 39.83 | 70.41 | 87.19 | 2.34 | 18.78 | 31.35 | 15.51 | 51.41 | 54.31 | 27.18 | `age * (size + 32) / (hits * max((res - age) / res, 0.4) + 0.15 + 300 / (age + 300))` |
| 22 | 39.88 | 70.55 | 87.00 | 2.33 | 20.57 | 31.10 | 15.47 | 50.88 | 54.59 | 26.40 | `(age + 300) * (size + 32) / (hits + 0.2)` |
| 16 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `age * (size + 500) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.39 | 2.35 | 18.37 | 31.66 | 15.54 | 51.83 | 54.58 | 27.01 | `age * (size + 32) / (hits + 1)` |
| 14 | 40.18 | 70.49 | 87.42 | 2.35 | 19.94 | 32.01 | 15.58 | 51.69 | 54.86 | 27.28 | `(age + gap) * (size + 32) / (hits + 1)` |
| 12 | 40.27 | 70.45 | 87.52 | 2.36 | 17.33 | 32.72 | 16.39 | 52.22 | 54.59 | 28.84 | `age * (size + 32) / (min(hits, 3) + 1)` |
| 15 | 40.44 | 70.35 | 87.69 | 2.35 | 18.43 | 33.28 | 16.51 | 52.48 | 54.48 | 28.42 | `age * age * (size + 32) / (hits + 1)` |
| 20 | 40.50 | 70.49 | 86.98 | 2.33 | 22.72 | 31.56 | 15.41 | 50.86 | 57.73 | 26.45 | `age * (size + 32) / ((hits + 0.3) * (hits + 4))` |
| 10 | 40.92 | 70.45 | 87.94 | 2.39 | 16.50 | 34.10 | 17.19 | 53.01 | 55.82 | 30.91 | `age * (size + 32)` |
| 11 | 41.04 | 70.48 | 87.94 | 2.36 | 18.67 | 34.30 | 16.73 | 52.69 | 56.03 | 30.12 | `res * (size + 32) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `gap` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - res` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits + 0.2 + 500 / (age + 500))` | mean 39.75; better on D, H | mean 39.75 | A -0.06, B +0.07, C +0.01, D -1.17, E +0.36, F +0.03, G +0.15, H -0.03, I +0.51 |
| 26 | `age * (size + 32) * (1 + ((res - age) * 8 < age * hits)) / (hits + 0.2)` | mean 39.71; better on D, G, E | mean 39.72 | A -0.01, B +0.06, C +0.00, D -0.24, E -0.07, F -0.08, G +0.08, H -0.11, I -0.07 |
| 27 | `age * (size + 32) * (1 + (gap * 30 < age) + (gap * 300 < age)) / (hits + 0.2)` | mean 39.75; better on E, B | mean 39.73 | A -0.01, B -0.05, C +0.00, D -0.13, E -0.12, F +0.01, G +0.02, H -0.03, I -0.02 |
| 28 | `age * (size + 32) / (hits * max((res - age) / res, 0.4) + 0.2)` | mean 39.72; better on G, H, B | mean 39.83 | A +0.03, B +0.05, C -0.01, D +0.08, E +0.46, F +0.04, G -0.19, H -0.25, I +0.12 |
| 29 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits * max((res - age) / res, 0.4) + 0.2)` | mean 39.72; better on E, D, F | mean 39.81 | A -0.02, B +0.27, C +0.01, D -0.70, E -0.01, F -0.05, G +0.55, H +0.18, I +0.16 |
| 30 | `age * (size + 32) * (1 + (gap * 30 < age)) / (min(hits, 5 + hits * 0.3) + 0.2)` | mean 39.77; better on D, H | mean 39.71 | A -0.00, B +0.01, C +0.00, D -0.40, E -0.04, F +0.10, G +0.04, H -0.34, I +0.12 |
| 31 | `age * (size + 100) * (1 + (gap * 30 < age)) / (hits + 0.1 + 300 / (age + 300))` | mean 39.73; better on H, D, G | mean 39.74 | A -0.07, B -0.02, C +0.00, D -0.55, E +0.33, F +0.13, G -0.21, H -0.28, I +0.45 |
| 32 | `age * (size + 32) / (hits * max((res - age) / res, 0.4) + 0.15 + 300 / (age + 300))` | mean 39.72; better on D, G, H | mean 39.83 | A -0.02, B +0.04, C -0.00, D -0.61, E +0.73, F +0.12, G -0.23, H -0.30, I +0.63 |

## Where rule 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 92,174, res 92,174, hits 0, size 50, gap 69,356 | age 49,844, res 49,844, hits 1, size 50, gap 857 |
| B | 86.41% | 36% | 24% | age 12,805, res 12,805, hits 0, size 139, gap 12,114 | age 6,104, res 6,228, hits 0, size 160, gap 4,166 |
| C | 2.31% | 10% | 9% | age 13,382, res 13,382, hits 0, size 94, gap 12,392 | age 5,805, res 5,858, hits 0, size 94, gap 4,719 |
| D | 11.45% | 5% | 1% | age 4,043, res 4,132, hits 0, size 695, gap 2,573 | age 9,163, res 15,885, hits 6, size 902, gap 1,017 |
| E | 28.91% | 57% | 18% | age 10,954, res 10,964, hits 0, size 186, gap 8,235 | age 7,240, res 8,300, hits 2, size 283, gap 102 |
| F | 12.24% | 62% | 10% | age 14,541, res 15,404, hits 0, size 584, gap 4,392 | age 3,658, res 4,387, hits 1, size 824, gap 931 |
| G | 50.79% | 52% | 24% | age 58,500, res 58,500, hits 0, size 43, gap 57,222 | age 19,977, res 20,371, hits 0, size 68, gap 15,453 |
| H | 49.55% | 87% | 16% | age 12,716, res 12,721, hits 0, size 44, gap 12,446 | age 9,490, res 13,890, hits 2, size 89, gap 3,382 |
| I | 22.15% | 90% | 7% | age 1,740, res 1,744, hits 0, size 102, gap 1,346 | age 832, res 1,006, hits 1, size 207, gap 200 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,540, res 13,540, hits 0, size 149, gap 13,540; it was requested again 15,571 requests later. Also in the sample, never requested again: age 4,652, res 4,652, hits 0, size 164, gap 4,652.
* evicted: age 11,666, res 11,666, hits 0, size 137, gap 11,666; it was requested again 311,792 requests later. Also in the sample, never requested again: age 15,094, res 15,103, hits 1, size 147, gap 9.
* evicted: age 33,534, res 33,535, hits 1, size 153, gap 1; it was requested again 391,506 requests later. Also in the sample, never requested again: age 4,651, res 4,651, hits 0, size 162, gap 4,651.
* evicted: age 14,531, res 14,531, hits 0, size 98, gap 14,531; it was requested again 381,243 requests later. Also in the sample, never requested again: age 26,315, res 26,347, hits 1, size 152, gap 32.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
