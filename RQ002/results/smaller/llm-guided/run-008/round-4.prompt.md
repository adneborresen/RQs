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
| 24 | 39.83 | 70.51 | 87.07 | 2.33 | 19.82 | 31.27 | 15.58 | 50.92 | 54.31 | 26.66 | `if(hits, age * size / (1 + hits), 4 * age * size)` |
| 23 | 39.85 | 70.42 | 87.37 | 2.35 | 18.43 | 31.73 | 15.56 | 51.74 | 54.03 | 27.05 | `age * (size + 100) / (1 + hits)` |
| 14 | 39.98 | 70.48 | 87.39 | 2.35 | 18.39 | 31.65 | 15.63 | 51.98 | 55.00 | 26.97 | `age * size / (1 + hits)` |
| 18 | 40.22 | 70.50 | 87.52 | 2.36 | 18.88 | 31.98 | 15.72 | 52.16 | 55.44 | 27.38 | `max(age, gap) * size / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 40.44 | 70.35 | 87.69 | 2.35 | 18.32 | 33.22 | 16.46 | 52.52 | 54.64 | 28.39 | `age * age * size / (1 + hits)` |
| 32 | 40.57 | 70.45 | 87.48 | 2.37 | 18.59 | 33.26 | 16.68 | 52.85 | 55.09 | 28.30 | `if(hits, age * size * (age + gap) / (gap * (1 + hits)), 4 * age * size)` |
| 22 | 40.71 | 70.66 | 87.25 | 2.35 | 23.04 | 31.31 | 15.65 | 51.55 | 57.83 | 26.76 | `(age + 20 * size) / (1 + hits)` |
| 29 | 40.81 | 70.90 | 87.11 | 2.35 | 24.80 | 31.56 | 16.52 | 50.51 | 56.22 | 27.30 | `if(hits, age * size / (gap * (1 + hits)), gap * size)` |
| 17 | 40.83 | 70.48 | 88.05 | 2.37 | 17.09 | 33.90 | 17.09 | 53.34 | 55.80 | 29.37 | `age * size / (1 + 1000 * hits / res)` |
| 25 | 40.94 | 71.04 | 87.24 | 2.34 | 25.13 | 31.64 | 16.52 | 50.43 | 56.78 | 27.31 | `if(hits, age * size / (gap * (1 + hits)), 4 * age * size)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.54 | 34.08 | 17.39 | 53.20 | 56.28 | 31.03 | `age * size` |
| 31 | 41.05 | 71.09 | 87.25 | 2.34 | 25.69 | 31.83 | 16.55 | 50.34 | 56.96 | 27.35 | `if(hits, age * (size + 100) / (gap * (1 + hits)), 4 * age * (size + 100))` |
| 26 | 41.30 | 70.66 | 86.77 | 2.36 | 25.57 | 32.56 | 17.16 | 51.00 | 57.32 | 28.29 | `if(hits, age * age * size / (gap * gap * (1 + hits)), 4 * age * size)` |
| 13 | 41.38 | 71.13 | 88.20 | 2.37 | 25.77 | 33.21 | 16.97 | 49.99 | 57.10 | 27.70 | `size / (1 + hits)` |
| 28 | 41.92 | 70.89 | 89.78 | 2.40 | 17.86 | 36.34 | 18.65 | 53.75 | 58.43 | 29.14 | `if(hits, age * size / (1 + hits), 4 * age * size / (1 + age / 100))` |
| 20 | 41.92 | 70.36 | 87.39 | 2.34 | 27.44 | 32.64 | 16.17 | 52.66 | 61.17 | 27.10 | `age * min(size, 400) / (1 + hits)` |
| 12 | 42.08 | 70.62 | 87.90 | 2.77 | 17.62 | 34.63 | 19.06 | 52.72 | 56.69 | 36.68 | `age + 20 * size` |
| 27 | 42.26 | 71.18 | 88.28 | 2.42 | 23.23 | 34.54 | 19.23 | 51.01 | 56.91 | 33.52 | `if(hits, age * size * (1 + hits) / (res + 1), 4 * age * size)` |
| 15 | 42.53 | 70.52 | 88.41 | 2.67 | 17.86 | 36.23 | 19.60 | 54.47 | 57.55 | 35.41 | `res * size` |
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.65 | 16.78 | 53.48 | 62.43 | 27.47 | `age / (1 + hits)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 30 | 43.85 | 71.05 | 89.25 | 2.37 | 29.21 | 39.11 | 19.09 | 51.57 | 58.09 | 34.90 | `if(hits, min(age, gap) * size / (1 + hits), 4 * age * size)` |
| 11 | 44.11 | 70.50 | 87.82 | 2.34 | 31.22 | 34.15 | 17.12 | 54.09 | 72.49 | 27.26 | `age - 2000 * hits` |
| 19 | 44.37 | 70.99 | 89.38 | 2.38 | 29.49 | 39.50 | 20.09 | 52.51 | 58.86 | 36.12 | `gap * size / (1 + hits)` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `size` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 16 | 45.04 | 70.94 | 89.46 | 2.54 | 28.10 | 39.90 | 23.20 | 53.64 | 58.87 | 38.70 | `size * gap` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `gap` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - res` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `if(hits, age * size / (gap * (1 + hits)), 4 * age * size)` | mean 39.50; better on E, F, I, B | mean 40.94 | A +0.52, B +0.17, C +0.01, D +5.31, E +0.37, F +0.93, G -0.48, H +2.47, I +0.65 |
| 26 | `if(hits, age * age * size / (gap * gap * (1 + hits)), 4 * age * size)` | mean 39.90; better on E, I, G | mean 41.30 | A +0.15, B -0.30, C +0.03, D +5.75, E +1.28, F +1.58, G +0.09, H +3.01, I +1.63 |
| 27 | `if(hits, age * size * (1 + hits) / (res + 1), 4 * age * size)` | mean 39.70; better on E, F, H | mean 42.26 | A +0.66, B +1.21, C +0.08, D +3.41, E +3.27, F +3.65, G +0.10, H +2.60, I +6.85 |
| 28 | `if(hits, age * size / (1 + hits), 4 * age * size / (1 + age / 100))` | mean 40.20; better on A, D, H | mean 41.92 | A +0.38, B +2.71, C +0.07, D -1.95, E +5.07, F +3.07, G +2.83, H +4.13, I +2.48 |
| 29 | `if(hits, age * size / (gap * (1 + hits)), gap * size)` | mean 40.00; better on D, E, I | mean 40.81 | A +0.39, B +0.04, C +0.01, D +4.99, E +0.29, F +0.93, G -0.40, H +1.91, I +0.63 |
| 30 | `if(hits, min(age, gap) * size / (1 + hits), 4 * age * size)` | mean 39.80; better on E, F, G | mean 43.85 | A +0.54, B +2.17, C +0.04, D +9.40, E +7.84, F +3.50, G +0.66, H +3.78, I +8.24 |
| 31 | `if(hits, age * (size + 100) / (gap * (1 + hits)), 4 * age * (size + 100))` | mean 39.70; better on B, H, I | mean 41.05 | A +0.58, B +0.18, C +0.01, D +5.87, E +0.56, F +0.97, G -0.57, H +2.66, I +0.69 |
| 32 | `if(hits, age * size * (age + gap) / (gap * (1 + hits)), 4 * age * size)` | mean 39.60; better on E, F, I | mean 40.57 | A -0.06, B +0.41, C +0.04, D -1.22, E +1.99, F +1.10, G +1.93, H +0.78, I +1.64 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 58,616, res 58,616, hits 0, size 50, gap 50,830 | age 50,086, res 50,086, hits 1, size 50, gap 367 |
| B | 86.71% | 36% | 24% | age 11,005, res 11,005, hits 0, size 139, gap 10,336 | age 6,298, res 6,376, hits 0, size 159, gap 2,144 |
| C | 2.31% | 10% | 9% | age 12,182, res 12,182, hits 0, size 94, gap 11,253 | age 5,756, res 5,815, hits 0, size 94, gap 3,517 |
| D | 11.63% | 6% | 1% | age 2,167, res 2,195, hits 0, size 608, gap 1,254 | age 8,820, res 15,746, hits 7, size 860, gap 982 |
| E | 29.34% | 58% | 20% | age 9,279, res 9,308, hits 0, size 188, gap 6,576 | age 13,779, res 14,875, hits 2, size 280, gap 37 |
| F | 12.17% | 62% | 9% | age 14,648, res 15,636, hits 0, size 576, gap 4,760 | age 4,184, res 5,043, hits 1, size 816, gap 916 |
| G | 50.65% | 52% | 24% | age 61,088, res 61,096, hits 0, size 43, gap 59,566 | age 22,544, res 23,394, hits 0, size 62, gap 12,318 |
| H | 50.34% | 88% | 16% | age 13,076, res 13,080, hits 0, size 44, gap 12,797 | age 12,874, res 26,877, hits 3, size 89, gap 2,747 |
| I | 22.08% | 90% | 7% | age 1,676, res 1,682, hits 0, size 102, gap 1,322 | age 1,054, res 1,302, hits 1, size 206, gap 159 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 50,201, res 64,701, hits 2, size 121, gap 14,486; it was requested again 67,480 requests later. Also in the sample, never requested again: age 107, res 107, hits 0, size 158, gap 107.
* evicted: age 8,502, res 8,502, hits 0, size 150, gap 8,502; it was requested again 213,698 requests later. Also in the sample, never requested again: age 1,241, res 1,241, hits 0, size 161, gap 1,241.
* evicted: age 8,675, res 8,675, hits 0, size 136, gap 8,675; it was requested again 338,532 requests later. Also in the sample, never requested again: age 6,865, res 6,875, hits 1, size 155, gap 10.
* evicted: age 11,060, res 11,060, hits 0, size 140, gap 11,060; it was requested again 202,527 requests later. Also in the sample, never requested again: age 409,398, res 1,115,527, hits 27, size 141, gap 139,949.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
