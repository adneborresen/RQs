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
| 27 | 39.83 | 70.47 | 87.20 | 2.34 | 19.24 | 30.78 | 15.39 | 51.70 | 54.85 | 26.54 | `age * size / (hits + 1) * (age + 1) / (res + 1)` |
| 11 | 39.99 | 70.48 | 87.39 | 2.35 | 18.41 | 31.66 | 15.63 | 51.98 | 54.99 | 27.03 | `age * size / (hits + 1)` |
| 26 | 40.12 | 70.48 | 87.60 | 2.36 | 17.65 | 32.05 | 15.83 | 52.34 | 55.33 | 27.45 | `age * size / (hits + 2)` |
| 25 | 40.20 | 70.47 | 87.71 | 2.36 | 17.66 | 32.15 | 15.90 | 52.51 | 55.46 | 27.56 | `age * size / (hits + 1 + gap / (age + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 40.23 | 70.48 | 87.75 | 2.36 | 17.73 | 32.12 | 15.96 | 52.58 | 55.42 | 27.69 | `age * size / ((hits + 1) * (1 + gap / (res + 1)))` |
| 20 | 40.48 | 70.67 | 88.03 | 2.35 | 21.25 | 32.92 | 16.08 | 49.94 | 55.98 | 27.13 | `min(age, 5000) * size / (hits + 1)` |
| 21 | 40.65 | 70.62 | 87.63 | 2.37 | 18.79 | 32.48 | 16.97 | 52.54 | 56.54 | 27.93 | `age * size * size / (hits + 1)` |
| 28 | 40.68 | 70.40 | 87.39 | 2.35 | 20.41 | 31.76 | 15.77 | 52.14 | 58.86 | 27.03 | `age * min(size, 2000) / (hits + 1)` |
| 15 | 40.70 | 70.66 | 87.25 | 2.34 | 23.02 | 31.30 | 15.65 | 51.54 | 57.82 | 26.70 | `(age + size * 20) / (hits + 1)` |
| 17 | 40.75 | 70.83 | 87.04 | 2.34 | 24.79 | 31.41 | 16.38 | 50.53 | 56.26 | 27.14 | `age * size / (hits * gap + 1)` |
| 18 | 40.78 | 70.50 | 87.16 | 2.33 | 23.27 | 31.60 | 15.24 | 51.48 | 58.98 | 26.44 | `age * size / (hits * hits + 1)` |
| 30 | 40.99 | 70.64 | 87.33 | 2.44 | 22.66 | 32.14 | 16.66 | 52.02 | 56.87 | 28.19 | `(age + size * 20) * size / (hits + 1)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.25 | 56.28 | 31.03 | `age * size` |
| 32 | 41.34 | 70.89 | 87.24 | 2.35 | 25.51 | 31.61 | 17.07 | 50.47 | 56.99 | 29.92 | `(age + 20 * size) * size / (hits * gap + hits + 1)` |
| 31 | 41.37 | 70.72 | 88.73 | 2.39 | 21.45 | 34.28 | 17.70 | 51.55 | 56.63 | 28.89 | `min(age, 5000) * size * size / (hits + 1)` |
| 22 | 41.39 | 70.89 | 87.25 | 2.35 | 25.53 | 31.68 | 17.13 | 50.57 | 56.98 | 30.13 | `(age + 20 * size) * size / (hits * gap + 1)` |
| 14 | 41.74 | 70.60 | 87.90 | 2.74 | 16.81 | 34.71 | 18.54 | 52.80 | 56.07 | 35.52 | `age + 10 * size` |
| 24 | 41.75 | 71.63 | 87.22 | 2.34 | 26.75 | 32.45 | 16.92 | 50.45 | 59.18 | 28.82 | `(age + size * 20) / (hits * gap + 1)` |
| 10 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.60 | 16.79 | 53.49 | 62.47 | 27.48 | `age / (hits + 1)` |
| 12 | 43.14 | 70.49 | 87.97 | 2.35 | 29.66 | 35.89 | 18.09 | 54.94 | 60.55 | 28.30 | `age - 100 * hits` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.87 | 36.11 | 18.75 | 54.77 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 23 | 43.84 | 71.00 | 89.33 | 2.37 | 30.77 | 38.63 | 17.32 | 51.72 | 62.00 | 31.46 | `if(hits, gap, age) * size / (hits * hits + 1)` |
| 19 | 44.39 | 70.99 | 89.39 | 2.39 | 29.55 | 39.52 | 20.08 | 52.54 | 58.87 | 36.20 | `gap * size / (hits + 1)` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `size` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `res` |
| 16 | 45.12 | 70.95 | 89.51 | 2.55 | 28.20 | 39.98 | 23.23 | 53.76 | 58.89 | 39.00 | `if(hits, gap, age) * size` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - hits` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `gap` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - res` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * size / (hits + 1 + gap / (age + 1))` | mean 39.90; better on D, E, I | mean 40.20 | A -0.01, B +0.32, C +0.01, D -0.75, E +0.49, F +0.27, G +0.54, H +0.47, I +0.53 |
| 26 | `age * size / (hits + 2)` | mean 40.20; better on D, H | mean 40.12 | A -0.00, B +0.21, C +0.00, D -0.76, E +0.39, F +0.20, G +0.36, H +0.34, I +0.42 |
| 27 | `age * size / (hits + 1) * (age + 1) / (res + 1)` | mean 40.00; better on D, E, I, H | mean 39.83 | A -0.01, B -0.19, C -0.01, D +0.83, E -0.88, F -0.24, G -0.28, H -0.14, I -0.49 |
| 28 | `age * min(size, 2000) / (hits + 1)` | mean 40.10; better on A, D, G | mean 40.68 | A -0.08, B +0.00, C +0.00, D +2.00, E +0.10, F +0.14, G +0.16, H +3.87, I +0.00 |
| 29 | `age * size / ((hits + 1) * (1 + gap / (res + 1)))` | mean 40.60; better on E, I | mean 40.23 | A -0.00, B +0.36, C +0.01, D -0.68, E +0.46, F +0.33, G +0.61, H +0.43, I +0.66 |
| 30 | `(age + size * 20) * size / (hits + 1)` | mean 40.20; better on D, E, F | mean 40.99 | A +0.16, B -0.06, C +0.08, D +4.25, E +0.47, F +1.03, G +0.04, H +1.88, I +1.16 |
| 31 | `min(age, 5000) * size * size / (hits + 1)` | mean 40.50; better on H, G | mean 41.37 | A +0.04, B +0.71, C +0.03, D +0.20, E +1.35, F +1.62, G +1.61, H +0.65, I +1.75 |
| 32 | `(age + 20 * size) * size / (hits * gap + hits + 1)` | mean 40.30; better on D, E | mean 41.34 | A +0.41, B -0.15, C -0.01, D +7.10, E -0.05, F +1.44, G -1.51, H +1.99, I +2.89 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 122,344, res 122,344, hits 0, size 50, gap 85,064 | age 53,906, res 54,250, hits 0, size 50, gap 3,002 |
| B | 86.75% | 36% | 24% | age 14,386, res 14,386, hits 0, size 139, gap 13,523 | age 5,959, res 6,043, hits 0, size 159, gap 4,513 |
| C | 2.32% | 10% | 9% | age 14,644, res 14,644, hits 0, size 94, gap 13,541 | age 6,210, res 6,237, hits 0, size 94, gap 5,480 |
| D | 11.33% | 4% | 1% | age 5,381, res 5,574, hits 0, size 699, gap 3,342 | age 7,297, res 13,523, hits 6, size 1,088, gap 983 |
| E | 28.78% | 57% | 18% | age 12,020, res 12,075, hits 0, size 179, gap 9,042 | age 5,736, res 6,344, hits 1, size 279, gap 126 |
| F | 11.98% | 62% | 9% | age 13,152, res 13,976, hits 0, size 592, gap 5,570 | age 2,751, res 3,332, hits 0, size 832, gap 1,281 |
| G | 51.41% | 53% | 23% | age 71,924, res 72,041, hits 0, size 43, gap 70,292 | age 19,550, res 20,108, hits 0, size 52, gap 17,380 |
| H | 50.77% | 88% | 15% | age 15,846, res 15,856, hits 0, size 44, gap 15,527 | age 8,862, res 11,160, hits 0, size 68, gap 3,730 |
| I | 21.97% | 90% | 6% | age 2,118, res 2,146, hits 0, size 102, gap 1,627 | age 647, res 748, hits 0, size 206, gap 254 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,430, res 10,430, hits 0, size 169, gap 10,430; it was requested again 72,812 requests later. Also in the sample, never requested again: age 6,670, res 6,670, hits 0, size 173, gap 6,670.
* evicted: age 24,425, res 24,425, hits 0, size 89, gap 24,425; it was requested again 355,425 requests later. Also in the sample, never requested again: age 5,902, res 5,902, hits 0, size 143, gap 5,902.
* evicted: age 17,273, res 17,273, hits 0, size 117, gap 17,273; it was requested again 1,039,510 requests later. Also in the sample, never requested again: age 1,274, res 1,274, hits 0, size 154, gap 1,274.
* evicted: age 32,180, res 32,189, hits 1, size 154, gap 9; it was requested again 183,759 requests later. Also in the sample, never requested again: age 10,514, res 10,514, hits 0, size 163, gap 10,514.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
