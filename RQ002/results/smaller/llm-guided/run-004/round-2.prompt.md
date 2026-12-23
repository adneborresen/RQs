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
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.39 | 31.65 | 15.64 | 51.97 | 55.02 | 27.01 | `age * size / (hits + 1)` |
| 14 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.07 | 17.38 | 53.19 | 56.29 | 31.03 | `age * size` |
| 15 | 41.20 | 70.51 | 87.95 | 2.37 | 18.81 | 34.33 | 17.03 | 52.96 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 16 | 42.32 | 72.07 | 87.71 | 2.33 | 26.81 | 33.85 | 17.60 | 50.50 | 61.68 | 28.34 | `if(hits, age - gap, age * size)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.63 | 16.78 | 53.47 | 62.43 | 27.48 | `age / (hits + 1)` |
| 13 | 43.29 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.76 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 12 | 43.88 | 70.51 | 88.08 | 2.36 | 29.51 | 37.32 | 19.64 | 55.54 | 60.01 | 31.96 | `2 * age - gap` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 11 | 45.13 | 72.56 | 87.55 | 2.33 | 39.71 | 34.52 | 16.88 | 51.20 | 73.84 | 27.55 | `age - 10000000 * hits` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 42.90; better on D, F, I | mean 39.99 | A -0.01, B -0.52, C -0.00, D -11.56, E -4.94, F -3.25, G -3.12, H -5.35, I -3.87 |
| 10 | `age / (hits + 1)` | mean 43.30; better on E, F, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.08, E -2.96, F -2.11, G -1.62, H +2.07, I -3.40 |
| 11 | `age - 10000000 * hits` | mean 43.40; better on F, I, E | mean 45.13 | A +2.07, B -0.36, C -0.02, D +9.76, E -2.06, F -2.01, G -3.89, H +13.47, I -3.33 |
| 12 | `2 * age - gap` | mean 43.60; better on E, F | mean 43.88 | A +0.02, B +0.17, C +0.01, D -0.44, E +0.73, F +0.76, G +0.44, H -0.35, I +1.08 |
| 13 | `if(hits, age - gap, age)` | mean 43.20; better on H, I | mean 43.29 | A -0.03, B -0.17, C -0.00, D -1.04, E -0.48, F -0.13, G -0.32, H -0.38, I -0.40 |
| 14 | `age * size` | mean 43.70; better on D, H | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.45, E -2.51, F -1.51, G -1.90, H -4.08, I +0.15 |
| 15 | `res * size / (hits + 1)` | mean 44.60; better on D | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.93, E -4.54, F -4.72, G -3.65, H -4.37, I -4.66 |
| 16 | `if(hits, age - gap, age * size)` | mean 43.00; better on A, B | mean 42.32 | A +1.58, B -0.20, C -0.02, D -3.13, E -2.74, F -1.28, G -4.60, H +1.31, I -2.54 |

## Where rule 9 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 126,039, res 126,039, hits 0, size 50, gap 91,605 | age 46,231, res 47,410, hits 0, size 50, gap 6,178 |
| B | 87.03% | 36% | 24% | age 15,381, res 15,386, hits 0, size 138, gap 14,314 | age 6,234, res 6,297, hits 0, size 158, gap 4,822 |
| C | 2.32% | 10% | 9% | age 15,448, res 15,461, hits 0, size 94, gap 14,311 | age 6,311, res 6,357, hits 0, size 94, gap 5,550 |
| D | 11.36% | 4% | 1% | age 7,992, res 8,320, hits 0, size 700, gap 4,262 | age 8,436, res 15,436, hits 7, size 936, gap 988 |
| E | 29.74% | 59% | 19% | age 14,512, res 14,686, hits 0, size 188, gap 10,801 | age 7,664, res 8,279, hits 2, size 279, gap 103 |
| F | 12.33% | 63% | 10% | age 14,409, res 15,932, hits 0, size 580, gap 6,624 | age 3,107, res 3,675, hits 0, size 825, gap 1,333 |
| G | 51.60% | 53% | 23% | age 74,287, res 74,488, hits 0, size 43, gap 73,072 | age 20,962, res 21,522, hits 0, size 52, gap 18,708 |
| H | 51.17% | 88% | 14% | age 21,736, res 21,748, hits 0, size 44, gap 21,334 | age 10,944, res 12,798, hits 0, size 44, gap 4,573 |
| I | 22.36% | 90% | 7% | age 2,576, res 2,643, hits 0, size 102, gap 1,985 | age 749, res 846, hits 0, size 205, gap 248 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,870, res 9,870, hits 0, size 172, gap 9,870; it was requested again 116,604 requests later. Also in the sample, never requested again: age 3,139, res 3,139, hits 0, size 177, gap 3,139.
* evicted: age 10,892, res 10,892, hits 0, size 163, gap 10,892; it was requested again 342,841 requests later. Also in the sample, never requested again: age 23,367, res 23,391, hits 2, size 183, gap 8.
* evicted: age 30,879, res 30,879, hits 0, size 52, gap 30,879; it was requested again 78,852 requests later. Also in the sample, never requested again: age 10,624, res 10,624, hits 0, size 52, gap 10,624.
* evicted: age 18,574, res 18,574, hits 0, size 89, gap 18,574; it was requested again 357,835 requests later. Also in the sample, never requested again: age 19,472, res 19,499, hits 1, size 155, gap 27.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
