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
| 12 | 39.79 | 70.48 | 87.08 | 2.33 | 19.59 | 31.33 | 15.57 | 51.03 | 54.01 | 26.66 | `age * (size + 32) * if(hits, 1, 3) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.38 | 2.35 | 18.38 | 31.65 | 15.54 | 51.83 | 54.56 | 27.00 | `age * (size + 32) / (hits + 1)` |
| 15 | 39.97 | 70.46 | 87.39 | 2.35 | 18.07 | 31.83 | 15.78 | 51.87 | 54.41 | 27.58 | `age * (size + 32) / (min(hits, 15) + 1)` |
| 13 | 40.12 | 70.47 | 87.50 | 2.36 | 18.89 | 31.95 | 15.63 | 51.99 | 55.00 | 27.34 | `max(age, gap) * (size + 32) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.14 | 70.45 | 87.52 | 2.37 | 17.49 | 32.39 | 16.29 | 52.09 | 54.30 | 28.39 | `age * (size + 32) / if(age * (hits + 1) > 4 * res, 1, hits + 1)` |
| 11 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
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
| 9 | `age * (size + 32) / (hits + 1)` | mean 39.90; better on D, H, G | mean 39.91 | A -0.04, B -0.53, C -0.00, D -11.58, E -4.94, F -3.35, G -3.26, H -5.80, I -3.88 |
| 10 | `age * res * (size + 32) / ((hits + 1) * (hits + 1))` | mean 39.90; better on D, E, F | mean 40.54 | A -0.14, B -0.27, C -0.00, D -10.09, E -3.43, F -2.69, G -2.85, H -5.33, I -2.85 |
| 11 | `(age + gap) * (size + 32) / (hits + 1)` | mean 39.90; better on D, E, B | mean 40.17 | A -0.00, B -0.47, C -0.00, D -10.05, E -4.57, F -3.30, G -3.41, H -5.51, I -3.65 |
| 12 | `age * (size + 32) * if(hits, 1, 3) / (hits + 1)` | mean 39.70; better on F, E, I | mean 39.79 | A -0.01, B -0.83, C -0.02, D -10.37, E -5.27, F -3.32, G -4.06, H -6.36, I -4.22 |
| 13 | `max(age, gap) * (size + 32) / (hits + 1)` | mean 40.00; better on D, H, E | mean 40.12 | A -0.02, B -0.41, C +0.00, D -11.07, E -4.65, F -3.26, G -3.11, H -5.36, I -3.54 |
| 14 | `age * (size + 32) / (hits * hits + 1)` | mean 39.90; better on F, I, G | mean 40.81 | A -0.02, B -0.75, C -0.02, D -6.57, E -4.92, F -3.61, G -3.71, H -1.31, I -4.37 |
| 15 | `age * (size + 32) / (min(hits, 15) + 1)` | mean 40.10; better on H, D, I | mean 39.97 | A -0.04, B -0.52, C -0.00, D -11.90, E -4.76, F -3.10, G -3.22, H -5.95, I -3.30 |
| 16 | `age * (size + 32) / if(age * (hits + 1) > 4 * res, 1, hits + 1)` | mean 39.90; better on D, H, I | mean 40.14 | A -0.04, B -0.39, C +0.01, D -12.47, E -4.20, F -2.59, G -3.00, H -6.07, I -2.49 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 68,918, res 68,918, hits 0, size 50, gap 56,102 | age 66,057, res 66,443, hits 1, size 50, gap 430 |
| B | 86.66% | 36% | 24% | age 12,021, res 12,021, hits 0, size 139, gap 11,214 | age 6,570, res 6,725, hits 0, size 159, gap 2,860 |
| C | 2.31% | 10% | 9% | age 12,978, res 12,978, hits 0, size 94, gap 11,946 | age 6,032, res 6,126, hits 0, size 94, gap 4,162 |
| D | 11.53% | 6% | 1% | age 3,263, res 3,318, hits 0, size 690, gap 2,128 | age 8,858, res 16,147, hits 7, size 893, gap 979 |
| E | 29.39% | 58% | 21% | age 9,678, res 9,697, hits 0, size 183, gap 6,972 | age 13,568, res 15,699, hits 2, size 273, gap 49 |
| F | 12.15% | 62% | 10% | age 13,945, res 14,804, hits 0, size 584, gap 4,727 | age 3,745, res 4,486, hits 1, size 821, gap 920 |
| G | 50.75% | 52% | 25% | age 57,715, res 57,715, hits 0, size 43, gap 56,345 | age 22,505, res 23,026, hits 0, size 68, gap 14,040 |
| H | 49.87% | 87% | 16% | age 12,268, res 12,282, hits 0, size 44, gap 11,965 | age 11,936, res 24,612, hits 3, size 95, gap 2,580 |
| I | 22.11% | 90% | 7% | age 1,684, res 1,695, hits 0, size 102, gap 1,323 | age 956, res 1,158, hits 1, size 207, gap 165 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,396, res 9,396, hits 0, size 162, gap 9,396; it was requested again 185,402 requests later. Also in the sample, never requested again: age 8,743, res 8,743, hits 0, size 166, gap 8,743.
* evicted: age 10,430, res 10,430, hits 0, size 114, gap 10,430; it was requested again 139,375 requests later. Also in the sample, never requested again: age 46,444, res 46,460, hits 1, size 131, gap 16.
* evicted: age 13,187, res 13,187, hits 0, size 101, gap 13,187; it was requested again 762,546 requests later. Also in the sample, never requested again: age 20,272, res 20,280, hits 1, size 151, gap 8.
* evicted: age 24,047, res 24,047, hits 0, size 94, gap 24,047; it was requested again 305,092 requests later. Also in the sample, never requested again: age 22,613, res 70,512, hits 2, size 138, gap 46,876.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
