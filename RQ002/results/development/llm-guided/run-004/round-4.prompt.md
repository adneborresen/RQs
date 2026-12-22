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
| 29 | 39.75 | 70.48 | 87.18 | 2.34 | 19.15 | 31.23 | 15.67 | 51.15 | 53.72 | 26.86 | `age * (size + 30) / if(hits, hits + 2 * min(hits, 2 * res / age) + 3, 1)` |
| 28 | 39.76 | 70.48 | 87.21 | 2.34 | 19.08 | 31.17 | 15.64 | 51.18 | 53.92 | 26.81 | `age * (size + 30) / if(hits, (hits + 6) * (min(hits, 2 * res / age) + 6), 8)` |
| 31 | 39.77 | 70.48 | 87.12 | 2.34 | 19.14 | 31.40 | 15.71 | 51.08 | 53.75 | 26.90 | `age * (size + 30) / if(hits, min(hits, 5) * 2 + hits + 3, 1)` |
| 26 | 39.77 | 70.45 | 87.02 | 2.35 | 18.79 | 31.23 | 15.80 | 51.36 | 54.03 | 26.95 | `age * (size + 30) / (hits + if(res > age * 1.1, 6, 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 39.80 | 70.47 | 87.22 | 2.35 | 18.77 | 31.69 | 15.89 | 51.15 | 53.55 | 27.08 | `age * (size + 60) / if(hits, hits + 6, 1)` |
| 25 | 39.82 | 70.45 | 87.23 | 2.35 | 18.49 | 31.40 | 15.63 | 51.67 | 54.18 | 26.98 | `age * (size + 30) / (hits + 6 - 5 * age / res)` |
| 27 | 39.82 | 70.48 | 87.29 | 2.35 | 18.61 | 31.44 | 15.90 | 51.31 | 53.76 | 27.24 | `age * (size + 30) / if(hits, min(hits, 6 * res / age) + 6, 1)` |
| 21 | 39.83 | 70.48 | 87.23 | 2.35 | 18.70 | 31.67 | 15.88 | 51.20 | 53.82 | 27.14 | `age * (size + 30) / if(hits, hits + 6, 1)` |
| 30 | 39.83 | 70.44 | 87.32 | 2.36 | 18.39 | 31.23 | 15.53 | 51.86 | 54.44 | 26.91 | `age * (size + 30) / ((hits + 2) * (3 - 2 * age / res))` |
| 14 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `age * (size + 30) / if(hits, hits + 3, 1)` |
| 18 | 39.86 | 70.46 | 87.37 | 2.35 | 17.91 | 31.67 | 15.92 | 51.68 | 53.97 | 27.36 | `age * (size + 30) / if(hits, min(hits, 2 * res / age) + 3, 1)` |
| 20 | 39.90 | 70.48 | 87.14 | 2.35 | 18.79 | 31.74 | 16.00 | 51.25 | 53.77 | 27.63 | `age * (size + 30) / if(hits, min(hits, 5) * 3 + 2, 1)` |
| 23 | 39.90 | 70.45 | 87.45 | 2.36 | 17.62 | 31.80 | 15.80 | 51.99 | 54.34 | 27.34 | `(age + max(age - gap, 0)) * (size + 30) / if(hits, hits + 3, 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 17 | 40.00 | 70.47 | 87.29 | 2.35 | 18.09 | 32.04 | 16.13 | 51.62 | 54.04 | 27.94 | `age * (size + 30) / if(hits, min(hits, 8) + 3, 1)` |
| 15 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(age + gap) * (size + 30) / (hits + 1)` |
| 19 | 40.19 | 70.44 | 87.48 | 2.37 | 17.78 | 32.48 | 16.18 | 52.35 | 54.66 | 27.98 | `age * (size + 30) / (hits * min(1, 4 * gap / age) + 1)` |
| 13 | 40.28 | 70.35 | 87.35 | 2.34 | 20.09 | 32.15 | 15.88 | 51.90 | 55.29 | 27.14 | `age / (hits + 1) * (age / (hits + 1)) * (size + 30)` |
| 22 | 40.29 | 70.62 | 87.37 | 2.36 | 18.53 | 32.11 | 16.41 | 51.88 | 55.83 | 27.52 | `age * (size + 30) * (size + 30) / if(hits, hits + 3, 1)` |
| 24 | 40.31 | 70.45 | 87.47 | 2.37 | 17.35 | 32.74 | 16.71 | 52.26 | 54.42 | 29.08 | `age * (size + 30) / if(hits, min(hits, 8 * gap / age) + 2, 1)` |
| 16 | 40.63 | 70.48 | 87.02 | 2.33 | 23.05 | 31.58 | 15.34 | 50.99 | 58.39 | 26.45 | `age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 12 | 40.93 | 70.47 | 88.03 | 2.38 | 16.72 | 33.96 | 17.07 | 53.06 | 55.91 | 30.78 | `(size + 30) * (age + res / (hits + 1))` |
| 11 | 40.93 | 70.45 | 87.94 | 2.39 | 16.54 | 34.11 | 17.21 | 53.03 | 55.82 | 30.91 | `age * (size + 30)` |
| 10 | 41.04 | 70.48 | 87.94 | 2.36 | 18.68 | 34.30 | 16.74 | 52.69 | 56.08 | 30.13 | `(size + 30) * res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 30) / (hits + 6 - 5 * age / res)` | mean 39.75; better on D, E, H | mean 39.82 | A -0.03, B +0.00, C +0.01, D -0.21, E -0.27, F -0.25, G +0.47, H +0.36, I -0.16 |
| 26 | `age * (size + 30) / (hits + if(res > age * 1.1, 6, 1))` | mean 39.78; better on E, A, D | mean 39.77 | A -0.03, B -0.21, C +0.00, D +0.09, E -0.44, F -0.08, G +0.16, H +0.20, I -0.19 |
| 27 | `age * (size + 30) / if(hits, min(hits, 6 * res / age) + 6, 1)` | mean 39.78; better on D, H | mean 39.82 | A +0.01, B +0.06, C +0.00, D -0.09, E -0.23, F +0.03, G +0.11, H -0.06, I +0.10 |
| 28 | `age * (size + 30) / if(hits, (hits + 6) * (min(hits, 2 * res / age) + 6), 8)` | mean 39.78; better on I, F, G | mean 39.76 | A +0.00, B -0.02, C -0.01, D +0.38, E -0.50, F -0.24, G -0.02, H +0.09, I -0.33 |
| 29 | `age * (size + 30) / if(hits, hits + 2 * min(hits, 2 * res / age) + 3, 1)` | mean 39.77; better on G, H, B | mean 39.75 | A +0.01, B -0.09, C -0.01, D +0.72, E -0.42, F -0.03, G -0.36, H -0.42, I -0.17 |
| 30 | `age * (size + 30) / ((hits + 2) * (3 - 2 * age / res))` | mean 39.85; better on D, H, G | mean 39.83 | A -0.03, B +0.06, C +0.01, D -0.03, E -0.42, F -0.17, G +0.34, H +0.31, I -0.11 |
| 31 | `age * (size + 30) / if(hits, min(hits, 5) * 2 + hits + 3, 1)` | mean 39.82; better on G, H, B | mean 39.77 | A +0.00, B -0.02, C -0.01, D +0.34, E -0.34, F -0.29, G -0.17, H -0.01, I -0.73 |
| 32 | `age * (size + 60) / if(hits, hits + 6, 1)` | mean 39.86; better on A, B, G | mean 39.80 | A -0.01, B -0.01, C -0.00, D +0.07, E +0.02, F +0.01, G -0.06, H -0.28, I -0.06 |

## Where rule 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 70,964, res 70,964, hits 0, size 50, gap 57,727 | age 42,527, res 42,564, hits 1, size 50, gap 426 |
| B | 86.78% | 36% | 24% | age 11,888, res 11,888, hits 0, size 140, gap 11,278 | age 6,272, res 6,352, hits 0, size 159, gap 2,892 |
| C | 2.31% | 10% | 9% | age 12,685, res 12,685, hits 0, size 94, gap 11,692 | age 5,669, res 5,720, hits 0, size 94, gap 3,882 |
| D | 11.38% | 4% | 1% | age 4,812, res 4,832, hits 0, size 696, gap 3,292 | age 7,698, res 14,182, hits 5, size 912, gap 1,000 |
| E | 29.26% | 58% | 19% | age 10,554, res 10,579, hits 0, size 188, gap 7,716 | age 8,452, res 9,384, hits 2, size 285, gap 55 |
| F | 12.26% | 62% | 10% | age 14,712, res 15,617, hits 0, size 580, gap 4,513 | age 4,056, res 4,727, hits 1, size 816, gap 893 |
| G | 50.85% | 52% | 25% | age 56,986, res 56,986, hits 0, size 43, gap 55,632 | age 21,868, res 22,495, hits 0, size 94, gap 13,152 |
| H | 49.58% | 87% | 15% | age 13,610, res 13,632, hits 0, size 44, gap 13,383 | age 9,584, res 13,102, hits 2, size 89, gap 3,021 |
| I | 22.26% | 90% | 7% | age 1,728, res 1,733, hits 0, size 102, gap 1,360 | age 902, res 1,097, hits 1, size 206, gap 175 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,127, res 12,127, hits 0, size 149, gap 12,127; it was requested again 8,365 requests later. Also in the sample, never requested again: age 9,997, res 9,997, hits 0, size 161, gap 9,997.
* evicted: age 14,079, res 14,079, hits 0, size 91, gap 14,079; it was requested again 322,630 requests later. Also in the sample, never requested again: age 12,087, res 12,087, hits 0, size 103, gap 12,087.
* evicted: age 14,386, res 14,386, hits 0, size 170, gap 14,386; it was requested again 1,343,124 requests later. Also in the sample, never requested again: age 4,208, res 4,208, hits 0, size 178, gap 4,208.
* evicted: age 11,465, res 11,465, hits 0, size 157, gap 11,465; it was requested again 332,260 requests later. Also in the sample, never requested again: age 601, res 601, hits 0, size 162, gap 601.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
