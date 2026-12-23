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
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.03 | 27.00 | `age * size / (hits + 1)` |
| 20 | 40.09 | 70.57 | 87.58 | 2.35 | 19.33 | 32.61 | 15.86 | 50.11 | 55.33 | 27.05 | `min(age, 20000) * size / (hits + 1)` |
| 22 | 40.20 | 70.48 | 87.79 | 2.36 | 17.46 | 32.15 | 15.89 | 52.58 | 55.47 | 27.62 | `age * size * (1 + (gap < age)) / (hits + 1)` |
| 19 | 40.26 | 70.52 | 87.44 | 2.35 | 19.95 | 32.03 | 15.63 | 51.83 | 55.32 | 27.29 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 40.65 | 70.62 | 87.62 | 2.37 | 18.80 | 32.46 | 16.97 | 52.55 | 56.54 | 27.94 | `age * size * size / (hits + 1)` |
| 17 | 40.78 | 70.50 | 87.17 | 2.33 | 23.27 | 31.62 | 15.23 | 51.47 | 59.00 | 26.46 | `age * size / (hits * hits + 1)` |
| 12 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.37 | 53.19 | 56.29 | 31.04 | `age * size` |
| 21 | 41.17 | 70.49 | 88.07 | 2.40 | 16.66 | 34.22 | 17.50 | 53.44 | 56.33 | 31.40 | `age * size / (1 + hits / res)` |
| 24 | 41.17 | 70.37 | 87.40 | 2.35 | 23.26 | 32.00 | 16.02 | 52.28 | 59.89 | 27.00 | `age * min(size, 1000) / (hits + 1)` |
| 13 | 41.40 | 71.13 | 88.23 | 2.37 | 25.70 | 33.28 | 17.00 | 49.98 | 57.10 | 27.78 | `size / (hits + 1)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.46 | 27.48 | `age / (hits + 1)` |
| 16 | 42.64 | 70.64 | 87.91 | 2.90 | 19.02 | 34.79 | 19.53 | 52.85 | 57.33 | 38.81 | `age + 50 * size` |
| 15 | 42.96 | 73.05 | 87.88 | 2.34 | 28.11 | 34.29 | 17.92 | 51.51 | 62.96 | 28.55 | `if(hits, age - gap, age + 1000000000)` |
| 11 | 42.99 | 73.05 | 87.94 | 2.33 | 27.96 | 34.63 | 18.00 | 51.55 | 62.82 | 28.61 | `if(hits, age, age + 1000000000)` |
| 14 | 43.45 | 70.45 | 87.38 | 2.35 | 30.50 | 34.92 | 17.38 | 53.96 | 65.72 | 28.37 | `age - hits * gap` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `age` |
| 18 | 44.38 | 71.00 | 89.38 | 2.38 | 29.53 | 39.50 | 20.11 | 52.51 | 58.88 | 36.16 | `if(hits, gap, age) * size / (hits + 1)` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - hits` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `gap` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - res` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (hits * hits + 1)` | mean 39.60; better on E, F, I | mean 40.78 | A +0.02, B -0.23, C -0.02, D +4.88, E -0.06, F -0.40, G -0.51, H +3.97, I -0.54 |
| 18 | `if(hits, gap, age) * size / (hits + 1)` | mean 39.60; better on E, F, G | mean 44.38 | A +0.51, B +1.98, C +0.03, D +11.14, E +7.82, F +4.48, G +0.52, H +3.85, I +9.16 |
| 19 | `(age + gap) * size / (hits + 1)` | mean 39.70; better on E, G, I | mean 40.26 | A +0.04, B +0.04, C -0.00, D +1.56, E +0.35, F +0.01, G -0.16, H +0.30, I +0.29 |
| 20 | `min(age, 20000) * size / (hits + 1)` | mean 40.00; better on B, C, F | mean 40.09 | A +0.09, B +0.18, C -0.00, D +0.93, E +0.93, F +0.23, G -1.88, H +0.31, I +0.05 |
| 21 | `age * size / (1 + hits / res)` | mean 40.00; better on D, G, H | mean 41.17 | A +0.01, B +0.67, C +0.05, D -1.74, E +2.54, F +1.87, G +1.46, H +1.30, I +4.40 |
| 22 | `age * size * (1 + (gap < age)) / (hits + 1)` | mean 39.50; better on B, E, F | mean 40.20 | A -0.00, B +0.39, C +0.01, D -0.94, E +0.48, F +0.27, G +0.60, H +0.44, I +0.62 |
| 23 | `age * size * size / (hits + 1)` | mean 40.30; better on H, G, I | mean 40.65 | A +0.14, B +0.22, C +0.02, D +0.41, E +0.79, F +1.35, G +0.57, H +1.51, I +0.94 |
| 24 | `age * min(size, 1000) / (hits + 1)` | mean 40.50; better on H, D, A | mean 41.17 | A -0.11, B +0.00, C -0.00, D +4.87, E +0.32, F +0.40, G +0.29, H +4.86, I +0.00 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 122,874, res 122,979, hits 0, size 50, gap 85,110 | age 41,286, res 41,618, hits 0, size 50, gap 9,858 |
| B | 87.03% | 36% | 24% | age 15,186, res 15,190, hits 0, size 139, gap 14,313 | age 6,016, res 6,154, hits 0, size 159, gap 4,698 |
| C | 2.32% | 10% | 9% | age 15,292, res 15,306, hits 0, size 94, gap 14,210 | age 6,339, res 6,386, hits 0, size 94, gap 5,588 |
| D | 11.36% | 4% | 1% | age 7,755, res 8,169, hits 0, size 699, gap 4,548 | age 8,470, res 15,862, hits 7, size 951, gap 977 |
| E | 29.75% | 59% | 19% | age 14,654, res 14,976, hits 0, size 184, gap 10,788 | age 7,456, res 8,292, hits 2, size 279, gap 110 |
| F | 12.30% | 63% | 10% | age 14,608, res 15,916, hits 0, size 588, gap 6,340 | age 3,132, res 3,718, hits 0, size 832, gap 1,318 |
| G | 51.65% | 53% | 23% | age 73,658, res 73,988, hits 0, size 43, gap 72,314 | age 20,285, res 20,762, hits 0, size 52, gap 17,446 |
| H | 51.22% | 88% | 14% | age 21,792, res 21,817, hits 0, size 44, gap 21,330 | age 10,464, res 12,582, hits 0, size 44, gap 4,768 |
| I | 22.33% | 90% | 7% | age 2,524, res 2,576, hits 0, size 102, gap 1,945 | age 758, res 858, hits 0, size 205, gap 254 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,255, res 17,255, hits 0, size 159, gap 17,255; it was requested again 20,727 requests later. Also in the sample, never requested again: age 12,897, res 12,897, hits 0, size 169, gap 12,897.
* evicted: age 11,727, res 11,727, hits 0, size 152, gap 11,727; it was requested again 195,615 requests later. Also in the sample, never requested again: age 7,969, res 7,969, hits 0, size 159, gap 7,969.
* evicted: age 35,177, res 35,177, hits 0, size 42, gap 35,177; it was requested again 607,110 requests later. Also in the sample, never requested again: age 2,702, res 2,702, hits 0, size 101, gap 2,702.
* evicted: age 14,886, res 14,886, hits 0, size 131, gap 14,886; it was requested again 189,706 requests later. Also in the sample, never requested again: age 7,155, res 7,155, hits 0, size 133, gap 7,155.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
