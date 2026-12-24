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
| 13 | 40.00 | 70.49 | 87.40 | 2.35 | 18.43 | 31.66 | 15.63 | 51.97 | 55.05 | 27.02 | `age * size / (1 + hits)` |
| 19 | 40.19 | 70.48 | 87.79 | 2.36 | 17.44 | 32.14 | 15.91 | 52.56 | 55.43 | 27.59 | `age * size / (1 + hits) * (1 + (gap < age))` |
| 18 | 40.22 | 70.50 | 87.52 | 2.36 | 18.93 | 31.98 | 15.72 | 52.16 | 55.43 | 27.39 | `max(age, gap) * size / (1 + hits)` |
| 17 | 40.26 | 70.52 | 87.45 | 2.35 | 19.94 | 32.04 | 15.64 | 51.82 | 55.29 | 27.29 | `(age + gap) * size / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 40.66 | 70.63 | 87.63 | 2.37 | 18.81 | 32.45 | 16.98 | 52.59 | 56.57 | 27.89 | `age * size * size / (1 + hits)` |
| 20 | 40.78 | 70.50 | 87.17 | 2.33 | 23.35 | 31.61 | 15.23 | 51.45 | 58.96 | 26.46 | `age * size / (1 + hits * hits)` |
| 12 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.21 | 56.28 | 31.04 | `age * size` |
| 24 | 41.13 | 70.54 | 87.25 | 2.33 | 24.96 | 31.95 | 15.32 | 51.30 | 59.79 | 26.76 | `(age + gap) * size / (1 + hits * hits)` |
| 23 | 41.22 | 70.53 | 87.51 | 2.34 | 24.56 | 33.42 | 15.38 | 51.80 | 58.33 | 27.14 | `res * size / (1 + hits * hits)` |
| 10 | 42.55 | 70.51 | 87.34 | 2.33 | 28.89 | 33.61 | 16.80 | 53.50 | 62.45 | 27.49 | `age / (1 + hits)` |
| 15 | 42.65 | 70.63 | 87.39 | 2.33 | 28.53 | 33.77 | 16.80 | 53.25 | 63.52 | 27.68 | `(age + gap) / (1 + hits)` |
| 16 | 43.25 | 70.65 | 87.40 | 2.97 | 23.67 | 34.59 | 20.14 | 52.49 | 57.49 | 39.85 | `age / (1 + hits) + size * 100` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.09 | 60.36 | 30.88 | `age` |
| 9 | 43.77 | 70.48 | 87.89 | 2.34 | 29.44 | 34.45 | 17.31 | 54.38 | 70.27 | 27.35 | `age - hits * 1000` |
| 22 | 43.90 | 70.95 | 89.33 | 2.38 | 28.90 | 39.24 | 18.98 | 52.11 | 58.14 | 35.09 | `min(age, gap) * size / (1 + hits)` |
| 14 | 44.34 | 70.63 | 87.44 | 2.33 | 36.00 | 34.99 | 16.62 | 53.27 | 70.11 | 27.63 | `res / (1 + hits * hits)` |
| 4 | 44.41 | 71.01 | 89.53 | 2.87 | 24.63 | 37.71 | 20.88 | 53.90 | 58.68 | 40.51 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.71 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.35 | 39.23 | 22.73 | 56.60 | 63.03 | 35.39 | `0` |
| 3 | 45.34 | 73.45 | 87.62 | 2.34 | 39.79 | 34.66 | 17.05 | 51.23 | 74.23 | 27.73 | `0 - hits` |
| 5 | 48.27 | 72.37 | 89.49 | 2.46 | 38.36 | 43.10 | 24.76 | 54.97 | 68.31 | 40.64 | `gap` |
| 11 | 48.31 | 72.38 | 89.54 | 2.47 | 38.27 | 43.19 | 24.74 | 55.00 | 68.33 | 40.89 | `if(hits, gap, age)` |
| 7 | 48.78 | 75.67 | 89.39 | 2.40 | 42.32 | 39.34 | 22.69 | 54.53 | 76.97 | 35.75 | `0 - res` |
| 6 | 53.96 | 75.74 | 90.24 | 3.37 | 42.66 | 47.76 | 39.05 | 61.26 | 73.70 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `(age + gap) * size / (1 + hits)` | mean 39.80; better on B, E, G, H | mean 40.26 | A +0.03, B +0.05, C -0.00, D +1.51, E +0.38, F +0.01, G -0.15, H +0.24, I +0.26 |
| 18 | `max(age, gap) * size / (1 + hits)` | mean 39.90; better on E, H, I | mean 40.22 | A +0.02, B +0.11, C +0.00, D +0.50, E +0.32, F +0.09, G +0.19, H +0.38, I +0.37 |
| 19 | `age * size / (1 + hits) * (1 + (gap < age))` | mean 39.80; better on E, G, H, I | mean 40.19 | A -0.01, B +0.39, C +0.01, D -0.98, E +0.48, F +0.28, G +0.59, H +0.38, I +0.57 |
| 20 | `age * size / (1 + hits * hits)` | mean 40.30; better on E, G, I | mean 40.78 | A +0.01, B -0.24, C -0.02, D +4.92, E -0.05, F -0.40, G -0.52, H +3.91, I -0.56 |
| 21 | `age * size * size / (1 + hits)` | mean 39.60; better on D, H | mean 40.66 | A +0.14, B +0.23, C +0.01, D +0.38, E +0.79, F +1.35, G +0.62, H +1.52, I +0.87 |
| 22 | `min(age, gap) * size / (1 + hits)` | mean 40.40; better on E, F, G | mean 43.90 | A +0.46, B +1.93, C +0.03, D +10.48, E +7.58, F +3.35, G +0.14, H +3.09, I +8.07 |
| 23 | `res * size / (1 + hits * hits)` | mean 40.50; better on A, E, H | mean 41.22 | A +0.04, B +0.11, C -0.01, D +6.14, E +1.76, F -0.25, G -0.17, H +3.29, I +0.12 |
| 24 | `(age + gap) * size / (1 + hits * hits)` | mean 40.10; better on E, G, I | mean 41.13 | A -0.09, B -0.14, C -0.00, D -3.57, E -1.82, F -1.49, G -1.95, H -3.73, I -0.91 |

## Where rule 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 124,702, res 124,702, hits 0, size 50, gap 88,266 | age 50,760, res 50,886, hits 0, size 50, gap 6,834 |
| B | 87.03% | 36% | 24% | age 15,412, res 15,418, hits 0, size 139, gap 14,434 | age 6,264, res 6,420, hits 0, size 159, gap 4,930 |
| C | 2.32% | 10% | 9% | age 15,477, res 15,483, hits 0, size 94, gap 14,313 | age 6,520, res 6,573, hits 0, size 94, gap 5,797 |
| D | 11.35% | 4% | 1% | age 7,602, res 8,066, hits 0, size 699, gap 4,615 | age 7,404, res 14,668, hits 7, size 979, gap 984 |
| E | 29.74% | 59% | 19% | age 14,390, res 14,637, hits 0, size 184, gap 10,937 | age 7,492, res 8,114, hits 1, size 275, gap 110 |
| F | 12.30% | 63% | 10% | age 14,801, res 16,022, hits 0, size 587, gap 6,133 | age 3,201, res 3,683, hits 0, size 826, gap 1,356 |
| G | 51.60% | 53% | 23% | age 75,870, res 75,924, hits 0, size 43, gap 74,702 | age 20,584, res 21,046, hits 0, size 45, gap 18,454 |
| H | 51.28% | 88% | 14% | age 21,716, res 21,738, hits 0, size 44, gap 21,329 | age 10,714, res 12,502, hits 0, size 44, gap 4,638 |
| I | 22.34% | 90% | 7% | age 2,553, res 2,614, hits 0, size 102, gap 1,932 | age 746, res 839, hits 0, size 205, gap 253 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,120, res 10,120, hits 0, size 141, gap 10,120; it was requested again 161,972 requests later. Also in the sample, never requested again: age 1,852, res 1,852, hits 0, size 152, gap 1,852.
* evicted: age 9,289, res 9,289, hits 0, size 157, gap 9,289; it was requested again 52,092 requests later. Also in the sample, never requested again: age 8,581, res 8,581, hits 0, size 159, gap 8,581.
* evicted: age 9,378, res 9,378, hits 0, size 169, gap 9,378; it was requested again 54,052 requests later. Also in the sample, never requested again: age 6,303, res 6,303, hits 0, size 176, gap 6,303.
* evicted: age 17,255, res 17,255, hits 0, size 126, gap 17,255; it was requested again 127,303 requests later. Also in the sample, never requested again: age 13,657, res 13,657, hits 0, size 153, gap 13,657.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
