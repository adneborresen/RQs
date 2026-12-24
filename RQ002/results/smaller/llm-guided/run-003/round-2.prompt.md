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
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `age * size / (hits + 1)` |
| 16 | 40.74 | 70.83 | 87.04 | 2.34 | 24.73 | 31.42 | 16.38 | 50.50 | 56.25 | 27.14 | `age * size / (gap * hits + 1)` |
| 11 | 41.03 | 70.48 | 87.94 | 2.40 | 16.53 | 34.08 | 17.38 | 53.20 | 56.27 | 31.03 | `age * size` |
| 15 | 42.09 | 71.14 | 87.40 | 2.35 | 27.95 | 32.97 | 17.95 | 51.55 | 58.18 | 29.35 | `if(hits, age * size / gap, 1000000000 + age)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.61 | 16.81 | 53.48 | 62.43 | 27.49 | `age / (hits + 1)` |
| 13 | 42.95 | 73.04 | 87.88 | 2.34 | 28.12 | 34.30 | 17.92 | 51.51 | 62.92 | 28.54 | `if(hits, age - gap, 1000000000 + age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.89 | `age` |
| 14 | 43.70 | 72.75 | 87.05 | 2.34 | 33.33 | 33.58 | 17.11 | 51.75 | 67.65 | 27.69 | `age / (gap * hits + 1)` |
| 9 | 43.96 | 73.17 | 87.41 | 2.35 | 32.36 | 34.76 | 18.70 | 51.63 | 65.66 | 29.65 | `if(hits, age / gap, 1000000000 + age)` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.71 | 20.91 | 53.88 | 58.67 | 40.48 | `size` |
| 1 | 44.83 | 70.63 | 88.41 | 2.49 | 28.79 | 38.87 | 21.75 | 56.62 | 60.88 | 35.00 | `res` |
| 8 | 45.22 | 71.62 | 88.47 | 2.49 | 27.37 | 39.22 | 22.75 | 56.61 | 63.04 | 35.38 | `0` |
| 3 | 45.40 | 73.45 | 87.63 | 2.34 | 40.17 | 34.70 | 17.08 | 51.30 | 74.22 | 27.75 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.47 | 2.46 | 38.06 | 43.13 | 24.77 | 54.97 | 68.34 | 40.64 | `gap` |
| 7 | 48.73 | 75.60 | 89.41 | 2.40 | 42.14 | 39.27 | 22.77 | 54.59 | 76.76 | 35.64 | `0 - res` |
| 6 | 54.02 | 75.78 | 90.25 | 3.36 | 43.09 | 47.79 | 39.15 | 61.28 | 73.67 | 51.83 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `if(hits, age / gap, 1000000000 + age)` | mean 41.20; better on B, E, F, I | mean 43.96 | A +2.68, B -0.50, C -0.01, D +2.41, E -1.83, F -0.19, G -3.47, H +5.29, I -1.24 |
| 10 | `age * size / (hits + 1)` | mean 42.50; better on F, G, C, D | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.56, E -4.91, F -3.26, G -3.11, H -5.37, I -3.88 |
| 11 | `age * size` | mean 43.20; better on D, H, F | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.41, E -2.51, F -1.50, G -1.90, H -4.09, I +0.15 |
| 12 | `age / (hits + 1)` | mean 42.90; better on C, E, I | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.09, E -2.98, F -2.08, G -1.62, H +2.06, I -3.40 |
| 13 | `if(hits, age - gap, 1000000000 + age)` | mean 41.60; better on B, E, I | mean 42.95 | A +2.55, B -0.03, C -0.02, D -1.83, E -2.29, F -0.96, G -3.59, H +2.56, I -2.35 |
| 14 | `age / (gap * hits + 1)` | mean 41.40; better on B, E, F, G | mean 43.70 | A +2.25, B -0.86, C -0.01, D +3.39, E -3.01, F -1.78, G -3.34, H +7.29, I -3.20 |
| 15 | `if(hits, age * size / gap, 1000000000 + age)` | mean 41.90; better on D, H, E | mean 42.09 | A +0.65, B -0.51, C -0.00, D -2.00, E -3.62, F -0.94, G -3.54, H -2.19, I -1.54 |
| 16 | `age * size / (gap * hits + 1)` | mean 42.00; better on B, F, H, I | mean 40.74 | A +0.34, B -0.87, C -0.01, D -5.22, E -5.17, F -2.50, G -4.60, H -4.11, I -3.75 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 133,161, res 133,161, hits 0, size 50, gap 85,750 | age 54,505, res 54,505, hits 0, size 50, gap 6,032 |
| B | 87.02% | 36% | 24% | age 15,316, res 15,326, hits 0, size 139, gap 14,375 | age 6,244, res 6,317, hits 0, size 159, gap 4,778 |
| C | 2.32% | 10% | 9% | age 15,335, res 15,343, hits 0, size 94, gap 14,220 | age 6,360, res 6,384, hits 0, size 94, gap 5,450 |
| D | 11.36% | 4% | 1% | age 7,834, res 8,260, hits 0, size 700, gap 4,641 | age 7,546, res 15,002, hits 7, size 939, gap 994 |
| E | 29.75% | 59% | 19% | age 14,728, res 14,930, hits 0, size 189, gap 10,630 | age 6,879, res 7,524, hits 1, size 284, gap 116 |
| F | 12.30% | 63% | 10% | age 14,352, res 15,666, hits 0, size 593, gap 6,444 | age 3,084, res 3,604, hits 0, size 834, gap 1,332 |
| G | 51.63% | 53% | 23% | age 74,202, res 74,238, hits 0, size 43, gap 72,460 | age 20,636, res 21,050, hits 0, size 45, gap 18,103 |
| H | 51.17% | 88% | 14% | age 21,606, res 21,624, hits 0, size 44, gap 21,203 | age 10,258, res 12,194, hits 0, size 44, gap 4,460 |
| I | 22.35% | 90% | 7% | age 2,544, res 2,602, hits 0, size 102, gap 1,953 | age 748, res 852, hits 0, size 205, gap 251 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 19,158, res 19,158, hits 0, size 88, gap 19,158; it was requested again 111,625 requests later. Also in the sample, never requested again: age 15,035, res 15,080, hits 2, size 177, gap 35.
* evicted: age 72,041, res 72,045, hits 3, size 91, gap 2; it was requested again 280,967 requests later. Also in the sample, never requested again: age 3,361, res 3,361, hits 0, size 169, gap 3,361.
* evicted: age 12,200, res 12,200, hits 0, size 144, gap 12,200; it was requested again 169,340 requests later. Also in the sample, never requested again: age 4,631, res 4,633, hits 1, size 153, gap 2.
* evicted: age 11,698, res 11,698, hits 0, size 168, gap 11,698; it was requested again 640,048 requests later. Also in the sample, never requested again: age 3,531, res 3,531, hits 0, size 168, gap 3,531.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
