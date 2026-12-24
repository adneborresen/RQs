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
| 12 | 39.84 | 70.40 | 87.36 | 2.34 | 18.52 | 31.84 | 15.65 | 51.69 | 53.71 | 27.09 | `age * (size + 200) / (hits + 1)` |
| 14 | 39.85 | 70.51 | 87.03 | 2.33 | 20.11 | 31.21 | 15.48 | 50.99 | 54.48 | 26.52 | `age * size / (hits + 0.2)` |
| 11 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (hits + 1)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.64 | 51.82 | 55.29 | 27.27 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `age * size` | mean 41.30; better on H, D, G, E | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.46, E -2.52, F -1.51, G -1.89, H -4.06, I +0.16 |
| 10 | `age / (hits + 1)` | mean 42.00; better on I, F, E, G | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.10, E -2.95, F -2.09, G -1.62, H +2.07, I -3.39 |
| 11 | `age * size / (hits + 1)` | mean 39.80; better on H, G, E, F | mean 39.98 | A -0.01, B -0.52, C -0.00, D -11.59, E -4.95, F -3.25, G -3.13, H -5.34, I -3.88 |
| 12 | `age * (size + 200) / (hits + 1)` | mean 39.80; better on H, E, F, I | mean 39.84 | A -0.09, B -0.56, C -0.01, D -11.44, E -4.76, F -3.23, G -3.41, H -6.65, I -3.79 |
| 13 | `age * age * size / (hits + 1) / (hits + 1)` | mean 39.70; better on H, E, F, G | mean 40.26 | A -0.13, B -0.56, C -0.01, D -9.94, E -4.48, F -3.08, G -3.16, H -5.03, I -3.76 |
| 14 | `age * size / (hits + 0.2)` | mean 39.90; better on E, G, F, H | mean 39.85 | A +0.02, B -0.88, C -0.02, D -9.86, E -5.39, F -3.40, G -4.11, H -5.88, I -4.36 |
| 15 | `res * size / (hits + 1)` | mean 40.60; better on H, I, F, E | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.84, E -4.55, F -4.70, G -3.69, H -4.38, I -4.66 |
| 16 | `(age + gap) * size / (hits + 1)` | mean 39.90; better on H, G, E, F | mean 40.26 | A +0.03, B -0.46, C -0.00, D -10.00, E -4.56, F -3.24, G -3.28, H -5.07, I -3.61 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 105,544, res 106,938, hits 0, size 50, gap 81,844 | age 46,311, res 47,350, hits 0, size 86, gap 13,080 |
| B | 86.91% | 36% | 25% | age 15,266, res 15,270, hits 0, size 140, gap 14,456 | age 6,716, res 6,810, hits 0, size 160, gap 5,212 |
| C | 2.32% | 10% | 9% | age 15,170, res 15,180, hits 0, size 94, gap 14,171 | age 6,587, res 6,686, hits 0, size 94, gap 5,928 |
| D | 11.28% | 3% | 1% | age 7,936, res 8,288, hits 0, size 700, gap 4,926 | age 9,304, res 16,280, hits 7, size 1,021, gap 986 |
| E | 29.90% | 59% | 23% | age 11,836, res 12,010, hits 0, size 189, gap 9,132 | age 6,635, res 7,196, hits 1, size 303, gap 132 |
| F | 12.34% | 63% | 14% | age 13,534, res 14,308, hits 0, size 593, gap 6,073 | age 2,802, res 3,168, hits 0, size 880, gap 1,183 |
| G | 51.22% | 52% | 27% | age 56,102, res 56,108, hits 0, size 43, gap 55,080 | age 21,167, res 21,644, hits 0, size 115, gap 17,994 |
| H | 49.23% | 87% | 16% | age 12,622, res 12,638, hits 0, size 44, gap 12,327 | age 7,976, res 10,867, hits 2, size 95, gap 2,798 |
| I | 22.48% | 90% | 8% | age 1,930, res 1,963, hits 0, size 102, gap 1,561 | age 664, res 746, hits 0, size 241, gap 268 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,432, res 12,432, hits 0, size 104, gap 12,432; it was requested again 284,123 requests later. Also in the sample, never requested again: age 5,356, res 5,356, hits 0, size 126, gap 5,356.
* evicted: age 21,704, res 21,704, hits 0, size 162, gap 21,704; it was requested again 6,339 requests later. Also in the sample, never requested again: age 11,064, res 11,064, hits 0, size 164, gap 11,064.
* evicted: age 13,727, res 13,727, hits 0, size 95, gap 13,727; it was requested again 381,599 requests later. Also in the sample, never requested again: age 11,487, res 11,487, hits 0, size 151, gap 11,487.
* evicted: age 13,903, res 13,903, hits 0, size 144, gap 13,903; it was requested again 44,169 requests later. Also in the sample, never requested again: age 4,991, res 4,991, hits 0, size 166, gap 4,991.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
