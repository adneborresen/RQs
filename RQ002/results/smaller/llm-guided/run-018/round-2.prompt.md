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
| 12 | 40.00 | 70.48 | 87.40 | 2.35 | 18.37 | 31.67 | 15.63 | 51.98 | 55.05 | 27.02 | `age * size / (hits + 1)` |
| 11 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.39 | 53.22 | 56.29 | 31.04 | `age * size` |
| 13 | 42.18 | 70.50 | 88.20 | 2.46 | 18.04 | 36.34 | 19.02 | 54.23 | 57.02 | 33.84 | `age * age * size / (gap + 1)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.47 | 62.40 | 27.50 | `age / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | 43.44 | 70.50 | 87.98 | 2.35 | 29.52 | 36.12 | 18.42 | 54.86 | 60.68 | 30.52 | `age * res / (hits + 1)` |
| 15 | 43.44 | 70.55 | 87.90 | 2.35 | 29.37 | 36.07 | 18.04 | 54.62 | 62.00 | 30.06 | `res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.09 | 60.35 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.67 | 20.88 | 53.87 | 58.67 | 40.47 | `size` |
| 10 | 44.61 | 70.62 | 88.17 | 2.40 | 29.05 | 39.32 | 21.46 | 56.38 | 60.13 | 33.96 | `age * age / (gap + 1)` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.66 | 38.87 | 21.74 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.29 | 39.22 | 22.74 | 56.57 | 63.03 | 35.39 | `0` |
| 3 | 45.32 | 73.44 | 87.60 | 2.34 | 39.51 | 34.68 | 17.06 | 51.27 | 74.26 | 27.70 | `0 - hits` |
| 5 | 48.24 | 72.38 | 89.49 | 2.46 | 38.08 | 43.13 | 24.70 | 54.96 | 68.29 | 40.63 | `gap` |
| 7 | 48.80 | 75.69 | 89.38 | 2.40 | 42.71 | 39.37 | 22.50 | 54.66 | 76.65 | 35.88 | `0 - res` |
| 16 | 50.30 | 75.53 | 87.96 | 2.35 | 70.03 | 38.03 | 18.02 | 54.94 | 77.71 | 28.11 | `age - hits * size` |
| 6 | 54.02 | 75.82 | 90.24 | 3.36 | 43.09 | 47.71 | 39.24 | 61.14 | 73.76 | 51.81 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (hits + 1)` | mean 43.30; better on E, F, H, I | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.06, E -2.97, F -2.10, G -1.61, H +2.05, I -3.38 |
| 10 | `age * age / (gap + 1)` | mean 43.00; better on E, I, G | mean 44.61 | A +0.13, B +0.25, C +0.04, D -0.91, E +2.73, F +2.57, G +1.29, H -0.22, I +3.07 |
| 11 | `age * size` | mean 43.90; better on D, H | mean 41.04 | A -0.01, B +0.03, C +0.04, D -13.43, E -2.52, F -1.50, G -1.87, H -4.06, I +0.16 |
| 12 | `age * size / (hits + 1)` | mean 43.40; better on D, H, F | mean 40.00 | A -0.01, B -0.51, C -0.00, D -11.58, E -4.92, F -3.25, G -3.11, H -5.31, I -3.86 |
| 13 | `age * age * size / (gap + 1)` | mean 43.60; better on D, H, E | mean 42.18 | A +0.01, B +0.28, C +0.11, D -11.91, E -0.26, F +0.14, G -0.86, H -3.34, I +2.95 |
| 14 | `age * res / (hits + 1)` | mean 43.40; better on E, F, I | mean 43.44 | A +0.01, B +0.07, C -0.00, D -0.43, E -0.47, F -0.46, G -0.23, H +0.32, I -0.36 |
| 15 | `res / (hits + 1)` | mean 44.50; better on H, F | mean 43.44 | A -0.09, B -0.50, C -0.14, D +0.71, E -2.80, F -3.70, G -2.00, H +1.12, I -4.94 |
| 16 | `age - hits * size` | mean 44.20; better on D, H, A | mean 50.30 | A +5.04, B +0.05, C -0.01, D +40.08, E +1.44, F -0.87, G -0.14, H +17.35, I -2.78 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 134,616, res 134,616, hits 0, size 50, gap 84,053 | age 62,527, res 62,527, hits 0, size 50, gap 9,571 |
| B | 87.03% | 36% | 24% | age 15,361, res 15,380, hits 0, size 139, gap 14,333 | age 6,190, res 6,230, hits 0, size 159, gap 4,674 |
| C | 2.32% | 10% | 9% | age 15,472, res 15,475, hits 0, size 94, gap 14,149 | age 6,342, res 6,359, hits 0, size 94, gap 5,679 |
| D | 11.36% | 4% | 1% | age 7,627, res 8,211, hits 0, size 700, gap 4,442 | age 7,274, res 14,119, hits 7, size 986, gap 993 |
| E | 29.76% | 59% | 19% | age 14,615, res 14,974, hits 0, size 183, gap 10,640 | age 7,802, res 8,703, hits 2, size 276, gap 94 |
| F | 12.31% | 63% | 10% | age 14,790, res 16,089, hits 0, size 583, gap 6,512 | age 3,328, res 3,918, hits 0, size 824, gap 1,388 |
| G | 51.65% | 53% | 23% | age 74,743, res 74,792, hits 0, size 43, gap 72,842 | age 20,325, res 20,780, hits 0, size 45, gap 18,068 |
| H | 51.23% | 88% | 14% | age 21,792, res 21,820, hits 0, size 44, gap 21,430 | age 10,540, res 12,245, hits 0, size 44, gap 4,732 |
| I | 22.34% | 90% | 7% | age 2,496, res 2,564, hits 0, size 102, gap 1,899 | age 706, res 804, hits 0, size 206, gap 260 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 24,326, res 24,326, hits 0, size 108, gap 24,326; it was requested again 184,327 requests later. Also in the sample, never requested again: age 1,755, res 1,755, hits 0, size 134, gap 1,755.
* evicted: age 14,025, res 14,025, hits 0, size 123, gap 14,025; it was requested again 415,522 requests later. Also in the sample, never requested again: age 5,092, res 5,092, hits 0, size 156, gap 5,092.
* evicted: age 15,856, res 15,856, hits 0, size 95, gap 15,856; it was requested again 341,918 requests later. Also in the sample, never requested again: age 1,025, res 1,025, hits 0, size 144, gap 1,025.
* evicted: age 28,005, res 28,005, hits 0, size 94, gap 28,005; it was requested again 346,105 requests later. Also in the sample, never requested again: age 2,376, res 2,376, hits 0, size 134, gap 2,376.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
