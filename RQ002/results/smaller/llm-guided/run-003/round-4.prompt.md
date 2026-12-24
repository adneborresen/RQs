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
| 21 | 39.83 | 70.47 | 87.21 | 2.34 | 19.19 | 30.80 | 15.40 | 51.70 | 54.83 | 26.54 | `age * age * size / (res * (hits + 1))` |
| 32 | 39.86 | 70.49 | 87.16 | 2.35 | 19.09 | 31.40 | 15.56 | 51.44 | 54.57 | 26.72 | `age * size * (1 + (hits < 1)) / (hits + 1)` |
| 30 | 39.89 | 70.47 | 87.40 | 2.35 | 18.57 | 31.04 | 15.47 | 52.02 | 54.96 | 26.71 | `age * age * size / (res * (hits + 1) + age)` |
| 26 | 39.93 | 70.47 | 87.44 | 2.35 | 18.63 | 31.02 | 15.51 | 52.15 | 54.96 | 26.82 | `age * age * size / ((res + gap) * (hits + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 39.96 | 70.50 | 87.22 | 2.33 | 20.13 | 30.90 | 15.41 | 51.45 | 54.97 | 26.68 | `(age + gap) * age * size / (res * (hits + 1))` |
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `age * size / (hits + 1)` |
| 28 | 40.05 | 70.49 | 87.47 | 2.36 | 18.45 | 31.72 | 15.68 | 52.07 | 55.04 | 27.16 | `age * size / (hits + 1) + age * size / (res + 1)` |
| 24 | 40.19 | 70.47 | 87.79 | 2.36 | 17.45 | 32.16 | 15.89 | 52.57 | 55.41 | 27.57 | `age * size * (1 + (gap < age)) / (hits + 1)` |
| 22 | 40.26 | 70.52 | 87.46 | 2.35 | 19.95 | 32.02 | 15.64 | 51.83 | 55.30 | 27.28 | `(age + gap) * size / (hits + 1)` |
| 18 | 40.64 | 70.62 | 87.64 | 2.37 | 18.78 | 32.45 | 16.98 | 52.56 | 56.55 | 27.84 | `age * size * size / (hits + 1)` |
| 29 | 40.71 | 70.83 | 87.08 | 2.34 | 24.62 | 31.37 | 16.34 | 50.44 | 56.27 | 27.06 | `age * size / (hits * (gap + 1) + 1)` |
| 16 | 40.74 | 70.83 | 87.04 | 2.34 | 24.73 | 31.42 | 16.38 | 50.50 | 56.25 | 27.14 | `age * size / (gap * hits + 1)` |
| 17 | 40.78 | 70.50 | 87.17 | 2.33 | 23.28 | 31.61 | 15.23 | 51.48 | 58.95 | 26.46 | `age * size / (hits * hits + 1)` |
| 31 | 40.85 | 70.51 | 87.77 | 2.36 | 18.66 | 33.63 | 16.63 | 52.64 | 56.07 | 29.38 | `(age + res) * size / (hits + 1)` |
| 11 | 41.03 | 70.48 | 87.94 | 2.40 | 16.53 | 34.08 | 17.38 | 53.20 | 56.27 | 31.03 | `age * size` |
| 25 | 41.20 | 70.51 | 87.95 | 2.37 | 18.88 | 34.33 | 17.05 | 52.91 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 23 | 41.64 | 71.13 | 87.33 | 2.34 | 27.82 | 32.22 | 16.74 | 51.43 | 58.27 | 27.46 | `if(hits, age * size / (gap * (hits + 1)), 1000000000 + age)` |
| 15 | 42.09 | 71.14 | 87.40 | 2.35 | 27.95 | 32.97 | 17.95 | 51.55 | 58.18 | 29.35 | `if(hits, age * size / gap, 1000000000 + age)` |
| 12 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.61 | 16.81 | 53.48 | 62.43 | 27.49 | `age / (hits + 1)` |
| 13 | 42.95 | 73.04 | 87.88 | 2.34 | 28.12 | 34.30 | 17.92 | 51.51 | 62.92 | 28.54 | `if(hits, age - gap, 1000000000 + age)` |
| 20 | 43.48 | 70.81 | 89.35 | 2.38 | 27.61 | 39.02 | 18.20 | 52.39 | 57.42 | 34.13 | `min(age, 4 * gap) * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.89 | `age` |
| 14 | 43.70 | 72.75 | 87.05 | 2.34 | 33.33 | 33.58 | 17.11 | 51.75 | 67.65 | 27.69 | `age / (gap * hits + 1)` |
| 9 | 43.96 | 73.17 | 87.41 | 2.35 | 32.36 | 34.76 | 18.70 | 51.63 | 65.66 | 29.65 | `if(hits, age / gap, 1000000000 + age)` |
| 19 | 44.24 | 70.99 | 89.38 | 2.38 | 29.21 | 39.34 | 19.87 | 52.49 | 58.82 | 35.68 | `age * size * (gap + 1) / ((age + 1) * (hits + 1))` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.71 | 20.91 | 53.88 | 58.67 | 40.48 | `size` |
| 1 | 44.83 | 70.63 | 88.41 | 2.49 | 28.79 | 38.87 | 21.75 | 56.62 | 60.88 | 35.00 | `res` |
| 8 | 45.22 | 71.62 | 88.47 | 2.49 | 27.37 | 39.22 | 22.75 | 56.61 | 63.04 | 35.38 | `0` |
| 3 | 45.40 | 73.45 | 87.63 | 2.34 | 40.17 | 34.70 | 17.08 | 51.30 | 74.22 | 27.75 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.47 | 2.46 | 38.06 | 43.13 | 24.77 | 54.97 | 68.34 | 40.64 | `gap` |
| 7 | 48.73 | 75.60 | 89.41 | 2.40 | 42.14 | 39.27 | 22.77 | 54.59 | 76.76 | 35.64 | `0 - res` |
| 6 | 54.02 | 75.78 | 90.25 | 3.36 | 43.09 | 47.79 | 39.15 | 61.28 | 73.67 | 51.83 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `res * size / (hits + 1)` | mean 39.90; better on D, H | mean 41.20 | A +0.03, B +0.56, C +0.02, D +0.49, E +2.65, F +1.43, G +0.93, H +1.50, I +3.32 |
| 26 | `age * age * size / ((res + gap) * (hits + 1))` | mean 39.90; better on E, I | mean 39.93 | A -0.01, B +0.23, C +0.01, D -0.56, E +0.23, F +0.12, G +0.45, H +0.13, I +0.28 |
| 27 | `(age + gap) * age * size / (res * (hits + 1))` | mean 39.70; better on B, G, H | mean 39.96 | A +0.03, B +0.01, C -0.01, D +0.94, E +0.10, F +0.02, G -0.25, H +0.14, I +0.14 |
| 28 | `age * size / (hits + 1) + age * size / (res + 1)` | mean 40.00; better on D, E | mean 40.05 | A +0.00, B +0.07, C +0.00, D +0.06, E +0.04, F +0.06, G +0.08, H +0.04, I +0.14 |
| 29 | `age * size / (hits * (gap + 1) + 1)` | mean 40.10; better on E, I, F | mean 40.71 | A +0.35, B -0.32, C -0.01, D +6.24, E -0.31, F +0.71, G -1.55, H +1.27, I +0.05 |
| 30 | `age * age * size / (res * (hits + 1) + age)` | mean 39.90; better on D, H | mean 39.89 | A -0.00, B +0.20, C +0.01, D -0.62, E +0.24, F +0.07, G +0.31, H +0.12, I +0.17 |
| 31 | `(age + res) * size / (hits + 1)` | mean 40.10; better on G, H, B | mean 40.85 | A +0.03, B +0.37, C +0.01, D +0.28, E +1.95, F +1.01, G +0.65, H +1.07, I +2.37 |
| 32 | `age * size * (1 + (hits < 1)) / (hits + 1)` | mean 40.30; better on A, F, I | mean 39.86 | A +0.01, B -0.24, C -0.01, D +0.70, E -0.29, F -0.06, G -0.55, H -0.43, I -0.30 |

## Where rule 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 126,442, res 127,152, hits 0, size 50, gap 83,585 | age 47,591, res 48,044, hits 1, size 50, gap 727 |
| B | 86.75% | 36% | 24% | age 14,617, res 14,617, hits 0, size 140, gap 13,496 | age 5,852, res 5,954, hits 0, size 160, gap 4,688 |
| C | 2.32% | 10% | 9% | age 14,639, res 14,644, hits 0, size 94, gap 13,535 | age 6,092, res 6,154, hits 0, size 94, gap 5,418 |
| D | 11.32% | 4% | 1% | age 5,697, res 5,926, hits 0, size 699, gap 3,408 | age 8,136, res 14,950, hits 7, size 1,032, gap 994 |
| E | 28.81% | 57% | 18% | age 12,283, res 12,396, hits 0, size 185, gap 9,149 | age 5,818, res 6,562, hits 2, size 285, gap 120 |
| F | 11.98% | 62% | 9% | age 13,178, res 14,030, hits 0, size 586, gap 5,797 | age 2,828, res 3,354, hits 0, size 822, gap 1,259 |
| G | 51.42% | 53% | 23% | age 71,105, res 71,105, hits 0, size 43, gap 69,376 | age 19,166, res 19,676, hits 0, size 48, gap 16,552 |
| H | 50.75% | 88% | 15% | age 15,884, res 15,892, hits 0, size 44, gap 15,548 | age 8,862, res 11,244, hits 0, size 68, gap 3,540 |
| I | 21.96% | 90% | 6% | age 2,120, res 2,146, hits 0, size 102, gap 1,604 | age 638, res 748, hits 0, size 206, gap 246 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,598, res 12,598, hits 0, size 159, gap 12,598; it was requested again 116,146 requests later. Also in the sample, never requested again: age 3,185, res 3,185, hits 0, size 164, gap 3,185.
* evicted: age 13,106, res 13,106, hits 0, size 148, gap 13,106; it was requested again 257,139 requests later. Also in the sample, never requested again: age 1,447, res 1,447, hits 0, size 150, gap 1,447.
* evicted: age 12,100, res 12,100, hits 0, size 152, gap 12,100; it was requested again 6,295 requests later. Also in the sample, never requested again: age 6,722, res 6,722, hits 0, size 172, gap 6,722.
* evicted: age 9,156, res 9,156, hits 0, size 151, gap 9,156; it was requested again 54,054 requests later. Also in the sample, never requested again: age 4,904, res 4,904, hits 0, size 164, gap 4,904.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
