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
| 21 | 39.95 | 70.47 | 87.26 | 2.35 | 19.05 | 31.35 | 15.76 | 51.81 | 54.55 | 26.97 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.39 | 31.65 | 15.64 | 51.97 | 55.02 | 27.01 | `age * size / (hits + 1)` |
| 20 | 40.15 | 70.47 | 87.65 | 2.36 | 17.77 | 31.92 | 15.89 | 52.44 | 55.35 | 27.47 | `(2 * age - gap) * size / (hits + 1)` |
| 24 | 40.25 | 70.48 | 87.55 | 2.37 | 17.75 | 32.19 | 16.14 | 52.44 | 54.95 | 28.41 | `age * size / (hits + 1) + (age - gap) * hits` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.65 | 51.79 | 55.28 | 27.28 | `(age + gap) * size / (hits + 1)` |
| 17 | 40.73 | 70.83 | 87.03 | 2.35 | 24.75 | 31.43 | 16.37 | 50.48 | 56.24 | 27.09 | `age * size / (hits * gap + 1)` |
| 19 | 40.77 | 70.50 | 87.17 | 2.33 | 23.28 | 31.57 | 15.23 | 51.45 | 58.97 | 26.45 | `age * size / (hits * hits + 1)` |
| 14 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.07 | 17.38 | 53.19 | 56.29 | 31.03 | `age * size` |
| 15 | 41.20 | 70.51 | 87.95 | 2.37 | 18.81 | 34.33 | 17.03 | 52.96 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 23 | 41.66 | 70.83 | 87.23 | 2.36 | 25.56 | 32.91 | 17.81 | 50.93 | 56.87 | 30.45 | `res * size / (hits * gap + 1)` |
| 16 | 42.32 | 72.07 | 87.71 | 2.33 | 26.81 | 33.85 | 17.60 | 50.50 | 61.68 | 28.34 | `if(hits, age - gap, age * size)` |
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.63 | 16.78 | 53.47 | 62.43 | 27.48 | `age / (hits + 1)` |
| 13 | 43.29 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.76 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 12 | 43.88 | 70.51 | 88.08 | 2.36 | 29.51 | 37.32 | 19.64 | 55.54 | 60.01 | 31.96 | `2 * age - gap` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 22 | 44.54 | 73.30 | 88.51 | 2.36 | 30.46 | 36.97 | 20.29 | 50.90 | 65.89 | 32.17 | `if(hits, 0, age * size)` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 11 | 45.13 | 72.56 | 87.55 | 2.33 | 39.71 | 34.52 | 16.88 | 51.20 | 73.84 | 27.55 | `age - 10000000 * hits` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (hits * gap + 1)` | mean 39.60; better on E, H, I | mean 40.73 | A +0.35, B -0.36, C -0.01, D +6.36, E -0.22, F +0.73, G -1.49, H +1.23, I +0.08 |
| 18 | `(age + gap) * size / (hits + 1)` | mean 40.50; better on B, E, F | mean 40.26 | A +0.03, B +0.06, C -0.00, D +1.57, E +0.38, F +0.01, G -0.18, H +0.27, I +0.27 |
| 19 | `age * size / (hits * hits + 1)` | mean 40.20; better on C, F, I | mean 40.77 | A +0.01, B -0.22, C -0.02, D +4.89, E -0.08, F -0.41, G -0.52, H +3.95, I -0.57 |
| 20 | `(2 * age - gap) * size / (hits + 1)` | mean 40.30; better on E, F, I | mean 40.15 | A -0.01, B +0.26, C +0.01, D -0.62, E +0.28, F +0.25, G +0.46, H +0.33, I +0.46 |
| 21 | `if(hits, age - gap, age) * size / (hits + 1)` | mean 39.70; better on D, E, H | mean 39.95 | A +0.01, B -0.48, C -0.00, D -9.86, E -4.76, F -3.00, G -2.96, H -5.44, I -3.51 |
| 22 | `if(hits, 0, age * size)` | mean 41.00; better on C, F, I | mean 44.54 | A +2.82, B +0.57, C -0.03, D +13.96, E +2.89, F +2.91, G -2.30, H +9.60, I +1.13 |
| 23 | `res * size / (hits * gap + 1)` | mean 40.80; better on D, H, I | mean 41.66 | A +0.32, B -0.72, C -0.01, D +6.75, E -1.42, F +0.78, G -2.03, H +0.34, I +0.12 |
| 24 | `age * size / (hits + 1) + (age - gap) * hits` | mean 40.10; better on A, B, G | mean 40.25 | A -0.00, B +0.16, C +0.02, D -0.64, E +0.54, F +0.50, G +0.47, H -0.07, I +1.40 |

## Where rule 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 120,809, res 120,809, hits 0, size 50, gap 80,263 | age 48,948, res 49,718, hits 0, size 68, gap 6,648 |
| B | 86.83% | 36% | 24% | age 14,608, res 14,608, hits 0, size 139, gap 13,727 | age 5,832, res 5,912, hits 0, size 158, gap 4,568 |
| C | 2.32% | 10% | 9% | age 14,710, res 14,710, hits 0, size 94, gap 13,637 | age 6,004, res 6,052, hits 0, size 94, gap 5,243 |
| D | 11.26% | 3% | 1% | age 7,272, res 7,414, hits 0, size 699, gap 3,943 | age 7,290, res 14,377, hits 6, size 972, gap 999 |
| E | 29.41% | 58% | 19% | age 13,326, res 13,361, hits 0, size 192, gap 9,937 | age 6,798, res 7,685, hits 2, size 285, gap 127 |
| F | 12.31% | 63% | 10% | age 14,436, res 15,574, hits 0, size 587, gap 5,360 | age 2,998, res 3,579, hits 0, size 833, gap 1,296 |
| G | 51.49% | 53% | 23% | age 71,026, res 71,074, hits 0, size 43, gap 69,580 | age 19,891, res 20,231, hits 0, size 52, gap 17,218 |
| H | 50.67% | 88% | 14% | age 16,386, res 16,418, hits 0, size 44, gap 16,086 | age 7,903, res 9,991, hits 0, size 44, gap 4,002 |
| I | 22.37% | 90% | 6% | age 2,304, res 2,342, hits 0, size 102, gap 1,753 | age 698, res 812, hits 0, size 207, gap 264 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,088, res 13,088, hits 0, size 102, gap 13,088; it was requested again 148,308 requests later. Also in the sample, never requested again: age 6,494, res 6,494, hits 0, size 106, gap 6,494.
* evicted: age 12,110, res 12,110, hits 0, size 144, gap 12,110; it was requested again 20,970 requests later. Also in the sample, never requested again: age 2,834, res 2,834, hits 0, size 157, gap 2,834.
* evicted: age 20,800, res 20,800, hits 0, size 153, gap 20,800; it was requested again 325,053 requests later. Also in the sample, never requested again: age 6,584, res 6,584, hits 0, size 172, gap 6,584.
* evicted: age 15,376, res 15,376, hits 0, size 93, gap 15,376; it was requested again 347,600 requests later. Also in the sample, never requested again: age 10,011, res 10,011, hits 0, size 123, gap 10,011.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
