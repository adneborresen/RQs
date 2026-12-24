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
| 27 | 39.77 | 70.45 | 87.14 | 2.33 | 19.14 | 31.42 | 15.55 | 51.27 | 53.91 | 26.75 | `age * (size + 64) * if(hits, 1, 2) / (hits + 1)` |
| 26 | 39.81 | 70.44 | 87.16 | 2.34 | 19.21 | 31.42 | 15.48 | 51.41 | 54.07 | 26.75 | `age * (size + 64) / (hits * 2 + 1)` |
| 29 | 39.83 | 70.41 | 87.37 | 2.34 | 18.41 | 31.75 | 15.58 | 51.69 | 53.90 | 27.03 | `age * (size + 128) / (hits + 1)` |
| 25 | 39.84 | 70.43 | 87.23 | 2.35 | 19.10 | 31.37 | 15.69 | 51.61 | 53.81 | 27.02 | `if(hits, age - gap, age) * (size + 64) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.87 | 70.44 | 87.37 | 2.35 | 18.39 | 31.67 | 15.54 | 51.76 | 54.26 | 27.03 | `age * (size + 64) / (hits + 1)` |
| 20 | 39.87 | 70.50 | 87.17 | 2.35 | 19.06 | 31.40 | 15.56 | 51.45 | 54.60 | 26.74 | `age * size * if(hits, 1, 2) / (hits + 1)` |
| 19 | 39.95 | 70.47 | 87.26 | 2.35 | 19.10 | 31.31 | 15.76 | 51.81 | 54.53 | 26.97 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 13 | 39.98 | 70.49 | 87.40 | 2.35 | 18.37 | 31.64 | 15.62 | 51.99 | 54.98 | 27.01 | `age * size / (hits + 1)` |
| 32 | 39.99 | 70.41 | 87.45 | 2.36 | 18.62 | 31.69 | 15.82 | 52.03 | 54.17 | 27.32 | `if(hits, age - gap, age) * (size + 64) / (hits + 1 + gap / (age + 1))` |
| 28 | 40.08 | 70.45 | 87.49 | 2.35 | 18.88 | 31.98 | 15.61 | 51.91 | 54.71 | 27.34 | `max(age, gap) * (size + 64) / (hits + 1)` |
| 24 | 40.20 | 70.48 | 87.71 | 2.36 | 17.66 | 32.10 | 15.91 | 52.52 | 55.47 | 27.59 | `age * size / (hits + 1 + gap / (age + 1))` |
| 30 | 40.21 | 70.43 | 87.52 | 2.36 | 17.24 | 32.76 | 16.36 | 52.11 | 54.28 | 28.79 | `age * (size + 64) / (min(hits, 3) + 1)` |
| 22 | 40.37 | 70.48 | 87.48 | 2.36 | 19.85 | 32.72 | 15.66 | 52.09 | 55.56 | 27.17 | `min(age, res / (hits + 1) * 8) * size / (hits + 1)` |
| 17 | 40.65 | 70.63 | 87.62 | 2.37 | 18.78 | 32.46 | 16.98 | 52.60 | 56.55 | 27.88 | `age * size * size / (hits + 1)` |
| 18 | 40.79 | 70.50 | 87.17 | 2.33 | 23.33 | 31.64 | 15.23 | 51.47 | 59.05 | 26.42 | `age * size / (hits * hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.37 | 53.21 | 56.28 | 31.03 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.05 | 52.92 | 56.52 | 30.33 | `res * size / (hits + 1)` |
| 14 | 41.44 | 70.60 | 88.91 | 2.40 | 16.79 | 35.40 | 18.08 | 52.54 | 56.87 | 31.34 | `min(age, 10000) * size` |
| 31 | 41.74 | 70.36 | 87.40 | 2.35 | 26.54 | 32.41 | 16.18 | 52.53 | 60.87 | 27.04 | `age * min(size, 512) / (hits + 1)` |
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.43 | 27.47 | `age / (hits + 1)` |
| 12 | 43.28 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 16 | 43.42 | 70.54 | 87.97 | 2.35 | 28.74 | 36.43 | 18.62 | 54.89 | 60.43 | 30.84 | `age + gap` |
| 21 | 43.49 | 70.81 | 89.36 | 2.38 | 27.65 | 39.02 | 18.20 | 52.40 | 57.38 | 34.19 | `min(age, gap * 4) * size / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.60 | 18.87 | 55.10 | 60.37 | 30.89 | `age` |
| 15 | 44.10 | 70.50 | 87.82 | 2.34 | 31.21 | 34.15 | 17.10 | 54.10 | 72.43 | 27.26 | `age - 2000 * hits` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.60 | 37.68 | 20.88 | 53.86 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.63 | 88.40 | 2.49 | 28.69 | 38.87 | 21.75 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.25 | 39.20 | 22.74 | 56.60 | 63.07 | 35.38 | `0` |
| 3 | 45.37 | 73.44 | 87.63 | 2.34 | 40.03 | 34.66 | 17.08 | 51.26 | 74.18 | 27.71 | `0 - hits` |
| 5 | 48.29 | 72.40 | 89.48 | 2.46 | 38.44 | 43.08 | 24.78 | 54.97 | 68.29 | 40.69 | `gap` |
| 7 | 48.68 | 75.65 | 89.37 | 2.40 | 41.94 | 39.29 | 22.72 | 54.75 | 76.72 | 35.24 | `0 - res` |
| 6 | 54.07 | 75.79 | 90.25 | 3.35 | 43.13 | 47.70 | 39.49 | 61.27 | 73.72 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `if(hits, age - gap, age) * (size + 64) / (hits + 1)` | mean 39.60; better on E, F, G, H, I | mean 39.84 | A -0.04, B -0.03, C -0.01, D -0.00, E +0.07, F -0.07, G -0.20, H -0.72, I +0.05 |
| 26 | `age * (size + 64) / (hits * 2 + 1)` | mean 39.80; better on F, G, I | mean 39.81 | A +0.01, B -0.21, C -0.02, D +0.82, E -0.26, F -0.07, G -0.36, H -0.18, I -0.28 |
| 27 | `age * (size + 64) * if(hits, 1, 2) / (hits + 1)` | mean 39.80; better on B, E | mean 39.77 | A -0.05, B -0.03, C -0.01, D +0.07, E +0.02, F -0.01, G -0.19, H -0.69, I +0.01 |
| 28 | `max(age, gap) * (size + 64) / (hits + 1)` | mean 39.90; better on E, F, I | mean 40.08 | A +0.01, B +0.12, C +0.00, D +0.49, E +0.31, F +0.06, G +0.15, H +0.45, I +0.32 |
| 29 | `age * (size + 128) / (hits + 1)` | mean 39.90; better on C, I | mean 39.83 | A -0.02, B -0.00, C -0.01, D +0.02, E +0.08, F +0.04, G -0.07, H -0.36, I -0.00 |
| 30 | `age * (size + 64) / (min(hits, 3) + 1)` | mean 39.80; better on D, H | mean 40.21 | A -0.00, B +0.15, C +0.01, D -1.14, E +1.08, F +0.81, G +0.35, H +0.02, I +1.76 |
| 31 | `age * min(size, 512) / (hits + 1)` | mean 40.00; better on A, H | mean 41.74 | A -0.13, B +0.00, C -0.01, D +8.17, E +0.77, F +0.56, G +0.55, H +5.89, I +0.03 |
| 32 | `if(hits, age - gap, age) * (size + 64) / (hits + 1 + gap / (age + 1))` | mean 39.70; better on D, E, F, I | mean 39.99 | A -0.06, B -0.26, C -0.00, D +0.96, E -0.40, F -0.09, G -0.49, H -1.29, I -0.27 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 92,685, res 92,685, hits 0, size 50, gap 73,467 | age 46,958, res 46,979, hits 1, size 50, gap 771 |
| B | 86.69% | 36% | 25% | age 13,108, res 13,108, hits 0, size 139, gap 12,374 | age 6,351, res 6,462, hits 0, size 160, gap 3,668 |
| C | 2.31% | 10% | 9% | age 13,846, res 13,846, hits 0, size 94, gap 12,898 | age 6,063, res 6,095, hits 0, size 94, gap 4,806 |
| D | 11.42% | 5% | 1% | age 5,037, res 5,261, hits 0, size 697, gap 3,142 | age 9,206, res 16,405, hits 7, size 933, gap 980 |
| E | 29.50% | 58% | 21% | age 10,538, res 10,622, hits 0, size 191, gap 7,674 | age 9,252, res 10,526, hits 2, size 288, gap 72 |
| F | 12.16% | 62% | 11% | age 14,360, res 15,242, hits 0, size 568, gap 5,590 | age 3,510, res 4,162, hits 1, size 818, gap 992 |
| G | 50.95% | 52% | 26% | age 57,894, res 57,894, hits 0, size 43, gap 56,318 | age 22,358, res 22,860, hits 0, size 105, gap 15,932 |
| H | 49.69% | 87% | 16% | age 12,774, res 12,798, hits 0, size 44, gap 12,474 | age 10,740, res 19,430, hits 3, size 95, gap 2,707 |
| I | 22.18% | 90% | 7% | age 1,864, res 1,874, hits 0, size 102, gap 1,460 | age 784, res 931, hits 1, size 206, gap 202 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,381, res 11,381, hits 0, size 168, gap 11,381; it was requested again 6,215 requests later. Also in the sample, never requested again: age 6,687, res 6,698, hits 1, size 172, gap 11.
* evicted: age 13,090, res 13,090, hits 0, size 148, gap 13,090; it was requested again 222,432 requests later. Also in the sample, never requested again: age 19,667, res 19,825, hits 1, size 164, gap 158.
* evicted: age 24,856, res 24,856, hits 0, size 104, gap 24,856; it was requested again 161,567 requests later. Also in the sample, never requested again: age 8,609, res 8,609, hits 0, size 129, gap 8,609.
* evicted: age 14,689, res 14,689, hits 0, size 141, gap 14,689; it was requested again 196,468 requests later. Also in the sample, never requested again: age 4,200, res 4,200, hits 0, size 174, gap 4,200.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
