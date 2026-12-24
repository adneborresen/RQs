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
| 22 | 39.96 | 70.47 | 87.26 | 2.35 | 19.09 | 31.32 | 15.76 | 51.82 | 54.54 | 27.00 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 12 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 17 | 40.65 | 70.63 | 87.63 | 2.37 | 18.80 | 32.48 | 16.97 | 52.56 | 56.57 | 27.87 | `age * size * size / (hits + 1)` |
| 18 | 40.79 | 70.50 | 87.17 | 2.33 | 23.32 | 31.62 | 15.22 | 51.48 | 59.00 | 26.44 | `age * size / (hits * hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 40.92 | 70.41 | 87.95 | 2.35 | 20.56 | 34.97 | 17.35 | 54.02 | 53.16 | 27.55 | `age + size / 8 - 300 * hits` |
| 20 | 40.93 | 70.46 | 87.77 | 2.39 | 17.74 | 33.60 | 17.35 | 53.08 | 55.49 | 30.47 | `size * if(hits, age - gap, age)` |
| 19 | 41.11 | 70.45 | 87.35 | 2.33 | 21.35 | 33.28 | 16.40 | 52.80 | 58.79 | 27.21 | `(age + size / 8) / (hits + 1)` |
| 21 | 41.20 | 70.51 | 87.96 | 2.37 | 18.80 | 34.33 | 17.04 | 52.93 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 11 | 41.22 | 70.42 | 87.91 | 2.35 | 17.56 | 36.30 | 18.41 | 54.20 | 52.99 | 30.84 | `age + size / 8` |
| 15 | 42.36 | 72.07 | 87.71 | 2.33 | 27.14 | 33.86 | 17.63 | 50.51 | 61.67 | 28.34 | `if(hits, age - gap, age * size)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.49 | 62.46 | 27.48 | `age / (hits + 1)` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.85 | 36.12 | 18.75 | 54.77 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 24 | 43.49 | 70.81 | 89.35 | 2.38 | 27.61 | 39.03 | 18.20 | 52.42 | 57.37 | 34.28 | `min(age, 4 * gap) * size / (hits + 1)` |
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
| 17 | `age * size * size / (hits + 1)` | mean 39.50; better on D, H | mean 40.65 | A +0.14, B +0.23, C +0.01, D +0.38, E +0.82, F +1.34, G +0.58, H +1.55, I +0.85 |
| 18 | `age * size / (hits * hits + 1)` | mean 39.80; better on E, F, I | mean 40.79 | A +0.01, B -0.23, C -0.02, D +4.89, E -0.04, F -0.41, G -0.50, H +3.98, I -0.58 |
| 19 | `(age + size / 8) / (hits + 1)` | mean 40.80; better on E, F, I | mean 41.11 | A +0.04, B -0.56, C -0.02, D +3.79, E -3.01, F -2.01, G -1.40, H +5.80, I -3.63 |
| 20 | `size * if(hits, age - gap, age)` | mean 40.60; better on D, H | mean 40.93 | A -1.61, B +0.06, C +0.06, D -9.40, E -0.27, F -0.28, G +2.58, H -6.18, I +2.13 |
| 21 | `res * size / (hits + 1)` | mean 40.20; better on D, E | mean 41.20 | A +0.03, B +0.56, C +0.02, D +0.38, E +2.67, F +1.41, G +0.95, H +1.51, I +3.32 |
| 22 | `if(hits, age - gap, age) * size / (hits + 1)` | mean 40.00; better on G, E | mean 39.96 | A -0.02, B -0.14, C -0.00, D +0.67, E -0.34, F +0.13, G -0.16, H -0.48, I -0.02 |
| 23 | `age + size / 8 - 300 * hits` | mean 41.00; better on E, F, I | mean 40.92 | A -0.00, B +0.04, C -0.01, D +3.00, E -1.33, F -1.07, G -0.18, H +0.17, I -3.29 |
| 24 | `min(age, 4 * gap) * size / (hits + 1)` | mean 40.10; better on G, E | mean 43.49 | A +0.33, B +1.95, C +0.02, D +9.19, E +7.37, F +2.57, G +0.45, H +2.35, I +7.27 |

## Where rule 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 122,064, res 122,674, hits 0, size 50, gap 73,086 | age 43,145, res 43,145, hits 0, size 50, gap 1,531 |
| B | 86.83% | 36% | 24% | age 14,500, res 14,500, hits 0, size 139, gap 13,562 | age 5,910, res 6,044, hits 0, size 159, gap 4,627 |
| C | 2.32% | 10% | 9% | age 14,740, res 14,741, hits 0, size 94, gap 13,576 | age 6,095, res 6,160, hits 0, size 94, gap 5,474 |
| D | 11.26% | 3% | 1% | age 7,198, res 7,301, hits 0, size 700, gap 4,221 | age 7,336, res 14,243, hits 6, size 932, gap 1,011 |
| E | 29.39% | 58% | 19% | age 13,572, res 13,654, hits 0, size 186, gap 9,888 | age 6,616, res 7,290, hits 2, size 280, gap 122 |
| F | 12.30% | 63% | 10% | age 14,789, res 15,948, hits 0, size 591, gap 5,990 | age 3,132, res 3,760, hits 0, size 829, gap 1,349 |
| G | 51.46% | 53% | 23% | age 72,101, res 72,134, hits 0, size 43, gap 70,461 | age 20,070, res 20,635, hits 0, size 51, gap 17,844 |
| H | 50.66% | 88% | 14% | age 16,229, res 16,262, hits 0, size 44, gap 15,952 | age 7,688, res 9,549, hits 0, size 44, gap 3,964 |
| I | 22.36% | 90% | 6% | age 2,351, res 2,391, hits 0, size 102, gap 1,786 | age 683, res 802, hits 0, size 206, gap 262 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 27,729, res 27,733, hits 1, size 123, gap 4; it was requested again 23,103 requests later. Also in the sample, never requested again: age 1,567, res 1,567, hits 0, size 157, gap 1,567.
* evicted: age 12,334, res 12,334, hits 0, size 138, gap 12,334; it was requested again 141,928 requests later. Also in the sample, never requested again: age 1,786, res 1,786, hits 0, size 153, gap 1,786.
* evicted: age 26,367, res 26,367, hits 0, size 53, gap 26,367; it was requested again 1,202,318 requests later. Also in the sample, never requested again: age 10,496, res 58,161, hits 3, size 157, gap 30,005.
* evicted: age 11,032, res 11,032, hits 0, size 132, gap 11,032; it was requested again 308,885 requests later. Also in the sample, never requested again: age 7,227, res 7,227, hits 0, size 161, gap 7,227.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
