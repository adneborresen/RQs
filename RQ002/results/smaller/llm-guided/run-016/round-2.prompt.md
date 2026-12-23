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
| 10 | 39.98 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.63 | 51.97 | 54.99 | 26.97 | `age * size / (hits + 1)` |
| 12 | 41.39 | 71.13 | 88.22 | 2.36 | 25.72 | 33.27 | 16.94 | 49.97 | 57.10 | 27.77 | `size / (hits + 1)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.82 | 33.61 | 16.79 | 53.49 | 62.43 | 27.53 | `age / (hits + 1)` |
| 15 | 42.69 | 70.51 | 87.46 | 2.33 | 29.04 | 33.86 | 16.87 | 53.60 | 62.76 | 27.75 | `max(age, gap) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 43.09 | 70.64 | 88.39 | 2.90 | 18.07 | 36.46 | 20.72 | 53.97 | 57.32 | 39.36 | `res + 30 * size` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.87 | `age` |
| 13 | 43.67 | 70.47 | 87.89 | 2.34 | 28.77 | 34.45 | 17.29 | 54.40 | 70.18 | 27.30 | `age - 1000 * hits` |
| 11 | 43.95 | 73.17 | 87.41 | 2.35 | 32.32 | 34.74 | 18.70 | 51.58 | 65.64 | 29.68 | `if(hits, age / gap, 1e9 + age)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.70 | 20.88 | 53.89 | 58.70 | 40.48 | `size` |
| 14 | 44.53 | 73.27 | 88.51 | 2.37 | 30.30 | 37.03 | 20.22 | 51.23 | 65.57 | 32.30 | `if(hits, 0, age + size)` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.69 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.34 | 39.18 | 22.75 | 56.61 | 63.05 | 35.37 | `0` |
| 3 | 45.40 | 73.41 | 87.61 | 2.34 | 40.49 | 34.72 | 17.03 | 51.25 | 74.07 | 27.73 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.46 | 38.16 | 43.11 | 24.77 | 54.96 | 68.33 | 40.65 | `gap` |
| 7 | 48.76 | 75.70 | 89.39 | 2.39 | 42.30 | 39.31 | 22.53 | 54.70 | 76.78 | 35.70 | `0 - res` |
| 6 | 54.01 | 75.77 | 90.24 | 3.35 | 42.85 | 47.78 | 38.89 | 61.51 | 73.70 | 52.02 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (hits + 1)` | mean 43.40; better on C, F, I, B | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.14, E -2.99, F -2.10, G -1.61, H +2.07, I -3.35 |
| 10 | `age * size / (hits + 1)` | mean 43.00; better on A, G, H, D | mean 39.98 | A -0.01, B -0.51, C +0.00, D -11.57, E -4.94, F -3.25, G -3.13, H -5.37, I -3.90 |
| 11 | `if(hits, age / gap, 1e9 + age)` | mean 43.20; better on C, F, I, E | mean 43.95 | A +2.68, B -0.51, C -0.01, D +2.37, E -1.86, F -0.19, G -3.52, H +5.28, I -1.19 |
| 12 | `size / (hits + 1)` | mean 44.00; better on A, D, G | mean 41.39 | A +0.12, B -1.31, C -0.51, D +1.13, E -4.43, F -3.94, G -3.92, H -1.59, I -12.71 |
| 13 | `age - 1000 * hits` | mean 44.00; better on B, E, F | mean 43.67 | A -0.02, B -0.02, C -0.01, D -1.19, E -2.15, F -1.60, G -0.71, H +9.82, I -3.58 |
| 14 | `if(hits, 0, age + size)` | mean 44.10; better on A, G, H | mean 44.53 | A +2.78, B +0.60, C +0.01, D +0.34, E +0.44, F +1.34, G -3.87, H +5.21, I +1.43 |
| 15 | `max(age, gap) / (hits + 1)` | mean 43.50; better on E, C, I | mean 42.69 | A +0.02, B -0.45, C -0.02, D -0.92, E -2.74, F -2.02, G -1.50, H +2.40, I -3.12 |
| 16 | `res + 30 * size` | mean 44.30; better on A, G, D | mean 43.09 | A -0.37, B -1.13, C +0.04, D -6.52, E -1.25, F -0.16, G +0.08, H -1.37, I -1.12 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 119,650, res 119,650, hits 0, size 50, gap 88,592 | age 50,715, res 52,630, hits 0, size 50, gap 11,694 |
| B | 87.03% | 36% | 24% | age 15,366, res 15,376, hits 0, size 139, gap 14,266 | age 6,128, res 6,198, hits 0, size 159, gap 4,568 |
| C | 2.32% | 10% | 9% | age 15,407, res 15,409, hits 0, size 94, gap 14,292 | age 6,522, res 6,645, hits 0, size 94, gap 5,589 |
| D | 11.36% | 4% | 1% | age 7,478, res 7,888, hits 0, size 701, gap 4,400 | age 7,360, res 13,947, hits 6, size 968, gap 990 |
| E | 29.73% | 59% | 19% | age 14,460, res 14,676, hits 0, size 185, gap 10,592 | age 7,626, res 8,372, hits 2, size 281, gap 110 |
| F | 12.31% | 63% | 10% | age 14,748, res 16,022, hits 0, size 588, gap 6,461 | age 3,129, res 3,632, hits 0, size 832, gap 1,369 |
| G | 51.63% | 53% | 23% | age 74,401, res 74,555, hits 0, size 43, gap 72,343 | age 20,283, res 20,781, hits 0, size 51, gap 17,762 |
| H | 51.21% | 88% | 14% | age 21,512, res 21,526, hits 0, size 44, gap 21,148 | age 11,114, res 13,172, hits 0, size 44, gap 4,698 |
| I | 22.33% | 90% | 7% | age 2,574, res 2,648, hits 0, size 102, gap 2,010 | age 722, res 824, hits 0, size 205, gap 261 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 24,109, res 27,538, hits 1, size 170, gap 3,429; it was requested again 793 requests later. Also in the sample, never requested again: age 5,391, res 5,391, hits 0, size 174, gap 5,391.
* evicted: age 14,517, res 14,517, hits 0, size 141, gap 14,517; it was requested again 164,309 requests later. Also in the sample, never requested again: age 3,416, res 3,416, hits 0, size 172, gap 3,416.
* evicted: age 13,917, res 13,917, hits 0, size 131, gap 13,917; it was requested again 394,037 requests later. Also in the sample, never requested again: age 5,832, res 5,832, hits 0, size 152, gap 5,832.
* evicted: age 24,853, res 25,909, hits 1, size 147, gap 1,056; it was requested again 18,544 requests later. Also in the sample, never requested again: age 6,838, res 6,838, hits 0, size 156, gap 6,838.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
