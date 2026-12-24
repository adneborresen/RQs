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
| 30 | 39.84 | 70.47 | 87.20 | 2.35 | 19.28 | 30.78 | 15.40 | 51.70 | 54.85 | 26.52 | `age * size * age / (res * (hits + 1))` |
| 20 | 39.84 | 70.42 | 87.37 | 2.35 | 18.39 | 31.72 | 15.56 | 51.72 | 54.04 | 27.01 | `age * (size + 100) / (hits + 1)` |
| 17 | 39.90 | 70.49 | 87.20 | 2.34 | 19.15 | 31.40 | 15.50 | 51.57 | 54.76 | 26.71 | `age * size / (2 * hits + 1)` |
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.40 | 31.68 | 15.63 | 51.97 | 54.98 | 27.05 | `age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 31 | 40.08 | 70.59 | 87.52 | 2.34 | 20.48 | 32.73 | 15.38 | 49.44 | 55.22 | 26.99 | `min(age, 8000) * (size + 100) / (hits + 1)` |
| 21 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.02 | 15.65 | 51.83 | 55.29 | 27.26 | `(age + gap) * size / (hits + 1)` |
| 24 | 40.33 | 70.64 | 87.91 | 2.35 | 20.45 | 32.82 | 15.99 | 49.94 | 55.74 | 27.11 | `min(age, 8000) * size / (hits + 1)` |
| 23 | 40.54 | 70.63 | 87.36 | 2.35 | 22.11 | 31.76 | 15.68 | 51.85 | 56.53 | 26.59 | `age * size * size / (1 + hits * hits)` |
| 29 | 40.62 | 70.46 | 87.56 | 2.38 | 18.55 | 33.39 | 16.68 | 52.95 | 55.26 | 28.37 | `age * size * (1 + age / gap) / (2 * hits + 1)` |
| 19 | 40.66 | 70.63 | 87.63 | 2.37 | 18.80 | 32.47 | 16.99 | 52.59 | 56.54 | 27.88 | `age * size * size / (hits + 1)` |
| 26 | 40.74 | 70.84 | 87.03 | 2.34 | 24.73 | 31.45 | 16.36 | 50.50 | 56.23 | 27.15 | `age * size / (1 + hits * gap)` |
| 28 | 40.74 | 70.83 | 87.02 | 2.34 | 24.74 | 31.46 | 16.39 | 50.51 | 56.25 | 27.14 | `if(hits, age * size / (gap * hits), age * size)` |
| 15 | 40.79 | 70.50 | 87.17 | 2.33 | 23.30 | 31.62 | 15.23 | 51.47 | 59.04 | 26.45 | `age * size / (1 + hits * hits)` |
| 32 | 40.86 | 70.90 | 87.04 | 2.34 | 25.27 | 31.62 | 16.43 | 50.47 | 56.46 | 27.20 | `if(hits, age * (size + 100) / (gap * hits), age * (size + 100))` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.39 | 53.23 | 56.28 | 31.04 | `age * size` |
| 27 | 41.05 | 70.42 | 87.90 | 2.38 | 18.31 | 34.83 | 17.31 | 53.17 | 55.11 | 30.02 | `age * (size + 100) * age / (gap * (hits + 1))` |
| 25 | 41.15 | 70.47 | 87.90 | 2.38 | 18.18 | 34.59 | 17.40 | 53.44 | 55.87 | 30.08 | `size * age * age / (gap * (hits + 1))` |
| 18 | 41.21 | 70.51 | 87.95 | 2.37 | 18.84 | 34.34 | 17.05 | 52.94 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 14 | 42.36 | 72.07 | 87.72 | 2.33 | 27.17 | 33.87 | 17.62 | 50.46 | 61.63 | 28.33 | `if(hits, age - gap, age * size)` |
| 12 | 42.55 | 70.51 | 87.35 | 2.33 | 28.93 | 33.65 | 16.80 | 53.48 | 62.42 | 27.48 | `age / (hits + 1)` |
| 10 | 43.28 | 70.46 | 87.74 | 2.35 | 28.86 | 36.11 | 18.75 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
| 22 | 43.48 | 70.81 | 89.35 | 2.38 | 27.60 | 39.04 | 18.23 | 52.39 | 57.38 | 34.10 | `min(age, gap * 4) * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.87 | `age` |
| 13 | 44.14 | 70.97 | 89.59 | 2.84 | 20.28 | 38.39 | 21.21 | 54.67 | 59.10 | 40.18 | `age * size / (gap + 1)` |
| 16 | 44.22 | 70.78 | 89.42 | 2.50 | 26.22 | 39.51 | 21.30 | 53.54 | 57.42 | 37.34 | `min(age, gap * 4) * size` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.63 | 37.69 | 20.87 | 53.95 | 58.65 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.77 | 38.86 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.24 | 39.19 | 22.75 | 56.61 | 63.06 | 35.37 | `0` |
| 3 | 45.38 | 73.42 | 87.63 | 2.34 | 40.07 | 34.67 | 17.06 | 51.27 | 74.28 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.37 | 89.48 | 2.45 | 37.97 | 43.13 | 24.77 | 54.97 | 68.29 | 40.60 | `gap` |
| 7 | 48.74 | 75.70 | 89.40 | 2.40 | 42.21 | 39.23 | 22.66 | 54.59 | 76.77 | 35.67 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.35 | 42.98 | 47.84 | 39.01 | 61.32 | 73.83 | 51.57 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `size * age * age / (gap * (hits + 1))` | mean 39.60; better on B, E, I | mean 41.15 | A -0.01, B +0.50, C +0.03, D -0.22, E +2.91, F +1.77, G +1.47, H +0.88, I +3.03 |
| 26 | `age * size / (1 + hits * gap)` | mean 40.00; better on D, H | mean 40.74 | A +0.35, B -0.36, C -0.01, D +6.33, E -0.23, F +0.73, G -1.47, H +1.24, I +0.10 |
| 27 | `age * (size + 100) * age / (gap * (hits + 1))` | mean 39.50; better on B, E, F | mean 41.05 | A +0.00, B +0.53, C +0.03, D -0.09, E +3.11, F +1.75, G +1.44, H +1.07, I +3.01 |
| 28 | `if(hits, age * size / (gap * hits), age * size)` | mean 39.90; better on A, G, E | mean 40.74 | A -1.24, B -0.71, C +0.01, D -2.43, E -2.41, F -1.23, G +0.05, H -5.39, I -1.19 |
| 29 | `age * size * (1 + age / gap) / (2 * hits + 1)` | mean 39.70; better on B, E, F | mean 40.62 | A -0.03, B +0.36, C +0.03, D -0.60, E +1.99, F +1.17, G +1.38, H +0.49, I +1.66 |
| 30 | `age * size * age / (res * (hits + 1))` | mean 40.00; better on E, F, H | mean 39.84 | A -0.01, B -0.20, C -0.01, D +0.89, E -0.90, F -0.23, G -0.27, H -0.13, I -0.53 |
| 31 | `min(age, 8000) * (size + 100) / (hits + 1)` | mean 39.60; better on G, B | mean 40.08 | A -0.05, B -0.39, C -0.01, D +0.03, E -0.09, F -0.61, G -0.50, H -0.53, I -0.12 |
| 32 | `if(hits, age * (size + 100) / (gap * hits), age * (size + 100))` | mean 40.20; better on A, G, D | mean 40.86 | A -1.17, B -0.69, C +0.01, D -1.89, E -2.24, F -1.19, G +0.01, H -5.17, I -1.13 |

## Where rule 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 122,153, res 122,153, hits 0, size 50, gap 87,567 | age 62,494, res 62,494, hits 1, size 50, gap 2,549 |
| B | 86.75% | 36% | 24% | age 14,478, res 14,480, hits 0, size 139, gap 13,528 | age 6,046, res 6,147, hits 0, size 159, gap 4,812 |
| C | 2.32% | 10% | 9% | age 14,697, res 14,697, hits 0, size 94, gap 13,604 | age 5,882, res 5,942, hits 0, size 94, gap 5,160 |
| D | 11.32% | 4% | 1% | age 5,452, res 5,747, hits 0, size 700, gap 3,376 | age 7,650, res 14,568, hits 7, size 1,006, gap 1,002 |
| E | 28.79% | 57% | 18% | age 12,143, res 12,269, hits 0, size 190, gap 9,054 | age 5,571, res 6,250, hits 1, size 290, gap 135 |
| F | 11.97% | 62% | 9% | age 13,033, res 13,767, hits 0, size 588, gap 5,842 | age 2,766, res 3,334, hits 0, size 825, gap 1,242 |
| G | 51.41% | 53% | 23% | age 71,582, res 71,648, hits 0, size 43, gap 70,031 | age 19,764, res 20,247, hits 0, size 51, gap 17,216 |
| H | 50.73% | 88% | 15% | age 15,792, res 15,808, hits 0, size 44, gap 15,504 | age 8,862, res 11,504, hits 0, size 68, gap 3,738 |
| I | 21.93% | 90% | 6% | age 2,070, res 2,092, hits 0, size 102, gap 1,630 | age 632, res 730, hits 0, size 206, gap 241 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,747, res 14,747, hits 0, size 176, gap 14,747; it was requested again 57,126 requests later. Also in the sample, never requested again: age 6,884, res 6,884, hits 0, size 182, gap 6,884.
* evicted: age 8,709, res 8,709, hits 0, size 180, gap 8,709; it was requested again 264,159 requests later. Also in the sample, never requested again: age 7,203, res 7,203, hits 0, size 188, gap 7,203.
* evicted: age 18,066, res 18,066, hits 0, size 105, gap 18,066; it was requested again 369,140 requests later. Also in the sample, never requested again: age 2,799, res 2,799, hits 0, size 177, gap 2,799.
* evicted: age 7,025, res 7,025, hits 0, size 159, gap 7,025; it was requested again 284,631 requests later. Also in the sample, never requested again: age 2,045, res 2,045, hits 0, size 160, gap 2,045.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
