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
| 13 | 39.98 | 70.49 | 87.40 | 2.35 | 18.37 | 31.64 | 15.62 | 51.99 | 54.98 | 27.01 | `age * size / (hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.37 | 53.21 | 56.28 | 31.03 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.05 | 52.92 | 56.52 | 30.33 | `res * size / (hits + 1)` |
| 14 | 41.44 | 70.60 | 88.91 | 2.40 | 16.79 | 35.40 | 18.08 | 52.54 | 56.87 | 31.34 | `min(age, 10000) * size` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.43 | 27.47 | `age / (hits + 1)` |
| 12 | 43.28 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 16 | 43.42 | 70.54 | 87.97 | 2.35 | 28.74 | 36.43 | 18.62 | 54.89 | 60.43 | 30.84 | `age + gap` |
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
| 9 | `age * size` | mean 43.00; better on D, A | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.45, E -2.53, F -1.50, G -1.90, H -4.10, I +0.14 |
| 10 | `age / (hits + 1)` | mean 43.40; better on E, F, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.07, E -2.99, F -2.10, G -1.62, H +2.05, I -3.43 |
| 11 | `res * size / (hits + 1)` | mean 44.00; better on D, C | mean 41.20 | A -0.12, B -0.45, C -0.12, D -9.84, E -4.53, F -4.70, G -3.70, H -4.37, I -4.66 |
| 12 | `if(hits, age - gap, age)` | mean 43.20; better on I, F, E | mean 43.28 | A -0.03, B -0.17, C -0.00, D -1.06, E -0.49, F -0.11, G -0.33, H -0.39, I -0.42 |
| 13 | `age * size / (hits + 1)` | mean 42.90; better on D, A, E | mean 39.98 | A -0.00, B -0.51, C +0.00, D -11.59, E -4.96, F -3.25, G -3.12, H -5.39, I -3.89 |
| 14 | `min(age, 10000) * size` | mean 43.70; better on B, E | mean 41.44 | A +0.11, B +1.00, C +0.05, D -13.17, E -1.20, F -0.79, G -2.56, H -3.50, I +0.44 |
| 15 | `age - 2000 * hits` | mean 43.60; better on E, H, I | mean 44.10 | A +0.01, B -0.09, C -0.01, D +1.25, E -2.45, F -1.77, G -1.00, H +12.05, I -3.64 |
| 16 | `age + gap` | mean 43.80; better on E, I | mean 43.42 | A +0.05, B +0.06, C -0.00, D -1.22, E -0.17, F -0.25, G -0.22, H +0.06, I -0.06 |

## Where rule 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 123,854, res 124,545, hits 0, size 50, gap 91,067 | age 44,840, res 45,051, hits 0, size 50, gap 9,703 |
| B | 87.02% | 36% | 24% | age 15,216, res 15,220, hits 0, size 139, gap 14,232 | age 6,283, res 6,384, hits 0, size 159, gap 4,888 |
| C | 2.32% | 10% | 9% | age 15,485, res 15,492, hits 0, size 94, gap 14,271 | age 6,429, res 6,457, hits 0, size 94, gap 5,701 |
| D | 11.36% | 4% | 1% | age 7,620, res 8,276, hits 0, size 700, gap 4,422 | age 7,974, res 15,169, hits 7, size 965, gap 973 |
| E | 29.73% | 59% | 19% | age 14,437, res 14,642, hits 0, size 186, gap 10,911 | age 7,828, res 8,656, hits 2, size 280, gap 110 |
| F | 12.32% | 63% | 10% | age 15,180, res 16,527, hits 0, size 580, gap 6,558 | age 3,250, res 3,827, hits 0, size 818, gap 1,364 |
| G | 51.62% | 53% | 23% | age 75,090, res 75,133, hits 0, size 43, gap 73,418 | age 21,028, res 21,598, hits 0, size 45, gap 18,768 |
| H | 51.19% | 88% | 14% | age 21,792, res 21,828, hits 0, size 44, gap 21,480 | age 11,028, res 12,965, hits 0, size 44, gap 4,446 |
| I | 22.34% | 90% | 7% | age 2,538, res 2,613, hits 0, size 102, gap 2,006 | age 745, res 844, hits 0, size 205, gap 264 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,930, res 14,930, hits 0, size 161, gap 14,930; it was requested again 108,473 requests later. Also in the sample, never requested again: age 288, res 288, hits 0, size 168, gap 288.
* evicted: age 11,087, res 11,087, hits 0, size 101, gap 11,087; it was requested again 314,038 requests later. Also in the sample, never requested again: age 1,472, res 1,472, hits 0, size 177, gap 1,472.
* evicted: age 20,276, res 20,276, hits 0, size 120, gap 20,276; it was requested again 348,406 requests later. Also in the sample, never requested again: age 7,117, res 7,117, hits 0, size 141, gap 7,117.
* evicted: age 10,044, res 10,044, hits 0, size 139, gap 10,044; it was requested again 291,312 requests later. Also in the sample, never requested again: age 4,582, res 4,582, hits 0, size 176, gap 4,582.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
