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
| 11 | 39.84 | 70.38 | 87.35 | 2.34 | 18.59 | 31.92 | 15.71 | 51.68 | 53.49 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 14 | 39.88 | 70.51 | 87.05 | 2.34 | 19.59 | 31.33 | 15.80 | 51.09 | 54.10 | 27.15 | `age * size / (min(hits, 8) + 0.2)` |
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.37 | 31.64 | 15.54 | 51.85 | 54.62 | 26.99 | `age * (size + 28) / (hits + 1)` |
| 16 | 40.13 | 70.50 | 87.38 | 2.35 | 19.54 | 31.71 | 15.57 | 51.86 | 55.23 | 27.07 | `size * (age + res / (hits + 1)) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.30 | 27.29 | `(age + gap) * size / (hits + 1)` |
| 13 | 40.59 | 70.51 | 87.02 | 2.33 | 22.90 | 31.55 | 15.29 | 51.08 | 58.21 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.54 | 34.08 | 17.39 | 53.20 | 56.28 | 31.03 | `age * size` |
| 12 | 41.20 | 70.51 | 87.95 | 2.37 | 18.82 | 34.33 | 17.04 | 52.93 | 56.50 | 30.34 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `size` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `gap` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - res` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size` | mean 40.60; better on H, G, D, E | mean 41.04 | A -0.02, B +0.02, C +0.04, D -13.40, E -2.52, F -1.49, G -1.89, H -4.08, I +0.15 |
| 10 | `age * (size + 28) / (hits + 1)` | mean 38.40; better on E, F, G, H | mean 39.91 | A -0.03, B -0.52, C -0.00, D -11.57, E -4.96, F -3.34, G -3.25, H -5.74, I -3.89 |
| 11 | `age * (size + 300) / (hits + 1)` | mean 38.70; better on F, I, E, H | mean 39.84 | A -0.11, B -0.56, C -0.01, D -11.35, E -4.68, F -3.17, G -3.42, H -6.87, I -3.75 |
| 12 | `res * size / (hits + 1)` | mean 39.00; better on G, E, F, I | mean 41.20 | A -0.12, B -0.45, C -0.12, D -9.98, E -4.54, F -4.70, G -3.69, H -4.39, I -4.65 |
| 13 | `age * size / ((hits + 1) * (hits + 1))` | mean 38.60; better on B, E, F, G | mean 40.59 | A +0.02, B -0.89, C -0.02, D -7.04, E -5.05, F -3.59, G -4.02, H -2.15, I -4.49 |
| 14 | `age * size / (min(hits, 8) + 0.2)` | mean 38.60; better on B, G, E, F | mean 39.88 | A +0.02, B -0.86, C -0.01, D -10.35, E -5.27, F -3.08, G -4.01, H -6.26, I -3.73 |
| 15 | `(age + gap) * size / (hits + 1)` | mean 38.70; better on E, G, F, H | mean 40.26 | A +0.03, B -0.46, C -0.00, D -9.99, E -4.57, F -3.24, G -3.27, H -5.06, I -3.59 |
| 16 | `size * (age + res / (hits + 1)) / (hits + 1)` | mean 38.50; better on E, F, G, I | mean 40.13 | A +0.01, B -0.54, C -0.00, D -10.40, E -4.89, F -3.31, G -3.24, H -5.13, I -3.81 |

## Where rule 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | age 97,499, res 97,499, hits 0, size 50, gap 74,605 | age 45,974, res 45,974, hits 0, size 50, gap 3,153 |
| B | 86.91% | 36% | 26% | age 15,264, res 15,270, hits 0, size 140, gap 14,407 | age 6,736, res 6,857, hits 0, size 160, gap 5,322 |
| C | 2.32% | 10% | 9% | age 15,119, res 15,120, hits 0, size 94, gap 14,036 | age 6,486, res 6,570, hits 0, size 94, gap 5,876 |
| D | 11.27% | 3% | 1% | age 8,047, res 8,477, hits 0, size 701, gap 4,752 | age 10,500, res 17,034, hits 7, size 1,014, gap 978 |
| E | 29.97% | 59% | 24% | age 10,937, res 11,052, hits 0, size 186, gap 8,462 | age 6,559, res 7,284, hits 2, size 303, gap 135 |
| F | 12.39% | 63% | 15% | age 12,592, res 13,344, hits 0, size 590, gap 5,831 | age 2,789, res 3,180, hits 0, size 888, gap 1,162 |
| G | 51.20% | 52% | 27% | age 53,470, res 53,494, hits 0, size 43, gap 52,414 | age 21,471, res 21,954, hits 0, size 116, gap 18,146 |
| H | 48.86% | 87% | 16% | age 10,966, res 11,006, hits 0, size 44, gap 10,667 | age 7,310, res 10,799, hits 2, size 116, gap 2,394 |
| I | 22.50% | 90% | 8% | age 1,804, res 1,832, hits 0, size 102, gap 1,472 | age 668, res 745, hits 0, size 275, gap 277 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,815, res 17,815, hits 0, size 102, gap 17,815; it was requested again 301,016 requests later. Also in the sample, never requested again: age 1,862, res 1,862, hits 0, size 156, gap 1,862.
* evicted: age 9,943, res 9,943, hits 0, size 140, gap 9,943; it was requested again 120,337 requests later. Also in the sample, never requested again: age 11,336, res 16,875, hits 1, size 147, gap 5,539.
* evicted: age 19,216, res 19,216, hits 0, size 140, gap 19,216; it was requested again 534,764 requests later. Also in the sample, never requested again: age 11,371, res 11,371, hits 0, size 164, gap 11,371.
* evicted: age 9,186, res 9,186, hits 0, size 135, gap 9,186; it was requested again 143,340 requests later. Also in the sample, never requested again: age 5,095, res 5,095, hits 0, size 154, gap 5,095.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
