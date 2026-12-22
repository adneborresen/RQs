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
| 20 | 39.71 | 70.41 | 87.14 | 2.33 | 19.36 | 31.46 | 15.82 | 51.16 | 52.72 | 26.95 | `age * (size + 300) / (if(age * hits > 4 * res, hits * 0.3, hits) + 0.3)` |
| 18 | 39.78 | 70.43 | 87.00 | 2.33 | 19.99 | 31.55 | 15.97 | 50.91 | 52.71 | 27.18 | `age * (size + 300) / (min(hits, 8) + 0.2)` |
| 22 | 39.79 | 70.44 | 87.00 | 2.33 | 20.78 | 31.06 | 15.80 | 50.82 | 53.18 | 26.73 | `if(age * hits > 4 * res, hits + 1, 1) * age * (size + 300) / ((hits + 0.5) * (hits + 1))` |
| 10 | 39.84 | 70.38 | 87.35 | 2.34 | 18.61 | 31.91 | 15.72 | 51.68 | 53.46 | 27.13 | `age * (size + 300) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.19 | 15.47 | 50.99 | 54.51 | 26.55 | `age * size / (hits + 0.2)` |
| 17 | 39.88 | 70.43 | 87.00 | 2.33 | 20.66 | 31.49 | 15.76 | 50.85 | 53.72 | 26.74 | `age * (size + 300) / (hits + 0.2)` |
| 19 | 39.92 | 70.37 | 86.95 | 2.35 | 19.87 | 31.82 | 16.00 | 51.54 | 53.26 | 27.14 | `age * (size + 300) / (hits * min(1, 10 * gap / age) + 0.3)` |
| 23 | 39.97 | 70.51 | 86.97 | 2.33 | 21.27 | 31.29 | 15.73 | 50.80 | 54.26 | 26.60 | `(age + 500) * (size + 300) / (hits + 0.2)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.45 | 31.66 | 15.61 | 51.99 | 55.00 | 26.98 | `age * size / (hits + 1)` |
| 24 | 40.04 | 70.37 | 87.15 | 2.33 | 20.43 | 32.07 | 15.96 | 51.43 | 53.53 | 27.07 | `age * (size + 1000) / (hits + 0.5)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.63 | 51.82 | 55.31 | 27.27 | `(age + gap) * size / (hits + 1)` |
| 21 | 40.31 | 70.43 | 86.99 | 2.33 | 21.37 | 31.44 | 15.71 | 50.95 | 56.88 | 26.68 | `age * (size + 150) / ((hits + 0.2) * (size + 8000))` |
| 12 | 40.44 | 70.35 | 87.69 | 2.35 | 18.36 | 33.20 | 16.45 | 52.51 | 54.65 | 28.38 | `age * age * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.63 | 2.35 | 19.84 | 33.11 | 16.14 | 52.28 | 55.13 | 28.01 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.60 | 70.51 | 87.02 | 2.33 | 22.93 | 31.51 | 15.30 | 51.10 | 58.27 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.03 | 52.95 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.87 | 55.10 | 60.37 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.69 | 20.88 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.70 | 38.87 | 21.73 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.46 | 2.49 | 27.33 | 39.16 | 22.73 | 56.60 | 63.04 | 35.36 | `0` |
| 3 | 45.41 | 73.44 | 87.63 | 2.34 | 40.29 | 34.70 | 17.09 | 51.25 | 74.29 | 27.69 | `0 - hits` |
| 5 | 48.24 | 72.37 | 89.47 | 2.46 | 38.07 | 43.10 | 24.77 | 54.96 | 68.31 | 40.67 | `gap` |
| 7 | 48.70 | 75.66 | 89.38 | 2.39 | 42.33 | 39.20 | 22.49 | 54.51 | 76.84 | 35.45 | `0 - res` |
| 6 | 54.05 | 75.75 | 90.24 | 3.37 | 43.61 | 47.69 | 39.20 | 61.37 | 73.60 | 51.61 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 300) / (hits + 0.2)` | mean 39.65; better on B, E, F, G, I | mean 39.88 | A +0.05, B -0.36, C -0.01, D +2.04, E -0.42, F +0.03, G -0.83, H +0.25, I -0.38 |
| 18 | `age * (size + 300) / (min(hits, 8) + 0.2)` | mean 39.75; better on E, G, B | mean 39.78 | A +0.05, B -0.36, C -0.01, D +1.38, E -0.37, F +0.25, G -0.77, H -0.76, I +0.05 |
| 19 | `age * (size + 300) / (hits * min(1, 10 * gap / age) + 0.3)` | mean 39.60; better on E, F, D | mean 39.92 | A -0.01, B -0.40, C +0.01, D +1.26, E -0.10, F +0.28, G -0.13, H -0.20, I +0.01 |
| 20 | `age * (size + 300) / (if(age * hits > 4 * res, hits * 0.3, hits) + 0.3)` | mean 39.55; better on D, E, F, G | mean 39.71 | A +0.03, B -0.21, C -0.01, D +0.75, E -0.45, F +0.10, G -0.51, H -0.74, I -0.17 |
| 21 | `age * (size + 150) / ((hits + 0.2) * (size + 8000))` | mean 39.70; better on H, G, E | mean 40.31 | A +0.05, B -0.36, C -0.01, D +2.76, E -0.47, F -0.01, G -0.72, H +3.41, I -0.45 |
| 22 | `if(age * hits > 4 * res, hits + 1, 1) * age * (size + 300) / ((hits + 0.5) * (hits + 1))` | mean 39.70; better on B, F, G, I | mean 39.79 | A +0.06, B -0.36, C -0.01, D +2.16, E -0.85, F +0.08, G -0.85, H -0.28, I -0.39 |
| 23 | `(age + 500) * (size + 300) / (hits + 0.2)` | mean 39.75; better on B, E, F, I | mean 39.97 | A +0.13, B -0.38, C -0.01, D +2.66, E -0.63, F +0.01, G -0.88, H +0.80, I -0.53 |
| 24 | `age * (size + 1000) / (hits + 0.5)` | mean 39.80; better on H, G, B | mean 40.04 | A -0.01, B -0.21, C -0.01, D +1.82, E +0.15, F +0.24, G -0.25, H +0.06, I -0.05 |

## Where rule 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 66,586, res 66,586, hits 0, size 50, gap 52,524 | age 41,893, res 41,893, hits 1, size 50, gap 788 |
| B | 86.66% | 36% | 25% | age 12,606, res 12,606, hits 0, size 140, gap 11,840 | age 6,406, res 6,537, hits 0, size 161, gap 3,774 |
| C | 2.31% | 10% | 9% | age 13,022, res 13,022, hits 0, size 94, gap 12,126 | age 5,894, res 5,960, hits 0, size 94, gap 4,455 |
| D | 11.27% | 3% | 1% | age 5,525, res 5,673, hits 0, size 699, gap 3,615 | age 9,427, res 15,545, hits 5, size 977, gap 1,003 |
| E | 29.46% | 58% | 23% | age 8,626, res 8,642, hits 0, size 189, gap 6,632 | age 7,241, res 8,118, hits 1, size 320, gap 74 |
| F | 12.38% | 63% | 13% | age 10,720, res 11,040, hits 0, size 566, gap 4,716 | age 3,066, res 3,630, hits 1, size 842, gap 881 |
| G | 50.80% | 52% | 28% | age 47,889, res 47,889, hits 0, size 43, gap 46,874 | age 21,610, res 22,186, hits 0, size 119, gap 14,064 |
| H | 48.05% | 87% | 16% | age 7,881, res 7,895, hits 0, size 44, gap 7,626 | age 6,576, res 14,035, hits 3, size 143, gap 1,942 |
| I | 22.42% | 90% | 8% | age 1,423, res 1,430, hits 0, size 102, gap 1,140 | age 716, res 839, hits 1, size 275, gap 202 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,614, res 8,614, hits 0, size 130, gap 8,614; it was requested again 206,708 requests later. Also in the sample, never requested again: age 1,098, res 1,098, hits 0, size 142, gap 1,098.
* evicted: age 9,787, res 9,787, hits 0, size 136, gap 9,787; it was requested again 188,932 requests later. Also in the sample, never requested again: age 3,212, res 3,212, hits 0, size 159, gap 3,212.
* evicted: age 14,015, res 14,015, hits 0, size 106, gap 14,015; it was requested again 185,931 requests later. Also in the sample, never requested again: age 4,155, res 4,155, hits 0, size 120, gap 4,155.
* evicted: age 38,566, res 38,568, hits 1, size 138, gap 2; it was requested again 297,906 requests later. Also in the sample, never requested again: age 12,034, res 22,604, hits 1, size 162, gap 10,570.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
