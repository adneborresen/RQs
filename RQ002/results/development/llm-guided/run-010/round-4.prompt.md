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
| 26 | 39.50 | 70.60 | 87.14 | 2.34 | 18.26 | 30.55 | 15.22 | 50.57 | 54.38 | 26.48 | `(age + 300) / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 1)` |
| 28 | 39.54 | 70.45 | 87.11 | 2.34 | 18.41 | 30.96 | 15.54 | 50.54 | 53.36 | 27.19 | `age / (age + 20000) * (size + 400) / (min(hits, 3 * res / age) + 1)` |
| 30 | 39.54 | 70.53 | 87.14 | 2.33 | 18.95 | 30.62 | 15.41 | 50.30 | 53.78 | 26.82 | `age / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 0.5)` |
| 25 | 39.58 | 70.51 | 87.14 | 2.34 | 18.17 | 30.83 | 15.41 | 50.62 | 54.05 | 27.11 | `age / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 39.62 | 70.45 | 87.20 | 2.35 | 17.97 | 31.14 | 15.51 | 51.07 | 53.71 | 27.18 | `age / (age + 60000) * (size + 150) / (min(hits, 3 * res / age) + 1)` |
| 32 | 39.66 | 70.54 | 87.08 | 2.34 | 18.73 | 30.50 | 15.29 | 51.15 | 54.36 | 26.93 | `(age / (age + 5000) + age / 100000) * (size + 150) / (min(hits, 3 * res / age) + 1)` |
| 29 | 39.70 | 70.47 | 87.28 | 2.35 | 17.85 | 30.89 | 15.38 | 51.49 | 54.36 | 27.20 | `age / (age + 20000) * (size + 150) / (min(hits * (res - age) / res, 3 * res / age) + 1)` |
| 24 | 39.70 | 70.56 | 87.26 | 2.35 | 18.12 | 30.96 | 15.52 | 50.66 | 54.76 | 27.10 | `age / (age + 20000) * (size + 40) / (min(hits, 3 * res / age) + 1)` |
| 22 | 39.83 | 70.41 | 87.37 | 2.35 | 18.47 | 31.78 | 15.61 | 51.69 | 53.82 | 26.99 | `age * (size + 150) / (hits + 1)` |
| 17 | 39.88 | 70.45 | 87.50 | 2.36 | 17.60 | 31.71 | 15.76 | 51.98 | 54.23 | 27.33 | `age * (size + 40) / (min(hits, 2 * res / age) + 1)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.38 | 31.67 | 15.54 | 51.83 | 54.50 | 27.01 | `age * (size + 40) / (hits + 1)` |
| 31 | 39.95 | 70.49 | 87.42 | 2.35 | 17.96 | 32.51 | 16.18 | 51.17 | 53.71 | 27.79 | `age / (age + 20000) * (size + 150) / (min(hits, 20000 / age + 1) + 1)` |
| 18 | 39.95 | 70.43 | 87.63 | 2.36 | 17.78 | 31.49 | 15.61 | 52.24 | 54.80 | 27.24 | `age * (size + 40) / (hits * (res - age) / res + 1)` |
| 9 | 39.99 | 70.48 | 87.39 | 2.35 | 18.41 | 31.66 | 15.63 | 51.98 | 54.99 | 27.03 | `age * size / (hits + 1)` |
| 23 | 40.01 | 70.48 | 87.51 | 2.35 | 18.89 | 31.61 | 15.68 | 51.76 | 54.38 | 27.40 | `(age + gap) * (size + 40) / (min(hits, 3 * res / age) + 1)` |
| 20 | 40.02 | 70.56 | 87.25 | 2.35 | 19.72 | 32.16 | 15.39 | 50.47 | 55.35 | 26.95 | `age / (age + 20000) * (size + 40) / (hits + 1)` |
| 21 | 40.03 | 70.57 | 87.34 | 2.36 | 19.76 | 31.35 | 15.41 | 51.76 | 55.29 | 26.47 | `(age + 1000) * (size + 40) / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.93 | 32.01 | 15.59 | 51.64 | 54.80 | 27.23 | `(age + gap) * (size + 40) / (hits + 1)` |
| 19 | 40.22 | 70.45 | 87.52 | 2.36 | 17.65 | 32.53 | 16.32 | 52.19 | 54.35 | 28.58 | `age * (size + 40) / (if(age > 8 * gap, min(hits, 2), hits) + 1)` |
| 12 | 40.25 | 70.45 | 87.53 | 2.36 | 17.29 | 32.72 | 16.37 | 52.18 | 54.50 | 28.83 | `age * (size + 40) / (min(hits, 3) + 1)` |
| 15 | 40.29 | 70.45 | 87.49 | 2.36 | 17.30 | 32.92 | 16.72 | 51.99 | 54.30 | 29.09 | `age * (size + 40) * if(hits, 1, 4)` |
| 16 | 40.44 | 70.34 | 87.69 | 2.35 | 18.39 | 33.31 | 16.53 | 52.46 | 54.45 | 28.41 | `age * age * (size + 40) / (hits + 1)` |
| 13 | 40.56 | 70.36 | 87.64 | 2.35 | 19.95 | 33.19 | 16.22 | 52.24 | 55.02 | 28.04 | `age * res * (size + 40) / ((hits + 1) * (hits + 1))` |
| 11 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.25 | 56.28 | 31.03 | `age * size` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `size` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - hits` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `gap` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - res` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 1)` | mean 39.57; better on H, G | mean 39.58 | A -0.05, B -0.11, C -0.01, D +0.04, E -0.13, F -0.11, G -0.04, H -0.71, I +0.00 |
| 26 | `(age + 300) / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 1)` | mean 39.55; better on I, H, E | mean 39.50 | A +0.04, B -0.12, C -0.01, D +0.14, E -0.40, F -0.30, G -0.09, H -0.38, I -0.62 |
| 27 | `age / (age + 60000) * (size + 150) / (min(hits, 3 * res / age) + 1)` | mean 39.58; better on H, D | mean 39.62 | A -0.11, B -0.05, C -0.00, D -0.15, E +0.18, F -0.01, G +0.41, H -1.05, I +0.08 |
| 28 | `age / (age + 20000) * (size + 400) / (min(hits, 3 * res / age) + 1)` | mean 39.65; better on H, G | mean 39.54 | A -0.11, B -0.15, C -0.01, D +0.29, E +0.01, F +0.01, G -0.11, H -1.40, I +0.09 |
| 29 | `age / (age + 20000) * (size + 150) / (min(hits * (res - age) / res, 3 * res / age) + 1)` | mean 39.62; better on E, H, D | mean 39.70 | A -0.09, B +0.03, C +0.00, D -0.27, E -0.07, F -0.14, G +0.83, H -0.39, I +0.09 |
| 30 | `age / (age + 20000) * (size + 150) / (min(hits, 3 * res / age) + 0.5)` | mean 39.68; better on H, B, F | mean 39.54 | A -0.03, B -0.11, C -0.02, D +0.83, E -0.33, F -0.11, G -0.35, H -0.98, I -0.29 |
| 31 | `age / (age + 20000) * (size + 150) / (min(hits, 20000 / age + 1) + 1)` | mean 39.63; better on H, I, D | mean 39.95 | A -0.07, B +0.16, C +0.00, D -0.16, E +1.55, F +0.66, G +0.52, H -1.05, I +0.69 |
| 32 | `(age / (age + 5000) + age / 100000) * (size + 150) / (min(hits, 3 * res / age) + 1)` | mean 39.60; better on H, G, I | mean 39.66 | A -0.02, B -0.18, C -0.01, D +0.61, E -0.46, F -0.23, G +0.49, H -0.40, I -0.18 |

## Where rule 26 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.42% | 0% | 0% | age 37,657, res 37,657, hits 0, size 50, gap 31,792 | age 231,535, res 231,952, hits 2, size 50, gap 292 |
| B | 86.68% | 36% | 24% | age 11,667, res 11,667, hits 0, size 140, gap 10,986 | age 6,249, res 6,334, hits 0, size 160, gap 4,040 |
| C | 2.31% | 10% | 9% | age 12,704, res 12,704, hits 0, size 94, gap 11,773 | age 5,922, res 5,982, hits 0, size 94, gap 4,367 |
| D | 11.50% | 5% | 1% | age 6,678, res 7,039, hits 0, size 698, gap 4,199 | age 7,083, res 13,187, hits 5, size 899, gap 1,006 |
| E | 28.53% | 57% | 15% | age 12,024, res 12,076, hits 0, size 184, gap 9,266 | age 5,024, res 5,470, hits 1, size 289, gap 168 |
| F | 11.92% | 61% | 9% | age 13,312, res 14,154, hits 0, size 576, gap 5,831 | age 2,728, res 3,258, hits 0, size 820, gap 1,045 |
| G | 50.18% | 51% | 24% | age 46,628, res 46,628, hits 0, size 43, gap 45,598 | age 23,204, res 24,350, hits 0, size 92, gap 9,858 |
| H | 50.70% | 88% | 16% | age 15,439, res 15,440, hits 0, size 44, gap 15,032 | age 30,089, res 64,092, hits 5, size 89, gap 3,300 |
| I | 22.10% | 90% | 7% | age 1,983, res 1,999, hits 0, size 102, gap 1,598 | age 704, res 822, hits 0, size 206, gap 224 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,377, res 10,377, hits 0, size 123, gap 10,377; it was requested again 124,161 requests later. Also in the sample, never requested again: age 5,437, res 1,650,274, hits 43, size 178, gap 13,372.
* evicted: age 12,899, res 12,899, hits 0, size 106, gap 12,899; it was requested again 218,081 requests later. Also in the sample, never requested again: age 1,378, res 1,382, hits 1, size 131, gap 4.
* evicted: age 12,095, res 12,095, hits 0, size 93, gap 12,095; it was requested again 358,433 requests later. Also in the sample, never requested again: age 2,755, res 2,755, hits 0, size 153, gap 2,755.
* evicted: age 9,420, res 9,420, hits 0, size 110, gap 9,420; it was requested again 381,051 requests later. Also in the sample, never requested again: age 13,189, res 21,062, hits 1, size 144, gap 7,873.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
