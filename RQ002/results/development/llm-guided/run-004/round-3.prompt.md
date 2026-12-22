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
| 21 | 39.83 | 70.48 | 87.23 | 2.35 | 18.70 | 31.67 | 15.88 | 51.20 | 53.82 | 27.14 | `age * (size + 30) / if(hits, hits + 6, 1)` |
| 14 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `age * (size + 30) / if(hits, hits + 3, 1)` |
| 18 | 39.86 | 70.46 | 87.37 | 2.35 | 17.91 | 31.67 | 15.92 | 51.68 | 53.97 | 27.36 | `age * (size + 30) / if(hits, min(hits, 2 * res / age) + 3, 1)` |
| 20 | 39.90 | 70.48 | 87.14 | 2.35 | 18.79 | 31.74 | 16.00 | 51.25 | 53.77 | 27.63 | `age * (size + 30) / if(hits, min(hits, 5) * 3 + 2, 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.90 | 70.45 | 87.45 | 2.36 | 17.62 | 31.80 | 15.80 | 51.99 | 54.34 | 27.34 | `(age + max(age - gap, 0)) * (size + 30) / if(hits, hits + 3, 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 17 | 40.00 | 70.47 | 87.29 | 2.35 | 18.09 | 32.04 | 16.13 | 51.62 | 54.04 | 27.94 | `age * (size + 30) / if(hits, min(hits, 8) + 3, 1)` |
| 15 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(age + gap) * (size + 30) / (hits + 1)` |
| 19 | 40.19 | 70.44 | 87.48 | 2.37 | 17.78 | 32.48 | 16.18 | 52.35 | 54.66 | 27.98 | `age * (size + 30) / (hits * min(1, 4 * gap / age) + 1)` |
| 13 | 40.28 | 70.35 | 87.35 | 2.34 | 20.09 | 32.15 | 15.88 | 51.90 | 55.29 | 27.14 | `age / (hits + 1) * (age / (hits + 1)) * (size + 30)` |
| 22 | 40.29 | 70.62 | 87.37 | 2.36 | 18.53 | 32.11 | 16.41 | 51.88 | 55.83 | 27.52 | `age * (size + 30) * (size + 30) / if(hits, hits + 3, 1)` |
| 24 | 40.31 | 70.45 | 87.47 | 2.37 | 17.35 | 32.74 | 16.71 | 52.26 | 54.42 | 29.08 | `age * (size + 30) / if(hits, min(hits, 8 * gap / age) + 2, 1)` |
| 16 | 40.63 | 70.48 | 87.02 | 2.33 | 23.05 | 31.58 | 15.34 | 50.99 | 58.39 | 26.45 | `age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 12 | 40.93 | 70.47 | 88.03 | 2.38 | 16.72 | 33.96 | 17.07 | 53.06 | 55.91 | 30.78 | `(size + 30) * (age + res / (hits + 1))` |
| 11 | 40.93 | 70.45 | 87.94 | 2.39 | 16.54 | 34.11 | 17.21 | 53.03 | 55.82 | 30.91 | `age * (size + 30)` |
| 10 | 41.04 | 70.48 | 87.94 | 2.36 | 18.68 | 34.30 | 16.74 | 52.69 | 56.08 | 30.13 | `(size + 30) * res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 30) / if(hits, min(hits, 8) + 3, 1)` | mean 39.70; better on D, H | mean 40.00 | A -0.00, B +0.03, C +0.00, D -0.33, E +0.39, F +0.43, G +0.11, H -0.09, I +0.92 |
| 18 | `age * (size + 30) / if(hits, min(hits, 2 * res / age) + 3, 1)` | mean 39.70; better on D, H | mean 39.86 | A -0.01, B +0.11, C +0.00, D -0.51, E +0.03, F +0.22, G +0.17, H -0.17, I +0.33 |
| 19 | `age * (size + 30) / (hits * min(1, 4 * gap / age) + 1)` | mean 39.80; better on D, E, H | mean 40.19 | A -0.02, B +0.10, C +0.01, D -0.62, E +0.81, F +0.64, G +0.52, H +0.08, I +0.99 |
| 20 | `age * (size + 30) / if(hits, min(hits, 5) * 3 + 2, 1)` | mean 39.80; better on G, I, B, E | mean 39.90 | A +0.01, B -0.13, C -0.00, D +0.37, E +0.09, F +0.30, G -0.26, H -0.37, I +0.60 |
| 21 | `age * (size + 30) / if(hits, hits + 6, 1)` | mean 39.82; better on G, B, H | mean 39.83 | A +0.01, B -0.03, C -0.00, D +0.28, E +0.03, F +0.18, G -0.31, H -0.31, I +0.11 |
| 22 | `age * (size + 30) * (size + 30) / if(hits, hits + 3, 1)` | mean 40.30; better on H, G | mean 40.29 | A +0.15, B +0.11, C +0.01, D +0.11, E +0.47, F +0.71, G +0.37, H +1.70, I +0.49 |
| 23 | `(age + max(age - gap, 0)) * (size + 30) / if(hits, hits + 3, 1)` | mean 39.80; better on D, H, E | mean 39.90 | A -0.02, B +0.18, C +0.01, D -0.80, E +0.15, F +0.10, G +0.47, H +0.20, I +0.31 |
| 24 | `age * (size + 30) / if(hits, min(hits, 8 * gap / age) + 2, 1)` | mean 39.75; better on D, H | mean 40.31 | A -0.02, B +0.21, C +0.02, D -1.08, E +1.09, F +1.01, G +0.75, H +0.28, I +2.05 |

## Where rule 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 65,110, res 65,110, hits 0, size 50, gap 56,401 | age 37,420, res 37,630, hits 1, size 68, gap 430 |
| B | 86.87% | 36% | 24% | age 12,099, res 12,099, hits 0, size 140, gap 11,358 | age 6,439, res 6,546, hits 0, size 159, gap 2,538 |
| C | 2.31% | 10% | 9% | age 12,802, res 12,802, hits 0, size 94, gap 11,934 | age 6,036, res 6,081, hits 0, size 94, gap 3,881 |
| D | 11.37% | 4% | 1% | age 5,551, res 5,610, hits 0, size 696, gap 3,695 | age 7,965, res 13,749, hits 6, size 911, gap 994 |
| E | 29.77% | 59% | 20% | age 10,820, res 10,877, hits 0, size 184, gap 8,071 | age 9,836, res 10,970, hits 1, size 285, gap 52 |
| F | 12.47% | 63% | 11% | age 16,432, res 17,482, hits 0, size 589, gap 4,494 | age 4,436, res 5,274, hits 1, size 818, gap 926 |
| G | 50.88% | 52% | 25% | age 57,316, res 57,316, hits 0, size 43, gap 56,020 | age 23,103, res 23,564, hits 0, size 94, gap 13,372 |
| H | 49.89% | 87% | 15% | age 14,576, res 14,590, hits 0, size 44, gap 14,281 | age 9,359, res 11,948, hits 1, size 72, gap 3,038 |
| I | 22.52% | 90% | 7% | age 1,870, res 1,876, hits 0, size 102, gap 1,444 | age 1,008, res 1,220, hits 1, size 206, gap 175 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,065, res 11,065, hits 0, size 150, gap 11,065; it was requested again 19,197 requests later. Also in the sample, never requested again: age 25,576, res 25,579, hits 1, size 154, gap 3.
* evicted: age 5,916, res 5,916, hits 0, size 156, gap 5,916; it was requested again 500,882 requests later. Also in the sample, never requested again: age 2,778, res 2,778, hits 0, size 162, gap 2,778.
* evicted: age 11,524, res 11,524, hits 0, size 126, gap 11,524; it was requested again 166,564 requests later. Also in the sample, never requested again: age 17,775, res 28,569, hits 2, size 160, gap 10,792.
* evicted: age 80,217, res 80,233, hits 5, size 142, gap 1; it was requested again 259,230 requests later. Also in the sample, never requested again: age 4,248, res 4,248, hits 0, size 158, gap 4,248.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
