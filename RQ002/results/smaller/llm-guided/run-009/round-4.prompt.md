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
| 17 | 39.86 | 70.51 | 87.05 | 2.33 | 19.90 | 31.22 | 15.47 | 51.13 | 54.54 | 26.56 | `age * size / (1 + 4 * hits)` |
| 25 | 39.86 | 70.52 | 87.01 | 2.33 | 20.55 | 31.18 | 15.51 | 50.73 | 54.44 | 26.51 | `age * size / (1 + 8 * hits)` |
| 31 | 39.92 | 70.49 | 87.29 | 2.35 | 18.89 | 31.42 | 15.51 | 51.75 | 54.69 | 26.86 | `age * size * (1 + (age > gap)) / (1 + 4 * hits)` |
| 11 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.68 | 15.63 | 51.95 | 55.01 | 27.04 | `age * size / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 40.19 | 70.48 | 87.71 | 2.36 | 17.65 | 32.14 | 15.93 | 52.50 | 55.44 | 27.54 | `age * size / (1 + hits + gap / (age + 1))` |
| 29 | 40.22 | 70.57 | 87.26 | 2.35 | 20.07 | 31.45 | 16.00 | 51.58 | 55.74 | 26.96 | `age * size * min(size, 256) / (1 + 4 * hits)` |
| 20 | 40.26 | 70.51 | 87.45 | 2.35 | 19.96 | 32.01 | 15.63 | 51.83 | 55.32 | 27.26 | `(age + gap) * size / (1 + hits)` |
| 32 | 40.38 | 70.63 | 87.26 | 2.36 | 19.86 | 31.85 | 16.51 | 51.59 | 56.04 | 27.30 | `age * size * size / (1 + 4 * hits)` |
| 27 | 40.57 | 70.45 | 87.49 | 2.38 | 18.76 | 33.24 | 16.65 | 52.84 | 55.17 | 28.18 | `age * size * age / (gap + 1) / (1 + 4 * hits)` |
| 22 | 40.65 | 70.62 | 87.63 | 2.36 | 18.83 | 32.45 | 16.99 | 52.57 | 56.56 | 27.88 | `age * size * size / (1 + hits)` |
| 18 | 40.79 | 70.50 | 87.16 | 2.33 | 23.28 | 31.62 | 15.23 | 51.47 | 59.03 | 26.47 | `age * size / (1 + hits * hits)` |
| 23 | 41.04 | 70.36 | 87.98 | 2.36 | 18.43 | 34.41 | 17.18 | 53.03 | 55.18 | 30.40 | `age * size * res / (1 + hits)` |
| 13 | 41.39 | 71.12 | 88.21 | 2.36 | 25.71 | 33.28 | 16.91 | 49.93 | 57.14 | 27.82 | `size / (1 + hits)` |
| 26 | 41.69 | 70.42 | 87.05 | 2.33 | 26.93 | 31.97 | 15.92 | 51.67 | 62.33 | 26.61 | `age * min(size, 512) / (1 + 4 * hits)` |
| 24 | 41.74 | 70.46 | 87.99 | 2.35 | 25.94 | 33.05 | 16.30 | 53.10 | 59.23 | 27.28 | `(age - 300 * hits) * size` |
| 30 | 42.26 | 71.02 | 87.00 | 2.33 | 28.13 | 32.31 | 16.14 | 51.22 | 65.42 | 26.75 | `age * size / (1 + hits * size / 25)` |
| 16 | 42.44 | 70.70 | 87.00 | 2.33 | 28.55 | 33.05 | 16.56 | 52.70 | 63.93 | 27.11 | `age / (1 + 4 * hits)` |
| 9 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.63 | 16.77 | 53.48 | 62.44 | 27.50 | `age / (1 + hits)` |
| 10 | 43.29 | 70.46 | 87.74 | 2.35 | 28.90 | 36.13 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 12 | 43.29 | 70.48 | 87.95 | 2.35 | 29.47 | 35.20 | 17.68 | 54.73 | 64.12 | 27.67 | `age - 300 * hits` |
| 21 | 43.59 | 70.83 | 89.34 | 2.38 | 27.88 | 39.10 | 18.38 | 52.37 | 57.57 | 34.43 | `min(age, 3 * gap) * size / (1 + hits)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `age` |
| 19 | 44.40 | 71.00 | 89.39 | 2.39 | 29.64 | 39.51 | 20.06 | 52.53 | 58.88 | 36.17 | `if(hits, gap, age) * size / (1 + hits)` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - hits` |
| 14 | 45.96 | 71.72 | 90.08 | 3.10 | 28.12 | 40.35 | 22.94 | 55.24 | 59.03 | 43.08 | `100 * size - age` |
| 15 | 47.57 | 72.58 | 89.39 | 2.37 | 39.99 | 41.20 | 21.34 | 53.81 | 70.44 | 37.05 | `gap / (1 + hits)` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `gap` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - res` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * size / (1 + 8 * hits)` | mean 39.90; better on E, I | mean 39.86 | A +0.02, B -0.04, C -0.01, D +0.64, E -0.04, F +0.04, G -0.40, H -0.10, I -0.05 |
| 26 | `age * min(size, 512) / (1 + 4 * hits)` | mean 39.80; better on D, H | mean 41.69 | A -0.09, B +0.00, C -0.00, D +7.02, E +0.75, F +0.45, G +0.54, H +7.79, I +0.05 |
| 27 | `age * size * age / (gap + 1) / (1 + 4 * hits)` | mean 39.80; better on B, G | mean 40.57 | A -0.05, B +0.44, C +0.04, D -1.15, E +2.02, F +1.18, G +1.71, H +0.63, I +1.62 |
| 28 | `age * size / (1 + hits + gap / (age + 1))` | mean 40.00; better on D, A | mean 40.19 | A -0.01, B +0.31, C +0.01, D -0.75, E +0.46, F +0.30, G +0.55, H +0.43, I +0.51 |
| 29 | `age * size * min(size, 256) / (1 + 4 * hits)` | mean 40.20; better on A, D | mean 40.22 | A +0.07, B +0.21, C +0.02, D +0.17, E +0.23, F +0.53, G +0.45, H +1.20, I +0.40 |
| 30 | `age * size / (1 + hits * size / 25)` | mean 40.00; better on H, F | mean 42.26 | A +0.51, B -0.05, C -0.01, D +8.23, E +1.09, F +0.67, G +0.09, H +10.89, I +0.19 |
| 31 | `age * size * (1 + (age > gap)) / (1 + 4 * hits)` | mean 39.70; better on I, E | mean 39.92 | A -0.02, B +0.24, C +0.02, D -1.01, E +0.20, F +0.05, G +0.62, H +0.16, I +0.30 |
| 32 | `age * size * size / (1 + 4 * hits)` | mean 40.60; better on G, H | mean 40.38 | A +0.00, B -0.36, C -0.01, D +1.03, E -0.60, F -0.48, G -0.98, H -0.52, I -0.58 |

## Where rule 17 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 78,568, res 78,568, hits 0, size 50, gap 64,424 | age 50,496, res 50,496, hits 1, size 50, gap 782 |
| B | 86.64% | 36% | 24% | age 12,318, res 12,318, hits 0, size 139, gap 11,532 | age 6,164, res 6,254, hits 0, size 160, gap 2,980 |
| C | 2.31% | 10% | 9% | age 13,238, res 13,238, hits 0, size 94, gap 12,245 | age 5,824, res 5,844, hits 0, size 94, gap 4,212 |
| D | 11.61% | 6% | 1% | age 2,806, res 2,858, hits 0, size 658, gap 1,690 | age 9,032, res 15,927, hits 7, size 865, gap 975 |
| E | 29.33% | 58% | 20% | age 9,898, res 9,954, hits 0, size 182, gap 7,285 | age 15,018, res 17,300, hits 3, size 273, gap 39 |
| F | 12.08% | 62% | 9% | age 14,088, res 14,965, hits 0, size 588, gap 5,318 | age 3,542, res 4,249, hits 1, size 820, gap 945 |
| G | 50.87% | 52% | 23% | age 65,754, res 65,754, hits 0, size 43, gap 64,147 | age 20,934, res 21,696, hits 0, size 59, gap 14,692 |
| H | 50.47% | 88% | 16% | age 14,252, res 14,270, hits 0, size 44, gap 13,908 | age 13,006, res 25,553, hits 4, size 89, gap 2,751 |
| I | 21.97% | 90% | 6% | age 1,804, res 1,814, hits 0, size 102, gap 1,408 | age 894, res 1,050, hits 1, size 206, gap 178 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,310, res 11,310, hits 0, size 136, gap 11,310; it was requested again 149,655 requests later. Also in the sample, never requested again: age 5,424, res 5,424, hits 0, size 168, gap 5,424.
* evicted: age 33,427, res 33,442, hits 1, size 154, gap 15; it was requested again 13,701 requests later. Also in the sample, never requested again: age 5,161, res 5,161, hits 0, size 163, gap 5,161.
* evicted: age 15,668, res 15,668, hits 0, size 100, gap 15,668; it was requested again 369,213 requests later. Also in the sample, never requested again: age 2,302, res 2,302, hits 0, size 146, gap 2,302.
* evicted: age 12,360, res 12,360, hits 0, size 150, gap 12,360; it was requested again 130,133 requests later. Also in the sample, never requested again: age 7,531, res 7,531, hits 0, size 155, gap 7,531.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
