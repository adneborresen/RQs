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
| 19 | 39.75 | 70.39 | 87.09 | 2.34 | 19.17 | 31.32 | 15.74 | 51.43 | 53.43 | 26.87 | `age * (size + 200) / (hits + 0.3) * (1 + 2 * (age > 6 * gap))` |
| 20 | 39.81 | 70.38 | 87.26 | 2.34 | 19.23 | 31.01 | 15.54 | 51.67 | 54.11 | 26.78 | `age * (size + 200) / (hits * (1 - age / res) + 0.3)` |
| 17 | 39.84 | 70.44 | 86.99 | 2.33 | 20.47 | 31.38 | 15.68 | 50.84 | 53.76 | 26.69 | `age * (size + 200) / (hits + 0.2)` |
| 21 | 39.84 | 70.42 | 87.14 | 2.34 | 18.88 | 31.98 | 16.12 | 51.23 | 52.79 | 27.69 | `age * (size + 200) / (min(hits, 4) + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 39.84 | 70.40 | 87.36 | 2.34 | 18.52 | 31.84 | 15.65 | 51.69 | 53.71 | 27.09 | `age * (size + 200) / (hits + 1)` |
| 14 | 39.85 | 70.51 | 87.03 | 2.33 | 20.11 | 31.21 | 15.48 | 50.99 | 54.48 | 26.52 | `age * size / (hits + 0.2)` |
| 24 | 39.89 | 70.38 | 87.15 | 2.33 | 19.78 | 31.79 | 15.79 | 51.36 | 53.45 | 26.95 | `age * (size + 500) / (hits + 0.5)` |
| 18 | 39.90 | 70.41 | 86.98 | 2.36 | 19.46 | 31.61 | 15.88 | 51.63 | 53.65 | 27.09 | `age * (size + 100) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 22 | 39.96 | 70.55 | 87.09 | 2.33 | 21.51 | 31.25 | 15.74 | 50.33 | 54.30 | 26.58 | `age * (size + 50) / (hits + 0.05)` |
| 11 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (hits + 1)` |
| 23 | 40.00 | 70.53 | 87.01 | 2.33 | 21.22 | 31.17 | 15.61 | 50.97 | 54.61 | 26.56 | `(age + 1000) * (size + 200) / (hits + 0.3)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.64 | 51.82 | 55.29 | 27.27 | `(age + gap) * size / (hits + 1)` |
| 13 | 40.26 | 70.36 | 87.35 | 2.34 | 20.02 | 32.11 | 15.80 | 51.94 | 55.32 | 27.12 | `age * age * size / (hits + 1) / (hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.37 | 53.21 | 56.30 | 31.04 | `age * size` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.04 | 52.94 | 56.51 | 30.33 | `res * size / (hits + 1)` |
| 10 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.64 | 16.79 | 53.48 | 62.43 | 27.49 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.69 | 20.89 | 53.89 | 58.68 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.68 | 38.87 | 21.74 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.29 | 39.19 | 22.74 | 56.58 | 63.08 | 35.38 | `0` |
| 3 | 45.41 | 73.46 | 87.63 | 2.34 | 40.34 | 34.70 | 17.07 | 51.27 | 74.19 | 27.70 | `0 - hits` |
| 5 | 48.28 | 72.38 | 89.48 | 2.47 | 38.37 | 43.10 | 24.75 | 54.95 | 68.37 | 40.68 | `gap` |
| 7 | 48.77 | 75.72 | 89.39 | 2.40 | 42.11 | 39.37 | 22.67 | 54.67 | 76.74 | 35.82 | `0 - res` |
| 6 | 54.05 | 75.74 | 90.25 | 3.35 | 43.34 | 47.92 | 39.01 | 61.30 | 73.85 | 51.67 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 200) / (hits + 0.2)` | mean 39.70; better on H, A | mean 39.84 | A -0.07, B -0.04, C -0.00, D +0.36, E +0.17, F +0.20, G -0.15, H -0.72, I +0.16 |
| 18 | `age * (size + 100) / (hits * min(1, 8 * gap / age) + 0.3)` | mean 39.50; better on E, G, D, I | mean 39.90 | A +0.01, B -0.38, C +0.01, D +0.94, E -0.23, F +0.23, G -0.06, H -0.06, I +0.00 |
| 19 | `age * (size + 200) / (hits + 0.3) * (1 + 2 * (age > 6 * gap))` | mean 39.60; better on E, G, D, B | mean 39.75 | A -0.01, B -0.27, C -0.00, D +0.65, E -0.52, F +0.09, G -0.26, H -0.28, I -0.22 |
| 20 | `age * (size + 200) / (hits * (1 - age / res) + 0.3)` | mean 39.60; better on D, H, E | mean 39.81 | A -0.13, B +0.22, C +0.01, D -0.88, E -0.19, F +0.07, G +0.69, H -0.37, I +0.25 |
| 21 | `age * (size + 200) / (min(hits, 4) + 0.3)` | mean 39.80; better on D, H | mean 39.84 | A -0.09, B +0.11, C +0.01, D -1.23, E +0.78, F +0.64, G +0.24, H -1.69, I +1.17 |
| 22 | `age * (size + 50) / (hits + 0.05)` | mean 39.90; better on B, G, H | mean 39.96 | A +0.04, B +0.06, C -0.01, D +1.40, E +0.04, F +0.27, G -0.66, H -0.18, I +0.06 |
| 23 | `(age + 1000) * (size + 200) / (hits + 0.3)` | mean 39.80; better on G, B, E | mean 40.00 | A +0.14, B -0.35, C -0.01, D +2.70, E -0.67, F -0.04, G -0.72, H +0.90, I -0.53 |
| 24 | `age * (size + 500) / (hits + 0.5)` | mean 39.75; better on H, B, G, I | mean 39.89 | A -0.02, B -0.21, C -0.01, D +1.26, E -0.05, F +0.14, G -0.34, H -0.26, I -0.14 |

## Where rule 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 113,066, res 113,155, hits 0, size 50, gap 83,320 | age 46,510, res 46,822, hits 0, size 50, gap 12,790 |
| B | 86.54% | 36% | 25% | age 14,479, res 14,480, hits 0, size 140, gap 13,684 | age 6,580, res 6,668, hits 0, size 160, gap 5,462 |
| C | 2.32% | 10% | 9% | age 14,818, res 14,818, hits 0, size 94, gap 13,862 | age 6,403, res 6,459, hits 0, size 94, gap 5,906 |
| D | 11.25% | 3% | 1% | age 6,990, res 7,078, hits 0, size 700, gap 4,220 | age 8,529, res 15,236, hits 6, size 1,027, gap 994 |
| E | 29.34% | 58% | 22% | age 10,753, res 10,790, hits 0, size 184, gap 8,472 | age 5,586, res 6,031, hits 1, size 312, gap 174 |
| F | 12.27% | 62% | 14% | age 12,463, res 13,158, hits 0, size 598, gap 4,916 | age 2,562, res 2,929, hits 0, size 926, gap 1,240 |
| G | 51.05% | 52% | 26% | age 52,947, res 52,947, hits 0, size 43, gap 52,026 | age 21,056, res 21,542, hits 0, size 111, gap 18,620 |
| H | 49.04% | 87% | 16% | age 10,257, res 10,271, hits 0, size 44, gap 10,007 | age 6,608, res 9,980, hits 2, size 110, gap 2,762 |
| I | 22.33% | 90% | 7% | age 1,717, res 1,738, hits 0, size 136, gap 1,378 | age 604, res 684, hits 0, size 275, gap 295 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,397, res 13,397, hits 0, size 171, gap 13,397; it was requested again 55,285 requests later. Also in the sample, never requested again: age 7,252, res 7,252, hits 0, size 171, gap 7,252.
* evicted: age 15,137, res 15,137, hits 0, size 91, gap 15,137; it was requested again 152,460 requests later. Also in the sample, never requested again: age 68,750, res 85,746, hits 8, size 148, gap 144.
* evicted: age 16,908, res 16,908, hits 0, size 171, gap 16,908; it was requested again 662,979 requests later. Also in the sample, never requested again: age 113,302, res 113,533, hits 15, size 173, gap 76.
* evicted: age 17,683, res 17,683, hits 0, size 103, gap 17,683; it was requested again 357,358 requests later. Also in the sample, never requested again: age 4,695, res 4,695, hits 0, size 140, gap 4,695.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
