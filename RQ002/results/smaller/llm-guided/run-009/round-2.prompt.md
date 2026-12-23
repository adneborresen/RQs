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
| 11 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.68 | 15.63 | 51.95 | 55.01 | 27.04 | `age * size / (1 + hits)` |
| 13 | 41.39 | 71.12 | 88.21 | 2.36 | 25.71 | 33.28 | 16.91 | 49.93 | 57.14 | 27.82 | `size / (1 + hits)` |
| 16 | 42.44 | 70.70 | 87.00 | 2.33 | 28.55 | 33.05 | 16.56 | 52.70 | 63.93 | 27.11 | `age / (1 + 4 * hits)` |
| 9 | 42.54 | 70.51 | 87.34 | 2.33 | 28.89 | 33.63 | 16.77 | 53.48 | 62.44 | 27.50 | `age / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 43.29 | 70.46 | 87.74 | 2.35 | 28.90 | 36.13 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 12 | 43.29 | 70.48 | 87.95 | 2.35 | 29.47 | 35.20 | 17.68 | 54.73 | 64.12 | 27.67 | `age - 300 * hits` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - hits` |
| 14 | 45.96 | 71.72 | 90.08 | 3.10 | 28.12 | 40.35 | 22.94 | 55.24 | 59.03 | 43.08 | `100 * size - age` |
| 15 | 47.57 | 72.58 | 89.39 | 2.37 | 39.99 | 41.20 | 21.34 | 53.81 | 70.44 | 37.05 | `gap / (1 + hits)` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `gap` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - res` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (1 + hits)` | mean 42.60; better on E, F, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.05, E -2.96, F -2.11, G -1.62, H +2.10, I -3.38 |
| 10 | `if(hits, age - gap, age)` | mean 43.20; better on E, F, I | mean 43.29 | A -0.03, B -0.17, C -0.00, D -1.04, E -0.46, F -0.12, G -0.32, H -0.36, I -0.41 |
| 11 | `age * size / (1 + hits)` | mean 43.30; better on D, H, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.91, F -3.25, G -3.15, H -5.33, I -3.84 |
| 12 | `age - 300 * hits` | mean 43.50; better on E, I, B | mean 43.29 | A -0.01, B +0.04, C -0.01, D -0.48, E -1.39, F -1.20, G -0.37, H +3.78, I -3.21 |
| 13 | `size / (1 + hits)` | mean 43.90; better on D, H, E | mean 41.39 | A +0.12, B -1.31, C -0.50, D +1.08, E -4.41, F -3.98, G -3.97, H -1.56, I -12.64 |
| 14 | `100 * size - age` | mean 44.40; better on B, D, H | mean 45.96 | A +0.72, B +0.56, C +0.24, D +3.49, E +2.67, F +2.05, G +1.34, H +0.34, I +2.62 |
| 15 | `gap / (1 + hits)` | mean 43.40; better on E, F, I | mean 47.57 | A +0.21, B -0.10, C -0.09, D +1.81, E -1.88, F -3.42, G -1.16, H +2.19, I -3.61 |
| 16 | `age / (1 + 4 * hits)` | mean 43.00; better on E, I, F | mean 42.44 | A +0.21, B -0.91, C -0.03, D -1.39, E -3.54, F -2.32, G -2.40, H +3.59, I -3.76 |

## Where rule 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 122,846, res 123,070, hits 0, size 50, gap 75,884 | age 52,258, res 52,334, hits 0, size 50, gap 5,378 |
| B | 87.02% | 36% | 24% | age 15,317, res 15,323, hits 0, size 139, gap 14,166 | age 6,130, res 6,198, hits 0, size 159, gap 4,543 |
| C | 2.32% | 10% | 9% | age 15,448, res 15,448, hits 0, size 94, gap 14,248 | age 6,452, res 6,492, hits 0, size 94, gap 5,858 |
| D | 11.37% | 4% | 1% | age 7,815, res 8,076, hits 0, size 700, gap 4,757 | age 7,523, res 13,910, hits 6, size 931, gap 995 |
| E | 29.75% | 59% | 19% | age 14,387, res 14,634, hits 0, size 187, gap 10,589 | age 7,354, res 8,018, hits 2, size 282, gap 110 |
| F | 12.30% | 63% | 10% | age 14,662, res 16,050, hits 0, size 591, gap 6,506 | age 3,163, res 3,683, hits 0, size 830, gap 1,368 |
| G | 51.62% | 53% | 23% | age 75,456, res 75,538, hits 0, size 43, gap 73,979 | age 20,672, res 21,184, hits 0, size 45, gap 18,372 |
| H | 51.22% | 88% | 14% | age 21,612, res 21,646, hits 0, size 44, gap 21,137 | age 10,752, res 12,483, hits 0, size 44, gap 4,546 |
| I | 22.36% | 90% | 7% | age 2,624, res 2,690, hits 0, size 102, gap 1,950 | age 724, res 844, hits 0, size 205, gap 271 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,392, res 14,392, hits 0, size 155, gap 14,392; it was requested again 145,544 requests later. Also in the sample, never requested again: age 11,402, res 11,402, hits 0, size 171, gap 11,402.
* evicted: age 18,213, res 18,213, hits 0, size 140, gap 18,213; it was requested again 303,998 requests later. Also in the sample, never requested again: age 5,631, res 5,631, hits 0, size 142, gap 5,631.
* evicted: age 13,663, res 13,663, hits 0, size 167, gap 13,663; it was requested again 838,178 requests later. Also in the sample, never requested again: age 8,319, res 8,319, hits 0, size 173, gap 8,319.
* evicted: age 113,520, res 236,497, hits 9, size 121, gap 4,514; it was requested again 410,063 requests later. Also in the sample, never requested again: age 9,847, res 9,847, hits 0, size 134, gap 9,847.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
