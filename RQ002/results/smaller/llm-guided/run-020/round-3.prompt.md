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
| 23 | 39.87 | 70.44 | 87.37 | 2.35 | 18.39 | 31.67 | 15.54 | 51.76 | 54.26 | 27.03 | `age * (size + 64) / (hits + 1)` |
| 20 | 39.87 | 70.50 | 87.17 | 2.35 | 19.06 | 31.40 | 15.56 | 51.45 | 54.60 | 26.74 | `age * size * if(hits, 1, 2) / (hits + 1)` |
| 19 | 39.95 | 70.47 | 87.26 | 2.35 | 19.10 | 31.31 | 15.76 | 51.81 | 54.53 | 26.97 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 13 | 39.98 | 70.49 | 87.40 | 2.35 | 18.37 | 31.64 | 15.62 | 51.99 | 54.98 | 27.01 | `age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 40.20 | 70.48 | 87.71 | 2.36 | 17.66 | 32.10 | 15.91 | 52.52 | 55.47 | 27.59 | `age * size / (hits + 1 + gap / (age + 1))` |
| 22 | 40.37 | 70.48 | 87.48 | 2.36 | 19.85 | 32.72 | 15.66 | 52.09 | 55.56 | 27.17 | `min(age, res / (hits + 1) * 8) * size / (hits + 1)` |
| 17 | 40.65 | 70.63 | 87.62 | 2.37 | 18.78 | 32.46 | 16.98 | 52.60 | 56.55 | 27.88 | `age * size * size / (hits + 1)` |
| 18 | 40.79 | 70.50 | 87.17 | 2.33 | 23.33 | 31.64 | 15.23 | 51.47 | 59.05 | 26.42 | `age * size / (hits * hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.37 | 53.21 | 56.28 | 31.03 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.05 | 52.92 | 56.52 | 30.33 | `res * size / (hits + 1)` |
| 14 | 41.44 | 70.60 | 88.91 | 2.40 | 16.79 | 35.40 | 18.08 | 52.54 | 56.87 | 31.34 | `min(age, 10000) * size` |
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
| 17 | `age * size * size / (hits + 1)` | mean 39.60; better on D, H | mean 40.65 | A +0.14, B +0.23, C +0.01, D +0.40, E +0.82, F +1.36, G +0.61, H +1.56, I +0.88 |
| 18 | `age * size / (hits * hits + 1)` | mean 39.70; better on E, F, I | mean 40.79 | A +0.01, B -0.23, C -0.02, D +4.96, E -0.00, F -0.39, G -0.52, H +4.07, I -0.58 |
| 19 | `if(hits, age - gap, age) * size / (hits + 1)` | mean 39.50; better on E, H, B | mean 39.95 | A +0.01, B -0.48, C +0.00, D -9.80, E -4.81, F -3.00, G -2.97, H -5.45, I -3.50 |
| 20 | `age * size * if(hits, 1, 2) / (hits + 1)` | mean 39.70; better on B, E | mean 39.87 | A +0.01, B -0.23, C -0.01, D +0.69, E -0.23, F -0.06, G -0.53, H -0.38, I -0.27 |
| 21 | `min(age, gap * 4) * size / (hits + 1)` | mean 39.40; better on E, F, G, H, I | mean 43.49 | A +0.32, B +1.96, C +0.02, D +9.28, E +7.38, F +2.58, G +0.41, H +2.40, I +7.19 |
| 22 | `min(age, res / (hits + 1) * 8) * size / (hits + 1)` | mean 39.60; better on G, H, E | mean 40.37 | A -0.00, B +0.08, C +0.00, D +1.48, E +1.08, F +0.04, G +0.10, H +0.58, I +0.16 |
| 23 | `age * (size + 64) / (hits + 1)` | mean 40.00; better on C, B, I | mean 39.87 | A -0.05, B -0.03, C -0.00, D +0.02, E +0.04, F -0.08, G -0.22, H -0.72, I +0.02 |
| 24 | `age * size / (hits + 1 + gap / (age + 1))` | mean 40.10; better on F, I, E | mean 40.20 | A -0.01, B +0.32, C +0.01, D -0.71, E +0.46, F +0.29, G +0.53, H +0.48, I +0.58 |

## Where rule 23 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 118,808, res 118,808, hits 0, size 50, gap 85,677 | age 54,783, res 54,783, hits 0, size 50, gap 2,089 |
| B | 86.95% | 36% | 25% | age 15,536, res 15,540, hits 0, size 139, gap 14,523 | age 6,562, res 6,689, hits 0, size 160, gap 5,112 |
| C | 2.32% | 10% | 9% | age 15,310, res 15,312, hits 0, size 94, gap 14,214 | age 6,368, res 6,450, hits 0, size 94, gap 5,654 |
| D | 11.34% | 4% | 1% | age 8,126, res 8,375, hits 0, size 700, gap 4,902 | age 8,509, res 15,227, hits 7, size 946, gap 982 |
| E | 29.74% | 59% | 21% | age 13,336, res 13,489, hits 0, size 189, gap 10,102 | age 7,256, res 8,082, hits 2, size 291, gap 120 |
| F | 12.25% | 62% | 12% | age 14,614, res 15,764, hits 0, size 572, gap 6,375 | age 2,998, res 3,404, hits 0, size 834, gap 1,206 |
| G | 51.31% | 52% | 25% | age 64,836, res 64,885, hits 0, size 43, gap 63,178 | age 22,150, res 22,848, hits 0, size 67, gap 19,096 |
| H | 50.07% | 88% | 15% | age 16,753, res 16,782, hits 0, size 44, gap 16,414 | age 9,930, res 12,125, hits 0, size 71, gap 3,749 |
| I | 22.40% | 90% | 7% | age 2,232, res 2,282, hits 0, size 102, gap 1,762 | age 706, res 809, hits 0, size 224, gap 265 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,427, res 8,427, hits 0, size 127, gap 8,427; it was requested again 20,534 requests later. Also in the sample, never requested again: age 5,337, res 5,337, hits 0, size 168, gap 5,337.
* evicted: age 18,848, res 18,848, hits 0, size 89, gap 18,848; it was requested again 305,098 requests later. Also in the sample, never requested again: age 5,758, res 5,758, hits 0, size 135, gap 5,758.
* evicted: age 23,579, res 23,579, hits 0, size 53, gap 23,579; it was requested again 101,767 requests later. Also in the sample, never requested again: age 4,815, res 4,815, hits 0, size 171, gap 4,815.
* evicted: age 18,263, res 18,263, hits 0, size 53, gap 18,263; it was requested again 4,869 requests later. Also in the sample, never requested again: age 4,029, res 4,029, hits 0, size 137, gap 4,029.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
