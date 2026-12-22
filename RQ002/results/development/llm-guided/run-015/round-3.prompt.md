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
| 20 | 39.75 | 70.40 | 87.05 | 2.34 | 19.46 | 31.15 | 15.74 | 51.50 | 53.32 | 26.81 | `age * (size + 100) * (4 + age / (gap + 1000)) / (hits + 0.2)` |
| 21 | 39.79 | 70.43 | 87.09 | 2.33 | 19.68 | 31.07 | 15.51 | 51.29 | 54.04 | 26.66 | `age * (size + 100) * (age / res + 0.5) / (hits + 0.5)` |
| 15 | 39.81 | 70.49 | 87.01 | 2.33 | 20.16 | 31.22 | 15.49 | 50.88 | 54.15 | 26.55 | `age * (size + 32) / (hits + 0.2)` |
| 17 | 39.81 | 70.46 | 86.99 | 2.33 | 20.30 | 31.31 | 15.61 | 50.82 | 53.85 | 26.61 | `age * (size + 120) / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.84 | 70.46 | 87.08 | 2.34 | 19.27 | 31.73 | 16.05 | 51.00 | 53.07 | 27.53 | `age * (size + 100) / (min(hits, 4) + 0.2)` |
| 14 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.92 | 15.70 | 51.69 | 53.48 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 24 | 39.85 | 70.47 | 86.99 | 2.33 | 20.68 | 31.10 | 15.82 | 50.81 | 53.74 | 26.73 | `age * (size + 100) / (if(age > 4 * gap + 2000, hits / 4, hits) + 0.05)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.36 | 31.65 | 15.53 | 51.82 | 54.60 | 26.96 | `age * (size + 32) / (hits + 1)` |
| 22 | 40.01 | 70.56 | 86.97 | 2.33 | 21.45 | 31.08 | 15.57 | 50.77 | 54.86 | 26.53 | `(age + 1000) * (size + 100) / (hits + 0.2)` |
| 19 | 40.12 | 70.40 | 87.08 | 2.35 | 19.09 | 32.41 | 16.61 | 51.90 | 53.74 | 27.46 | `age * (size + 100) / (if(age > 8 * gap + 2000, 0, hits) + 0.2)` |
| 13 | 40.16 | 70.48 | 87.43 | 2.35 | 19.89 | 32.00 | 15.59 | 51.66 | 54.84 | 27.25 | `(age + gap) * (size + 36) / (hits + 1)` |
| 18 | 40.27 | 70.65 | 87.10 | 2.33 | 23.09 | 31.42 | 15.43 | 50.26 | 55.76 | 26.42 | `age * (size + 100) * (size + 100) / ((hits + 0.3) * (hits + 0.3))` |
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
| 17 | `age * (size + 120) / (hits + 0.2)` | mean 39.70; better on H, D | mean 39.81 | A -0.03, B -0.02, C -0.00, D +0.14, E +0.09, F +0.12, G -0.05, H -0.30, I +0.06 |
| 18 | `age * (size + 100) * (size + 100) / ((hits + 0.3) * (hits + 0.3))` | mean 39.80; better on B, G, E | mean 40.27 | A +0.16, B +0.09, C -0.00, D +2.93, E +0.20, F -0.06, G -0.62, H +1.61, I -0.14 |
| 19 | `age * (size + 100) / (if(age > 8 * gap + 2000, 0, hits) + 0.2)` | mean 39.70; better on D, E, H | mean 40.12 | A -0.08, B +0.07, C +0.03, D -1.07, E +1.19, F +1.12, G +1.02, H -0.41, I +0.90 |
| 20 | `age * (size + 100) * (4 + age / (gap + 1000)) / (hits + 0.2)` | mean 39.65; better on D, H, E | mean 39.75 | A -0.09, B +0.03, C +0.01, D -0.71, E -0.07, F +0.26, G +0.62, H -0.83, I +0.25 |
| 21 | `age * (size + 100) * (age / res + 0.5) / (hits + 0.5)` | mean 39.80; better on G, E, I | mean 39.79 | A +0.05, B -0.26, C -0.01, D +1.03, E -0.85, F -0.19, G -0.41, H +0.55, I -0.47 |
| 22 | `(age + 1000) * (size + 100) / (hits + 0.2)` | mean 39.75; better on I, F, H | mean 40.01 | A +0.07, B -0.05, C -0.00, D +1.29, E -0.14, F +0.08, G -0.11, H +0.71, I -0.03 |
| 23 | `age * (size + 100) / (min(hits, 4) + 0.2)` | mean 39.85; better on D, H | mean 39.84 | A -0.03, B +0.07, C +0.01, D -0.90, E +0.51, F +0.56, G +0.12, H -1.08, I +0.98 |
| 24 | `age * (size + 100) / (if(age > 4 * gap + 2000, hits / 4, hits) + 0.05)` | mean 39.80; better on B, G, E | mean 39.85 | A -0.02, B -0.02, C -0.00, D +0.51, E -0.12, F +0.33, G -0.07, H -0.42, I +0.17 |

## Where rule 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 115,174, res 115,416, hits 0, size 50, gap 12,448 | age 40,728, res 40,792, hits 0, size 50, gap 32,310 |
| B | 86.47% | 36% | 25% | age 14,794, res 14,796, hits 0, size 140, gap 13,968 | age 6,418, res 6,569, hits 0, size 160, gap 5,532 |
| C | 2.32% | 10% | 9% | age 14,906, res 14,906, hits 0, size 94, gap 13,777 | age 6,318, res 6,390, hits 0, size 94, gap 5,783 |
| D | 11.23% | 3% | 1% | age 7,377, res 7,433, hits 0, size 700, gap 4,308 | age 8,653, res 15,292, hits 6, size 1,088, gap 1,009 |
| E | 29.17% | 58% | 20% | age 11,827, res 11,916, hits 0, size 189, gap 8,814 | age 4,359, res 4,638, hits 1, size 321, gap 324 |
| F | 12.31% | 62% | 13% | age 13,580, res 14,278, hits 0, size 590, gap 4,592 | age 2,913, res 3,394, hits 0, size 862, gap 1,062 |
| G | 51.17% | 52% | 25% | age 57,082, res 57,128, hits 0, size 43, gap 56,203 | age 20,594, res 21,026, hits 0, size 68, gap 18,990 |
| H | 48.96% | 87% | 16% | age 10,253, res 10,272, hits 0, size 44, gap 9,976 | age 6,280, res 9,106, hits 2, size 110, gap 2,831 |
| I | 22.28% | 90% | 7% | age 1,596, res 1,603, hits 0, size 102, gap 1,237 | age 764, res 902, hits 1, size 241, gap 194 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,638, res 12,638, hits 0, size 133, gap 12,638; it was requested again 201,335 requests later. Also in the sample, never requested again: age 10,997, res 10,997, hits 0, size 141, gap 10,997.
* evicted: age 14,350, res 14,350, hits 0, size 122, gap 14,350; it was requested again 309,163 requests later. Also in the sample, never requested again: age 1,097, res 1,097, hits 0, size 171, gap 1,097.
* evicted: age 16,000, res 16,000, hits 0, size 129, gap 16,000; it was requested again 114,640 requests later. Also in the sample, never requested again: age 9,512, res 9,512, hits 0, size 164, gap 9,512.
* evicted: age 16,085, res 16,085, hits 0, size 136, gap 16,085; it was requested again 561,425 requests later. Also in the sample, never requested again: age 6,204, res 6,204, hits 0, size 150, gap 6,204.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
