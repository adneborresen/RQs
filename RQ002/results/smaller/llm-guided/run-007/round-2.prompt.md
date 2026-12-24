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
| 12 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (1 + hits)` |
| 10 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.38 | 53.20 | 56.28 | 31.02 | `age * size` |
| 16 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.07 | 53.61 | 58.68 | 31.02 | `age * min(size, 1000)` |
| 11 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.62 | 16.79 | 53.48 | 62.46 | 27.48 | `age / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 43.47 | 70.45 | 87.38 | 2.35 | 30.58 | 34.90 | 17.36 | 53.96 | 65.79 | 28.47 | `age - hits * gap` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 13 | 43.62 | 70.61 | 87.13 | 2.33 | 33.20 | 33.36 | 16.45 | 52.88 | 69.53 | 27.08 | `age / (1 + hits * hits)` |
| 14 | 43.76 | 70.47 | 87.89 | 2.34 | 29.67 | 34.44 | 17.29 | 54.39 | 70.06 | 27.30 | `age - 1000 * hits` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `size` |
| 9 | 44.65 | 70.62 | 88.17 | 2.40 | 29.17 | 39.36 | 21.53 | 56.41 | 60.12 | 34.06 | `age * age / gap` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `gap` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - res` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * age / gap` | mean 43.00; better on E, F, H, I | mean 44.65 | A +0.12, B +0.26, C +0.05, D -0.78, E +2.77, F +2.65, G +1.31, H -0.24, I +3.18 |
| 10 | `age * size` | mean 43.20; better on A, D | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.45, E -2.52, F -1.50, G -1.89, H -4.08, I +0.15 |
| 11 | `age / (1 + hits)` | mean 42.60; better on E, F, G, I | mean 42.55 | A +0.02, B -0.57, C -0.02, D -1.01, E -2.97, F -2.09, G -1.62, H +2.10, I -3.39 |
| 12 | `age * size / (1 + hits)` | mean 42.80; better on A, D, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.94, F -3.26, G -3.13, H -5.36, I -3.85 |
| 13 | `age / (1 + hits * hits)` | mean 42.80; better on F, G, I | mean 43.62 | A +0.11, B -0.78, C -0.03, D +3.25, E -3.24, F -2.43, G -2.22, H +9.17, I -3.80 |
| 14 | `age - 1000 * hits` | mean 43.50; better on I, F, G | mean 43.76 | A -0.02, B -0.02, C -0.01, D -0.27, E -2.15, F -1.60, G -0.71, H +9.70, I -3.57 |
| 15 | `age - hits * gap` | mean 43.40; better on E, G, I | mean 43.47 | A -3.00, B -0.26, C +0.01, D -9.34, E +0.26, F +0.28, G +2.74, H -8.40, I +0.73 |
| 16 | `age * min(size, 1000)` | mean 43.40; better on A, D, H | mean 42.01 | A -0.13, B +0.03, C +0.04, D -8.48, E -2.05, F -0.82, G -1.49, H -1.68, I +0.15 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 118,850, res 118,850, hits 0, size 50, gap 91,012 | age 55,136, res 55,326, hits 0, size 86, gap 1,292 |
| B | 87.02% | 36% | 24% | age 15,384, res 15,388, hits 0, size 139, gap 14,273 | age 6,290, res 6,377, hits 0, size 159, gap 4,830 |
| C | 2.32% | 10% | 9% | age 15,146, res 15,150, hits 0, size 94, gap 14,156 | age 6,230, res 6,335, hits 0, size 94, gap 5,589 |
| D | 11.36% | 4% | 1% | age 7,813, res 8,299, hits 0, size 700, gap 4,542 | age 8,022, res 14,882, hits 7, size 995, gap 993 |
| E | 29.73% | 59% | 19% | age 14,266, res 14,535, hits 0, size 190, gap 10,684 | age 7,378, res 8,148, hits 2, size 285, gap 97 |
| F | 12.31% | 63% | 10% | age 14,448, res 15,607, hits 0, size 591, gap 6,503 | age 3,215, res 3,762, hits 0, size 843, gap 1,300 |
| G | 51.61% | 53% | 23% | age 75,788, res 75,940, hits 0, size 43, gap 74,055 | age 21,282, res 21,912, hits 0, size 45, gap 18,634 |
| H | 51.22% | 88% | 14% | age 21,837, res 21,838, hits 0, size 44, gap 21,452 | age 10,717, res 12,634, hits 0, size 44, gap 4,652 |
| I | 22.31% | 90% | 7% | age 2,588, res 2,656, hits 0, size 102, gap 1,998 | age 754, res 864, hits 0, size 204, gap 268 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,325, res 12,325, hits 0, size 167, gap 12,325; it was requested again 180,937 requests later. Also in the sample, never requested again: age 2,182, res 2,182, hits 0, size 175, gap 2,182.
* evicted: age 41,473, res 41,473, hits 0, size 44, gap 41,473; it was requested again 60,476 requests later. Also in the sample, never requested again: age 10,824, res 10,824, hits 0, size 167, gap 10,824.
* evicted: age 19,463, res 19,463, hits 0, size 123, gap 19,463; it was requested again 415,617 requests later. Also in the sample, never requested again: age 19,202, res 19,321, hits 1, size 146, gap 119.
* evicted: age 10,838, res 10,838, hits 0, size 140, gap 10,838; it was requested again 265,787 requests later. Also in the sample, never requested again: age 3,206, res 3,206, hits 0, size 149, gap 3,206.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
