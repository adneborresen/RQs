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
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.40 | 31.68 | 15.63 | 51.97 | 54.98 | 27.05 | `age * size / (hits + 1)` |
| 15 | 40.79 | 70.50 | 87.17 | 2.33 | 23.30 | 31.62 | 15.23 | 51.47 | 59.04 | 26.45 | `age * size / (1 + hits * hits)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.39 | 53.23 | 56.28 | 31.04 | `age * size` |
| 14 | 42.36 | 72.07 | 87.72 | 2.33 | 27.17 | 33.87 | 17.62 | 50.46 | 61.63 | 28.33 | `if(hits, age - gap, age * size)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 42.55 | 70.51 | 87.35 | 2.33 | 28.93 | 33.65 | 16.80 | 53.48 | 62.42 | 27.48 | `age / (hits + 1)` |
| 10 | 43.28 | 70.46 | 87.74 | 2.35 | 28.86 | 36.11 | 18.75 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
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
| 9 | `age * size` | mean 43.00; better on B, E, F, G | mean 41.04 | A -0.01, B +0.02, C +0.04, D -13.45, E -2.51, F -1.50, G -1.87, H -4.09, I +0.18 |
| 10 | `if(hits, age - gap, age)` | mean 43.20; better on E, F, I, B | mean 43.28 | A -0.03, B -0.17, C -0.00, D -1.09, E -0.48, F -0.13, G -0.33, H -0.39, I -0.38 |
| 11 | `age * size / (hits + 1)` | mean 42.90; better on D, I, B | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.91, F -3.25, G -3.12, H -5.39, I -3.82 |
| 12 | `age / (hits + 1)` | mean 43.30; better on F, I, E | mean 42.55 | A +0.02, B -0.56, C -0.02, D -1.02, E -2.94, F -2.08, G -1.61, H +2.04, I -3.39 |
| 13 | `age * size / (gap + 1)` | mean 43.00; better on E, H, I | mean 44.14 | A +0.48, B +1.68, C +0.49, D -9.67, E +1.80, F +2.33, G -0.42, H -1.28, I +9.31 |
| 14 | `if(hits, age - gap, age * size)` | mean 42.60; better on D, E, F, I | mean 42.36 | A +1.58, B -0.19, C -0.02, D -2.78, E -2.72, F -1.27, G -4.63, H +1.26, I -2.54 |
| 15 | `age * size / (1 + hits * hits)` | mean 42.80; better on F, I, E | mean 40.79 | A +0.01, B -0.75, C -0.02, D -6.65, E -4.97, F -3.65, G -3.63, H -1.34, I -4.42 |
| 16 | `min(age, gap * 4) * size` | mean 43.10; better on H, I, E | mean 44.22 | A +0.29, B +1.50, C +0.15, D -3.73, E +2.92, F +2.42, G -1.56, H -2.96, I +6.47 |

## Where rule 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 123,869, res 123,869, hits 0, size 50, gap 85,523 | age 67,630, res 67,630, hits 1, size 50, gap 1,444 |
| B | 87.03% | 36% | 24% | age 15,360, res 15,370, hits 0, size 139, gap 14,288 | age 6,220, res 6,332, hits 0, size 159, gap 4,858 |
| C | 2.32% | 10% | 9% | age 15,393, res 15,394, hits 0, size 94, gap 14,266 | age 6,443, res 6,496, hits 0, size 94, gap 5,625 |
| D | 11.37% | 4% | 1% | age 7,485, res 8,020, hits 0, size 700, gap 4,681 | age 7,942, res 14,712, hits 7, size 931, gap 983 |
| E | 29.74% | 59% | 19% | age 14,472, res 14,680, hits 0, size 191, gap 10,517 | age 7,227, res 7,956, hits 2, size 281, gap 115 |
| F | 12.32% | 63% | 10% | age 14,397, res 15,825, hits 0, size 592, gap 6,185 | age 3,211, res 3,730, hits 0, size 827, gap 1,290 |
| G | 51.61% | 53% | 23% | age 75,128, res 75,200, hits 0, size 43, gap 73,702 | age 20,654, res 21,257, hits 0, size 52, gap 18,499 |
| H | 51.19% | 88% | 14% | age 21,569, res 21,571, hits 0, size 44, gap 21,136 | age 10,732, res 12,582, hits 0, size 44, gap 4,706 |
| I | 22.36% | 90% | 7% | age 2,502, res 2,572, hits 0, size 102, gap 1,948 | age 754, res 872, hits 0, size 205, gap 247 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,674, res 15,674, hits 0, size 155, gap 15,674; it was requested again 72,048 requests later. Also in the sample, never requested again: age 23,910, res 23,931, hits 1, size 160, gap 21.
* evicted: age 16,331, res 16,331, hits 0, size 175, gap 16,331; it was requested again 3,261 requests later. Also in the sample, never requested again: age 3,610, res 3,610, hits 0, size 176, gap 3,610.
* evicted: age 16,300, res 16,300, hits 0, size 102, gap 16,300; it was requested again 1,403,528 requests later. Also in the sample, never requested again: age 605, res 605, hits 0, size 150, gap 605.
* evicted: age 64,540, res 64,618, hits 3, size 87, gap 1; it was requested again 324,325 requests later. Also in the sample, never requested again: age 616, res 616, hits 0, size 120, gap 616.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
