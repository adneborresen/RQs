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
| 18 | 39.74 | 70.40 | 87.10 | 2.34 | 17.90 | 31.96 | 15.93 | 50.91 | 53.11 | 27.95 | `age * (size + 100) * if(hits, 1, if(age > 1500, 4, 1)) / (min(hits, 8) + 1)` |
| 21 | 39.76 | 70.43 | 87.10 | 2.33 | 19.52 | 31.02 | 15.52 | 51.29 | 53.94 | 26.67 | `age * (size + 100) * if(hits, age / res + 0.3, 2) / (hits + 1)` |
| 17 | 39.78 | 70.46 | 87.06 | 2.33 | 19.61 | 31.57 | 16.02 | 50.84 | 52.82 | 27.27 | `age * (size + 150) * if(hits, 1, 4) / (min(hits, 8) + 1)` |
| 20 | 39.79 | 70.42 | 86.93 | 2.35 | 19.01 | 31.29 | 16.13 | 51.25 | 53.25 | 27.45 | `age * (size + 100) * if(hits, 1 + 2 * (gap * 30 < age), 3) / (min(hits, 8) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.79 | 70.43 | 87.13 | 2.34 | 18.87 | 31.58 | 15.81 | 51.30 | 53.31 | 27.34 | `age * (size + 100) / (min(hits, 8) + 0.4)` |
| 19 | 39.80 | 70.40 | 87.34 | 2.34 | 18.76 | 31.01 | 15.48 | 51.80 | 54.25 | 26.84 | `age * (size + 100) / (hits * (res - age) / res + 0.4)` |
| 24 | 39.82 | 70.53 | 87.07 | 2.34 | 19.81 | 31.33 | 15.89 | 50.98 | 53.55 | 26.90 | `(age + 500) * (size + 100) * if(hits, 1, 3) / (min(hits, 8) + 1)` |
| 16 | 39.83 | 70.50 | 87.08 | 2.34 | 19.42 | 31.48 | 15.91 | 50.92 | 53.54 | 27.26 | `age * (size + 30) * if(hits, 1, 4) / (min(hits, 8) + 1)` |
| 23 | 39.83 | 70.44 | 86.99 | 2.33 | 20.39 | 31.31 | 15.55 | 50.99 | 53.86 | 26.63 | `age * (size + 150) / (hits + 1) / (min(hits, 3) + 1)` |
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.71 | 51.65 | 53.49 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.39 | 31.64 | 15.55 | 51.85 | 54.59 | 26.98 | `age * (size + 30) / (hits + 1)` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.97 | 32.00 | 15.58 | 51.68 | 54.88 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |
| 13 | 40.44 | 70.34 | 87.69 | 2.35 | 18.40 | 33.28 | 16.51 | 52.47 | 54.49 | 28.38 | `age * age * (size + 30) / (hits + 1)` |
| 12 | 40.62 | 70.49 | 87.00 | 2.33 | 23.00 | 31.60 | 15.34 | 51.00 | 58.32 | 26.47 | `age / (hits + 1) * (size + 30) / (hits + 1)` |
| 11 | 40.94 | 70.45 | 87.94 | 2.39 | 16.48 | 34.12 | 17.21 | 53.05 | 55.85 | 30.93 | `age * (size + 28)` |
| 10 | 41.05 | 70.49 | 87.94 | 2.36 | 18.69 | 34.32 | 16.74 | 52.69 | 56.04 | 30.14 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.60 | 18.87 | 55.10 | 60.37 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.60 | 37.68 | 20.88 | 53.86 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.63 | 88.40 | 2.49 | 28.69 | 38.87 | 21.75 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.25 | 39.20 | 22.74 | 56.60 | 63.07 | 35.38 | `0` |
| 3 | 45.37 | 73.44 | 87.63 | 2.34 | 40.03 | 34.66 | 17.08 | 51.26 | 74.18 | 27.71 | `0 - hits` |
| 5 | 48.29 | 72.40 | 89.48 | 2.46 | 38.44 | 43.08 | 24.78 | 54.97 | 68.29 | 40.69 | `gap` |
| 7 | 48.68 | 75.65 | 89.37 | 2.40 | 41.94 | 39.29 | 22.72 | 54.75 | 76.72 | 35.24 | `0 - res` |
| 6 | 54.07 | 75.79 | 90.25 | 3.35 | 43.13 | 47.70 | 39.49 | 61.27 | 73.72 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 150) * if(hits, 1, 4) / (min(hits, 8) + 1)` | mean 39.70; better on H, D | mean 39.78 | A -0.04, B -0.02, C -0.01, D +0.19, E +0.10, F +0.12, G -0.08, H -0.72, I +0.01 |
| 18 | `age * (size + 100) * if(hits, 1, if(age > 1500, 4, 1)) / (min(hits, 8) + 1)` | mean 39.65; better on D, H, F | mean 39.74 | A -0.09, B +0.02, C +0.00, D -1.52, E +0.48, F +0.02, G -0.00, H -0.43, I +0.68 |
| 19 | `age * (size + 100) / (hits * (res - age) / res + 0.4)` | mean 39.60; better on E, B, G, I | mean 39.80 | A +0.02, B -0.01, C +0.00, D +0.12, E -0.91, F -0.23, G +0.15, H +0.77, I -0.31 |
| 20 | `age * (size + 100) * if(hits, 1 + 2 * (gap * 30 < age), 3) / (min(hits, 8) + 1)` | mean 39.75; better on E, H, D | mean 39.79 | A -0.07, B -0.15, C +0.00, D -0.41, E -0.19, F +0.22, G +0.34, H -0.29, I +0.18 |
| 21 | `age * (size + 100) * if(hits, age / res + 0.3, 2) / (hits + 1)` | mean 39.70; better on G, B, I, E | mean 39.76 | A -0.03, B -0.29, C -0.02, D +1.13, E -0.62, F -0.03, G -0.56, H -0.64, I -0.30 |
| 22 | `age * (size + 100) / (min(hits, 8) + 0.4)` | mean 39.65; better on D, H, F | mean 39.79 | A -0.06, B +0.05, C +0.00, D -0.55, E +0.10, F -0.09, G +0.38, H -0.23, I +0.08 |
| 23 | `age * (size + 150) / (hits + 1) / (min(hits, 3) + 1)` | mean 39.70; better on I, F, B, G | mean 39.83 | A +0.06, B -0.36, C -0.01, D +1.76, E -0.61, F -0.16, G -0.66, H +0.38, I -0.53 |
| 24 | `(age + 500) * (size + 100) * if(hits, 1, 3) / (min(hits, 8) + 1)` | mean 39.85; better on B, G, A | mean 39.82 | A +0.04, B -0.01, C -0.00, D +0.39, E -0.15, F -0.02, G +0.07, H +0.01, I -0.36 |

## Where rule 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 54,606, res 54,606, hits 0, size 50, gap 47,106 | age 45,978, res 46,801, hits 1, size 50, gap 483 |
| B | 86.66% | 36% | 25% | age 11,201, res 11,201, hits 0, size 140, gap 10,562 | age 6,834, res 6,971, hits 0, size 159, gap 2,370 |
| C | 2.31% | 10% | 9% | age 12,134, res 12,134, hits 0, size 94, gap 11,191 | age 5,832, res 5,869, hits 0, size 94, gap 3,716 |
| D | 11.37% | 4% | 1% | age 4,592, res 4,686, hits 0, size 689, gap 3,122 | age 10,232, res 16,641, hits 6, size 870, gap 1,000 |
| E | 29.74% | 59% | 21% | age 8,914, res 8,918, hits 0, size 191, gap 6,759 | age 7,346, res 8,204, hits 1, size 306, gap 58 |
| F | 12.61% | 63% | 13% | age 12,072, res 12,424, hits 0, size 603, gap 3,783 | age 3,374, res 4,128, hits 1, size 857, gap 856 |
| G | 50.57% | 51% | 27% | age 48,946, res 48,946, hits 0, size 43, gap 47,922 | age 22,712, res 23,526, hits 0, size 117, gap 11,924 |
| H | 48.64% | 87% | 16% | age 8,608, res 8,630, hits 0, size 44, gap 8,344 | age 8,166, res 17,290, hits 3, size 119, gap 1,982 |
| I | 23.34% | 90% | 9% | age 1,908, res 1,928, hits 0, size 102, gap 1,651 | age 802, res 910, hits 0, size 241, gap 290 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 66,921, res 66,935, hits 1, size 143, gap 14; it was requested again 270,244 requests later. Also in the sample, never requested again: age 27, res 27, hits 0, size 168, gap 27.
* evicted: age 48,748, res 48,770, hits 1, size 111, gap 22; it was requested again 456,088 requests later. Also in the sample, never requested again: age 31,220, res 31,259, hits 1, size 123, gap 39.
* evicted: age 11,570, res 11,570, hits 0, size 102, gap 11,570; it was requested again 360,528 requests later. Also in the sample, never requested again: age 7,531, res 7,531, hits 0, size 155, gap 7,531.
* evicted: age 9,857, res 9,857, hits 0, size 146, gap 9,857; it was requested again 169,645 requests later. Also in the sample, never requested again: age 600, res 600, hits 0, size 168, gap 600.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
