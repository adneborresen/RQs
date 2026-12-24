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
| 24 | 39.84 | 70.47 | 87.21 | 2.34 | 19.21 | 30.83 | 15.38 | 51.69 | 54.87 | 26.55 | `age * age * size / (res * (1 + hits))` |
| 23 | 39.85 | 70.42 | 87.37 | 2.35 | 18.40 | 31.73 | 15.58 | 51.73 | 54.05 | 27.04 | `age * (size + 100) / (1 + hits)` |
| 22 | 39.86 | 70.49 | 87.16 | 2.35 | 19.09 | 31.40 | 15.53 | 51.41 | 54.58 | 26.74 | `age * size / (1 + hits) * if(hits, 1, 2)` |
| 17 | 39.90 | 70.49 | 87.19 | 2.34 | 19.20 | 31.37 | 15.48 | 51.55 | 54.74 | 26.71 | `age * size / (1 + 2 * hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (1 + hits)` |
| 18 | 40.66 | 70.62 | 87.63 | 2.37 | 18.78 | 32.49 | 16.99 | 52.59 | 56.60 | 27.86 | `age * size * size / (1 + hits)` |
| 10 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.38 | 53.20 | 56.28 | 31.02 | `age * size` |
| 19 | 41.15 | 70.47 | 87.91 | 2.38 | 18.20 | 34.57 | 17.37 | 53.47 | 55.89 | 30.06 | `age * age * size / (gap * (1 + hits))` |
| 21 | 41.18 | 70.79 | 87.08 | 2.36 | 24.53 | 32.26 | 17.75 | 50.77 | 55.70 | 29.40 | `if(hits, age * size / (gap + 1), age * size)` |
| 16 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.07 | 53.61 | 58.68 | 31.02 | `age * min(size, 1000)` |
| 20 | 42.09 | 70.36 | 87.40 | 2.34 | 28.15 | 32.89 | 16.19 | 52.83 | 61.49 | 27.14 | `age * min(size, 300) / (1 + hits)` |
| 11 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.62 | 16.79 | 53.48 | 62.46 | 27.48 | `age / (1 + hits)` |
| 15 | 43.47 | 70.45 | 87.38 | 2.35 | 30.58 | 34.90 | 17.36 | 53.96 | 65.79 | 28.47 | `age - hits * gap` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 13 | 43.62 | 70.61 | 87.13 | 2.33 | 33.20 | 33.36 | 16.45 | 52.88 | 69.53 | 27.08 | `age / (1 + hits * hits)` |
| 14 | 43.76 | 70.47 | 87.89 | 2.34 | 29.67 | 34.44 | 17.29 | 54.39 | 70.06 | 27.30 | `age - 1000 * hits` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `size` |
| 9 | 44.65 | 70.62 | 88.17 | 2.40 | 29.17 | 39.36 | 21.53 | 56.41 | 60.12 | 34.06 | `age * age / gap` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `gap` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - res` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (1 + 2 * hits)` | mean 39.70; better on E, F, G, I | mean 39.90 | A +0.01, B -0.21, C -0.01, D +0.80, E -0.29, F -0.14, G -0.41, H -0.26, I -0.32 |
| 18 | `age * size * size / (1 + hits)` | mean 40.60; better on D, H | mean 40.66 | A +0.14, B +0.23, C +0.01, D +0.38, E +0.83, F +1.37, G +0.63, H +1.60, I +0.84 |
| 19 | `age * age * size / (gap * (1 + hits))` | mean 40.50; better on B, H | mean 41.15 | A -0.15, B -0.26, C -0.02, D -10.96, E -4.80, F -4.16, G -2.93, H -4.23, I -4.00 |
| 20 | `age * min(size, 300) / (1 + hits)` | mean 40.00; better on A, D | mean 42.09 | A -0.12, B +0.00, C -0.01, D +9.76, E +1.23, F +0.57, G +0.87, H +6.49, I +0.12 |
| 21 | `if(hits, age * size / (gap + 1), age * size)` | mean 40.20; better on E, F, I | mean 41.18 | A +0.31, B -0.85, C -0.03, D +8.04, E -1.81, F +0.37, G -2.44, H -0.58, I -1.63 |
| 22 | `age * size / (1 + hits) * if(hits, 1, 2)` | mean 40.00; better on B, G | mean 39.86 | A +0.01, B -0.24, C -0.01, D +0.69, E -0.26, F -0.09, G -0.55, H -0.41, I -0.28 |
| 23 | `age * (size + 100) / (1 + hits)` | mean 40.50; better on D, H | mean 39.85 | A -0.07, B -0.03, C -0.01, D -0.00, E +0.07, F -0.04, G -0.23, H -0.95, I +0.02 |
| 24 | `age * age * size / (res * (1 + hits))` | mean 39.90; better on E, G, I | mean 39.84 | A -0.01, B -0.19, C -0.01, D +0.81, E -0.83, F -0.24, G -0.28, H -0.13, I -0.48 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 119,132, res 119,132, hits 0, size 50, gap 84,664 | age 53,908, res 53,908, hits 0, size 50, gap 13,488 |
| B | 86.77% | 36% | 24% | age 14,640, res 14,643, hits 0, size 139, gap 13,684 | age 5,987, res 6,066, hits 0, size 158, gap 4,574 |
| C | 2.32% | 10% | 9% | age 14,648, res 14,648, hits 0, size 94, gap 13,448 | age 5,982, res 6,061, hits 0, size 94, gap 5,292 |
| D | 11.32% | 4% | 1% | age 5,715, res 5,983, hits 0, size 700, gap 3,307 | age 7,951, res 14,607, hits 7, size 993, gap 1,001 |
| E | 28.83% | 57% | 18% | age 12,218, res 12,269, hits 0, size 178, gap 9,174 | age 5,746, res 6,272, hits 1, size 281, gap 134 |
| F | 11.97% | 62% | 9% | age 12,791, res 13,724, hits 0, size 584, gap 5,386 | age 2,806, res 3,288, hits 0, size 832, gap 1,206 |
| G | 51.39% | 53% | 23% | age 70,860, res 70,907, hits 0, size 43, gap 69,464 | age 19,712, res 20,148, hits 0, size 45, gap 17,206 |
| H | 50.77% | 88% | 15% | age 15,844, res 15,850, hits 0, size 44, gap 15,582 | age 9,158, res 12,054, hits 0, size 71, gap 3,610 |
| I | 21.96% | 90% | 6% | age 2,079, res 2,110, hits 0, size 102, gap 1,566 | age 625, res 720, hits 0, size 207, gap 235 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 18,585, res 18,585, hits 0, size 158, gap 18,585; it was requested again 59,954 requests later. Also in the sample, never requested again: age 13,212, res 13,212, hits 0, size 164, gap 13,212.
* evicted: age 14,923, res 14,923, hits 0, size 151, gap 14,923; it was requested again 137,705 requests later. Also in the sample, never requested again: age 10,401, res 10,401, hits 0, size 152, gap 10,401.
* evicted: age 13,104, res 13,104, hits 0, size 155, gap 13,104; it was requested again 189,018 requests later. Also in the sample, never requested again: age 11,831, res 11,831, hits 0, size 165, gap 11,831.
* evicted: age 17,323, res 17,323, hits 0, size 131, gap 17,323; it was requested again 378,868 requests later. Also in the sample, never requested again: age 365, res 7,565, hits 1, size 183, gap 7,200.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
