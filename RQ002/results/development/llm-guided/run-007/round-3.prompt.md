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
| 24 | 39.76 | 70.41 | 87.04 | 2.33 | 19.86 | 31.42 | 15.78 | 51.06 | 52.97 | 26.94 | `age * (size + 300) / (min(hits, 20) + 0.3)` |
| 19 | 39.79 | 70.37 | 87.19 | 2.34 | 19.02 | 31.53 | 15.79 | 51.56 | 53.34 | 26.98 | `age * (size + 300) / (hits + 0.3) * (1 + (age > 4 * gap) * 2)` |
| 18 | 39.79 | 70.43 | 87.16 | 2.33 | 19.21 | 31.46 | 15.53 | 51.37 | 53.87 | 26.77 | `age * (size + 100) / (hits + 0.5)` |
| 21 | 39.81 | 70.37 | 87.33 | 2.34 | 18.76 | 31.73 | 15.75 | 51.70 | 53.21 | 27.06 | `age * (size + 300) / (hits + 0.3) * (1 + (age * hits > 3 * (res - age)) * 2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.85 | 70.41 | 87.04 | 2.33 | 20.15 | 31.53 | 15.71 | 51.06 | 53.64 | 26.77 | `age * (size + 300) / (hits + 0.3)` |
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 14 | 39.85 | 70.50 | 87.03 | 2.33 | 20.13 | 31.18 | 15.48 | 51.02 | 54.47 | 26.53 | `age * size / (hits + 0.2)` |
| 20 | 39.93 | 70.37 | 86.97 | 2.35 | 19.77 | 31.86 | 16.05 | 51.57 | 53.27 | 27.17 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (hits + 1)` |
| 23 | 40.13 | 70.40 | 87.03 | 2.33 | 20.70 | 31.60 | 15.75 | 51.13 | 55.41 | 26.79 | `age * (size + 300) / (size + 20000) / (hits + 0.3)` |
| 22 | 40.17 | 70.55 | 86.97 | 2.33 | 22.16 | 31.19 | 15.69 | 50.91 | 55.05 | 26.67 | `(age + 2000) * (size + 300) / (hits + 0.3)` |
| 13 | 40.26 | 70.52 | 87.45 | 2.35 | 19.93 | 32.03 | 15.64 | 51.84 | 55.31 | 27.28 | `(age + gap) * size / (hits + 1)` |
| 12 | 40.60 | 70.51 | 87.03 | 2.33 | 22.92 | 31.58 | 15.31 | 51.08 | 58.22 | 26.41 | `age * size / ((hits + 1) * (hits + 1))` |
| 16 | 41.01 | 70.36 | 87.34 | 2.34 | 21.23 | 32.33 | 16.14 | 52.21 | 59.63 | 27.48 | `age / (hits + 1) * (1 + (size > 1000) * 4)` |
| 15 | 41.04 | 70.36 | 87.99 | 2.36 | 18.51 | 34.41 | 17.18 | 53.04 | 55.16 | 30.40 | `age * res * size / (hits + 1)` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.81 | 34.33 | 17.05 | 52.93 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `gap` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - res` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 300) / (hits + 0.3)` | mean 39.60; better on I, E, G, B | mean 39.85 | A +0.03, B -0.32, C -0.01, D +1.50, E -0.40, F +0.00, G -0.62, H +0.16, I -0.39 |
| 18 | `age * (size + 100) / (hits + 0.5)` | mean 39.60; better on E, I, G | mean 39.79 | A +0.05, B -0.19, C -0.00, D +0.57, E -0.46, F -0.18, G -0.30, H +0.40, I -0.39 |
| 19 | `age * (size + 300) / (hits + 0.3) * (1 + (age > 4 * gap) * 2)` | mean 39.60; better on E, D, H, G | mean 39.79 | A -0.01, B -0.16, C -0.00, D +0.37, E -0.40, F +0.08, G -0.11, H -0.13, I -0.18 |
| 20 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` | mean 39.70; better on E, D, G, H | mean 39.93 | A -0.01, B -0.38, C +0.01, D +1.12, E -0.07, F +0.33, G -0.11, H -0.20, I +0.01 |
| 21 | `age * (size + 300) / (hits + 0.3) * (1 + (age * hits > 3 * (res - age)) * 2)` | mean 39.50; better on D, E, H, I | mean 39.81 | A -0.01, B -0.02, C +0.00, D +0.11, E -0.20, F +0.04, G +0.03, H -0.26, I -0.10 |
| 22 | `(age + 2000) * (size + 300) / (hits + 0.3)` | mean 39.70; better on B, G, I, E | mean 40.17 | A +0.17, B -0.39, C -0.01, D +3.52, E -0.73, F -0.02, G -0.76, H +1.58, I -0.49 |
| 23 | `age * (size + 300) / (size + 20000) / (hits + 0.3)` | mean 39.70; better on H, I, E | mean 40.13 | A +0.02, B -0.32, C -0.01, D +2.05, E -0.33, F +0.04, G -0.54, H +1.93, I -0.37 |
| 24 | `age * (size + 300) / (min(hits, 20) + 0.3)` | mean 39.80; better on I, E, G, B | mean 39.76 | A +0.03, B -0.32, C -0.01, D +1.21, E -0.51, F +0.07, G -0.62, H -0.51, I -0.22 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 66,783, res 66,783, hits 0, size 50, gap 53,390 | age 44,878, res 45,045, hits 1, size 50, gap 526 |
| B | 86.54% | 36% | 25% | age 12,696, res 12,696, hits 0, size 140, gap 11,970 | age 6,969, res 7,092, hits 0, size 160, gap 3,766 |
| C | 2.31% | 10% | 9% | age 13,190, res 13,190, hits 0, size 94, gap 12,313 | age 5,828, res 5,910, hits 0, size 94, gap 4,406 |
| D | 11.43% | 5% | 1% | age 4,018, res 4,132, hits 0, size 690, gap 2,691 | age 9,616, res 16,218, hits 6, size 899, gap 992 |
| E | 29.34% | 58% | 22% | age 8,566, res 8,572, hits 0, size 185, gap 6,464 | age 7,532, res 8,386, hits 2, size 303, gap 73 |
| F | 12.32% | 62% | 13% | age 10,875, res 11,134, hits 0, size 563, gap 4,694 | age 3,040, res 3,646, hits 1, size 831, gap 872 |
| G | 50.72% | 52% | 28% | age 49,162, res 49,162, hits 0, size 43, gap 48,047 | age 22,888, res 23,550, hits 0, size 119, gap 14,265 |
| H | 48.38% | 87% | 17% | age 7,234, res 7,245, hits 0, size 44, gap 6,997 | age 9,690, res 24,688, hits 5, size 167, gap 1,964 |
| I | 22.34% | 90% | 8% | age 1,391, res 1,404, hits 0, size 102, gap 1,130 | age 788, res 941, hits 1, size 277, gap 192 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 7,784, res 7,784, hits 0, size 159, gap 7,784; it was requested again 325,146 requests later. Also in the sample, never requested again: age 5,050, res 5,064, hits 1, size 175, gap 14.
* evicted: age 15,087, res 15,087, hits 0, size 153, gap 15,087; it was requested again 458,890 requests later. Also in the sample, never requested again: age 4,838, res 4,848, hits 1, size 160, gap 10.
* evicted: age 13,420, res 13,420, hits 0, size 127, gap 13,420; it was requested again 304,120 requests later. Also in the sample, never requested again: age 20,584, res 28,091, hits 1, size 159, gap 7,507.
* evicted: age 52,100, res 65,676, hits 1, size 160, gap 13,576; it was requested again 14,530 requests later. Also in the sample, never requested again: age 6,672, res 6,672, hits 0, size 173, gap 6,672.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
