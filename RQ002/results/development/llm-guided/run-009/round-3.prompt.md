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
| 21 | 39.76 | 70.47 | 86.91 | 2.33 | 19.91 | 30.95 | 15.57 | 51.06 | 54.07 | 26.61 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits + 0.2)` |
| 19 | 39.78 | 70.43 | 87.06 | 2.34 | 19.02 | 31.51 | 15.50 | 51.03 | 54.11 | 27.04 | `age * (size + 32) / (hits + 0.2 + 500 / (age + 500))` |
| 17 | 39.79 | 70.43 | 87.15 | 2.34 | 19.39 | 30.62 | 15.39 | 51.64 | 54.61 | 26.55 | `age * (size + 32) / (hits * (res - age) / res + 0.2)` |
| 13 | 39.81 | 70.49 | 87.01 | 2.33 | 20.17 | 31.21 | 15.50 | 50.91 | 54.17 | 26.54 | `age * (size + 32) / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 39.82 | 70.37 | 87.22 | 2.35 | 18.49 | 31.21 | 15.59 | 51.66 | 54.26 | 27.26 | `age * (size + 100) / (hits * (res - age) / res + 0.2 + 500 / (age + 500))` |
| 18 | 39.82 | 70.45 | 86.99 | 2.33 | 20.39 | 31.33 | 15.63 | 50.85 | 53.82 | 26.65 | `age * (size + 150) / (hits + 0.2)` |
| 23 | 39.83 | 70.43 | 87.06 | 2.33 | 20.06 | 31.17 | 15.58 | 51.14 | 53.94 | 26.72 | `age * (size + 150) / (hits * (res - age * 0.5) / res + 0.2)` |
| 22 | 39.88 | 70.55 | 87.00 | 2.33 | 20.57 | 31.10 | 15.47 | 50.88 | 54.59 | 26.40 | `(age + 300) * (size + 32) / (hits + 0.2)` |
| 16 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `age * (size + 500) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.39 | 2.35 | 18.37 | 31.66 | 15.54 | 51.83 | 54.58 | 27.01 | `age * (size + 32) / (hits + 1)` |
| 14 | 40.18 | 70.49 | 87.42 | 2.35 | 19.94 | 32.01 | 15.58 | 51.69 | 54.86 | 27.28 | `(age + gap) * (size + 32) / (hits + 1)` |
| 12 | 40.27 | 70.45 | 87.52 | 2.36 | 17.33 | 32.72 | 16.39 | 52.22 | 54.59 | 28.84 | `age * (size + 32) / (min(hits, 3) + 1)` |
| 15 | 40.44 | 70.35 | 87.69 | 2.35 | 18.43 | 33.28 | 16.51 | 52.48 | 54.48 | 28.42 | `age * age * (size + 32) / (hits + 1)` |
| 20 | 40.50 | 70.49 | 86.98 | 2.33 | 22.72 | 31.56 | 15.41 | 50.86 | 57.73 | 26.45 | `age * (size + 32) / ((hits + 0.3) * (hits + 4))` |
| 10 | 40.92 | 70.45 | 87.94 | 2.39 | 16.50 | 34.10 | 17.19 | 53.01 | 55.82 | 30.91 | `age * (size + 32)` |
| 11 | 41.04 | 70.48 | 87.94 | 2.36 | 18.67 | 34.30 | 16.73 | 52.69 | 56.03 | 30.12 | `res * (size + 32) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `gap` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - res` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 32) / (hits * (res - age) / res + 0.2)` | mean 39.55; better on E, F, D, H | mean 39.79 | A -0.06, B +0.14, C +0.01, D -0.78, E -0.58, F -0.11, G +0.73, H +0.44, I +0.01 |
| 18 | `age * (size + 150) / (hits + 0.2)` | mean 39.70; better on H, A, G | mean 39.82 | A -0.04, B -0.02, C -0.00, D +0.22, E +0.12, F +0.13, G -0.06, H -0.35, I +0.12 |
| 19 | `age * (size + 32) / (hits + 0.2 + 500 / (age + 500))` | mean 39.60; better on D, A, H | mean 39.78 | A -0.06, B +0.05, C +0.01, D -1.15, E +0.30, F -0.00, G +0.12, H -0.06, I +0.51 |
| 20 | `age * (size + 32) / ((hits + 0.3) * (hits + 4))` | mean 39.85; better on I, E, G, F | mean 40.50 | A +0.00, B -0.03, C -0.00, D +2.55, E +0.35, F -0.09, G -0.05, H +3.56, I -0.08 |
| 21 | `age * (size + 32) * (1 + (gap * 30 < age)) / (hits + 0.2)` | mean 39.70; better on E, F, I | mean 39.76 | A -0.02, B -0.10, C +0.00, D -0.26, E -0.26, F +0.07, G +0.15, H -0.10, I +0.07 |
| 22 | `(age + 300) * (size + 32) / (hits + 0.2)` | mean 39.90; better on I, G, B | mean 39.88 | A +0.06, B -0.01, C -0.00, D +0.40, E -0.10, F -0.02, G -0.03, H +0.42, I -0.13 |
| 23 | `age * (size + 150) / (hits * (res - age * 0.5) / res + 0.2)` | mean 39.55; better on H, E, F | mean 39.83 | A -0.06, B +0.05, C +0.00, D -0.11, E -0.04, F +0.09, G +0.23, H -0.23, I +0.19 |
| 24 | `age * (size + 100) / (hits * (res - age) / res + 0.2 + 500 / (age + 500))` | mean 39.40; better on D, H, E, F | mean 39.82 | A -0.12, B +0.21, C +0.02, D -1.68, E -0.00, F +0.09, G +0.75, H +0.09, I +0.72 |

## Where rule 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 91,016, res 91,016, hits 0, size 50, gap 68,955 | age 53,260, res 53,260, hits 1, size 86, gap 801 |
| B | 86.40% | 36% | 24% | age 12,590, res 12,590, hits 0, size 139, gap 11,806 | age 6,206, res 6,380, hits 0, size 160, gap 4,138 |
| C | 2.31% | 10% | 9% | age 13,444, res 13,444, hits 0, size 94, gap 12,423 | age 5,913, res 5,961, hits 0, size 94, gap 4,631 |
| D | 11.53% | 6% | 1% | age 3,210, res 3,222, hits 0, size 691, gap 1,903 | age 9,317, res 15,913, hits 6, size 912, gap 998 |
| E | 28.97% | 57% | 20% | age 10,346, res 10,366, hits 0, size 183, gap 7,326 | age 9,102, res 10,874, hits 2, size 285, gap 75 |
| F | 12.13% | 62% | 10% | age 14,038, res 14,836, hits 0, size 590, gap 4,198 | age 3,524, res 4,214, hits 1, size 828, gap 946 |
| G | 50.79% | 52% | 24% | age 57,512, res 57,512, hits 0, size 43, gap 56,164 | age 19,866, res 20,323, hits 0, size 68, gap 15,390 |
| H | 49.86% | 87% | 16% | age 11,514, res 11,520, hits 0, size 44, gap 11,235 | age 10,780, res 22,878, hits 4, size 96, gap 2,974 |
| I | 22.03% | 90% | 7% | age 1,696, res 1,705, hits 0, size 102, gap 1,301 | age 766, res 924, hits 1, size 240, gap 210 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,974, res 9,974, hits 0, size 142, gap 9,974; it was requested again 76,187 requests later. Also in the sample, never requested again: age 6,805, res 6,805, hits 0, size 163, gap 6,805.
* evicted: age 8,090, res 8,090, hits 0, size 166, gap 8,090; it was requested again 153,416 requests later. Also in the sample, never requested again: age 4,230, res 4,230, hits 0, size 166, gap 4,230.
* evicted: age 7,360, res 7,360, hits 0, size 162, gap 7,360; it was requested again 262,092 requests later. Also in the sample, never requested again: age 4,880, res 4,880, hits 0, size 168, gap 4,880.
* evicted: age 9,974, res 9,974, hits 0, size 131, gap 9,974; it was requested again 25,001 requests later. Also in the sample, never requested again: age 9,023, res 9,023, hits 0, size 140, gap 9,023.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
