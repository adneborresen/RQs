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
| 23 | 39.83 | 70.40 | 87.36 | 2.34 | 18.50 | 31.82 | 15.64 | 51.68 | 53.68 | 27.08 | `age * (size + 200) / (hits + 1)` |
| 20 | 39.87 | 70.49 | 87.16 | 2.35 | 19.09 | 31.39 | 15.56 | 51.43 | 54.60 | 26.77 | `age * size * (1 + (1 > hits)) / (hits + 1)` |
| 14 | 39.99 | 70.48 | 87.39 | 2.35 | 18.38 | 31.65 | 15.62 | 51.99 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 17 | 40.26 | 70.52 | 87.45 | 2.35 | 19.93 | 32.03 | 15.65 | 51.83 | 55.30 | 27.29 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 40.64 | 70.62 | 87.62 | 2.37 | 18.76 | 32.47 | 16.97 | 52.54 | 56.53 | 27.87 | `age * size * size / (hits + 1)` |
| 18 | 40.79 | 70.50 | 87.17 | 2.33 | 23.28 | 31.63 | 15.24 | 51.47 | 59.01 | 26.45 | `age * size / (hits * hits + 1)` |
| 24 | 40.98 | 70.52 | 87.33 | 2.34 | 23.74 | 33.30 | 15.48 | 51.49 | 57.47 | 27.13 | `min(age, res / (hits + 1)) * size / (hits + 1)` |
| 10 | 41.04 | 70.48 | 87.94 | 2.40 | 16.52 | 34.07 | 17.39 | 53.20 | 56.30 | 31.03 | `age * size` |
| 22 | 41.04 | 70.36 | 87.99 | 2.36 | 18.48 | 34.41 | 17.17 | 53.02 | 55.19 | 30.40 | `age * size * res / (hits + 1)` |
| 16 | 41.72 | 70.62 | 88.10 | 2.53 | 16.95 | 34.55 | 18.43 | 53.90 | 57.55 | 32.83 | `age * size * size` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.83 | 33.61 | 16.79 | 53.49 | 62.45 | 27.48 | `age / (hits + 1)` |
| 15 | 43.40 | 70.54 | 87.91 | 2.35 | 29.37 | 35.97 | 18.01 | 54.57 | 61.82 | 30.08 | `min(age, res / (hits + 1))` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 13 | 43.76 | 70.48 | 87.89 | 2.34 | 29.57 | 34.48 | 17.29 | 54.39 | 70.13 | 27.27 | `age - 1000 * hits` |
| 21 | 43.91 | 70.95 | 89.33 | 2.38 | 29.00 | 39.24 | 19.00 | 52.12 | 58.15 | 35.02 | `min(age, gap) * size / (hits + 1)` |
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
| 17 | `(age + gap) * size / (hits + 1)` | mean 40.20; better on E, H, I | mean 40.26 | A +0.04, B +0.06, C -0.00, D +1.55, E +0.37, F +0.03, G -0.16, H +0.30, I +0.27 |
| 18 | `age * size / (hits * hits + 1)` | mean 39.60; better on H, I, F | mean 40.79 | A +0.02, B -0.22, C -0.02, D +4.91, E -0.03, F -0.38, G -0.53, H +4.00, I -0.56 |
| 19 | `age * size * size / (hits + 1)` | mean 39.80; better on D, I | mean 40.64 | A +0.14, B +0.23, C +0.02, D +0.38, E +0.81, F +1.35, G +0.55, H +1.52, I +0.85 |
| 20 | `age * size * (1 + (1 > hits)) / (hits + 1)` | mean 39.40; better on E, F, B | mean 39.87 | A +0.01, B -0.23, C -0.01, D +0.72, E -0.27, F -0.06, G -0.56, H -0.41, I -0.25 |
| 21 | `min(age, gap) * size / (hits + 1)` | mean 39.50; better on B, E, I | mean 43.91 | A +0.02, B +0.16, C +0.02, D -2.56, E -0.95, F -0.81, G -2.40, H -3.30, I +1.16 |
| 22 | `age * size * res / (hits + 1)` | mean 40.30; better on E, I | mean 41.04 | A -0.13, B +0.60, C +0.01, D +0.10, E +2.76, F +1.56, G +1.02, H +0.18, I +3.39 |
| 23 | `age * (size + 200) / (hits + 1)` | mean 40.00; better on G, F | mean 39.83 | A -0.09, B -0.03, C -0.01, D +0.12, E +0.17, F +0.02, G -0.32, H -1.33, I +0.07 |
| 24 | `min(age, res / (hits + 1)) * size / (hits + 1)` | mean 40.60; better on H, E | mean 40.98 | A +0.04, B -0.06, C -0.02, D +5.36, E +1.65, F -0.14, G -0.51, H +2.46, I +0.11 |

## Where rule 23 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 96,200, res 96,200, hits 0, size 50, gap 78,530 | age 41,266, res 41,266, hits 0, size 50, gap 10,180 |
| B | 86.92% | 36% | 25% | age 15,217, res 15,217, hits 0, size 140, gap 14,498 | age 6,735, res 6,843, hits 0, size 160, gap 5,318 |
| C | 2.32% | 10% | 9% | age 15,125, res 15,127, hits 0, size 94, gap 13,962 | age 6,441, res 6,495, hits 0, size 94, gap 5,719 |
| D | 11.29% | 4% | 1% | age 8,002, res 8,359, hits 0, size 699, gap 4,840 | age 8,698, res 15,914, hits 7, size 959, gap 990 |
| E | 29.86% | 59% | 23% | age 11,678, res 11,756, hits 0, size 185, gap 9,056 | age 6,380, res 6,870, hits 1, size 304, gap 114 |
| F | 12.35% | 63% | 14% | age 13,418, res 14,139, hits 0, size 589, gap 5,884 | age 2,921, res 3,417, hits 0, size 864, gap 1,196 |
| G | 51.22% | 52% | 27% | age 55,814, res 55,828, hits 0, size 43, gap 54,692 | age 21,676, res 22,484, hits 0, size 115, gap 17,958 |
| H | 49.19% | 87% | 16% | age 12,555, res 12,597, hits 0, size 44, gap 12,266 | age 7,796, res 10,649, hits 2, size 96, gap 2,834 |
| I | 22.47% | 90% | 8% | age 1,922, res 1,952, hits 0, size 102, gap 1,577 | age 672, res 766, hits 0, size 242, gap 286 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 22,901, res 22,901, hits 0, size 149, gap 22,901; it was requested again 286,741 requests later. Also in the sample, never requested again: age 20,377, res 20,396, hits 1, size 178, gap 19.
* evicted: age 13,167, res 13,167, hits 0, size 141, gap 13,167; it was requested again 288,733 requests later. Also in the sample, never requested again: age 10,391, res 10,391, hits 0, size 158, gap 10,391.
* evicted: age 19,645, res 19,645, hits 0, size 100, gap 19,645; it was requested again 107,833 requests later. Also in the sample, never requested again: age 14,432, res 14,432, hits 0, size 144, gap 14,432.
* evicted: age 12,522, res 12,522, hits 0, size 152, gap 12,522; it was requested again 377,562 requests later. Also in the sample, never requested again: age 5,477, res 5,477, hits 0, size 155, gap 5,477.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
