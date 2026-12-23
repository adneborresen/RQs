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
| 29 | 39.85 | 70.43 | 87.24 | 2.35 | 19.18 | 31.38 | 15.70 | 51.62 | 53.84 | 26.97 | `if(hits, age - gap, age) * (size + 64) / (hits + 1)` |
| 25 | 39.87 | 70.49 | 87.09 | 2.34 | 19.82 | 31.12 | 15.69 | 51.30 | 54.22 | 26.78 | `if(hits, age - gap, 2 * age) * size / (hits + 1)` |
| 26 | 39.95 | 70.47 | 87.26 | 2.35 | 19.01 | 31.32 | 15.76 | 51.82 | 54.55 | 26.96 | `if(hits, max(age - gap, 1), age) * size / (hits + 1)` |
| 28 | 39.95 | 70.48 | 87.36 | 2.35 | 18.89 | 31.36 | 15.61 | 51.90 | 54.68 | 26.88 | `if(hits - 1, age - gap, age) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.96 | 70.47 | 87.26 | 2.35 | 19.09 | 31.32 | 15.76 | 51.82 | 54.54 | 27.00 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 12 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 31 | 40.01 | 70.55 | 87.72 | 2.36 | 19.24 | 31.06 | 16.15 | 51.00 | 54.98 | 27.06 | `if(hits, age - gap, age) * size / (hits + 1 + res / 10000)` |
| 30 | 40.35 | 70.49 | 87.03 | 2.33 | 21.64 | 31.29 | 15.42 | 51.16 | 57.30 | 26.52 | `if(hits, age - gap, age) * size / (hits * hits + hits + 1)` |
| 17 | 40.65 | 70.63 | 87.63 | 2.37 | 18.80 | 32.48 | 16.97 | 52.56 | 56.57 | 27.87 | `age * size * size / (hits + 1)` |
| 18 | 40.79 | 70.50 | 87.17 | 2.33 | 23.32 | 31.62 | 15.22 | 51.48 | 59.00 | 26.44 | `age * size / (hits * hits + 1)` |
| 23 | 40.92 | 70.41 | 87.95 | 2.35 | 20.56 | 34.97 | 17.35 | 54.02 | 53.16 | 27.55 | `age + size / 8 - 300 * hits` |
| 20 | 40.93 | 70.46 | 87.77 | 2.39 | 17.74 | 33.60 | 17.35 | 53.08 | 55.49 | 30.47 | `size * if(hits, age - gap, age)` |
| 19 | 41.11 | 70.45 | 87.35 | 2.33 | 21.35 | 33.28 | 16.40 | 52.80 | 58.79 | 27.21 | `(age + size / 8) / (hits + 1)` |
| 21 | 41.20 | 70.51 | 87.96 | 2.37 | 18.80 | 34.33 | 17.04 | 52.93 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 11 | 41.22 | 70.42 | 87.91 | 2.35 | 17.56 | 36.30 | 18.41 | 54.20 | 52.99 | 30.84 | `age + size / 8` |
| 27 | 42.02 | 70.37 | 87.26 | 2.34 | 28.06 | 32.75 | 16.31 | 52.74 | 61.21 | 27.15 | `if(hits, age - gap, age) * min(size, 256) / (hits + 1)` |
| 32 | 42.32 | 70.36 | 87.67 | 2.35 | 27.61 | 34.35 | 17.36 | 53.63 | 59.28 | 28.30 | `age * size / (hits + 1 + size / 64)` |
| 15 | 42.36 | 72.07 | 87.71 | 2.33 | 27.14 | 33.86 | 17.63 | 50.51 | 61.67 | 28.34 | `if(hits, age - gap, age * size)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.49 | 62.46 | 27.48 | `age / (hits + 1)` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.85 | 36.12 | 18.75 | 54.77 | 59.98 | 30.47 | `if(hits, age - gap, age)` |
| 24 | 43.49 | 70.81 | 89.35 | 2.38 | 27.61 | 39.03 | 18.20 | 52.42 | 57.37 | 34.28 | `min(age, 4 * gap) * size / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `age` |
| 10 | 43.66 | 70.61 | 87.14 | 2.33 | 33.46 | 33.33 | 16.43 | 52.89 | 69.62 | 27.12 | `age / (hits * hits + 1)` |
| 14 | 44.38 | 70.99 | 89.39 | 2.38 | 29.49 | 39.52 | 20.09 | 52.56 | 58.89 | 36.15 | `size * gap / (hits + 1)` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `size` |
| 16 | 44.67 | 70.82 | 87.62 | 2.34 | 35.93 | 33.89 | 16.91 | 53.65 | 73.52 | 27.38 | `age - 5000 * hits` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `gap` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `if(hits, age - gap, 2 * age) * size / (hits + 1)` | mean 39.90; better on C, F, I | mean 39.87 | A +0.02, B -0.17, C -0.01, D +0.73, E -0.21, F -0.07, G -0.52, H -0.32, I -0.22 |
| 26 | `if(hits, max(age - gap, 1), age) * size / (hits + 1)` | mean 39.90; better on E, G, B | mean 39.95 | A +0.00, B +0.00, C -0.00, D -0.08, E +0.00, F +0.00, G +0.00, H +0.01, I -0.03 |
| 27 | `if(hits, age - gap, age) * min(size, 256) / (hits + 1)` | mean 39.80; better on D, H, A | mean 42.02 | A -0.10, B +0.00, C -0.01, D +8.96, E +1.42, F +0.55, G +0.92, H +6.67, I +0.16 |
| 28 | `if(hits - 1, age - gap, age) * size / (hits + 1)` | mean 40.00; better on B, E | mean 39.95 | A +0.01, B +0.10, C +0.00, D -0.20, E +0.04, F -0.15, G +0.08, H +0.14, I -0.11 |
| 29 | `if(hits, age - gap, age) * (size + 64) / (hits + 1)` | mean 39.95; better on C, F | mean 39.85 | A -0.04, B -0.02, C -0.00, D +0.08, E +0.05, F -0.06, G -0.21, H -0.70, I -0.02 |
| 30 | `if(hits, age - gap, age) * size / (hits * hits + hits + 1)` | mean 40.20; better on A, B | mean 40.35 | A +0.03, B -0.23, C -0.02, D +2.55, E -0.03, F -0.34, G -0.66, H +2.76, I -0.48 |
| 31 | `if(hits, age - gap, age) * size / (hits + 1 + res / 10000)` | mean 40.40; better on G, D | mean 40.01 | A +0.08, B +0.46, C +0.00, D +0.14, E -0.26, F +0.39, G -0.82, H +0.44, I +0.07 |
| 32 | `age * size / (hits + 1 + size / 64)` | mean 40.00; better on A, D, H | mean 42.32 | A -0.12, B +0.27, C -0.00, D +9.19, E +2.69, F +1.73, G +1.66, H +4.26, I +1.29 |

## Where rule 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 117,205, res 117,205, hits 0, size 50, gap 86,291 | age 48,055, res 48,952, hits 0, size 86, gap 11,675 |
| B | 86.76% | 36% | 25% | age 14,707, res 14,707, hits 0, size 140, gap 13,880 | age 6,145, res 6,228, hits 0, size 159, gap 4,834 |
| C | 2.31% | 10% | 9% | age 14,682, res 14,683, hits 0, size 94, gap 13,683 | age 6,384, res 6,441, hits 0, size 94, gap 5,672 |
| D | 11.25% | 3% | 1% | age 7,719, res 7,873, hits 0, size 700, gap 4,565 | age 8,381, res 14,806, hits 6, size 952, gap 998 |
| E | 29.40% | 58% | 20% | age 12,454, res 12,496, hits 0, size 187, gap 9,480 | age 6,581, res 7,028, hits 1, size 290, gap 124 |
| F | 12.23% | 62% | 12% | age 14,527, res 15,458, hits 0, size 588, gap 5,882 | age 2,954, res 3,406, hits 0, size 851, gap 1,209 |
| G | 51.20% | 52% | 25% | age 60,372, res 60,406, hits 0, size 43, gap 58,813 | age 21,342, res 21,766, hits 0, size 68, gap 18,340 |
| H | 49.75% | 87% | 15% | age 13,078, res 13,099, hits 0, size 44, gap 12,730 | age 7,141, res 9,288, hits 1, size 71, gap 3,214 |
| I | 22.38% | 90% | 7% | age 2,091, res 2,102, hits 0, size 102, gap 1,618 | age 672, res 768, hits 0, size 240, gap 274 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 37,579, res 42,874, hits 1, size 53, gap 5,295; it was requested again 3,416 requests later. Also in the sample, never requested again: age 7,409, res 7,409, hits 0, size 128, gap 7,409.
* evicted: age 13,684, res 13,684, hits 0, size 146, gap 13,684; it was requested again 275,157 requests later. Also in the sample, never requested again: age 9,038, res 9,038, hits 0, size 148, gap 9,038.
* evicted: age 25,486, res 25,488, hits 1, size 86, gap 2; it was requested again 340,045 requests later. Also in the sample, never requested again: age 1,038, res 1,038, hits 0, size 163, gap 1,038.
* evicted: age 16,584, res 16,584, hits 0, size 136, gap 16,584; it was requested again 171,320 requests later. Also in the sample, never requested again: age 16,571, res 38,903, hits 2, size 152, gap 10,952.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
