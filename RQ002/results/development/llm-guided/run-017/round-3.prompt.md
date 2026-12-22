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
| 24 | 39.70 | 70.37 | 87.14 | 2.34 | 18.30 | 31.35 | 15.70 | 51.29 | 53.62 | 27.24 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / res + 1)` |
| 21 | 39.73 | 70.40 | 87.08 | 2.33 | 18.90 | 31.75 | 15.72 | 50.88 | 53.43 | 27.05 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits + 1)` |
| 19 | 39.76 | 70.43 | 86.90 | 2.33 | 19.98 | 31.19 | 15.85 | 50.92 | 53.36 | 26.85 | `age * (size + 200) * if(hits, if(age > gap * 100, 2, 1), 4) / (hits + 1)` |
| 20 | 39.80 | 70.42 | 87.03 | 2.33 | 19.97 | 31.43 | 15.64 | 51.04 | 53.57 | 26.73 | `age * (size + 200) / ((hits + 1) * min(hits + 1, 3))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.80 | 70.40 | 87.27 | 2.35 | 19.08 | 30.88 | 15.47 | 51.72 | 54.25 | 26.75 | `age * (size + 100) / (hits * (res - age) / res + 0.3)` |
| 17 | 39.80 | 70.45 | 87.05 | 2.33 | 20.11 | 31.45 | 15.79 | 50.78 | 53.46 | 26.77 | `age * (size + 200) * if(hits, 1, 4) / (hits + 1)` |
| 15 | 39.83 | 70.51 | 87.08 | 2.33 | 19.76 | 31.29 | 15.58 | 50.93 | 54.31 | 26.68 | `age * size * if(hits, 1, 4) / (hits + 1)` |
| 12 | 39.83 | 70.39 | 87.36 | 2.34 | 18.50 | 31.84 | 15.65 | 51.67 | 53.64 | 27.08 | `age * (size + 200) / (hits + 1)` |
| 23 | 39.86 | 70.39 | 87.12 | 2.33 | 19.74 | 31.83 | 15.88 | 51.25 | 53.24 | 26.99 | `age * (size + 500) * if(hits, 1, 2) / (hits + 1)` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.96 | 32.02 | 15.61 | 51.63 | 54.70 | 27.24 | `(age + gap) * (size + 50) / (hits + 1)` |
| 22 | 40.25 | 70.40 | 87.06 | 2.33 | 21.35 | 31.74 | 15.83 | 51.18 | 55.54 | 26.80 | `age * age * size * if(hits, 1, 8) / ((hits + 1) * (hits + 1))` |
| 13 | 40.58 | 70.51 | 87.02 | 2.33 | 22.83 | 31.51 | 15.29 | 51.08 | 58.26 | 26.42 | `age * size / ((hits + 1) * (hits + 1))` |
| 16 | 41.02 | 70.51 | 88.01 | 2.38 | 17.15 | 33.80 | 17.16 | 53.14 | 56.42 | 30.62 | `size * (age + 4 * res / (hits + 1))` |
| 10 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.37 | 53.21 | 56.28 | 31.04 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.03 | 52.93 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.67 | 20.87 | 53.85 | 58.72 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.75 | 38.87 | 21.74 | 56.62 | 60.90 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.19 | 22.74 | 56.57 | 63.04 | 35.37 | `0` |
| 3 | 45.36 | 73.46 | 87.61 | 2.34 | 39.92 | 34.68 | 17.07 | 51.26 | 74.20 | 27.76 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.49 | 2.46 | 38.38 | 43.13 | 24.70 | 54.97 | 68.33 | 40.67 | `gap` |
| 7 | 48.71 | 75.62 | 89.40 | 2.39 | 42.60 | 39.26 | 22.47 | 54.43 | 76.64 | 35.59 | `0 - res` |
| 6 | 54.03 | 75.76 | 90.25 | 3.36 | 43.14 | 47.67 | 39.05 | 61.37 | 73.83 | 51.85 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 200) * if(hits, 1, 4) / (hits + 1)` | mean 39.65; better on H, D | mean 39.80 | A -0.06, B -0.03, C -0.01, D +0.34, E +0.16, F +0.22, G -0.15, H -0.85, I +0.10 |
| 18 | `age * (size + 100) / (hits * (res - age) / res + 0.3)` | mean 39.55; better on E, B, H, D | mean 39.80 | A -0.11, B +0.19, C +0.01, D -0.68, E -0.40, F -0.11, G +0.79, H -0.06, I +0.07 |
| 19 | `age * (size + 200) * if(hits, if(age > gap * 100, 2, 1), 4) / (hits + 1)` | mean 39.60; better on E, H, B | mean 39.76 | A -0.09, B -0.18, C -0.00, D +0.22, E -0.10, F +0.27, G -0.01, H -0.95, I +0.17 |
| 20 | `age * (size + 200) / ((hits + 1) * min(hits + 1, 3))` | mean 39.75; better on B, G, I, E | mean 39.80 | A +0.03, B -0.33, C -0.01, D +1.47, E -0.41, F -0.01, G -0.63, H -0.08, I -0.35 |
| 21 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits + 1)` | mean 39.50; better on D, H | mean 39.73 | A -0.12, B -0.00, C -0.00, D -0.86, E +0.47, F +0.14, G -0.05, H -0.89, I +0.37 |
| 22 | `age * age * size * if(hits, 1, 8) / ((hits + 1) * (hits + 1))` | mean 40.20; better on H | mean 40.25 | A -0.11, B -0.02, C -0.00, D +1.58, E +0.45, F +0.25, G +0.25, H +1.23, I +0.13 |
| 23 | `age * (size + 500) * if(hits, 1, 2) / (hits + 1)` | mean 39.75; better on H, G, B, E | mean 39.86 | A -0.01, B -0.24, C -0.01, D +1.24, E -0.01, F +0.23, G -0.42, H -0.41, I -0.08 |
| 24 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / res + 1)` | mean 39.45; better on E, G, B, H | mean 39.70 | A -0.03, B -0.22, C -0.00, D -0.20, E -0.49, F +0.05, G -0.38, H -0.03, I +0.16 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 81,997, res 81,997, hits 0, size 50, gap 66,813 | age 41,154, res 41,154, hits 1, size 86, gap 1,444 |
| B | 86.61% | 36% | 25% | age 13,010, res 13,010, hits 0, size 139, gap 12,356 | age 6,534, res 6,659, hits 0, size 160, gap 4,248 |
| C | 2.31% | 10% | 9% | age 13,539, res 13,539, hits 0, size 94, gap 12,467 | age 6,142, res 6,186, hits 0, size 94, gap 4,751 |
| D | 11.18% | 3% | 1% | age 8,598, res 8,773, hits 0, size 701, gap 5,109 | age 9,910, res 16,883, hits 6, size 1,037, gap 1,001 |
| E | 29.33% | 58% | 21% | age 9,275, res 9,324, hits 0, size 201, gap 7,350 | age 3,744, res 3,975, hits 1, size 344, gap 397 |
| F | 12.39% | 63% | 15% | age 11,162, res 11,676, hits 0, size 595, gap 4,943 | age 2,534, res 2,894, hits 0, size 920, gap 1,032 |
| G | 50.88% | 52% | 27% | age 49,690, res 49,690, hits 0, size 43, gap 48,474 | age 22,040, res 22,724, hits 0, size 118, gap 14,688 |
| H | 48.84% | 87% | 16% | age 7,744, res 7,776, hits 0, size 44, gap 7,520 | age 5,952, res 11,726, hits 3, size 142, gap 2,030 |
| I | 22.59% | 90% | 8% | age 1,856, res 1,874, hits 0, size 102, gap 1,576 | age 637, res 710, hits 0, size 275, gap 351 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 38,230, res 38,245, hits 1, size 133, gap 15; it was requested again 135,801 requests later. Also in the sample, never requested again: age 6,488, res 6,488, hits 0, size 149, gap 6,488.
* evicted: age 13,364, res 13,364, hits 0, size 135, gap 13,364; it was requested again 146,744 requests later. Also in the sample, never requested again: age 8,016, res 8,016, hits 0, size 162, gap 8,016.
* evicted: age 15,825, res 15,825, hits 0, size 147, gap 15,825; it was requested again 196,262 requests later. Also in the sample, never requested again: age 7,219, res 7,219, hits 0, size 164, gap 7,219.
* evicted: age 10,185, res 10,185, hits 0, size 155, gap 10,185; it was requested again 36,350 requests later. Also in the sample, never requested again: age 5,252, res 5,252, hits 0, size 158, gap 5,252.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
