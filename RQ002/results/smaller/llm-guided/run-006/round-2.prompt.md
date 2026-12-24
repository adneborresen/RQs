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
| 10 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.48 | 34.08 | 17.38 | 53.18 | 56.30 | 31.03 | `age * size` |
| 15 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.08 | 53.60 | 58.65 | 31.03 | `min(size, 1000) * age` |
| 13 | 42.43 | 70.80 | 87.36 | 2.33 | 26.46 | 34.77 | 17.80 | 53.15 | 60.45 | 28.78 | `age * (1 + 9 * (hits < 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 11 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.62 | 16.78 | 53.48 | 62.45 | 27.48 | `age / (hits + 1)` |
| 16 | 43.28 | 70.46 | 87.74 | 2.35 | 28.88 | 36.12 | 18.76 | 54.78 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.92 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 14 | 44.14 | 70.97 | 89.59 | 2.84 | 20.28 | 38.37 | 21.19 | 54.68 | 59.14 | 40.15 | `age * size / (gap + 1)` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.68 | 20.87 | 53.86 | 58.70 | 40.48 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.78 | 38.86 | 21.74 | 56.62 | 60.90 | 34.98 | `res` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.31 | 39.20 | 22.75 | 56.65 | 63.04 | 35.35 | `0` |
| 3 | 45.33 | 73.42 | 87.64 | 2.34 | 39.59 | 34.69 | 17.08 | 51.25 | 74.25 | 27.67 | `0 - hits` |
| 12 | 46.52 | 71.77 | 88.67 | 2.77 | 24.80 | 42.45 | 26.90 | 58.36 | 63.10 | 39.90 | `age - gap` |
| 5 | 48.30 | 72.39 | 89.48 | 2.45 | 38.60 | 43.15 | 24.75 | 54.97 | 68.29 | 40.61 | `gap` |
| 7 | 48.67 | 75.65 | 89.38 | 2.40 | 42.20 | 39.20 | 22.55 | 54.58 | 76.72 | 35.36 | `0 - res` |
| 6 | 54.06 | 75.77 | 90.25 | 3.36 | 43.03 | 47.82 | 39.12 | 61.37 | 73.80 | 52.05 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size` | mean 42.60; better on D, H, F, I | mean 41.03 | A -0.01, B +0.02, C +0.04, D -13.47, E -2.52, F -1.49, G -1.92, H -4.06, I +0.15 |
| 10 | `age * size / (hits + 1)` | mean 42.00; better on D, E, F, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.95, F -3.24, G -3.12, H -5.35, I -3.87 |
| 11 | `age / (hits + 1)` | mean 43.00; better on E, F, I, G | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.09, E -2.98, F -2.10, G -1.62, H +2.08, I -3.41 |
| 12 | `age - gap` | mean 43.30; better on E, F, G, I | mean 46.52 | A +1.28, B +0.75, C +0.42, D -5.14, E +5.85, F +8.03, G +3.26, H +2.74, I +9.02 |
| 13 | `age * (1 + 9 * (hits < 1))` | mean 42.90; better on E, F, H, I | mean 42.43 | A +0.31, B -0.56, C -0.02, D -3.49, E -1.82, F -1.08, G -1.95, H +0.08, I -2.10 |
| 14 | `age * size / (gap + 1)` | mean 42.40; better on D, E, F, I | mean 44.14 | A +0.48, B +1.68, C +0.48, D -9.66, E +1.77, F +2.32, G -0.42, H -1.22, I +9.27 |
| 15 | `min(size, 1000) * age` | mean 42.90; better on H, D, A | mean 42.01 | A -0.64, B -1.59, C -0.47, D -3.16, E -3.13, F -2.79, G -0.27, H -0.05, I -9.46 |
| 16 | `if(hits, age - gap, age)` | mean 43.40; better on E, G, I, F | mean 43.28 | A -0.03, B -0.17, C -0.00, D -1.07, E -0.47, F -0.11, G -0.32, H -0.38, I -0.41 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 132,590, res 132,590, hits 0, size 50, gap 77,242 | age 54,508, res 54,558, hits 0, size 50, gap 4,323 |
| B | 87.04% | 36% | 24% | age 15,262, res 15,269, hits 0, size 138, gap 14,418 | age 6,111, res 6,230, hits 0, size 159, gap 4,796 |
| C | 2.32% | 10% | 9% | age 15,450, res 15,450, hits 0, size 94, gap 14,334 | age 6,274, res 6,348, hits 0, size 94, gap 5,648 |
| D | 11.37% | 4% | 1% | age 7,745, res 8,190, hits 0, size 699, gap 4,467 | age 8,170, res 15,378, hits 7, size 921, gap 981 |
| E | 29.73% | 59% | 19% | age 14,599, res 14,994, hits 0, size 188, gap 10,770 | age 7,157, res 7,869, hits 2, size 283, gap 108 |
| F | 12.33% | 63% | 10% | age 14,800, res 16,186, hits 0, size 586, gap 6,713 | age 3,249, res 3,814, hits 0, size 822, gap 1,396 |
| G | 51.63% | 53% | 23% | age 74,975, res 75,046, hits 0, size 43, gap 72,884 | age 20,726, res 21,369, hits 0, size 52, gap 18,500 |
| H | 51.21% | 88% | 14% | age 21,625, res 21,641, hits 0, size 44, gap 21,263 | age 10,370, res 12,327, hits 0, size 44, gap 4,552 |
| I | 22.37% | 90% | 7% | age 2,598, res 2,673, hits 0, size 102, gap 1,994 | age 728, res 844, hits 0, size 205, gap 274 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,665, res 15,665, hits 0, size 167, gap 15,665; it was requested again 6,382 requests later. Also in the sample, never requested again: age 23, res 23, hits 0, size 169, gap 23.
* evicted: age 19,155, res 19,155, hits 0, size 92, gap 19,155; it was requested again 306,847 requests later. Also in the sample, never requested again: age 2,910, res 2,910, hits 0, size 140, gap 2,910.
* evicted: age 11,990, res 11,990, hits 0, size 161, gap 11,990; it was requested again 187,190 requests later. Also in the sample, never requested again: age 7,201, res 7,201, hits 0, size 164, gap 7,201.
* evicted: age 18,615, res 18,615, hits 0, size 92, gap 18,615; it was requested again 368,837 requests later. Also in the sample, never requested again: age 513, res 513, hits 0, size 163, gap 513.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
