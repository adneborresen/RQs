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
| 19 | 39.75 | 70.41 | 86.99 | 2.35 | 19.05 | 31.25 | 15.78 | 51.53 | 53.54 | 26.85 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.3)` |
| 24 | 39.78 | 70.40 | 87.17 | 2.34 | 19.03 | 31.29 | 15.77 | 51.72 | 53.38 | 26.92 | `age * (size + 100) * (age / (gap + 1000) + 4) / (hits + 0.3)` |
| 18 | 39.79 | 70.44 | 87.06 | 2.35 | 19.17 | 31.09 | 15.62 | 51.49 | 54.14 | 26.73 | `age * (size + 30) * if(age > 8 * gap + 500, 3, 1) / (hits + 0.3)` |
| 17 | 39.80 | 70.44 | 87.04 | 2.33 | 19.87 | 31.37 | 15.57 | 51.06 | 53.84 | 26.68 | `age * (size + 120) / (hits + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 39.81 | 70.48 | 87.06 | 2.33 | 19.74 | 31.27 | 15.46 | 51.15 | 54.24 | 26.57 | `age * (size + 30) / (hits + 0.3)` |
| 20 | 39.81 | 70.44 | 87.28 | 2.35 | 18.96 | 30.77 | 15.41 | 51.82 | 54.62 | 26.68 | `age * (size + 30) / (hits * (res - age) / res + 0.3)` |
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.72 | 51.67 | 53.47 | 27.12 | `age * (size + 300) / (hits + 1)` |
| 23 | 39.88 | 70.50 | 87.00 | 2.33 | 21.02 | 31.27 | 15.70 | 50.53 | 54.03 | 26.58 | `age * (size + 100) / (hits + 0.1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.66 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 22 | 40.02 | 70.58 | 87.02 | 2.33 | 21.02 | 31.06 | 15.43 | 51.08 | 55.22 | 26.47 | `(age + 1000) * (size + 30) / (hits + 0.3)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.97 | 32.00 | 15.60 | 51.68 | 54.90 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |
| 12 | 40.19 | 70.46 | 87.49 | 2.36 | 17.45 | 32.53 | 16.26 | 52.11 | 54.54 | 28.56 | `age * (size + 30) / (min(hits, 4) + 1)` |
| 21 | 40.28 | 70.66 | 87.14 | 2.33 | 22.95 | 31.41 | 15.36 | 50.37 | 55.93 | 26.39 | `age * (size + 30) * (size + 30) / ((hits + 0.3) * (hits + 0.3))` |
| 11 | 40.44 | 70.35 | 87.69 | 2.35 | 18.41 | 33.28 | 16.51 | 52.47 | 54.49 | 28.41 | `age * age * (size + 30) / (hits + 1)` |
| 15 | 40.93 | 70.45 | 87.94 | 2.39 | 16.52 | 34.11 | 17.20 | 53.03 | 55.83 | 30.90 | `age * (size + 30)` |
| 13 | 41.04 | 70.48 | 87.94 | 2.36 | 18.61 | 34.30 | 16.74 | 52.71 | 56.04 | 30.12 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 120) / (hits + 0.3)` | mean 39.75; better on H, D, A | mean 39.80 | A -0.04, B -0.02, C -0.00, D +0.13, E +0.10, F +0.11, G -0.09, H -0.40, I +0.10 |
| 18 | `age * (size + 30) * if(age > 8 * gap + 500, 3, 1) / (hits + 0.3)` | mean 39.65; better on D, E, H, F | mean 39.79 | A -0.03, B -0.00, C +0.01, D -0.57, E -0.17, F +0.16, G +0.34, H -0.09, I +0.15 |
| 19 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.3)` | mean 39.60; better on D, H, E | mean 39.75 | A -0.07, B -0.08, C +0.01, D -0.68, E -0.02, F +0.31, G +0.39, H -0.70, I +0.28 |
| 20 | `age * (size + 30) / (hits * (res - age) / res + 0.3)` | mean 39.70; better on D, E, I | mean 39.81 | A -0.04, B +0.22, C +0.01, D -0.77, E -0.50, F -0.05, G +0.68, H +0.38, I +0.10 |
| 21 | `age * (size + 30) * (size + 30) / ((hits + 0.3) * (hits + 0.3))` | mean 39.90; better on B, G, E | mean 40.28 | A +0.19, B +0.07, C -0.01, D +3.21, E +0.15, F -0.10, G -0.78, H +1.69, I -0.18 |
| 22 | `(age + 1000) * (size + 30) / (hits + 0.3)` | mean 39.85; better on B, G, E | mean 40.02 | A +0.10, B -0.05, C -0.00, D +1.29, E -0.20, F -0.03, G -0.07, H +0.98, I -0.11 |
| 23 | `age * (size + 100) / (hits + 0.1)` | mean 39.80; better on B, G, E | mean 39.88 | A +0.02, B -0.07, C -0.01, D +1.28, E +0.01, F +0.24, G -0.62, H -0.20, I +0.00 |
| 24 | `age * (size + 100) * (age / (gap + 1000) + 4) / (hits + 0.3)` | mean 39.60; better on D, H, E, F | mean 39.78 | A -0.08, B +0.10, C +0.01, D -0.71, E +0.03, F +0.31, G +0.58, H -0.86, I +0.34 |

## Where rule 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 125,606, res 125,992, hits 0, size 50, gap 83,854 | age 53,540, res 53,618, hits 0, size 50, gap 29,678 |
| B | 86.40% | 36% | 25% | age 14,618, res 14,618, hits 0, size 140, gap 13,988 | age 6,479, res 6,603, hits 0, size 160, gap 5,786 |
| C | 2.32% | 10% | 9% | age 14,914, res 14,918, hits 0, size 94, gap 13,967 | age 6,123, res 6,168, hits 0, size 94, gap 5,582 |
| D | 11.23% | 3% | 1% | age 8,579, res 8,675, hits 0, size 701, gap 4,745 | age 9,432, res 15,872, hits 5, size 1,049, gap 1,027 |
| E | 29.27% | 58% | 19% | age 13,213, res 13,398, hits 0, size 202, gap 9,994 | age 3,788, res 4,038, hits 0, size 330, gap 1,330 |
| F | 12.41% | 63% | 13% | age 13,918, res 14,764, hits 0, size 598, gap 4,507 | age 3,183, res 3,769, hits 0, size 869, gap 1,113 |
| G | 51.20% | 52% | 25% | age 56,251, res 56,258, hits 0, size 43, gap 55,374 | age 20,404, res 20,948, hits 0, size 68, gap 18,547 |
| H | 49.22% | 87% | 15% | age 11,943, res 11,971, hits 0, size 44, gap 11,680 | age 7,004, res 9,276, hits 1, size 95, gap 3,586 |
| I | 22.32% | 90% | 7% | age 1,800, res 1,810, hits 0, size 102, gap 1,344 | age 646, res 734, hits 0, size 241, gap 262 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 69,964, res 79,903, hits 3, size 159, gap 2,946; it was requested again 10,930 requests later. Also in the sample, never requested again: age 10,360, res 10,360, hits 0, size 161, gap 10,360.
* evicted: age 17,283, res 17,283, hits 0, size 162, gap 17,283; it was requested again 380,711 requests later. Also in the sample, never requested again: age 12,694, res 12,694, hits 0, size 172, gap 12,694.
* evicted: age 13,830, res 13,830, hits 0, size 155, gap 13,830; it was requested again 81,829 requests later. Also in the sample, never requested again: age 9,786, res 9,786, hits 0, size 158, gap 9,786.
* evicted: age 15,252, res 15,252, hits 0, size 148, gap 15,252; it was requested again 432,925 requests later. Also in the sample, never requested again: age 135,154, res 543,960, hits 17, size 174, gap 23,384.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
