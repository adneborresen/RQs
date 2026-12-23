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
| 22 | 39.84 | 70.39 | 87.37 | 2.34 | 18.50 | 31.81 | 15.65 | 51.69 | 53.67 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 27 | 39.88 | 70.48 | 87.26 | 2.34 | 19.22 | 32.67 | 15.47 | 49.88 | 54.49 | 27.12 | `min(age, 20000) * (size + 200) / (hits + 1)` |
| 25 | 39.90 | 70.36 | 87.35 | 2.34 | 18.88 | 32.11 | 15.81 | 51.69 | 53.34 | 27.20 | `age * (size + 500) / (hits + 1)` |
| 12 | 40.00 | 70.48 | 87.40 | 2.35 | 18.37 | 31.67 | 15.63 | 51.98 | 55.05 | 27.02 | `age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 40.08 | 70.55 | 87.28 | 2.33 | 20.77 | 31.32 | 15.47 | 51.56 | 54.96 | 26.48 | `(age + 2000) * (size + 200) / (hits + 1)` |
| 23 | 40.19 | 70.48 | 87.79 | 2.36 | 17.44 | 32.16 | 15.89 | 52.56 | 55.45 | 27.55 | `age * size / (hits + 1) * (1 + (age > gap))` |
| 24 | 40.22 | 70.50 | 87.52 | 2.36 | 18.97 | 31.99 | 15.72 | 52.16 | 55.44 | 27.35 | `max(age, gap) * size / (hits + 1)` |
| 21 | 40.34 | 70.64 | 87.90 | 2.35 | 20.52 | 32.83 | 15.98 | 49.99 | 55.73 | 27.09 | `min(age, 8000) * size / (hits + 1)` |
| 26 | 40.66 | 70.42 | 87.06 | 2.33 | 22.84 | 31.84 | 15.53 | 51.16 | 58.12 | 26.67 | `age * (size + 200) / ((hits + 1) * (hits + 2))` |
| 20 | 40.68 | 70.48 | 87.73 | 2.38 | 16.73 | 33.42 | 17.05 | 52.77 | 55.57 | 30.03 | `age * size / (min(hits, 1) + 1)` |
| 29 | 40.71 | 70.39 | 87.75 | 2.37 | 18.31 | 34.36 | 16.93 | 52.88 | 54.42 | 29.01 | `age * (size + 200) / (hits + 1) * (1 + age / (gap + 1))` |
| 18 | 40.74 | 70.83 | 87.05 | 2.34 | 24.73 | 31.44 | 16.37 | 50.48 | 56.28 | 27.11 | `age * size / (gap * hits + 1)` |
| 32 | 40.82 | 70.43 | 87.05 | 2.33 | 23.65 | 31.82 | 15.53 | 51.09 | 58.88 | 26.64 | `age * (size + 200) / (hits * hits + hits + 1)` |
| 31 | 40.91 | 70.36 | 87.37 | 2.34 | 21.48 | 32.00 | 15.82 | 52.12 | 59.59 | 27.10 | `age * (min(size, 2000) + 200) / (hits + 1)` |
| 11 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.39 | 53.22 | 56.29 | 31.04 | `age * size` |
| 30 | 41.10 | 70.59 | 87.53 | 2.33 | 25.48 | 32.68 | 15.46 | 49.23 | 59.83 | 26.73 | `min(age, 8000) * (size + 200) / ((hits + 1) * (hits + 2))` |
| 13 | 42.18 | 70.50 | 88.20 | 2.46 | 18.04 | 36.34 | 19.02 | 54.23 | 57.02 | 33.84 | `age * age * size / (gap + 1)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.78 | 53.47 | 62.40 | 27.50 | `age / (hits + 1)` |
| 14 | 43.44 | 70.50 | 87.98 | 2.35 | 29.52 | 36.12 | 18.42 | 54.86 | 60.68 | 30.52 | `age * res / (hits + 1)` |
| 15 | 43.44 | 70.55 | 87.90 | 2.35 | 29.37 | 36.07 | 18.04 | 54.62 | 62.00 | 30.06 | `res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.09 | 60.35 | 30.89 | `age` |
| 19 | 44.25 | 70.99 | 89.38 | 2.38 | 29.27 | 39.35 | 19.90 | 52.50 | 58.79 | 35.69 | `age * size * (gap + 1) / ((age + 1) * (hits + 1))` |
| 17 | 44.38 | 71.00 | 89.38 | 2.39 | 29.54 | 39.49 | 20.08 | 52.52 | 58.84 | 36.22 | `if(hits, gap, age) * size / (hits + 1)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.67 | 20.88 | 53.87 | 58.67 | 40.47 | `size` |
| 10 | 44.61 | 70.62 | 88.17 | 2.40 | 29.05 | 39.32 | 21.46 | 56.38 | 60.13 | 33.96 | `age * age / (gap + 1)` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.66 | 38.87 | 21.74 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.29 | 39.22 | 22.74 | 56.57 | 63.03 | 35.39 | `0` |
| 3 | 45.32 | 73.44 | 87.60 | 2.34 | 39.51 | 34.68 | 17.06 | 51.27 | 74.26 | 27.70 | `0 - hits` |
| 5 | 48.24 | 72.38 | 89.49 | 2.46 | 38.08 | 43.13 | 24.70 | 54.96 | 68.29 | 40.63 | `gap` |
| 7 | 48.80 | 75.69 | 89.38 | 2.40 | 42.71 | 39.37 | 22.50 | 54.66 | 76.65 | 35.88 | `0 - res` |
| 16 | 50.30 | 75.53 | 87.96 | 2.35 | 70.03 | 38.03 | 18.02 | 54.94 | 77.71 | 28.11 | `age - hits * size` |
| 6 | 54.02 | 75.82 | 90.24 | 3.36 | 43.09 | 47.71 | 39.24 | 61.14 | 73.76 | 51.81 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 500) / (hits + 1)` | mean 39.85; better on H, I | mean 39.90 | A -0.03, B -0.02, C -0.01, D +0.38, E +0.30, F +0.16, G -0.00, H -0.33, I +0.10 |
| 26 | `age * (size + 200) / ((hits + 1) * (hits + 2))` | mean 39.70; better on E, F, I | mean 40.66 | A +0.03, B -0.30, C -0.01, D +4.34, E +0.03, F -0.13, G -0.53, H +4.45, I -0.44 |
| 27 | `min(age, 20000) * (size + 200) / (hits + 1)` | mean 39.70; better on B, G, H | mean 39.88 | A +0.08, B -0.10, C -0.00, D +0.72, E +0.87, F -0.19, G -1.81, H +0.82, I +0.01 |
| 28 | `(age + 2000) * (size + 200) / (hits + 1)` | mean 39.80; better on D, H | mean 40.08 | A +0.16, B -0.08, C -0.01, D +2.27, E -0.49, F -0.18, G -0.13, H +1.29, I -0.63 |
| 29 | `age * (size + 200) / (hits + 1) * (1 + age / (gap + 1))` | mean 40.05; better on E, F, I | mean 40.71 | A -0.01, B +0.38, C +0.03, D -0.19, E +2.55, F +1.27, G +1.19, H +0.75, I +1.91 |
| 30 | `min(age, 8000) * (size + 200) / ((hits + 1) * (hits + 2))` | mean 39.55; better on B, E, H | mean 41.10 | A -0.05, B -0.37, C -0.02, D +4.96, E -0.15, F -0.53, G -0.76, H +4.10, I -0.36 |
| 31 | `age * (min(size, 2000) + 200) / (hits + 1)` | mean 39.90; better on G, H | mean 40.91 | A -0.03, B +0.00, C -0.00, D +2.98, E +0.20, F +0.17, G +0.43, H +5.92, I +0.00 |
| 32 | `age * (size + 200) / (hits * hits + hits + 1)` | mean 39.70; better on E, D | mean 40.82 | A +0.03, B -0.32, C -0.01, D +5.15, E +0.01, F -0.12, G -0.60, H +5.21, I -0.46 |

## Where rule 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 107,209, res 107,209, hits 0, size 50, gap 76,121 | age 45,621, res 45,621, hits 0, size 86, gap 4,429 |
| B | 86.92% | 36% | 25% | age 15,237, res 15,237, hits 0, size 140, gap 14,442 | age 6,692, res 6,819, hits 0, size 160, gap 5,226 |
| C | 2.32% | 10% | 9% | age 15,202, res 15,206, hits 0, size 94, gap 14,208 | age 6,608, res 6,638, hits 0, size 94, gap 5,879 |
| D | 11.29% | 4% | 1% | age 7,844, res 8,226, hits 0, size 700, gap 4,744 | age 8,869, res 15,285, hits 7, size 1,012, gap 984 |
| E | 29.86% | 59% | 23% | age 11,652, res 11,771, hits 0, size 190, gap 9,098 | age 6,579, res 7,061, hits 1, size 303, gap 109 |
| F | 12.35% | 63% | 14% | age 13,514, res 14,388, hits 0, size 588, gap 6,297 | age 2,764, res 3,187, hits 0, size 872, gap 1,180 |
| G | 51.21% | 52% | 27% | age 55,839, res 55,882, hits 0, size 43, gap 54,704 | age 21,212, res 21,620, hits 0, size 114, gap 18,012 |
| H | 49.18% | 87% | 16% | age 12,474, res 12,500, hits 0, size 44, gap 12,168 | age 8,051, res 10,998, hits 2, size 95, gap 2,954 |
| I | 22.48% | 90% | 8% | age 1,940, res 1,969, hits 0, size 127, gap 1,579 | age 678, res 761, hits 0, size 242, gap 276 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 27,809, res 27,809, hits 0, size 90, gap 27,809; it was requested again 297,070 requests later. Also in the sample, never requested again: age 4,018, res 4,018, hits 0, size 131, gap 4,018.
* evicted: age 14,678, res 14,678, hits 0, size 139, gap 14,678; it was requested again 50,902 requests later. Also in the sample, never requested again: age 8,385, res 8,385, hits 0, size 154, gap 8,385.
* evicted: age 8,882, res 8,882, hits 0, size 149, gap 8,882; it was requested again 1,178,434 requests later. Also in the sample, never requested again: age 41,677, res 208,321, hits 14, size 163, gap 26,829.
* evicted: age 12,533, res 12,533, hits 0, size 150, gap 12,533; it was requested again 242,349 requests later. Also in the sample, never requested again: age 6,067, res 6,067, hits 0, size 156, gap 6,067.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
