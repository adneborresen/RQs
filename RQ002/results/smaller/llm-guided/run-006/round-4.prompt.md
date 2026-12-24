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
| 28 | 39.81 | 70.49 | 87.13 | 2.34 | 19.38 | 31.15 | 15.66 | 51.23 | 54.14 | 26.72 | `age * size * min(age / gap, 4) * (1 + 9 * (hits < 1)) / (hits + 1)` |
| 20 | 39.88 | 70.55 | 87.15 | 2.33 | 20.69 | 31.26 | 15.70 | 50.46 | 54.08 | 26.66 | `age * size * (1 + 9 * (hits < 1)) / (hits + 1)` |
| 31 | 39.89 | 70.52 | 87.13 | 2.33 | 20.93 | 31.34 | 15.86 | 50.40 | 53.75 | 26.70 | `age * (size + 100) * (1 + 9 * (hits < 1)) / (hits + 1)` |
| 30 | 39.91 | 70.55 | 87.15 | 2.33 | 21.17 | 30.75 | 15.65 | 50.49 | 54.57 | 26.51 | `age * size * (1 + 9 * (hits < 1)) / ((hits + 1) * (1 + res / (age + 1)))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 27 | 40.05 | 70.56 | 87.26 | 2.33 | 21.03 | 31.57 | 15.78 | 50.58 | 54.44 | 26.91 | `max(age, gap) * size * (1 + 9 * (hits < 1)) / (hits + 1)` |
| 29 | 40.12 | 70.53 | 87.10 | 2.33 | 22.04 | 31.14 | 15.30 | 51.14 | 54.95 | 26.51 | `age * size * (1 + 9 * (hits < 2)) / (hits + 1)` |
| 24 | 40.21 | 70.50 | 87.52 | 2.36 | 18.89 | 31.99 | 15.72 | 52.14 | 55.44 | 27.35 | `max(age, gap) * size / (hits + 1)` |
| 26 | 40.32 | 70.45 | 87.06 | 2.37 | 19.84 | 32.33 | 16.40 | 52.22 | 54.64 | 27.57 | `age * age * size * (1 + 9 * (hits < 1)) / (gap * (hits + 1))` |
| 22 | 40.33 | 70.63 | 87.90 | 2.35 | 20.47 | 32.87 | 15.98 | 49.95 | 55.70 | 27.10 | `min(age, 8000) * size / (hits + 1)` |
| 18 | 40.65 | 70.62 | 87.62 | 2.36 | 18.76 | 32.49 | 16.97 | 52.56 | 56.55 | 27.88 | `age * size * size / (hits + 1)` |
| 21 | 40.75 | 70.84 | 87.04 | 2.34 | 24.85 | 31.43 | 16.37 | 50.48 | 56.25 | 27.13 | `age * size / (hits * gap + 1)` |
| 17 | 40.77 | 70.50 | 87.16 | 2.33 | 23.25 | 31.61 | 15.23 | 51.46 | 58.93 | 26.48 | `age * size / (hits * hits + 1)` |
| 19 | 40.89 | 70.79 | 87.07 | 2.35 | 24.18 | 31.76 | 17.37 | 50.54 | 55.68 | 28.26 | `if(hits, age * size / (hits + gap), age * size)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.48 | 34.08 | 17.38 | 53.18 | 56.30 | 31.03 | `age * size` |
| 25 | 41.15 | 70.47 | 87.91 | 2.38 | 18.20 | 34.57 | 17.39 | 53.45 | 55.89 | 30.08 | `age * age * size / (gap * (hits + 1))` |
| 23 | 41.22 | 70.37 | 87.40 | 2.35 | 23.68 | 32.00 | 16.01 | 52.28 | 59.90 | 27.01 | `min(size, 1000) * age / (hits + 1)` |
| 15 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.08 | 53.60 | 58.65 | 31.03 | `min(size, 1000) * age` |
| 32 | 42.13 | 70.50 | 88.25 | 2.44 | 18.14 | 36.06 | 18.81 | 54.32 | 57.00 | 33.61 | `age * size * res / ((hits + 1) * gap)` |
| 13 | 42.43 | 70.80 | 87.36 | 2.33 | 26.46 | 34.77 | 17.80 | 53.15 | 60.45 | 28.78 | `age * (1 + 9 * (hits < 1))` |
| 11 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.62 | 16.78 | 53.48 | 62.45 | 27.48 | `age / (hits + 1)` |
| 16 | 43.28 | 70.46 | 87.74 | 2.35 | 28.88 | 36.12 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.92 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 14 | 44.14 | 70.97 | 89.59 | 2.84 | 20.28 | 38.37 | 21.19 | 54.68 | 59.14 | 40.15 | `age * size / (gap + 1)` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.68 | 20.87 | 53.86 | 58.70 | 40.48 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.78 | 38.86 | 21.74 | 56.62 | 60.90 | 34.98 | `res` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.31 | 39.20 | 22.75 | 56.65 | 63.04 | 35.35 | `0` |
| 3 | 45.33 | 73.42 | 87.64 | 2.34 | 39.59 | 34.69 | 17.08 | 51.25 | 74.25 | 27.67 | `0 - hits` |
| 12 | 46.52 | 71.77 | 88.67 | 2.77 | 24.80 | 42.45 | 26.90 | 58.36 | 63.10 | 39.90 | `age - gap` |
| 5 | 48.30 | 72.39 | 89.48 | 2.45 | 38.60 | 43.15 | 24.75 | 54.97 | 68.29 | 40.61 | `gap` |
| 7 | 48.67 | 75.65 | 89.38 | 2.40 | 42.20 | 39.20 | 22.55 | 54.58 | 76.72 | 35.36 | `0 - res` |
| 6 | 54.06 | 75.77 | 90.25 | 3.36 | 43.03 | 47.82 | 39.12 | 61.37 | 73.80 | 52.05 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * age * size / (gap * (hits + 1))` | mean 39.70; better on B, E, H, F | mean 41.15 | A -0.01, B +0.50, C +0.03, D -0.19, E +2.92, F +1.75, G +1.48, H +0.87, I +3.07 |
| 26 | `age * age * size * (1 + 9 * (hits < 1)) / (gap * (hits + 1))` | mean 39.60; better on B, E, H, I | mean 40.32 | A -0.10, B -0.09, C +0.04, D -0.85, E +1.06, F +0.70, G +1.76, H +0.56, I +0.90 |
| 27 | `max(age, gap) * size * (1 + 9 * (hits < 1)) / (hits + 1)` | mean 39.80; better on B, E | mean 40.05 | A +0.02, B +0.12, C +0.00, D +0.34, E +0.31, F +0.08, G +0.12, H +0.37, I +0.25 |
| 28 | `age * size * min(age / gap, 4) * (1 + 9 * (hits < 1)) / (hits + 1)` | mean 39.60; better on B, E, I | mean 39.81 | A -0.06, B -0.02, C +0.01, D -1.31, E -0.11, F -0.04, G +0.77, H +0.07, I +0.06 |
| 29 | `age * size * (1 + 9 * (hits < 2)) / (hits + 1)` | mean 39.90; better on B, E | mean 40.12 | A -0.02, B -0.05, C -0.00, D +1.36, E -0.12, F -0.40, G +0.68, H +0.87, I -0.16 |
| 30 | `age * size * (1 + 9 * (hits < 1)) / ((hits + 1) * (1 + res / (age + 1)))` | mean 39.90; better on D, H | mean 39.91 | A +0.00, B +0.00, C +0.00, D +0.48, E -0.52, F -0.05, G +0.03, H +0.50, I -0.15 |
| 31 | `age * (size + 100) * (1 + 9 * (hits < 1)) / (hits + 1)` | mean 39.90; better on A, H | mean 39.89 | A -0.03, B -0.01, C -0.00, D +0.24, E +0.07, F +0.16, G -0.06, H -0.32, I +0.04 |
| 32 | `age * size * res / ((hits + 1) * gap)` | mean 40.30; better on D, H, G | mean 42.13 | A +0.01, B +0.31, C +0.05, D +1.67, E +1.99, F +1.43, G +1.13, H +0.70, I +2.59 |

## Where rule 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 79,108, res 79,108, hits 0, size 50, gap 65,391 | age 61,376, res 63,427, hits 1, size 50, gap 438 |
| B | 86.73% | 36% | 24% | age 12,095, res 12,095, hits 0, size 139, gap 11,269 | age 5,896, res 5,998, hits 0, size 160, gap 3,168 |
| C | 2.31% | 10% | 9% | age 12,891, res 12,891, hits 0, size 94, gap 12,003 | age 5,683, res 5,768, hits 0, size 94, gap 4,215 |
| D | 11.43% | 5% | 1% | age 3,674, res 3,692, hits 0, size 691, gap 2,232 | age 7,450, res 14,516, hits 7, size 922, gap 982 |
| E | 29.20% | 58% | 19% | age 10,642, res 10,650, hits 0, size 179, gap 7,349 | age 10,544, res 12,152, hits 2, size 275, gap 45 |
| F | 12.17% | 62% | 9% | age 14,104, res 15,241, hits 0, size 588, gap 4,765 | age 3,471, res 4,213, hits 1, size 815, gap 988 |
| G | 50.97% | 52% | 23% | age 63,667, res 63,667, hits 0, size 43, gap 62,074 | age 20,188, res 20,958, hits 0, size 58, gap 13,714 |
| H | 50.17% | 87% | 15% | age 13,662, res 13,686, hits 0, size 44, gap 13,380 | age 9,006, res 12,414, hits 2, size 71, gap 3,146 |
| I | 22.12% | 90% | 6% | age 1,798, res 1,810, hits 0, size 102, gap 1,380 | age 843, res 1,018, hits 1, size 206, gap 178 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,650, res 9,650, hits 0, size 92, gap 9,650; it was requested again 36,783 requests later. Also in the sample, never requested again: age 6,553, res 6,553, hits 0, size 129, gap 6,553.
* evicted: age 13,982, res 13,982, hits 0, size 140, gap 13,982; it was requested again 332,897 requests later. Also in the sample, never requested again: age 323, res 323, hits 0, size 155, gap 323.
* evicted: age 12,186, res 12,186, hits 0, size 134, gap 12,186; it was requested again 346,396 requests later. Also in the sample, never requested again: age 4,908, res 4,908, hits 0, size 160, gap 4,908.
* evicted: age 11,348, res 11,348, hits 0, size 138, gap 11,348; it was requested again 324,699 requests later. Also in the sample, never requested again: age 6,975, res 6,975, hits 0, size 145, gap 6,975.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
