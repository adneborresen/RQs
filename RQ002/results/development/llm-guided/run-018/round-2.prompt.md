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
| 10 | 39.84 | 70.39 | 87.37 | 2.34 | 18.50 | 31.81 | 15.65 | 51.69 | 53.67 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 12 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.21 | 15.47 | 50.99 | 54.48 | 26.55 | `age * size / (hits + 0.2)` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.37 | 31.67 | 15.63 | 51.98 | 55.05 | 27.02 | `age * size / (hits + 1)` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.62 | 51.84 | 55.27 | 27.29 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 11 | 40.27 | 70.36 | 87.36 | 2.34 | 20.08 | 32.13 | 15.81 | 51.92 | 55.33 | 27.09 | `age * age * size / ((hits + 1) * (hits + 1))` |
| 16 | 40.31 | 70.61 | 87.32 | 2.36 | 20.76 | 31.34 | 15.63 | 51.94 | 56.02 | 26.77 | `(age + 2000) * size / (hits + 1)` |
| 14 | 40.53 | 70.36 | 87.64 | 2.35 | 19.76 | 33.10 | 16.13 | 52.29 | 55.11 | 27.98 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.61 | 70.51 | 87.03 | 2.33 | 22.88 | 31.55 | 15.31 | 51.10 | 58.32 | 26.41 | `age * size / ((hits + 1) * (hits + 1))` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.09 | 60.35 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.67 | 20.88 | 53.87 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.66 | 38.87 | 21.74 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.29 | 39.22 | 22.74 | 56.57 | 63.03 | 35.39 | `0` |
| 3 | 45.32 | 73.44 | 87.60 | 2.34 | 39.51 | 34.68 | 17.06 | 51.27 | 74.26 | 27.70 | `0 - hits` |
| 5 | 48.24 | 72.38 | 89.49 | 2.46 | 38.08 | 43.13 | 24.70 | 54.96 | 68.29 | 40.63 | `gap` |
| 7 | 48.80 | 75.69 | 89.38 | 2.40 | 42.71 | 39.37 | 22.50 | 54.66 | 76.65 | 35.88 | `0 - res` |
| 6 | 54.02 | 75.82 | 90.24 | 3.36 | 43.09 | 47.71 | 39.24 | 61.14 | 73.76 | 51.81 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 40.30; better on D, E, G, H | mean 40.00 | A -0.01, B -0.51, C -0.00, D -11.58, E -4.92, F -3.25, G -3.11, H -5.31, I -3.86 |
| 10 | `age * (size + 200) / (hits + 1)` | mean 40.20; better on D, E, F, H | mean 39.84 | A -0.10, B -0.55, C -0.01, D -11.45, E -4.79, F -3.23, G -3.39, H -6.69, I -3.78 |
| 11 | `age * age * size / ((hits + 1) * (hits + 1))` | mean 40.20; better on E, F, I, D | mean 40.27 | A -0.13, B -0.56, C -0.01, D -9.87, E -4.46, F -3.08, G -3.17, H -5.02, I -3.80 |
| 12 | `age * size / (hits + 0.2)` | mean 40.30; better on B, E, G, F | mean 39.85 | A +0.02, B -0.89, C -0.03, D -9.83, E -5.38, F -3.41, G -4.10, H -5.88, I -4.33 |
| 13 | `age * size / ((hits + 1) * (hits + 1))` | mean 40.40; better on E, F, G, I | mean 40.61 | A +0.02, B -0.88, C -0.03, D -7.07, E -5.04, F -3.57, G -3.99, H -2.03, I -4.47 |
| 14 | `age * res * size / ((hits + 1) * (hits + 1))` | mean 40.40; better on E, F, I, G | mean 40.53 | A -0.13, B -0.28, C -0.00, D -10.19, E -3.49, F -2.75, G -2.80, H -5.24, I -2.90 |
| 15 | `(age + gap) * size / (hits + 1)` | mean 40.60; better on D, E, F, H | mean 40.26 | A +0.03, B -0.46, C -0.00, D -9.99, E -4.57, F -3.26, G -3.25, H -5.08, I -3.59 |
| 16 | `(age + 2000) * size / (hits + 1)` | mean 40.50; better on B, G, E, H | mean 40.31 | A +0.12, B -0.59, C +0.00, D -9.20, E -5.25, F -3.25, G -3.15, H -4.34, I -4.11 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 107,209, res 107,209, hits 0, size 50, gap 76,121 | age 45,621, res 45,621, hits 0, size 86, gap 4,429 |
| B | 86.92% | 36% | 25% | age 15,237, res 15,237, hits 0, size 140, gap 14,442 | age 6,692, res 6,819, hits 0, size 160, gap 5,226 |
| C | 2.32% | 10% | 9% | age 15,202, res 15,206, hits 0, size 94, gap 14,208 | age 6,608, res 6,638, hits 0, size 94, gap 5,879 |
| D | 11.29% | 4% | 1% | age 7,844, res 8,226, hits 0, size 700, gap 4,744 | age 8,869, res 15,285, hits 7, size 1,012, gap 984 |
| E | 29.86% | 59% | 23% | age 11,652, res 11,771, hits 0, size 190, gap 9,098 | age 6,579, res 7,061, hits 1, size 303, gap 109 |
| F | 12.35% | 63% | 14% | age 13,514, res 14,388, hits 0, size 588, gap 6,297 | age 2,764, res 3,187, hits 0, size 872, gap 1,180 |
| G | 51.21% | 52% | 27% | age 55,839, res 55,882, hits 0, size 43, gap 54,704 | age 21,212, res 21,620, hits 0, size 114, gap 18,012 |
| H | 49.18% | 87% | 16% | age 12,474, res 12,500, hits 0, size 44, gap 12,168 | age 8,051, res 10,998, hits 2, size 95, gap 2,954 |
| I | 22.48% | 90% | 8% | age 1,940, res 1,969, hits 0, size 127, gap 1,579 | age 678, res 761, hits 0, size 242, gap 276 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 27,809, res 27,809, hits 0, size 90, gap 27,809; it was requested again 297,070 requests later. Also in the sample, never requested again: age 4,018, res 4,018, hits 0, size 131, gap 4,018.
* evicted: age 14,678, res 14,678, hits 0, size 139, gap 14,678; it was requested again 50,902 requests later. Also in the sample, never requested again: age 8,385, res 8,385, hits 0, size 154, gap 8,385.
* evicted: age 8,882, res 8,882, hits 0, size 149, gap 8,882; it was requested again 1,178,434 requests later. Also in the sample, never requested again: age 41,677, res 208,321, hits 14, size 163, gap 26,829.
* evicted: age 12,533, res 12,533, hits 0, size 150, gap 12,533; it was requested again 242,349 requests later. Also in the sample, never requested again: age 6,067, res 6,067, hits 0, size 156, gap 6,067.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
