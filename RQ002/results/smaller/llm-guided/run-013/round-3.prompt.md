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
| 22 | 39.83 | 70.39 | 87.36 | 2.34 | 18.49 | 31.81 | 15.65 | 51.68 | 53.69 | 27.06 | `age * (size + 200) / (hits + 1)` |
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.38 | 31.65 | 15.63 | 51.99 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 23 | 40.21 | 70.50 | 87.51 | 2.36 | 18.88 | 31.96 | 15.72 | 52.14 | 55.44 | 27.35 | `max(age, gap) * size / (hits + 1)` |
| 15 | 40.36 | 70.46 | 87.34 | 2.35 | 17.89 | 32.83 | 16.38 | 52.14 | 54.40 | 29.41 | `age / (hits + 1) + size` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 40.43 | 70.51 | 87.77 | 2.36 | 19.26 | 32.38 | 15.74 | 52.38 | 55.84 | 27.68 | `if(hits, size * (age + gap) / (hits + 1), age * size)` |
| 20 | 40.74 | 70.64 | 87.34 | 2.43 | 21.62 | 31.90 | 16.32 | 51.99 | 56.67 | 27.72 | `(age + 10 * size) * size / (hits + 1)` |
| 17 | 40.77 | 70.50 | 87.16 | 2.33 | 23.27 | 31.61 | 15.24 | 51.49 | 58.93 | 26.45 | `age * size / (hits * hits + 1)` |
| 18 | 41.15 | 70.47 | 87.91 | 2.38 | 18.19 | 34.57 | 17.40 | 53.45 | 55.90 | 30.07 | `size * age * age / ((hits + 1) * gap)` |
| 19 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.33 | 17.04 | 52.94 | 56.52 | 30.33 | `res * size / (hits + 1)` |
| 13 | 41.75 | 70.59 | 87.91 | 2.75 | 16.82 | 34.71 | 18.53 | 52.82 | 56.11 | 35.53 | `age + 10 * size` |
| 21 | 42.50 | 70.63 | 87.34 | 2.82 | 22.06 | 33.79 | 19.19 | 51.74 | 56.89 | 38.01 | `age / (hits + 1) + 30 * size` |
| 9 | 42.53 | 70.51 | 87.34 | 2.33 | 28.79 | 33.61 | 16.79 | 53.49 | 62.44 | 27.47 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 10 | 43.67 | 70.48 | 87.89 | 2.34 | 28.78 | 34.42 | 17.30 | 54.38 | 70.09 | 27.32 | `age - 1000 * hits` |
| 12 | 43.89 | 70.51 | 88.08 | 2.36 | 29.56 | 37.31 | 19.65 | 55.54 | 60.00 | 31.96 | `2 * age - gap` |
| 16 | 43.92 | 70.63 | 88.12 | 2.35 | 29.16 | 36.93 | 18.95 | 54.99 | 62.48 | 31.67 | `max(age / (hits + 1), gap)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 14 | 48.30 | 72.39 | 89.53 | 2.46 | 38.14 | 43.17 | 24.82 | 55.00 | 68.33 | 40.86 | `if(hits, gap, age)` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (hits * hits + 1)` | mean 39.60; better on E, F, I | mean 40.77 | A +0.02, B -0.24, C -0.02, D +4.89, E -0.05, F -0.39, G -0.50, H +3.91, I -0.57 |
| 18 | `size * age * age / ((hits + 1) * gap)` | mean 39.80; better on E, I, F | mean 41.15 | A -0.01, B +0.51, C +0.03, D -0.19, E +2.92, F +1.77, G +1.46, H +0.88, I +3.06 |
| 19 | `res * size / (hits + 1)` | mean 40.20; better on E, G, F | mean 41.20 | A +0.03, B +0.56, C +0.02, D +0.46, E +2.67, F +1.42, G +0.95, H +1.50, I +3.31 |
| 20 | `(age + 10 * size) * size / (hits + 1)` | mean 40.00; better on D, H, I | mean 40.74 | A +0.16, B -0.06, C +0.07, D +3.24, E +0.25, F +0.69, G +0.00, H +1.64, I +0.70 |
| 21 | `age / (hits + 1) + 30 * size` | mean 40.50; better on D, E, F | mean 42.50 | A +0.12, B -0.00, C +0.49, D -6.72, E +0.19, F +2.39, G -1.75, H -5.55, I +10.53 |
| 22 | `age * (size + 200) / (hits + 1)` | mean 40.30; better on F, D, E | mean 39.83 | A -0.09, B -0.03, C -0.01, D +0.10, E +0.16, F +0.03, G -0.31, H -1.33, I +0.04 |
| 23 | `max(age, gap) * size / (hits + 1)` | mean 40.50; better on H, E, G | mean 40.21 | A +0.02, B +0.11, C +0.00, D +0.50, E +0.30, F +0.10, G +0.15, H +0.42, I +0.33 |
| 24 | `if(hits, size * (age + gap) / (hits + 1), age * size)` | mean 39.90; better on H, I, B | mean 40.43 | A +0.03, B +0.37, C +0.00, D +0.87, E +0.72, F +0.12, G +0.39, H +0.82, I +0.66 |

## Where rule 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 111,596, res 111,596, hits 0, size 50, gap 85,370 | age 46,253, res 46,936, hits 0, size 50, gap 4,656 |
| B | 86.92% | 36% | 25% | age 15,316, res 15,316, hits 0, size 140, gap 14,418 | age 6,820, res 6,922, hits 0, size 160, gap 5,156 |
| C | 2.31% | 10% | 9% | age 15,273, res 15,274, hits 0, size 94, gap 14,128 | age 6,602, res 6,639, hits 0, size 94, gap 5,854 |
| D | 11.29% | 4% | 1% | age 7,778, res 8,152, hits 0, size 700, gap 4,614 | age 8,751, res 15,266, hits 7, size 976, gap 981 |
| E | 29.85% | 59% | 23% | age 11,716, res 11,818, hits 0, size 186, gap 9,024 | age 6,042, res 6,588, hits 1, size 308, gap 142 |
| F | 12.34% | 63% | 14% | age 13,528, res 14,190, hits 0, size 584, gap 6,252 | age 2,808, res 3,170, hits 0, size 874, gap 1,178 |
| G | 51.20% | 52% | 27% | age 55,940, res 55,966, hits 0, size 43, gap 54,963 | age 21,734, res 22,216, hits 0, size 112, gap 18,542 |
| H | 49.20% | 87% | 16% | age 12,546, res 12,553, hits 0, size 44, gap 12,303 | age 7,856, res 10,570, hits 1, size 95, gap 2,784 |
| I | 22.47% | 90% | 8% | age 1,964, res 1,990, hits 0, size 102, gap 1,566 | age 676, res 758, hits 0, size 243, gap 270 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,087, res 11,087, hits 0, size 184, gap 11,087; it was requested again 209,586 requests later. Also in the sample, never requested again: age 5,971, res 5,971, hits 0, size 185, gap 5,971.
* evicted: age 26,068, res 26,246, hits 1, size 52, gap 178; it was requested again 194,628 requests later. Also in the sample, never requested again: age 11,799, res 11,852, hits 1, size 144, gap 53.
* evicted: age 8,361, res 8,361, hits 0, size 125, gap 8,361; it was requested again 236,386 requests later. Also in the sample, never requested again: age 1,683, res 1,683, hits 0, size 157, gap 1,683.
* evicted: age 13,970, res 13,970, hits 0, size 150, gap 13,970; it was requested again 221,997 requests later. Also in the sample, never requested again: age 5,579, res 5,579, hits 0, size 152, gap 5,579.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
