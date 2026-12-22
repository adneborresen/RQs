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
| 29 | 39.65 | 70.37 | 87.12 | 2.34 | 18.00 | 31.56 | 15.78 | 51.06 | 53.25 | 27.36 | `age * (size + 300) / (min(hits, 3 * res / age) + if(age < 2000, 1, 0.2))` |
| 25 | 39.66 | 70.41 | 87.12 | 2.33 | 19.48 | 31.10 | 15.79 | 51.14 | 52.72 | 26.89 | `age * (size + 300) / (min(hits, 3 * res / age) + 0.3)` |
| 26 | 39.68 | 70.44 | 87.15 | 2.34 | 19.08 | 31.28 | 15.67 | 51.20 | 53.20 | 26.81 | `age * (size + 100) / (if(age * hits > 4 * res, hits * 0.3, hits) + 0.3)` |
| 20 | 39.71 | 70.41 | 87.14 | 2.33 | 19.36 | 31.46 | 15.82 | 51.16 | 52.72 | 26.95 | `age * (size + 300) / (if(age * hits > 4 * res, hits * 0.3, hits) + 0.3)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 39.74 | 70.43 | 87.03 | 2.33 | 20.19 | 31.17 | 15.78 | 51.00 | 52.89 | 26.82 | `age * (size + 300) / (if(age * hits > 4 * res, hits * 0.3, hits * (min(hits, 4) + 1) * 0.5) + 0.3)` |
| 27 | 39.74 | 70.42 | 87.09 | 2.33 | 19.66 | 31.35 | 15.90 | 51.09 | 52.65 | 27.17 | `age * (size + 300) / (min(min(hits, 12), 3 * res / age) + 0.25)` |
| 32 | 39.75 | 70.43 | 86.99 | 2.33 | 20.67 | 30.83 | 15.74 | 50.88 | 53.15 | 26.75 | `age * (size + 300) / (min(hits, 3 * res / age) * (min(hits, 3) + 1) + 0.5)` |
| 18 | 39.78 | 70.43 | 87.00 | 2.33 | 19.99 | 31.55 | 15.97 | 50.91 | 52.71 | 27.18 | `age * (size + 300) / (min(hits, 8) + 0.2)` |
| 31 | 39.79 | 70.40 | 87.27 | 2.34 | 18.73 | 32.02 | 16.12 | 51.38 | 52.45 | 27.37 | `age * (size + 300) / (if(age * hits > 2.5 * res, hits * 0.15, hits) + 0.3)` |
| 30 | 39.79 | 70.38 | 87.06 | 2.34 | 17.86 | 32.14 | 16.03 | 51.01 | 53.21 | 28.05 | `age * (size + 300) / (min(hits, 8) + if(age < 2000, 1, 0.2))` |
| 22 | 39.79 | 70.44 | 87.00 | 2.33 | 20.78 | 31.06 | 15.80 | 50.82 | 53.18 | 26.73 | `if(age * hits > 4 * res, hits + 1, 1) * age * (size + 300) / ((hits + 0.5) * (hits + 1))` |
| 10 | 39.84 | 70.38 | 87.35 | 2.34 | 18.61 | 31.91 | 15.72 | 51.68 | 53.46 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.19 | 15.47 | 50.99 | 54.51 | 26.55 | `age * size / (hits + 0.2)` |
| 17 | 39.88 | 70.43 | 87.00 | 2.33 | 20.66 | 31.49 | 15.76 | 50.85 | 53.72 | 26.74 | `age * (size + 300) / (hits + 0.2)` |
| 19 | 39.92 | 70.37 | 86.95 | 2.35 | 19.87 | 31.82 | 16.00 | 51.54 | 53.26 | 27.14 | `age * (size + 300) / (hits * min(1, 10 * gap / age) + 0.3)` |
| 23 | 39.97 | 70.51 | 86.97 | 2.33 | 21.27 | 31.29 | 15.73 | 50.80 | 54.26 | 26.60 | `(age + 500) * (size + 300) / (hits + 0.2)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.45 | 31.66 | 15.61 | 51.99 | 55.00 | 26.98 | `age * size / (hits + 1)` |
| 24 | 40.04 | 70.37 | 87.15 | 2.33 | 20.43 | 32.07 | 15.96 | 51.43 | 53.53 | 27.07 | `age * (size + 1000) / (hits + 0.5)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.63 | 51.82 | 55.31 | 27.27 | `(age + gap) * size / (hits + 1)` |
| 21 | 40.31 | 70.43 | 86.99 | 2.33 | 21.37 | 31.44 | 15.71 | 50.95 | 56.88 | 26.68 | `age * (size + 150) / ((hits + 0.2) * (size + 8000))` |
| 12 | 40.44 | 70.35 | 87.69 | 2.35 | 18.36 | 33.20 | 16.45 | 52.51 | 54.65 | 28.38 | `age * age * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.63 | 2.35 | 19.84 | 33.11 | 16.14 | 52.28 | 55.13 | 28.01 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.60 | 70.51 | 87.02 | 2.33 | 22.93 | 31.51 | 15.30 | 51.10 | 58.27 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.03 | 52.95 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.87 | 55.10 | 60.37 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.69 | 20.88 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.70 | 38.87 | 21.73 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.46 | 2.49 | 27.33 | 39.16 | 22.73 | 56.60 | 63.04 | 35.36 | `0` |
| 3 | 45.41 | 73.44 | 87.63 | 2.34 | 40.29 | 34.70 | 17.09 | 51.25 | 74.29 | 27.69 | `0 - hits` |
| 5 | 48.24 | 72.37 | 89.47 | 2.46 | 38.07 | 43.10 | 24.77 | 54.96 | 68.31 | 40.67 | `gap` |
| 7 | 48.70 | 75.66 | 89.38 | 2.39 | 42.33 | 39.20 | 22.49 | 54.51 | 76.84 | 35.45 | `0 - res` |
| 6 | 54.05 | 75.75 | 90.24 | 3.37 | 43.61 | 47.69 | 39.20 | 61.37 | 73.60 | 51.61 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 300) / (min(hits, 3 * res / age) + 0.3)` | mean 39.62; better on D, H | mean 39.66 | A -0.00, B -0.03, C -0.00, D +0.12, E -0.36, F -0.03, G -0.03, H -0.00, I -0.06 |
| 26 | `age * (size + 100) / (if(age * hits > 4 * res, hits * 0.3, hits) + 0.3)` | mean 39.68; better on E, F, I, D | mean 39.68 | A +0.03, B +0.01, C +0.01, D -0.28, E -0.19, F -0.15, G +0.03, H +0.48, I -0.15 |
| 27 | `age * (size + 300) / (min(min(hits, 12), 3 * res / age) + 0.25)` | mean 39.65; better on H, D | mean 39.74 | A +0.01, B -0.05, C +0.00, D +0.30, E -0.11, F +0.08, G -0.08, H -0.07, I +0.22 |
| 28 | `age * (size + 300) / (if(age * hits > 4 * res, hits * 0.3, hits * (min(hits, 4) + 1) * 0.5) + 0.3)` | mean 39.68; better on E, I, F | mean 39.74 | A +0.02, B -0.11, C -0.00, D +0.83, E -0.29, F -0.04, G -0.16, H +0.17, I -0.14 |
| 29 | `age * (size + 300) / (min(hits, 3 * res / age) + if(age < 2000, 1, 0.2))` | mean 39.55; better on D, H | mean 39.65 | A -0.03, B -0.02, C +0.01, D -1.36, E +0.09, F -0.04, G -0.11, H +0.53, I +0.41 |
| 30 | `age * (size + 300) / (min(hits, 8) + if(age < 2000, 1, 0.2))` | mean 39.65; better on D | mean 39.79 | A -0.05, B +0.06, C +0.01, D -2.13, E +0.59, F +0.06, G +0.11, H +0.51, I +0.87 |
| 31 | `age * (size + 300) / (if(age * hits > 2.5 * res, hits * 0.15, hits) + 0.3)` | mean 39.68; better on D, H | mean 39.79 | A -0.01, B +0.13, C +0.01, D -0.63, E +0.56, F +0.30, G +0.21, H -0.27, I +0.41 |
| 32 | `age * (size + 300) / (min(hits, 3 * res / age) * (min(hits, 3) + 1) + 0.5)` | mean 39.66; better on D, H | mean 39.75 | A -0.01, B -0.01, C -0.00, D -0.10, E -0.23, F -0.06, G +0.06, H -0.03, I +0.02 |

## Where rule 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 53,173, res 53,173, hits 0, size 50, gap 43,022 | age 39,836, res 39,836, hits 1, size 50, gap 471 |
| B | 86.61% | 36% | 25% | age 11,447, res 11,447, hits 0, size 139, gap 10,821 | age 6,700, res 6,820, hits 0, size 160, gap 3,033 |
| C | 2.31% | 10% | 9% | age 11,970, res 11,970, hits 0, size 94, gap 11,115 | age 5,620, res 5,654, hits 0, size 94, gap 3,944 |
| D | 11.22% | 3% | 1% | age 5,154, res 5,257, hits 0, size 692, gap 3,634 | age 10,461, res 16,876, hits 5, size 904, gap 1,020 |
| E | 29.44% | 58% | 22% | age 7,675, res 7,702, hits 0, size 194, gap 5,691 | age 4,894, res 5,455, hits 1, size 339, gap 109 |
| F | 12.51% | 63% | 15% | age 9,145, res 9,524, hits 0, size 591, gap 3,798 | age 2,338, res 2,922, hits 1, size 900, gap 892 |
| G | 50.68% | 51% | 28% | age 43,648, res 43,648, hits 0, size 43, gap 42,929 | age 21,028, res 21,538, hits 0, size 119, gap 11,850 |
| H | 48.33% | 87% | 16% | age 5,106, res 5,121, hits 0, size 44, gap 4,899 | age 4,750, res 12,238, hits 3, size 173, gap 1,516 |
| I | 22.81% | 90% | 8% | age 1,959, res 1,987, hits 0, size 136, gap 1,552 | age 657, res 734, hits 0, size 277, gap 352 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,083, res 11,083, hits 0, size 101, gap 11,083; it was requested again 300,609 requests later. Also in the sample, never requested again: age 3,985, res 3,985, hits 0, size 157, gap 3,985.
* evicted: age 13,332, res 13,332, hits 0, size 101, gap 13,332; it was requested again 75,495 requests later. Also in the sample, never requested again: age 6,227, res 6,227, hits 0, size 153, gap 6,227.
* evicted: age 8,160, res 8,160, hits 0, size 147, gap 8,160; it was requested again 299,833 requests later. Also in the sample, never requested again: age 7,524, res 7,524, hits 0, size 169, gap 7,524.
* evicted: age 8,445, res 8,445, hits 0, size 121, gap 8,445; it was requested again 264,281 requests later. Also in the sample, never requested again: age 27,876, res 27,932, hits 1, size 134, gap 56.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
