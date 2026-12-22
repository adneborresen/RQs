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
| 24 | 39.73 | 70.41 | 87.09 | 2.33 | 19.31 | 31.57 | 15.84 | 51.16 | 52.78 | 27.08 | `age * (size + 300) * (0.05 + 1 / (hits + 0.3))` |
| 23 | 39.77 | 70.42 | 87.12 | 2.33 | 19.49 | 31.67 | 15.88 | 51.04 | 53.10 | 26.92 | `age * (size + 300) / if(hits, hits + 2, 0.5)` |
| 13 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `age * (size + 300) / (hits + 1)` |
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.13 | 31.21 | 15.48 | 50.96 | 54.47 | 26.54 | `size * age / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 39.88 | 70.43 | 86.99 | 2.33 | 20.68 | 31.49 | 15.75 | 50.84 | 53.71 | 26.73 | `age * (size + 300) / (hits + 0.2)` |
| 19 | 39.94 | 70.37 | 86.96 | 2.35 | 19.81 | 31.87 | 16.05 | 51.59 | 53.26 | 27.18 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 21 | 39.99 | 70.42 | 86.96 | 2.33 | 21.14 | 30.97 | 15.72 | 50.94 | 54.81 | 26.67 | `age * age * (size + 300) / (res * (hits + 0.3))` |
| 9 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 18 | 40.05 | 70.38 | 87.10 | 2.33 | 20.74 | 31.97 | 15.96 | 51.31 | 53.61 | 27.03 | `age * (size + 1000) / (hits + 0.4)` |
| 20 | 40.07 | 70.36 | 87.36 | 2.36 | 18.38 | 32.64 | 16.29 | 52.06 | 53.25 | 27.90 | `age * (size + 300) / (hits * gap / (age + gap) + 0.2)` |
| 12 | 40.26 | 70.51 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.31 | 27.26 | `size * (age + gap) / (hits + 1)` |
| 16 | 40.41 | 70.62 | 87.28 | 2.36 | 21.41 | 31.32 | 15.71 | 51.93 | 56.22 | 26.84 | `(age + 3000) * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.64 | 2.35 | 19.84 | 33.10 | 16.14 | 52.31 | 55.12 | 27.99 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 22 | 40.59 | 70.40 | 87.02 | 2.33 | 22.70 | 32.09 | 16.05 | 51.38 | 56.42 | 26.95 | `age * age * (size + 300) / ((hits + 0.3) * (hits + 0.3))` |
| 10 | 40.63 | 70.48 | 87.01 | 2.33 | 23.11 | 31.60 | 15.37 | 50.99 | 58.28 | 26.50 | `age * (size + 40) / ((hits + 1) * (hits + 1))` |
| 11 | 41.20 | 70.51 | 87.96 | 2.37 | 18.80 | 34.33 | 17.04 | 52.93 | 56.53 | 30.33 | `size * res / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `size` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `gap` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 300) / (hits + 0.2)` | mean 39.65; better on G, E, I, B | mean 39.88 | A +0.05, B -0.37, C -0.01, D +2.09, E -0.42, F +0.04, G -0.83, H +0.22, I -0.38 |
| 18 | `age * (size + 1000) / (hits + 0.4)` | mean 39.70; better on H, G, I | mean 40.05 | A +0.00, B -0.26, C -0.01, D +2.15, E +0.06, F +0.26, G -0.36, H +0.12, I -0.08 |
| 19 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` | mean 39.55; better on E, G, D, I | mean 39.94 | A -0.01, B -0.40, C +0.01, D +1.22, E -0.04, F +0.35, G -0.09, H -0.23, I +0.07 |
| 20 | `age * (size + 300) / (hits * gap / (age + gap) + 0.2)` | mean 39.90; better on D, E, G | mean 40.07 | A -0.01, B +0.00, C +0.01, D -0.21, E +0.73, F +0.59, G +0.38, H -0.23, I +0.79 |
| 21 | `age * age * (size + 300) / (res * (hits + 0.3))` | mean 39.80; better on E, G, I, F | mean 39.99 | A +0.04, B -0.41, C -0.01, D +2.55, E -0.95, F +0.01, G -0.74, H +1.32, I -0.44 |
| 22 | `age * age * (size + 300) / ((hits + 0.3) * (hits + 0.3))` | mean 39.85; better on H, G, I | mean 40.59 | A +0.02, B -0.34, C -0.01, D +4.11, E +0.17, F +0.35, G -0.29, H +2.93, I -0.16 |
| 23 | `age * (size + 300) / if(hits, hits + 2, 0.5)` | mean 39.65; better on E, G, B, D | mean 39.77 | A +0.04, B -0.25, C -0.01, D +0.91, E -0.25, F +0.18, G -0.63, H -0.38, I -0.19 |
| 24 | `age * (size + 300) * (0.05 + 1 / (hits + 0.3))` | mean 39.60; better on G, E, I, B | mean 39.73 | A +0.03, B -0.28, C -0.01, D +0.73, E -0.34, F +0.14, G -0.51, H -0.70, I -0.03 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 66,041, res 66,041, hits 0, size 50, gap 54,700 | age 39,311, res 39,727, hits 1, size 50, gap 944 |
| B | 86.62% | 36% | 25% | age 13,038, res 13,038, hits 0, size 140, gap 12,396 | age 6,732, res 6,875, hits 0, size 160, gap 4,016 |
| C | 2.31% | 10% | 9% | age 13,326, res 13,326, hits 0, size 94, gap 12,411 | age 5,980, res 6,040, hits 0, size 94, gap 4,556 |
| D | 11.35% | 4% | 1% | age 4,974, res 5,189, hits 0, size 696, gap 3,300 | age 9,583, res 15,887, hits 6, size 931, gap 1,006 |
| E | 29.55% | 58% | 23% | age 9,103, res 9,140, hits 0, size 193, gap 6,974 | age 6,492, res 7,200, hits 1, size 311, gap 81 |
| F | 12.41% | 63% | 14% | age 11,658, res 12,162, hits 0, size 577, gap 4,718 | age 3,078, res 3,692, hits 1, size 846, gap 892 |
| G | 50.78% | 52% | 28% | age 49,959, res 49,959, hits 0, size 43, gap 49,094 | age 22,321, res 23,048, hits 0, size 119, gap 14,586 |
| H | 48.18% | 87% | 17% | age 8,127, res 8,150, hits 0, size 44, gap 7,906 | age 7,420, res 16,646, hits 3, size 144, gap 2,070 |
| I | 22.49% | 90% | 8% | age 1,490, res 1,497, hits 0, size 102, gap 1,201 | age 791, res 955, hits 1, size 275, gap 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 18,484, res 18,484, hits 0, size 108, gap 18,484; it was requested again 304,662 requests later. Also in the sample, never requested again: age 12,501, res 12,521, hits 1, size 147, gap 20.
* evicted: age 14,925, res 14,925, hits 0, size 125, gap 14,925; it was requested again 318,474 requests later. Also in the sample, never requested again: age 34,922, res 240,483, hits 11, size 152, gap 3.
* evicted: age 17,519, res 17,519, hits 0, size 132, gap 17,519; it was requested again 382,446 requests later. Also in the sample, never requested again: age 6,464, res 6,464, hits 0, size 136, gap 6,464.
* evicted: age 14,652, res 14,652, hits 0, size 87, gap 14,652; it was requested again 370,387 requests later. Also in the sample, never requested again: age 3,475, res 3,475, hits 0, size 92, gap 3,475.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
