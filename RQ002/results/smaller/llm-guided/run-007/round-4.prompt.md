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
| 25 | 39.76 | 70.44 | 87.13 | 2.33 | 19.22 | 31.44 | 15.60 | 51.22 | 53.71 | 26.77 | `age * (size + 100) / (1 + hits) * if(hits, 1, 2)` |
| 31 | 39.79 | 70.42 | 87.18 | 2.33 | 19.39 | 30.91 | 15.45 | 51.49 | 54.31 | 26.62 | `age * age * (size + 100) / (res * (1 + hits))` |
| 26 | 39.82 | 70.48 | 87.06 | 2.33 | 19.93 | 30.62 | 15.37 | 51.36 | 54.85 | 26.42 | `age * age * size / (res * (1 + 2 * hits))` |
| 32 | 39.83 | 70.39 | 87.15 | 2.33 | 19.51 | 31.68 | 15.69 | 51.33 | 53.50 | 26.88 | `age * (size + 300) / (1 + 2 * hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 39.84 | 70.47 | 87.21 | 2.34 | 19.21 | 30.83 | 15.38 | 51.69 | 54.87 | 26.55 | `age * age * size / (res * (1 + hits))` |
| 23 | 39.85 | 70.42 | 87.37 | 2.35 | 18.40 | 31.73 | 15.58 | 51.73 | 54.05 | 27.04 | `age * (size + 100) / (1 + hits)` |
| 22 | 39.86 | 70.49 | 87.16 | 2.35 | 19.09 | 31.40 | 15.53 | 51.41 | 54.58 | 26.74 | `age * size / (1 + hits) * if(hits, 1, 2)` |
| 17 | 39.90 | 70.49 | 87.19 | 2.34 | 19.20 | 31.37 | 15.48 | 51.55 | 54.74 | 26.71 | `age * size / (1 + 2 * hits)` |
| 30 | 39.92 | 70.48 | 87.34 | 2.35 | 18.70 | 31.32 | 15.54 | 51.90 | 54.80 | 26.86 | `age * size / (1 + hits) * (1 + age / (res + 1))` |
| 12 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (1 + hits)` |
| 27 | 40.21 | 70.50 | 87.51 | 2.36 | 18.91 | 31.96 | 15.72 | 52.17 | 55.43 | 27.35 | `max(age, gap) * size / (1 + hits)` |
| 29 | 40.26 | 70.52 | 87.45 | 2.35 | 19.93 | 32.03 | 15.64 | 51.84 | 55.31 | 27.28 | `(age + gap) * size / (1 + hits)` |
| 28 | 40.60 | 70.51 | 87.03 | 2.33 | 22.92 | 31.58 | 15.31 | 51.08 | 58.22 | 26.41 | `age * size / ((1 + hits) * (1 + hits))` |
| 18 | 40.66 | 70.62 | 87.63 | 2.37 | 18.78 | 32.49 | 16.99 | 52.59 | 56.60 | 27.86 | `age * size * size / (1 + hits)` |
| 10 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.38 | 53.20 | 56.28 | 31.02 | `age * size` |
| 19 | 41.15 | 70.47 | 87.91 | 2.38 | 18.20 | 34.57 | 17.37 | 53.47 | 55.89 | 30.06 | `age * age * size / (gap * (1 + hits))` |
| 21 | 41.18 | 70.79 | 87.08 | 2.36 | 24.53 | 32.26 | 17.75 | 50.77 | 55.70 | 29.40 | `if(hits, age * size / (gap + 1), age * size)` |
| 16 | 42.01 | 70.37 | 87.94 | 2.39 | 21.47 | 34.55 | 18.07 | 53.61 | 58.68 | 31.02 | `age * min(size, 1000)` |
| 20 | 42.09 | 70.36 | 87.40 | 2.34 | 28.15 | 32.89 | 16.19 | 52.83 | 61.49 | 27.14 | `age * min(size, 300) / (1 + hits)` |
| 11 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.62 | 16.79 | 53.48 | 62.46 | 27.48 | `age / (1 + hits)` |
| 15 | 43.47 | 70.45 | 87.38 | 2.35 | 30.58 | 34.90 | 17.36 | 53.96 | 65.79 | 28.47 | `age - hits * gap` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 13 | 43.62 | 70.61 | 87.13 | 2.33 | 33.20 | 33.36 | 16.45 | 52.88 | 69.53 | 27.08 | `age / (1 + hits * hits)` |
| 14 | 43.76 | 70.47 | 87.89 | 2.34 | 29.67 | 34.44 | 17.29 | 54.39 | 70.06 | 27.30 | `age - 1000 * hits` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `size` |
| 9 | 44.65 | 70.62 | 88.17 | 2.40 | 29.17 | 39.36 | 21.53 | 56.41 | 60.12 | 34.06 | `age * age / gap` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `gap` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - res` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 100) / (1 + hits) * if(hits, 1, 2)` | mean 39.78; better on B, G, D, H | mean 39.76 | A -0.06, B -0.03, C -0.02, D +0.13, E +0.05, F +0.06, G -0.19, H -0.88, I +0.03 |
| 26 | `age * age * size / (res * (1 + 2 * hits))` | mean 39.80; better on E, G, I | mean 39.82 | A +0.01, B -0.15, C -0.01, D +0.72, E -0.21, F -0.01, G -0.33, H -0.02, I -0.13 |
| 27 | `max(age, gap) * size / (1 + hits)` | mean 39.90; better on E, H | mean 40.21 | A +0.01, B +0.12, C +0.00, D +0.52, E +0.31, F +0.10, G +0.21, H +0.44, I +0.33 |
| 28 | `age * size / ((1 + hits) * (1 + hits))` | mean 39.92; better on E, H, G | mean 40.60 | A +0.02, B -0.37, C -0.03, D +4.52, E -0.08, F -0.31, G -0.88, H +3.22, I -0.61 |
| 29 | `(age + gap) * size / (1 + hits)` | mean 39.88; better on E, F | mean 40.26 | A +0.03, B +0.05, C -0.00, D +1.53, E +0.37, F +0.02, G -0.13, H +0.32, I +0.25 |
| 30 | `age * size / (1 + hits) * (1 + age / (res + 1))` | mean 39.92; better on D, F, I | mean 39.92 | A -0.00, B -0.06, C +0.00, D +0.30, E -0.33, F -0.08, G -0.06, H -0.19, I -0.16 |
| 31 | `age * age * (size + 100) / (res * (1 + hits))` | mean 39.82; better on B, G, D | mean 39.79 | A -0.06, B -0.03, C -0.01, D +0.18, E +0.08, F +0.07, G -0.20, H -0.56, I +0.07 |
| 32 | `age * (size + 300) / (1 + 2 * hits)` | mean 39.90; better on D, H | mean 39.83 | A -0.03, B -0.22, C -0.02, D +1.11, E -0.05, F +0.12, G -0.40, H -0.55, I -0.15 |

## Where rule 25 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 81,416, res 81,416, hits 0, size 50, gap 67,978 | age 57,476, res 57,842, hits 1, size 50, gap 787 |
| B | 86.67% | 36% | 25% | age 13,428, res 13,428, hits 0, size 139, gap 12,542 | age 6,386, res 6,506, hits 0, size 160, gap 3,981 |
| C | 2.31% | 10% | 9% | age 13,874, res 13,874, hits 0, size 94, gap 12,923 | age 5,995, res 6,060, hits 0, size 94, gap 4,542 |
| D | 11.41% | 5% | 1% | age 4,948, res 5,156, hits 0, size 696, gap 3,198 | age 8,982, res 15,725, hits 7, size 931, gap 983 |
| E | 29.51% | 58% | 22% | age 10,200, res 10,263, hits 0, size 189, gap 7,656 | age 10,080, res 11,278, hits 2, size 288, gap 54 |
| F | 12.22% | 62% | 12% | age 13,888, res 14,576, hits 0, size 573, gap 5,536 | age 3,324, res 3,867, hits 1, size 823, gap 940 |
| G | 50.88% | 52% | 26% | age 55,662, res 55,663, hits 0, size 43, gap 54,354 | age 22,204, res 22,652, hits 0, size 112, gap 15,600 |
| H | 49.37% | 87% | 16% | age 11,428, res 11,449, hits 0, size 44, gap 11,224 | age 9,470, res 17,766, hits 3, size 110, gap 2,390 |
| I | 22.22% | 90% | 7% | age 1,726, res 1,732, hits 0, size 102, gap 1,361 | age 756, res 896, hits 1, size 241, gap 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,401, res 9,401, hits 0, size 141, gap 9,401; it was requested again 67,690 requests later. Also in the sample, never requested again: age 15,979, res 15,994, hits 1, size 145, gap 15.
* evicted: age 13,611, res 13,611, hits 0, size 155, gap 13,611; it was requested again 28,122 requests later. Also in the sample, never requested again: age 3,955, res 3,955, hits 0, size 156, gap 3,955.
* evicted: age 11,751, res 11,751, hits 0, size 136, gap 11,751; it was requested again 155,084 requests later. Also in the sample, never requested again: age 17,920, res 17,948, hits 1, size 150, gap 28.
* evicted: age 9,543, res 9,543, hits 0, size 144, gap 9,543; it was requested again 209,078 requests later. Also in the sample, never requested again: age 22,876, res 187,012, hits 14, size 187, gap 26,765.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
