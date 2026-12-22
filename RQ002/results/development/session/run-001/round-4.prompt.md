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
| 25 | 39.73 | 70.47 | 86.92 | 2.34 | 19.67 | 30.90 | 15.71 | 51.06 | 53.69 | 26.87 | `age * (size + 32) * if(age > 50 * gap, 2, 1) / (min(hits, 15) + 0.2)` |
| 31 | 39.75 | 70.48 | 87.02 | 2.33 | 20.13 | 30.85 | 15.57 | 50.90 | 53.70 | 26.73 | `age * (size + 32) * (1 + age / res) / (min(hits, 15) + 0.2)` |
| 26 | 39.75 | 70.43 | 87.16 | 2.35 | 19.10 | 30.68 | 15.48 | 51.67 | 54.13 | 26.71 | `age * (size + 32) / (min(hits, 15) * (res - age) / res + 0.2)` |
| 19 | 39.76 | 70.48 | 87.00 | 2.33 | 19.80 | 31.14 | 15.61 | 50.90 | 53.76 | 26.80 | `age * (size + 32) / (min(hits, 15) + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.76 | 70.45 | 87.00 | 2.34 | 19.47 | 31.00 | 15.55 | 51.29 | 54.08 | 26.67 | `age * (size + 32) * if(age > 50 * gap, 2, 1) / (hits + 0.3)` |
| 30 | 39.78 | 70.43 | 87.05 | 2.34 | 18.91 | 31.47 | 15.66 | 51.01 | 53.74 | 27.44 | `age * (size + 32) / (min(hits, 15) + 0.2 + 300 / (age + 300))` |
| 12 | 39.79 | 70.48 | 87.08 | 2.33 | 19.59 | 31.33 | 15.57 | 51.03 | 54.01 | 26.66 | `age * (size + 32) * if(hits, 1, 3) / (hits + 1)` |
| 28 | 39.80 | 70.48 | 87.10 | 2.34 | 19.60 | 31.07 | 15.66 | 51.23 | 53.70 | 26.99 | `age * (size + 32) / (min(hits, 15) + 0.2) * if(age > 5 * max(gap, (res - age) / hits), 1.5, 1)` |
| 20 | 39.81 | 70.49 | 87.00 | 2.33 | 20.15 | 31.23 | 15.50 | 50.89 | 54.17 | 26.55 | `age * (size + 32) / (hits + 0.2)` |
| 17 | 39.82 | 70.43 | 87.30 | 2.35 | 18.86 | 30.83 | 15.42 | 51.84 | 54.63 | 26.75 | `age * (size + 32) / (hits * (res - age) / res + 0.33)` |
| 29 | 39.83 | 70.48 | 87.05 | 2.34 | 19.42 | 31.44 | 15.85 | 50.99 | 53.62 | 27.25 | `age * (size + 32) / (min(hits, 6) + 0.2)` |
| 23 | 39.83 | 70.46 | 87.16 | 2.34 | 19.49 | 31.13 | 15.44 | 51.42 | 54.35 | 26.68 | `age * (size + 32) / (hits * res / (res + age) + 0.25)` |
| 24 | 39.85 | 70.47 | 86.98 | 2.33 | 20.47 | 30.64 | 15.43 | 51.00 | 54.83 | 26.46 | `age * age * (size + 32) / (res * (hits + 0.3))` |
| 9 | 39.91 | 70.45 | 87.38 | 2.35 | 18.38 | 31.65 | 15.54 | 51.83 | 54.56 | 27.00 | `age * (size + 32) / (hits + 1)` |
| 27 | 39.91 | 70.59 | 87.05 | 2.35 | 19.48 | 31.23 | 15.70 | 51.04 | 54.81 | 26.92 | `age * size * (size + 1000) / (min(hits, 15) + 0.2)` |
| 18 | 39.94 | 70.43 | 87.02 | 2.36 | 19.20 | 31.58 | 15.84 | 51.76 | 54.14 | 27.09 | `age * (size + 32) / (hits * min(1, 8 * gap / age) + 0.33)` |
| 15 | 39.97 | 70.46 | 87.39 | 2.35 | 18.07 | 31.83 | 15.78 | 51.87 | 54.41 | 27.58 | `age * (size + 32) / (min(hits, 15) + 1)` |
| 13 | 40.12 | 70.47 | 87.50 | 2.36 | 18.89 | 31.95 | 15.63 | 51.99 | 55.00 | 27.34 | `max(age, gap) * (size + 32) / (hits + 1)` |
| 16 | 40.14 | 70.45 | 87.52 | 2.37 | 17.49 | 32.39 | 16.29 | 52.09 | 54.30 | 28.39 | `age * (size + 32) / if(age * (hits + 1) > 4 * res, 1, hits + 1)` |
| 11 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 32 | 40.19 | 70.63 | 86.98 | 2.33 | 22.25 | 30.84 | 15.65 | 50.78 | 55.34 | 26.92 | `(age + 3000) * (size + 32) / (min(hits, 15) + 0.2)` |
| 21 | 40.49 | 70.43 | 87.14 | 2.37 | 19.22 | 32.53 | 17.05 | 52.09 | 54.42 | 29.13 | `age * (size + 32) * if(hits * (8 * gap > age), 1 / (hits + 1), 3)` |
| 10 | 40.54 | 70.36 | 87.64 | 2.35 | 19.88 | 33.17 | 16.20 | 52.24 | 55.04 | 28.03 | `age * res * (size + 32) / ((hits + 1) * (hits + 1))` |
| 14 | 40.81 | 70.47 | 87.16 | 2.33 | 23.40 | 31.68 | 15.28 | 51.38 | 59.06 | 26.51 | `age * (size + 32) / (hits * hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `age` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - hits` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `gap` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - res` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 32) * if(age > 50 * gap, 2, 1) / (min(hits, 15) + 0.2)` | mean 39.70; better on E, D, I | mean 39.73 | A -0.02, B -0.08, C +0.01, D -0.13, E -0.24, F +0.09, G +0.16, H -0.07, I +0.06 |
| 26 | `age * (size + 32) / (min(hits, 15) * (res - age) / res + 0.2)` | mean 39.70; better on E, F, D | mean 39.75 | A -0.05, B +0.16, C +0.01, D -0.70, E -0.46, F -0.13, G +0.77, H +0.37, I -0.09 |
| 27 | `age * size * (size + 1000) / (min(hits, 15) + 0.2)` | mean 39.90; better on H, D | mean 39.91 | A +0.11, B +0.05, C +0.01, D -0.31, E +0.09, F +0.09, G +0.14, H +1.05, I +0.11 |
| 28 | `age * (size + 32) / (min(hits, 15) + 0.2) * if(age > 5 * max(gap, (res - age) / hits), 1.5, 1)` | mean 39.70; better on D, E | mean 39.80 | A -0.01, B +0.10, C +0.01, D -0.20, E -0.07, F +0.05, G +0.33, H -0.06, I +0.19 |
| 29 | `age * (size + 32) / (min(hits, 6) + 0.2)` | mean 39.80; better on D, H | mean 39.83 | A -0.00, B +0.04, C +0.01, D -0.38, E +0.30, F +0.23, G +0.09, H -0.14, I +0.45 |
| 30 | `age * (size + 32) / (min(hits, 15) + 0.2 + 300 / (age + 300))` | mean 39.72; better on D, H | mean 39.78 | A -0.05, B +0.05, C +0.01, D -0.89, E +0.32, F +0.05, G +0.11, H -0.02, I +0.64 |
| 31 | `age * (size + 32) * (1 + age / res) / (min(hits, 15) + 0.2)` | mean 39.73; better on E, B, I | mean 39.75 | A +0.00, B +0.02, C -0.00, D +0.33, E -0.29, F -0.04, G +0.00, H -0.06, I -0.08 |
| 32 | `(age + 3000) * (size + 32) / (min(hits, 15) + 0.2)` | mean 39.80; better on G, B | mean 40.19 | A +0.14, B -0.02, C -0.01, D +2.45, E -0.31, F +0.04, G -0.12, H +1.58, I +0.12 |

## Where rule 25 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 84,928, res 84,928, hits 0, size 50, gap 65,312 | age 51,116, res 52,525, hits 1, size 50, gap 890 |
| B | 86.42% | 36% | 24% | age 12,754, res 12,754, hits 0, size 140, gap 11,990 | age 6,144, res 6,259, hits 0, size 160, gap 4,198 |
| C | 2.31% | 10% | 9% | age 13,217, res 13,217, hits 0, size 94, gap 12,343 | age 5,967, res 6,011, hits 0, size 94, gap 4,566 |
| D | 11.56% | 6% | 1% | age 3,414, res 3,462, hits 0, size 693, gap 2,220 | age 9,345, res 15,611, hits 6, size 898, gap 1,012 |
| E | 28.82% | 57% | 17% | age 11,230, res 11,256, hits 0, size 192, gap 8,339 | age 5,726, res 6,410, hits 1, size 298, gap 142 |
| F | 12.27% | 62% | 10% | age 14,412, res 15,188, hits 0, size 586, gap 4,288 | age 3,498, res 4,225, hits 1, size 821, gap 898 |
| G | 50.78% | 52% | 24% | age 58,554, res 58,554, hits 0, size 43, gap 57,240 | age 20,215, res 20,684, hits 0, size 62, gap 15,424 |
| H | 49.52% | 87% | 16% | age 12,244, res 12,247, hits 0, size 44, gap 11,982 | age 9,620, res 17,075, hits 3, size 95, gap 2,977 |
| I | 22.25% | 90% | 7% | age 1,730, res 1,736, hits 0, size 102, gap 1,359 | age 870, res 1,042, hits 1, size 207, gap 198 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,824, res 8,824, hits 0, size 135, gap 8,824; it was requested again 82,740 requests later. Also in the sample, never requested again: age 64,495, res 394,460, hits 16, size 176, gap 277,787.
* evicted: age 43,909, res 44,080, hits 2, size 167, gap 166; it was requested again 295,173 requests later. Also in the sample, never requested again: age 5,739, res 5,739, hits 0, size 177, gap 5,739.
* evicted: age 10,954, res 10,954, hits 0, size 144, gap 10,954; it was requested again 432,241 requests later. Also in the sample, never requested again: age 6,124, res 6,124, hits 0, size 184, gap 6,124.
* evicted: age 7,598, res 7,598, hits 0, size 143, gap 7,598; it was requested again 155,661 requests later. Also in the sample, never requested again: age 4,614, res 4,614, hits 0, size 178, gap 4,614.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
