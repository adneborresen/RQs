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
| 22 | 39.87 | 70.49 | 87.16 | 2.35 | 19.08 | 31.41 | 15.56 | 51.44 | 54.60 | 26.74 | `age * size * (1 + (hits < 1)) / (hits + 1)` |
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.45 | 31.66 | 15.61 | 51.99 | 55.00 | 26.98 | `age * size / (hits + 1)` |
| 24 | 40.17 | 70.48 | 87.64 | 2.36 | 17.54 | 32.16 | 15.99 | 52.39 | 55.43 | 27.53 | `age * size / (hits + 1) * (1 + (hits > 1))` |
| 18 | 40.20 | 70.48 | 87.79 | 2.36 | 17.47 | 32.16 | 15.90 | 52.57 | 55.41 | 27.64 | `age * size * (1 + (gap < age)) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 40.51 | 70.46 | 87.88 | 2.37 | 17.31 | 32.82 | 16.68 | 52.99 | 55.65 | 28.40 | `age * size / (hits + 1) * min(age / gap, 8)` |
| 19 | 40.79 | 70.50 | 87.18 | 2.33 | 23.29 | 31.62 | 15.23 | 51.48 | 59.04 | 26.46 | `age * size / (hits * hits + 1)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.23 | 56.28 | 31.03 | `age * size` |
| 21 | 41.13 | 70.37 | 87.40 | 2.35 | 22.85 | 32.00 | 16.02 | 52.30 | 59.91 | 26.98 | `age * min(size, 1000) / (hits + 1)` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.03 | 52.95 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 23 | 41.27 | 70.52 | 88.02 | 2.37 | 18.94 | 34.40 | 17.09 | 53.03 | 56.53 | 30.51 | `age * size / (hits + 1) * res / (age + 1)` |
| 20 | 41.54 | 71.20 | 87.71 | 2.34 | 27.53 | 33.48 | 16.18 | 50.05 | 57.81 | 27.52 | `age * size / (hits * age + 1)` |
| 10 | 42.55 | 70.51 | 87.35 | 2.33 | 28.90 | 33.65 | 16.78 | 53.47 | 62.45 | 27.49 | `age / (hits + 1)` |
| 16 | 42.98 | 73.03 | 87.94 | 2.34 | 27.93 | 34.64 | 18.00 | 51.54 | 62.81 | 28.60 | `age + 1000000000 * (hits < 1)` |
| 14 | 43.08 | 70.50 | 87.68 | 2.35 | 28.70 | 35.79 | 18.31 | 54.48 | 59.96 | 29.96 | `age * (1 + (hits < 1))` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.75 | 54.77 | 59.98 | 30.47 | `age - gap + age * (hits < 1)` |
| 12 | 43.42 | 70.54 | 87.97 | 2.35 | 28.73 | 36.43 | 18.62 | 54.88 | 60.42 | 30.84 | `age + gap` |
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
| 17 | `age * size / (hits + 1) * min(age / gap, 8)` | mean 39.30; better on E, F, I | mean 40.51 | A -0.02, B +0.48, C +0.02, D -1.14, E +1.16, F +1.06, G +1.01, H +0.65, I +1.42 |
| 18 | `age * size * (1 + (gap < age)) / (hits + 1)` | mean 39.40; better on E, F, I | mean 40.20 | A -0.01, B +0.39, C +0.01, D -0.98, E +0.50, F +0.28, G +0.58, H +0.41, I +0.66 |
| 19 | `age * size / (hits * hits + 1)` | mean 40.10; better on I, F, E | mean 40.79 | A +0.01, B -0.22, C -0.02, D +4.84, E -0.04, F -0.38, G -0.51, H +4.03, I -0.52 |
| 20 | `age * size / (hits * age + 1)` | mean 41.20; better on F, I, G | mean 41.54 | A +0.72, B -0.22, C -0.06, D +11.02, E -0.59, F -1.20, G -3.18, H +1.54, I -3.51 |
| 21 | `age * min(size, 1000) / (hits + 1)` | mean 40.30; better on H, G | mean 41.13 | A -0.11, B +0.00, C -0.00, D +4.41, E +0.33, F +0.40, G +0.31, H +4.91, I +0.00 |
| 22 | `age * size * (1 + (hits < 1)) / (hits + 1)` | mean 39.70; better on E, G, I | mean 39.87 | A +0.01, B -0.24, C -0.01, D +0.64, E -0.25, F -0.05, G -0.54, H -0.40, I -0.24 |
| 23 | `age * size / (hits + 1) * res / (age + 1)` | mean 39.80; better on D, H | mean 41.27 | A +0.03, B +0.62, C +0.02, D +0.49, E +2.74, F +1.48, G +1.04, H +1.53, I +3.53 |
| 24 | `age * size / (hits + 1) * (1 + (hits > 1))` | mean 40.00; better on F, I | mean 40.17 | A -0.00, B +0.24, C +0.00, D -0.91, E +0.50, F +0.38, G +0.41, H +0.43, I +0.55 |

## Where rule 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 95,452, res 95,452, hits 0, size 50, gap 71,565 | age 42,681, res 42,744, hits 1, size 50, gap 765 |
| B | 86.77% | 36% | 24% | age 13,448, res 13,448, hits 0, size 139, gap 12,370 | age 6,096, res 6,180, hits 0, size 160, gap 3,519 |
| C | 2.31% | 10% | 9% | age 13,903, res 13,903, hits 0, size 94, gap 12,833 | age 5,968, res 6,072, hits 0, size 94, gap 4,645 |
| D | 11.46% | 5% | 1% | age 4,613, res 4,933, hits 0, size 696, gap 2,938 | age 8,113, res 15,085, hits 7, size 916, gap 986 |
| E | 29.52% | 58% | 20% | age 11,920, res 12,064, hits 0, size 183, gap 8,746 | age 10,111, res 11,582, hits 2, size 268, gap 58 |
| F | 12.19% | 62% | 9% | age 14,797, res 15,867, hits 0, size 583, gap 5,548 | age 3,770, res 4,428, hits 0, size 818, gap 1,061 |
| G | 51.15% | 52% | 23% | age 68,936, res 68,936, hits 0, size 43, gap 67,617 | age 21,274, res 21,694, hits 0, size 52, gap 15,128 |
| H | 50.66% | 88% | 15% | age 17,514, res 17,517, hits 0, size 44, gap 17,162 | age 10,874, res 13,313, hits 1, size 68, gap 3,644 |
| I | 22.13% | 90% | 7% | age 2,100, res 2,128, hits 0, size 102, gap 1,625 | age 825, res 970, hits 1, size 205, gap 195 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,609, res 10,609, hits 0, size 160, gap 10,609; it was requested again 81,167 requests later. Also in the sample, never requested again: age 10,082, res 10,082, hits 0, size 168, gap 10,082.
* evicted: age 14,940, res 14,940, hits 0, size 126, gap 14,940; it was requested again 130,730 requests later. Also in the sample, never requested again: age 13,039, res 13,039, hits 0, size 143, gap 13,039.
* evicted: age 11,258, res 11,258, hits 0, size 138, gap 11,258; it was requested again 349,536 requests later. Also in the sample, never requested again: age 21,711, res 21,737, hits 1, size 142, gap 26.
* evicted: age 12,923, res 12,923, hits 0, size 127, gap 12,923; it was requested again 11,206 requests later. Also in the sample, never requested again: age 1,111, res 1,111, hits 0, size 166, gap 1,111.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
