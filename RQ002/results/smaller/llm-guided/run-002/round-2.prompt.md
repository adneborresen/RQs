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
| 12 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 11 | 41.22 | 70.42 | 87.91 | 2.35 | 17.56 | 36.30 | 18.41 | 54.20 | 52.99 | 30.84 | `age + size / 8` |
| 15 | 42.36 | 72.07 | 87.71 | 2.33 | 27.14 | 33.86 | 17.63 | 50.51 | 61.67 | 28.34 | `if(hits, age - gap, age * size)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.49 | 62.46 | 27.48 | `age / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.85 | 36.12 | 18.75 | 54.77 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `age` |
| 10 | 43.66 | 70.61 | 87.14 | 2.33 | 33.46 | 33.33 | 16.43 | 52.89 | 69.62 | 27.12 | `age / (hits * hits + 1)` |
| 14 | 44.38 | 70.99 | 89.39 | 2.38 | 29.49 | 39.52 | 20.09 | 52.56 | 58.89 | 36.15 | `size * gap / (hits + 1)` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `size` |
| 16 | 44.67 | 70.82 | 87.62 | 2.34 | 35.93 | 33.89 | 16.91 | 53.65 | 73.52 | 27.38 | `age - 5000 * hits` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `gap` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (hits + 1)` | mean 43.20; better on B, E, F | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.06, E -2.98, F -2.10, G -1.62, H +2.10, I -3.41 |
| 10 | `age / (hits * hits + 1)` | mean 43.30; better on E, F, B | mean 43.66 | A +0.12, B -0.78, C -0.02, D +3.52, E -3.27, F -2.45, G -2.21, H +9.26, I -3.77 |
| 11 | `age + size / 8` | mean 43.50; better on D, C | mean 41.22 | A -0.07, B -0.01, C +0.00, D -12.38, E -0.30, F -0.47, G -0.91, H -7.37, I -0.05 |
| 12 | `age * size / (hits + 1)` | mean 43.80; better on D, A | mean 40.00 | A -0.00, B -0.51, C +0.00, D -11.53, E -4.93, F -3.26, G -3.13, H -5.34, I -3.87 |
| 13 | `if(hits, age - gap, age)` | mean 43.40; better on B, E, G, H | mean 43.28 | A -2.98, B +0.11, C +0.01, D -10.96, E +1.40, F +1.68, G +3.54, H -14.32, I +2.76 |
| 14 | `size * gap / (hits + 1)` | mean 44.00; better on D, E, F | mean 44.38 | A -0.01, B -0.14, C -0.48, D +4.90, E +1.83, F -0.78, G -1.39, H +0.26, I -4.32 |
| 15 | `if(hits, age - gap, age * size)` | mean 43.60; better on A, D, B | mean 42.36 | A -1.37, B +0.08, C -0.01, D -12.67, E -0.85, F +0.56, G -0.72, H -12.62, I +0.63 |
| 16 | `age - 5000 * hits` | mean 43.70; better on E, F, H | mean 44.67 | A +0.33, B -0.29, C -0.02, D +5.98, E -2.70, F -1.98, G -1.45, H +13.16, I -3.52 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 127,264, res 127,528, hits 0, size 50, gap 83,355 | age 46,309, res 46,309, hits 0, size 50, gap 2,755 |
| B | 87.03% | 36% | 24% | age 15,456, res 15,460, hits 0, size 139, gap 14,342 | age 5,996, res 6,076, hits 0, size 159, gap 4,664 |
| C | 2.32% | 10% | 9% | age 15,535, res 15,542, hits 0, size 94, gap 14,313 | age 6,537, res 6,631, hits 0, size 94, gap 5,837 |
| D | 11.36% | 4% | 1% | age 7,693, res 8,088, hits 0, size 700, gap 4,542 | age 7,844, res 14,701, hits 6, size 968, gap 982 |
| E | 29.71% | 59% | 19% | age 14,322, res 14,514, hits 0, size 188, gap 10,696 | age 7,360, res 8,080, hits 2, size 284, gap 106 |
| F | 12.30% | 63% | 10% | age 14,761, res 15,890, hits 0, size 589, gap 6,122 | age 3,069, res 3,608, hits 0, size 830, gap 1,377 |
| G | 51.62% | 53% | 23% | age 74,898, res 74,965, hits 0, size 43, gap 73,244 | age 20,919, res 21,229, hits 0, size 45, gap 17,854 |
| H | 51.21% | 88% | 14% | age 21,637, res 21,668, hits 0, size 44, gap 21,194 | age 10,686, res 12,428, hits 0, size 44, gap 4,340 |
| I | 22.36% | 90% | 7% | age 2,529, res 2,590, hits 0, size 102, gap 2,006 | age 754, res 861, hits 0, size 205, gap 266 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,884, res 13,884, hits 0, size 131, gap 13,884; it was requested again 74,140 requests later. Also in the sample, never requested again: age 3,233, res 3,233, hits 0, size 154, gap 3,233.
* evicted: age 15,273, res 15,273, hits 0, size 155, gap 15,273; it was requested again 295,405 requests later. Also in the sample, never requested again: age 7,074, res 7,074, hits 0, size 161, gap 7,074.
* evicted: age 21,342, res 21,342, hits 0, size 93, gap 21,342; it was requested again 931,376 requests later. Also in the sample, never requested again: age 7,963, res 7,963, hits 0, size 128, gap 7,963.
* evicted: age 15,722, res 15,722, hits 0, size 135, gap 15,722; it was requested again 352,415 requests later. Also in the sample, never requested again: age 13,918, res 13,944, hits 1, size 142, gap 26.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
