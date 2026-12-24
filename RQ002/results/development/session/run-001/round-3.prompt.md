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
| 19 | 39.76 | 70.48 | 87.00 | 2.33 | 19.80 | 31.14 | 15.61 | 50.90 | 53.76 | 26.80 | `age * (size + 32) / (min(hits, 15) + 0.2)` |
| 22 | 39.76 | 70.45 | 87.00 | 2.34 | 19.47 | 31.00 | 15.55 | 51.29 | 54.08 | 26.67 | `age * (size + 32) * if(age > 50 * gap, 2, 1) / (hits + 0.3)` |
| 12 | 39.79 | 70.48 | 87.08 | 2.33 | 19.59 | 31.33 | 15.57 | 51.03 | 54.01 | 26.66 | `age * (size + 32) * if(hits, 1, 3) / (hits + 1)` |
| 20 | 39.81 | 70.49 | 87.00 | 2.33 | 20.15 | 31.23 | 15.50 | 50.89 | 54.17 | 26.55 | `age * (size + 32) / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.82 | 70.43 | 87.30 | 2.35 | 18.86 | 30.83 | 15.42 | 51.84 | 54.63 | 26.75 | `age * (size + 32) / (hits * (res - age) / res + 0.33)` |
| 23 | 39.83 | 70.46 | 87.16 | 2.34 | 19.49 | 31.13 | 15.44 | 51.42 | 54.35 | 26.68 | `age * (size + 32) / (hits * res / (res + age) + 0.25)` |
| 24 | 39.85 | 70.47 | 86.98 | 2.33 | 20.47 | 30.64 | 15.43 | 51.00 | 54.83 | 26.46 | `age * age * (size + 32) / (res * (hits + 0.3))` |
| 9 | 39.91 | 70.45 | 87.38 | 2.35 | 18.38 | 31.65 | 15.54 | 51.83 | 54.56 | 27.00 | `age * (size + 32) / (hits + 1)` |
| 18 | 39.94 | 70.43 | 87.02 | 2.36 | 19.20 | 31.58 | 15.84 | 51.76 | 54.14 | 27.09 | `age * (size + 32) / (hits * min(1, 8 * gap / age) + 0.33)` |
| 15 | 39.97 | 70.46 | 87.39 | 2.35 | 18.07 | 31.83 | 15.78 | 51.87 | 54.41 | 27.58 | `age * (size + 32) / (min(hits, 15) + 1)` |
| 13 | 40.12 | 70.47 | 87.50 | 2.36 | 18.89 | 31.95 | 15.63 | 51.99 | 55.00 | 27.34 | `max(age, gap) * (size + 32) / (hits + 1)` |
| 16 | 40.14 | 70.45 | 87.52 | 2.37 | 17.49 | 32.39 | 16.29 | 52.09 | 54.30 | 28.39 | `age * (size + 32) / if(age * (hits + 1) > 4 * res, 1, hits + 1)` |
| 11 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 21 | 40.49 | 70.43 | 87.14 | 2.37 | 19.22 | 32.53 | 17.05 | 52.09 | 54.42 | 29.13 | `age * (size + 32) * if(hits * (8 * gap > age), 1 / (hits + 1), 3)` |
| 10 | 40.54 | 70.36 | 87.64 | 2.35 | 19.88 | 33.17 | 16.20 | 52.24 | 55.04 | 28.03 | `age * res * (size + 32) / ((hits + 1) * (hits + 1))` |
| 14 | 40.81 | 70.47 | 87.16 | 2.33 | 23.40 | 31.68 | 15.28 | 51.38 | 59.06 | 26.51 | `age * (size + 32) / (hits * hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `age` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - hits` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `gap` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - res` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 32) / (hits * (res - age) / res + 0.33)` | mean 39.60; better on B, E, G | mean 39.82 | A -0.05, B +0.22, C +0.02, D -0.73, E -0.49, F -0.15, G +0.82, H +0.63, I +0.09 |
| 18 | `age * (size + 32) / (hits * min(1, 8 * gap / age) + 0.33)` | mean 39.60; better on B, E, D | mean 39.94 | A -0.05, B -0.06, C +0.03, D -0.39, E +0.25, F +0.27, G +0.73, H +0.13, I +0.43 |
| 19 | `age * (size + 32) / (min(hits, 15) + 0.2)` | mean 39.80; better on D, B, G | mean 39.76 | A +0.00, B -0.08, C +0.00, D +0.21, E -0.18, F +0.04, G -0.13, H -0.25, I +0.14 |
| 20 | `age * (size + 32) / (hits + 0.2)` | mean 39.70; better on B, G, E | mean 39.81 | A +0.03, B -0.38, C -0.02, D +1.77, E -0.43, F -0.04, G -0.94, H -0.39, I -0.45 |
| 21 | `age * (size + 32) * if(hits * (8 * gap > age), 1 / (hits + 1), 3)` | mean 39.80; better on D, H, E | mean 40.49 | A -0.05, B +0.06, C +0.04, D -0.37, E +1.21, F +1.48, G +1.07, H +0.42, I +2.47 |
| 22 | `age * (size + 32) * if(age > 50 * gap, 2, 1) / (hits + 0.3)` | mean 39.70; better on E, B, I | mean 39.76 | A -0.03, B -0.08, C +0.01, D -0.12, E -0.33, F -0.02, G +0.26, H +0.07, I +0.01 |
| 23 | `age * (size + 32) / (hits * res / (res + age) + 0.25)` | mean 39.70; better on B, E, G | mean 39.83 | A -0.02, B +0.08, C +0.01, D -0.10, E -0.20, F -0.13, G +0.39, H +0.34, I +0.02 |
| 24 | `age * age * (size + 32) / (res * (hits + 0.3))` | mean 39.80; better on D, H, E | mean 39.85 | A +0.02, B -0.40, C -0.02, D +2.09, E -1.01, F -0.10, G -0.83, H +0.26, I -0.54 |

## Where rule 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 65,073, res 65,073, hits 0, size 50, gap 57,130 | age 60,833, res 61,128, hits 1, size 50, gap 666 |
| B | 86.57% | 36% | 24% | age 11,685, res 11,685, hits 0, size 139, gap 11,008 | age 6,366, res 6,482, hits 0, size 159, gap 2,805 |
| C | 2.31% | 10% | 9% | age 12,629, res 12,629, hits 0, size 94, gap 11,639 | age 5,858, res 5,883, hits 0, size 94, gap 3,901 |
| D | 11.64% | 6% | 1% | age 2,595, res 2,617, hits 0, size 669, gap 1,697 | age 8,632, res 15,382, hits 6, size 866, gap 984 |
| E | 29.11% | 58% | 19% | age 9,733, res 9,754, hits 0, size 188, gap 7,214 | age 8,976, res 10,272, hits 2, size 289, gap 51 |
| F | 12.18% | 62% | 10% | age 14,029, res 14,630, hits 0, size 578, gap 4,828 | age 3,445, res 4,247, hits 1, size 818, gap 892 |
| G | 50.64% | 52% | 25% | age 57,486, res 57,486, hits 0, size 43, gap 56,024 | age 22,549, res 23,112, hits 0, size 94, gap 14,182 |
| H | 49.61% | 87% | 16% | age 11,578, res 11,588, hits 0, size 44, gap 11,356 | age 12,820, res 26,902, hits 4, size 95, gap 2,472 |
| I | 22.20% | 90% | 7% | age 1,663, res 1,668, hits 0, size 102, gap 1,322 | age 994, res 1,194, hits 1, size 239, gap 171 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,542, res 12,542, hits 0, size 116, gap 12,542; it was requested again 143,884 requests later. Also in the sample, never requested again: age 7,178, res 7,178, hits 0, size 143, gap 7,178.
* evicted: age 12,124, res 12,124, hits 0, size 159, gap 12,124; it was requested again 444,849 requests later. Also in the sample, never requested again: age 71,342, res 100,024, hits 2, size 181, gap 26,596.
* evicted: age 64,325, res 64,327, hits 2, size 135, gap 1; it was requested again 296,347 requests later. Also in the sample, never requested again: age 305, res 305, hits 0, size 158, gap 305.
* evicted: age 9,344, res 9,344, hits 0, size 138, gap 9,344; it was requested again 247,773 requests later. Also in the sample, never requested again: age 114,049, res 114,121, hits 11, size 159, gap 52.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
