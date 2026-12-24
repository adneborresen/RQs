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
| 15 | 39.83 | 70.51 | 87.08 | 2.33 | 19.76 | 31.29 | 15.58 | 50.93 | 54.31 | 26.68 | `age * size * if(hits, 1, 4) / (hits + 1)` |
| 12 | 39.83 | 70.39 | 87.36 | 2.34 | 18.50 | 31.84 | 15.65 | 51.67 | 53.64 | 27.08 | `age * (size + 200) / (hits + 1)` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.96 | 32.02 | 15.61 | 51.63 | 54.70 | 27.24 | `(age + gap) * (size + 50) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 40.58 | 70.51 | 87.02 | 2.33 | 22.83 | 31.51 | 15.29 | 51.08 | 58.26 | 26.42 | `age * size / ((hits + 1) * (hits + 1))` |
| 16 | 41.02 | 70.51 | 88.01 | 2.38 | 17.15 | 33.80 | 17.16 | 53.14 | 56.42 | 30.62 | `size * (age + 4 * res / (hits + 1))` |
| 10 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.37 | 53.21 | 56.28 | 31.04 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.03 | 52.93 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.67 | 20.87 | 53.85 | 58.72 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.75 | 38.87 | 21.74 | 56.62 | 60.90 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.19 | 22.74 | 56.57 | 63.04 | 35.37 | `0` |
| 3 | 45.36 | 73.46 | 87.61 | 2.34 | 39.92 | 34.68 | 17.07 | 51.26 | 74.20 | 27.76 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.49 | 2.46 | 38.38 | 43.13 | 24.70 | 54.97 | 68.33 | 40.67 | `gap` |
| 7 | 48.71 | 75.62 | 89.40 | 2.39 | 42.60 | 39.26 | 22.47 | 54.43 | 76.64 | 35.59 | `0 - res` |
| 6 | 54.03 | 75.76 | 90.25 | 3.36 | 43.14 | 47.67 | 39.05 | 61.37 | 73.83 | 51.85 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 40.30; better on E, G, H, F | mean 40.00 | A -0.01, B -0.51, C +0.00, D -11.58, E -4.92, F -3.27, G -3.14, H -5.29, I -3.86 |
| 10 | `age * size` | mean 41.60; better on D, H, G | mean 41.04 | A -0.01, B +0.04, C +0.04, D -13.44, E -2.52, F -1.51, G -1.90, H -4.06, I +0.15 |
| 11 | `res * size / (hits + 1)` | mean 40.90; better on E, G, I | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.90, E -4.54, F -4.71, G -3.69, H -4.40, I -4.66 |
| 12 | `age * (size + 200) / (hits + 1)` | mean 40.20; better on E, F, H, G | mean 39.83 | A -0.10, B -0.55, C -0.01, D -11.46, E -4.75, F -3.23, G -3.44, H -6.70, I -3.80 |
| 13 | `age * size / ((hits + 1) * (hits + 1))` | mean 40.40; better on I, E, F, G | mean 40.58 | A +0.02, B -0.89, C -0.02, D -7.14, E -5.09, F -3.59, G -4.03, H -2.09, I -4.47 |
| 14 | `(age + gap) * (size + 50) / (hits + 1)` | mean 40.20; better on E, G, F | mean 40.16 | A -0.01, B -0.48, C -0.00, D -10.00, E -4.57, F -3.28, G -3.48, H -5.65, I -3.65 |
| 15 | `age * size * if(hits, 1, 4) / (hits + 1)` | mean 40.30; better on E, I, F, G | mean 39.83 | A +0.02, B -0.83, C -0.02, D -10.20, E -5.31, F -3.31, G -4.18, H -6.03, I -4.21 |
| 16 | `size * (age + 4 * res / (hits + 1))` | mean 40.60; better on E, G, H | mean 41.02 | A +0.02, B +0.11, C +0.03, D -12.82, E -2.79, F -1.72, G -1.97, H -3.93, I -0.27 |

## Where rule 15 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.35% | 0% | 0% | age 61,888, res 61,888, hits 0, size 50, gap 51,546 | age 80,983, res 81,736, hits 1, size 50, gap 436 |
| B | 86.72% | 36% | 24% | age 11,204, res 11,204, hits 0, size 139, gap 10,433 | age 6,562, res 6,662, hits 0, size 159, gap 2,060 |
| C | 2.31% | 10% | 9% | age 12,182, res 12,182, hits 0, size 94, gap 11,265 | age 5,754, res 5,824, hits 0, size 94, gap 3,557 |
| D | 11.63% | 6% | 1% | age 2,167, res 2,173, hits 0, size 572, gap 1,337 | age 8,424, res 15,520, hits 7, size 862, gap 986 |
| E | 29.35% | 58% | 20% | age 9,288, res 9,307, hits 0, size 184, gap 6,655 | age 13,812, res 15,758, hits 2, size 280, gap 36 |
| F | 12.17% | 62% | 9% | age 14,562, res 15,554, hits 0, size 576, gap 4,673 | age 4,268, res 5,044, hits 1, size 813, gap 900 |
| G | 50.64% | 52% | 23% | age 61,622, res 61,622, hits 0, size 43, gap 60,039 | age 22,679, res 23,392, hits 0, size 62, gap 12,730 |
| H | 50.34% | 88% | 16% | age 12,920, res 12,934, hits 0, size 44, gap 12,627 | age 12,604, res 27,558, hits 4, size 92, gap 2,592 |
| I | 22.07% | 90% | 7% | age 1,696, res 1,709, hits 0, size 102, gap 1,352 | age 1,068, res 1,270, hits 1, size 205, gap 156 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,309, res 15,309, hits 0, size 154, gap 15,309; it was requested again 5,635 requests later. Also in the sample, never requested again: age 30,562, res 30,573, hits 1, size 189, gap 11.
* evicted: age 9,241, res 9,241, hits 0, size 133, gap 9,241; it was requested again 8,388 requests later. Also in the sample, never requested again: age 5,489, res 5,489, hits 0, size 157, gap 5,489.
* evicted: age 15,951, res 15,951, hits 0, size 90, gap 15,951; it was requested again 388,028 requests later. Also in the sample, never requested again: age 14,313, res 14,316, hits 1, size 100, gap 3.
* evicted: age 7,044, res 7,044, hits 0, size 151, gap 7,044; it was requested again 483,412 requests later. Also in the sample, never requested again: age 2,331, res 2,331, hits 0, size 151, gap 2,331.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
