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
| 10 | 39.83 | 70.39 | 87.36 | 2.34 | 18.55 | 31.82 | 15.64 | 51.68 | 53.65 | 27.07 | `age * (size + 200) / (hits + 1)` |
| 11 | 39.85 | 70.51 | 87.02 | 2.33 | 20.08 | 31.21 | 15.47 | 50.98 | 54.51 | 26.51 | `age * size / (hits + 0.2)` |
| 9 | 39.99 | 70.48 | 87.39 | 2.35 | 18.39 | 31.68 | 15.62 | 51.98 | 55.02 | 26.98 | `age * size / (hits + 1)` |
| 15 | 40.43 | 70.35 | 87.69 | 2.36 | 18.30 | 33.20 | 16.45 | 52.53 | 54.65 | 28.35 | `age * age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.54 | 70.36 | 87.64 | 2.35 | 19.80 | 33.11 | 16.14 | 52.28 | 55.11 | 28.02 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.61 | 70.51 | 87.03 | 2.33 | 22.90 | 31.56 | 15.31 | 51.06 | 58.30 | 26.46 | `age * size / ((hits + 1) * (hits + 1))` |
| 14 | 41.04 | 70.48 | 87.94 | 2.40 | 16.55 | 34.08 | 17.38 | 53.22 | 56.29 | 31.03 | `age * size` |
| 12 | 41.06 | 70.50 | 88.04 | 2.39 | 16.77 | 33.97 | 17.30 | 53.27 | 56.38 | 30.95 | `size * (age + res / (hits + 1))` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.68 | 20.88 | 53.88 | 58.64 | 40.48 | `size` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.76 | 38.87 | 21.74 | 56.63 | 60.88 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.47 | 2.49 | 27.28 | 39.23 | 22.72 | 56.61 | 63.03 | 35.35 | `0` |
| 3 | 45.36 | 73.43 | 87.61 | 2.34 | 39.97 | 34.64 | 17.05 | 51.24 | 74.26 | 27.72 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.48 | 2.45 | 38.27 | 43.15 | 24.78 | 54.98 | 68.32 | 40.67 | `gap` |
| 7 | 48.75 | 75.67 | 89.39 | 2.41 | 42.47 | 39.34 | 22.77 | 54.54 | 76.82 | 35.32 | `0 - res` |
| 6 | 54.03 | 75.79 | 90.24 | 3.36 | 43.02 | 47.73 | 39.16 | 61.43 | 73.76 | 51.82 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 40.60; better on E, G, F, D | mean 39.99 | A -0.01, B -0.52, C +0.00, D -11.56, E -4.91, F -3.26, G -3.11, H -5.33, I -3.91 |
| 10 | `age * (size + 200) / (hits + 1)` | mean 40.70; better on E, F, G, I | mean 39.83 | A -0.10, B -0.55, C -0.01, D -11.41, E -4.77, F -3.24, G -3.41, H -6.71, I -3.82 |
| 11 | `age * size / (hits + 0.2)` | mean 40.60; better on E, F, G, I | mean 39.85 | A +0.02, B -0.88, C -0.02, D -9.88, E -5.38, F -3.41, G -4.12, H -5.85, I -4.38 |
| 12 | `size * (age + res / (hits + 1))` | mean 40.90; better on I, F, E, C | mean 41.06 | A -0.51, B -1.49, C -0.47, D -7.84, E -3.71, F -3.58, G -0.61, H -2.26, I -9.54 |
| 13 | `age * size / ((hits + 1) * (hits + 1))` | mean 40.90; better on E, F, G, I | mean 40.61 | A +0.02, B -0.88, C -0.03, D -7.06, E -5.03, F -3.57, G -4.03, H -2.06, I -4.43 |
| 14 | `age * size` | mean 41.60; better on D, G, H, E | mean 41.04 | A -0.01, B +0.03, C +0.04, D -13.41, E -2.51, F -1.50, G -1.88, H -4.07, I +0.14 |
| 15 | `age * age * size / (hits + 1)` | mean 40.80; better on E, F, G, D | mean 40.43 | A -0.14, B -0.22, C +0.00, D -11.66, E -3.39, F -2.43, G -2.57, H -5.71, I -2.54 |
| 16 | `age * res * size / ((hits + 1) * (hits + 1))` | mean 40.70; better on E, F, I, G | mean 40.54 | A -0.13, B -0.27, C -0.00, D -10.15, E -3.48, F -2.74, G -2.82, H -5.24, I -2.87 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 104,450, res 104,450, hits 0, size 50, gap 68,746 | age 39,896, res 40,444, hits 1, size 86, gap 1,946 |
| B | 86.92% | 36% | 25% | age 15,306, res 15,320, hits 0, size 139, gap 14,392 | age 6,776, res 6,869, hits 0, size 160, gap 5,372 |
| C | 2.31% | 10% | 9% | age 15,205, res 15,205, hits 0, size 94, gap 14,156 | age 6,402, res 6,437, hits 0, size 94, gap 5,521 |
| D | 11.30% | 4% | 1% | age 8,128, res 8,312, hits 0, size 700, gap 4,926 | age 9,605, res 15,996, hits 6, size 1,005, gap 991 |
| E | 29.85% | 59% | 23% | age 11,922, res 12,038, hits 0, size 193, gap 9,191 | age 6,932, res 7,502, hits 1, size 300, gap 127 |
| F | 12.34% | 63% | 14% | age 13,588, res 14,410, hits 0, size 580, gap 6,116 | age 2,813, res 3,289, hits 0, size 862, gap 1,224 |
| G | 51.22% | 52% | 27% | age 56,314, res 56,339, hits 0, size 43, gap 55,010 | age 21,882, res 22,318, hits 0, size 110, gap 18,556 |
| H | 49.18% | 87% | 16% | age 12,550, res 12,594, hits 0, size 44, gap 12,262 | age 8,050, res 10,998, hits 1, size 95, gap 2,748 |
| I | 22.43% | 90% | 8% | age 1,918, res 1,948, hits 0, size 102, gap 1,548 | age 684, res 766, hits 0, size 241, gap 262 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,674, res 17,674, hits 0, size 89, gap 17,674; it was requested again 291,045 requests later. Also in the sample, never requested again: age 11,283, res 11,283, hits 0, size 93, gap 11,283.
* evicted: age 12,446, res 12,446, hits 0, size 153, gap 12,446; it was requested again 8,913 requests later. Also in the sample, never requested again: age 354, res 354, hits 0, size 164, gap 354.
* evicted: age 13,686, res 13,686, hits 0, size 151, gap 13,686; it was requested again 291,722 requests later. Also in the sample, never requested again: age 16,325, res 16,361, hits 1, size 161, gap 36.
* evicted: age 20,732, res 20,732, hits 0, size 161, gap 20,732; it was requested again 707,646 requests later. Also in the sample, never requested again: age 9,589, res 9,589, hits 0, size 180, gap 9,589.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
