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
| 31 | 39.65 | 70.44 | 87.12 | 2.33 | 19.21 | 30.94 | 15.66 | 51.13 | 53.18 | 26.84 | `age * (size + 100) * (4 + age * hits / (res + 1000)) / (hits + 0.2)` |
| 26 | 39.68 | 70.45 | 87.08 | 2.33 | 19.66 | 30.89 | 15.63 | 51.01 | 53.35 | 26.73 | `age * (size + 100) * (1 / (hits + 0.2) + 0.1 * age / res)` |
| 27 | 39.73 | 70.45 | 87.15 | 2.33 | 19.62 | 30.99 | 15.68 | 51.14 | 53.29 | 26.93 | `age * (size + 100) * (4 + age / (max(gap, res / (hits + 1)) + 500)) / (hits + 0.2)` |
| 20 | 39.75 | 70.40 | 87.05 | 2.34 | 19.46 | 31.15 | 15.74 | 51.50 | 53.32 | 26.81 | `age * (size + 100) * (4 + age / (gap + 1000)) / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 30 | 39.76 | 70.40 | 87.09 | 2.34 | 19.11 | 31.38 | 15.89 | 51.59 | 53.05 | 27.03 | `age * (size + 100) * (4 + age / (gap + 1000)) * (1 / (hits + 0.2) + 0.03)` |
| 25 | 39.77 | 70.43 | 87.08 | 2.33 | 19.56 | 31.30 | 15.64 | 51.26 | 53.52 | 26.79 | `age * (size + 100) * (4 + min(age / (gap + 1000), 6)) / (hits + 0.2)` |
| 21 | 39.79 | 70.43 | 87.09 | 2.33 | 19.68 | 31.07 | 15.51 | 51.29 | 54.04 | 26.66 | `age * (size + 100) * (age / res + 0.5) / (hits + 0.5)` |
| 29 | 39.81 | 70.37 | 87.16 | 2.34 | 19.29 | 31.50 | 15.89 | 51.68 | 53.07 | 26.98 | `age * (size + 250) * (4 + age / (gap + 1000)) / (hits + 0.3)` |
| 15 | 39.81 | 70.49 | 87.01 | 2.33 | 20.16 | 31.22 | 15.49 | 50.88 | 54.15 | 26.55 | `age * (size + 32) / (hits + 0.2)` |
| 17 | 39.81 | 70.46 | 86.99 | 2.33 | 20.30 | 31.31 | 15.61 | 50.82 | 53.85 | 26.61 | `age * (size + 120) / (hits + 0.2)` |
| 28 | 39.81 | 70.40 | 87.27 | 2.35 | 19.09 | 31.19 | 15.73 | 51.85 | 53.56 | 26.91 | `age * (size + 100) * (age / res + 0.5) * (4 + age / (gap + 1000)) / (hits + 0.5)` |
| 23 | 39.84 | 70.46 | 87.08 | 2.34 | 19.27 | 31.73 | 16.05 | 51.00 | 53.07 | 27.53 | `age * (size + 100) / (min(hits, 4) + 0.2)` |
| 14 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.92 | 15.70 | 51.69 | 53.48 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 24 | 39.85 | 70.47 | 86.99 | 2.33 | 20.68 | 31.10 | 15.82 | 50.81 | 53.74 | 26.73 | `age * (size + 100) / (if(age > 4 * gap + 2000, hits / 4, hits) + 0.05)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.36 | 31.65 | 15.53 | 51.82 | 54.60 | 26.96 | `age * (size + 32) / (hits + 1)` |
| 22 | 40.01 | 70.56 | 86.97 | 2.33 | 21.45 | 31.08 | 15.57 | 50.77 | 54.86 | 26.53 | `(age + 1000) * (size + 100) / (hits + 0.2)` |
| 19 | 40.12 | 70.40 | 87.08 | 2.35 | 19.09 | 32.41 | 16.61 | 51.90 | 53.74 | 27.46 | `age * (size + 100) / (if(age > 8 * gap + 2000, 0, hits) + 0.2)` |
| 13 | 40.16 | 70.48 | 87.43 | 2.35 | 19.89 | 32.00 | 15.59 | 51.66 | 54.84 | 27.25 | `(age + gap) * (size + 36) / (hits + 1)` |
| 18 | 40.27 | 70.65 | 87.10 | 2.33 | 23.09 | 31.42 | 15.43 | 50.26 | 55.76 | 26.42 | `age * (size + 100) * (size + 100) / ((hits + 0.3) * (hits + 0.3))` |
| 32 | 40.42 | 70.39 | 87.05 | 2.34 | 20.77 | 31.18 | 15.77 | 51.69 | 57.82 | 26.81 | `age * (min(size, 4000) + 100) * (4 + age / (gap + 1000)) / (hits + 0.2)` |
| 12 | 40.44 | 70.35 | 87.69 | 2.35 | 18.43 | 33.28 | 16.51 | 52.48 | 54.49 | 28.38 | `age * age * (size + 32) / (hits + 1)` |
| 16 | 40.55 | 70.36 | 87.63 | 2.35 | 19.90 | 33.19 | 16.21 | 52.25 | 55.02 | 28.06 | `age * res * (size + 36) / ((hits + 1) * (hits + 1))` |
| 9 | 40.94 | 70.45 | 87.94 | 2.39 | 16.53 | 34.11 | 17.22 | 53.04 | 55.83 | 30.92 | `age * (size + 28)` |
| 11 | 41.04 | 70.48 | 87.93 | 2.36 | 18.67 | 34.30 | 16.74 | 52.68 | 56.03 | 30.12 | `res * (size + 32) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.87 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.63 | 37.69 | 20.87 | 53.95 | 58.65 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.77 | 38.86 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.24 | 39.19 | 22.75 | 56.61 | 63.06 | 35.37 | `0` |
| 3 | 45.38 | 73.42 | 87.63 | 2.34 | 40.07 | 34.67 | 17.06 | 51.27 | 74.28 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.37 | 89.48 | 2.45 | 37.97 | 43.13 | 24.77 | 54.97 | 68.29 | 40.60 | `gap` |
| 7 | 48.74 | 75.70 | 89.40 | 2.40 | 42.21 | 39.23 | 22.66 | 54.59 | 76.77 | 35.67 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.35 | 42.98 | 47.84 | 39.01 | 61.32 | 73.83 | 51.57 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 100) * (4 + min(age / (gap + 1000), 6)) / (hits + 0.2)` | mean 39.68; better on G, I, F | mean 39.77 | A +0.03, B +0.03, C -0.01, D +0.10, E +0.15, F -0.11, G -0.24, H +0.20, I -0.02 |
| 26 | `age * (size + 100) * (1 / (hits + 0.2) + 0.1 * age / res)` | mean 39.68; better on G, I, E | mean 39.68 | A +0.05, B +0.03, C -0.01, D +0.21, E -0.26, F -0.11, G -0.49, H +0.02, I -0.08 |
| 27 | `age * (size + 100) * (4 + age / (max(gap, res / (hits + 1)) + 500)) / (hits + 0.2)` | mean 39.70; better on G, F, I | mean 39.73 | A +0.04, B +0.11, C -0.00, D +0.17, E -0.16, F -0.07, G -0.36, H -0.03, I +0.13 |
| 28 | `age * (size + 100) * (age / res + 0.5) * (4 + age / (gap + 1000)) / (hits + 0.5)` | mean 39.72; better on E, I, G | mean 39.81 | A -0.00, B +0.22, C +0.01, D -0.37, E +0.04, F -0.02, G +0.34, H +0.24, I +0.10 |
| 29 | `age * (size + 250) * (4 + age / (gap + 1000)) / (hits + 0.3)` | mean 39.71; better on H, D | mean 39.81 | A -0.03, B +0.11, C +0.00, D -0.16, E +0.35, F +0.14, G +0.18, H -0.26, I +0.17 |
| 30 | `age * (size + 100) * (4 + age / (gap + 1000)) * (1 / (hits + 0.2) + 0.03)` | mean 39.75; better on D, H | mean 39.76 | A +0.00, B +0.04, C +0.00, D -0.34, E +0.23, F +0.14, G +0.09, H -0.27, I +0.22 |
| 31 | `age * (size + 100) * (4 + age * hits / (res + 1000)) / (hits + 0.2)` | mean 39.72; better on G, I, E | mean 39.65 | A +0.04, B +0.08, C -0.01, D -0.24, E -0.21, F -0.08, G -0.38, H -0.14, I +0.03 |
| 32 | `age * (min(size, 4000) + 100) * (4 + age / (gap + 1000)) / (hits + 0.2)` | mean 39.95; better on H | mean 40.42 | A -0.01, B +0.00, C +0.00, D +1.31, E +0.03, F +0.03, G +0.19, H +4.50, I +0.00 |

## Where rule 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 76,608, res 76,608, hits 0, size 50, gap 63,670 | age 55,422, res 55,422, hits 1, size 50, gap 523 |
| B | 86.68% | 36% | 25% | age 12,254, res 12,254, hits 0, size 140, gap 11,602 | age 6,394, res 6,529, hits 0, size 160, gap 3,496 |
| C | 2.31% | 10% | 9% | age 12,936, res 12,936, hits 0, size 94, gap 12,005 | age 5,864, res 5,931, hits 0, size 94, gap 4,424 |
| D | 11.33% | 4% | 1% | age 5,212, res 5,236, hits 0, size 698, gap 3,408 | age 8,227, res 14,450, hits 5, size 931, gap 1,009 |
| E | 28.94% | 57% | 19% | age 10,078, res 10,086, hits 0, size 190, gap 7,650 | age 5,406, res 5,868, hits 1, size 310, gap 103 |
| F | 12.24% | 62% | 12% | age 13,423, res 13,992, hits 0, size 573, gap 4,519 | age 3,508, res 4,200, hits 1, size 826, gap 882 |
| G | 50.82% | 52% | 26% | age 52,320, res 52,320, hits 0, size 43, gap 50,992 | age 22,167, res 22,700, hits 0, size 114, gap 14,836 |
| H | 48.86% | 87% | 16% | age 10,628, res 10,644, hits 0, size 44, gap 10,400 | age 7,384, res 11,784, hits 2, size 97, gap 2,566 |
| I | 22.25% | 90% | 7% | age 1,553, res 1,556, hits 0, size 102, gap 1,232 | age 812, res 956, hits 1, size 207, gap 181 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,046, res 15,046, hits 0, size 143, gap 15,046; it was requested again 150,592 requests later. Also in the sample, never requested again: age 2,205, res 2,205, hits 0, size 160, gap 2,205.
* evicted: age 11,555, res 11,555, hits 0, size 114, gap 11,555; it was requested again 194,806 requests later. Also in the sample, never requested again: age 41,665, res 41,817, hits 1, size 136, gap 152.
* evicted: age 15,099, res 15,099, hits 0, size 147, gap 15,099; it was requested again 393,629 requests later. Also in the sample, never requested again: age 9,395, res 9,395, hits 0, size 171, gap 9,395.
* evicted: age 10,701, res 10,701, hits 0, size 163, gap 10,701; it was requested again 135,015 requests later. Also in the sample, never requested again: age 66,881, res 560,520, hits 14, size 170, gap 120,118.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
