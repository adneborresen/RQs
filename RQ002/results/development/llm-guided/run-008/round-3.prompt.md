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
| 21 | 39.64 | 70.39 | 87.06 | 2.33 | 19.52 | 30.95 | 15.74 | 51.22 | 52.70 | 26.83 | `age * (size + 300) * age / res / (min(hits, 4) + 0.5)` |
| 17 | 39.78 | 70.43 | 87.00 | 2.33 | 19.98 | 31.55 | 15.96 | 50.90 | 52.72 | 27.16 | `age * (size + 300) / (min(hits, 8) + 0.2)` |
| 20 | 39.80 | 70.45 | 87.02 | 2.34 | 19.50 | 31.51 | 15.81 | 51.08 | 53.22 | 27.29 | `age * (size + 100) / ((min(hits, 4) + 1) * (min(hits, 4) + 1))` |
| 11 | 39.84 | 70.38 | 87.35 | 2.34 | 18.59 | 31.92 | 15.71 | 51.68 | 53.49 | 27.13 | `age * (size + 300) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.85 | 70.37 | 87.40 | 2.35 | 18.80 | 31.38 | 15.65 | 51.83 | 53.85 | 27.05 | `age * (size + 300) / (hits * (1 - age / res) + 0.5)` |
| 14 | 39.88 | 70.51 | 87.05 | 2.34 | 19.59 | 31.33 | 15.80 | 51.09 | 54.10 | 27.15 | `age * size / (min(hits, 8) + 0.2)` |
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.37 | 31.64 | 15.54 | 51.85 | 54.62 | 26.99 | `age * (size + 28) / (hits + 1)` |
| 24 | 39.94 | 70.39 | 87.26 | 2.34 | 18.40 | 32.44 | 16.35 | 51.48 | 52.67 | 28.11 | `age * (size + 300) / (min(hits, 3) + 0.4)` |
| 22 | 39.96 | 70.39 | 87.06 | 2.33 | 20.31 | 32.11 | 16.20 | 51.22 | 52.54 | 27.44 | `age * (size + 1000) / (min(hits, 8) + 0.3)` |
| 19 | 40.02 | 70.37 | 86.99 | 2.35 | 19.60 | 32.10 | 16.38 | 51.62 | 52.94 | 27.80 | `age * (size + 300) / (min(hits, 8) * min(1, 8 * gap / age) + 0.3)` |
| 16 | 40.13 | 70.50 | 87.38 | 2.35 | 19.54 | 31.71 | 15.57 | 51.86 | 55.23 | 27.07 | `size * (age + res / (hits + 1)) / (hits + 1)` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.30 | 27.29 | `(age + gap) * size / (hits + 1)` |
| 13 | 40.59 | 70.51 | 87.02 | 2.33 | 22.90 | 31.55 | 15.29 | 51.08 | 58.21 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 23 | 40.62 | 70.40 | 87.10 | 2.33 | 21.28 | 31.48 | 15.57 | 51.44 | 59.24 | 26.69 | `age * (min(size, 3000) + 100) / (hits + 0.4)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.54 | 34.08 | 17.39 | 53.20 | 56.28 | 31.03 | `age * size` |
| 12 | 41.20 | 70.51 | 87.95 | 2.37 | 18.82 | 34.33 | 17.04 | 52.93 | 56.50 | 30.34 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `size` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `gap` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - res` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 300) / (min(hits, 8) + 0.2)` | mean 39.55; better on G, E, B, H | mean 39.78 | A +0.05, B -0.35, C -0.01, D +1.39, E -0.37, F +0.25, G -0.78, H -0.77, I +0.04 |
| 18 | `age * (size + 300) / (hits * (1 - age / res) + 0.5)` | mean 39.60; better on D, E, H, G | mean 39.85 | A -0.01, B +0.05, C +0.01, D +0.22, E -0.54, F -0.06, G +0.15, H +0.36, I -0.07 |
| 19 | `age * (size + 300) / (min(hits, 8) * min(1, 8 * gap / age) + 0.3)` | mean 39.60; better on D, E, G | mean 40.02 | A -0.01, B -0.37, C +0.01, D +1.01, E +0.19, F +0.66, G -0.06, H -0.55, I +0.67 |
| 20 | `age * (size + 100) / ((min(hits, 4) + 1) * (min(hits, 4) + 1))` | mean 39.75; better on I, G, B, F | mean 39.80 | A -0.01, B -0.37, C -0.02, D +1.13, E -0.13, F +0.27, G -0.77, H -1.40, I +0.30 |
| 21 | `age * (size + 300) * age / res / (min(hits, 4) + 0.5)` | mean 39.80; better on D, E, G | mean 39.64 | A +0.01, B -0.29, C -0.01, D +0.94, E -0.96, F +0.02, G -0.46, H -0.79, I -0.30 |
| 22 | `age * (size + 1000) / (min(hits, 8) + 0.3)` | mean 39.80; better on H, G, B | mean 39.96 | A +0.01, B -0.29, C -0.01, D +1.73, E +0.19, F +0.49, G -0.46, H -0.95, I +0.31 |
| 23 | `age * (min(size, 3000) + 100) / (hits + 0.4)` | mean 39.85; better on H, E, G | mean 40.62 | A +0.02, B -0.25, C -0.01, D +2.69, E -0.44, F -0.14, G -0.24, H +5.75, I -0.44 |
| 24 | `age * (size + 300) / (min(hits, 3) + 0.4)` | mean 39.65; better on G, E, B, D | mean 39.94 | A +0.01, B -0.10, C +0.00, D -0.19, E +0.53, F +0.63, G -0.20, H -0.82, I +0.99 |

## Where rule 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 78,346, res 78,346, hits 0, size 50, gap 60,344 | age 41,411, res 41,694, hits 1, size 68, gap 838 |
| B | 86.55% | 36% | 25% | age 13,240, res 13,240, hits 0, size 140, gap 12,502 | age 6,361, res 6,426, hits 0, size 161, gap 4,463 |
| C | 2.31% | 10% | 9% | age 13,763, res 13,763, hits 0, size 94, gap 12,743 | age 6,189, res 6,230, hits 0, size 94, gap 5,129 |
| D | 11.23% | 3% | 1% | age 6,454, res 6,564, hits 0, size 699, gap 3,928 | age 9,256, res 15,750, hits 5, size 978, gap 1,016 |
| E | 28.92% | 57% | 20% | age 9,324, res 9,334, hits 0, size 191, gap 7,284 | age 4,243, res 4,468, hits 1, size 328, gap 247 |
| F | 12.25% | 62% | 13% | age 11,019, res 11,480, hits 0, size 573, gap 4,888 | age 2,758, res 3,262, hits 1, size 855, gap 964 |
| G | 50.84% | 52% | 27% | age 48,966, res 48,966, hits 0, size 43, gap 48,036 | age 20,412, res 20,912, hits 0, size 117, gap 15,082 |
| H | 48.12% | 87% | 16% | age 7,742, res 7,774, hits 0, size 44, gap 7,442 | age 5,374, res 9,355, hits 2, size 145, gap 2,177 |
| I | 22.27% | 90% | 7% | age 1,440, res 1,442, hits 0, size 136, gap 1,166 | age 654, res 752, hits 1, size 277, gap 226 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 36,706, res 40,112, hits 1, size 107, gap 3,406; it was requested again 5,694 requests later. Also in the sample, never requested again: age 3,154, res 3,154, hits 0, size 110, gap 3,154.
* evicted: age 15,974, res 15,974, hits 0, size 157, gap 15,974; it was requested again 349,842 requests later. Also in the sample, never requested again: age 7,526, res 7,526, hits 0, size 160, gap 7,526.
* evicted: age 9,748, res 9,748, hits 0, size 139, gap 9,748; it was requested again 261,531 requests later. Also in the sample, never requested again: age 3,162, res 3,162, hits 0, size 153, gap 3,162.
* evicted: age 12,846, res 12,846, hits 0, size 131, gap 12,846; it was requested again 179,614 requests later. Also in the sample, never requested again: age 17,476, res 17,497, hits 1, size 137, gap 21.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
