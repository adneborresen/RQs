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
| 20 | 39.88 | 70.55 | 87.15 | 2.33 | 20.69 | 31.26 | 15.70 | 50.46 | 54.08 | 26.66 | `age * size * (1 + 9 * (hits < 1)) / (hits + 1)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 24 | 40.21 | 70.50 | 87.52 | 2.36 | 18.89 | 31.99 | 15.72 | 52.14 | 55.44 | 27.35 | `max(age, gap) * size / (hits + 1)` |
| 22 | 40.33 | 70.63 | 87.90 | 2.35 | 20.47 | 32.87 | 15.98 | 49.95 | 55.70 | 27.10 | `min(age, 8000) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 40.65 | 70.62 | 87.62 | 2.36 | 18.76 | 32.49 | 16.97 | 52.56 | 56.55 | 27.88 | `age * size * size / (hits + 1)` |
| 21 | 40.75 | 70.84 | 87.04 | 2.34 | 24.85 | 31.43 | 16.37 | 50.48 | 56.25 | 27.13 | `age * size / (hits * gap + 1)` |
| 17 | 40.77 | 70.50 | 87.16 | 2.33 | 23.25 | 31.61 | 15.23 | 51.46 | 58.93 | 26.48 | `age * size / (hits * hits + 1)` |
| 19 | 40.89 | 70.79 | 87.07 | 2.35 | 24.18 | 31.76 | 17.37 | 50.54 | 55.68 | 28.26 | `if(hits, age * size / (hits + gap), age * size)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.48 | 34.08 | 17.38 | 53.18 | 56.30 | 31.03 | `age * size` |
| 23 | 41.22 | 70.37 | 87.40 | 2.35 | 23.68 | 32.00 | 16.01 | 52.28 | 59.90 | 27.01 | `min(size, 1000) * age / (hits + 1)` |
| 15 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.08 | 53.60 | 58.65 | 31.03 | `min(size, 1000) * age` |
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
| 17 | `age * size / (hits * hits + 1)` | mean 39.60; better on D, E, H, F | mean 40.77 | A +0.02, B -0.24, C -0.02, D +4.86, E -0.04, F -0.41, G -0.52, H +3.92, I -0.53 |
| 18 | `age * size * size / (hits + 1)` | mean 40.30; better on H, D, F | mean 40.65 | A +0.14, B +0.22, C +0.01, D +0.37, E +0.84, F +1.33, G +0.59, H +1.54, I +0.88 |
| 19 | `if(hits, age * size / (hits + gap), age * size)` | mean 39.80; better on E, G, I | mean 40.89 | A +0.30, B -0.34, C -0.00, D +5.79, E +0.11, F +1.73, G -1.43, H +0.66, I +1.25 |
| 20 | `age * size * (1 + 9 * (hits < 1)) / (hits + 1)` | mean 39.60; better on B, E, F, I | mean 39.88 | A +0.07, B -0.26, C -0.03, D +2.30, E -0.38, F +0.06, G -1.52, H -0.94, I -0.34 |
| 21 | `age * size / (hits * gap + 1)` | mean 40.00; better on E, I, G | mean 40.75 | A +0.36, B -0.37, C -0.01, D +6.46, E -0.22, F +0.73, G -1.49, H +1.23, I +0.12 |
| 22 | `min(age, 8000) * size / (hits + 1)` | mean 39.90; better on A, B, G | mean 40.33 | A +0.15, B +0.50, C -0.00, D +2.08, E +1.22, F +0.34, G -2.02, H +0.69, I +0.09 |
| 23 | `min(size, 1000) * age / (hits + 1)` | mean 40.50; better on H, D, A | mean 41.22 | A +0.01, B -0.54, C -0.04, D +2.21, E -2.56, F -2.07, G -1.32, H +1.24, I -4.02 |
| 24 | `max(age, gap) * size / (hits + 1)` | mean 39.80; better on E, I, H | mean 40.21 | A +0.02, B +0.12, C +0.00, D +0.50, E +0.34, F +0.08, G +0.16, H +0.43, I +0.34 |

## Where rule 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.36% | 0% | 0% | age 35,868, res 35,868, hits 0, size 50, gap 32,786 | age 112,552, res 112,870, hits 1, size 50, gap 331 |
| B | 86.92% | 36% | 24% | age 8,592, res 8,592, hits 0, size 139, gap 7,885 | age 11,304, res 13,056, hits 1, size 160, gap 771 |
| C | 2.31% | 10% | 9% | age 9,506, res 9,506, hits 0, size 94, gap 8,760 | age 5,888, res 5,994, hits 0, size 94, gap 2,231 |
| D | 12.05% | 10% | 4% | age 872, res 872, hits 0, size 359, gap 845 | age 12,920, res 19,699, hits 7, size 550, gap 992 |
| E | 29.35% | 58% | 20% | age 6,998, res 7,005, hits 0, size 192, gap 5,003 | age 17,426, res 19,458, hits 2, size 278, gap 26 |
| F | 12.28% | 63% | 9% | age 13,142, res 13,736, hits 0, size 584, gap 3,491 | age 4,960, res 5,750, hits 1, size 812, gap 812 |
| G | 50.19% | 51% | 25% | age 49,097, res 49,097, hits 0, size 43, gap 47,820 | age 28,042, res 29,514, hits 0, size 113, gap 8,132 |
| H | 50.01% | 87% | 17% | age 8,500, res 8,515, hits 0, size 44, gap 8,327 | age 25,809, res 51,010, hits 6, size 110, gap 1,938 |
| I | 22.12% | 90% | 7% | age 1,301, res 1,302, hits 0, size 102, gap 1,024 | age 1,552, res 1,848, hits 1, size 206, gap 135 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,996, res 11,996, hits 0, size 131, gap 11,996; it was requested again 69,784 requests later. Also in the sample, never requested again: age 8,980, res 8,989, hits 1, size 151, gap 9.
* evicted: age 7,170, res 7,170, hits 0, size 153, gap 7,170; it was requested again 31,325 requests later. Also in the sample, never requested again: age 78,612, res 78,614, hits 2, size 166, gap 1.
* evicted: age 8,396, res 8,396, hits 0, size 119, gap 8,396; it was requested again 953,568 requests later. Also in the sample, never requested again: age 13,768, res 13,769, hits 1, size 171, gap 1.
* evicted: age 3,188, res 3,188, hits 0, size 148, gap 3,188; it was requested again 48,870 requests later. Also in the sample, never requested again: age 52,524, res 52,561, hits 1, size 157, gap 37.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
