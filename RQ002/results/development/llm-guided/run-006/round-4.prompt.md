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
| 27 | 39.64 | 70.39 | 86.89 | 2.34 | 19.61 | 30.62 | 15.66 | 51.23 | 53.31 | 26.69 | `age * (size + 200) / (min(hits, 8 * (res - age) / age) + 0.3)` |
| 28 | 39.65 | 70.44 | 87.09 | 2.33 | 19.20 | 31.46 | 15.72 | 51.12 | 52.87 | 26.66 | `(age + 100) * (size + 200) / (min(hits, hits / 4 + 3) + 0.3)` |
| 32 | 39.69 | 70.38 | 87.07 | 2.34 | 19.39 | 30.84 | 15.61 | 51.44 | 53.40 | 26.73 | `age * (size + 200) / (min(hits, hits / 4 + 3) * (res - age) / res + 0.15)` |
| 31 | 39.70 | 70.48 | 86.80 | 2.33 | 20.40 | 31.06 | 15.84 | 50.86 | 53.00 | 26.51 | `(age + 100) * (size + 200) / (min(min(hits, hits / 4 + 3), (res - age) / 50) + 0.15)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 39.78 | 70.44 | 87.04 | 2.33 | 20.08 | 31.34 | 15.59 | 51.04 | 53.69 | 26.50 | `(age + 100) * (size + 200) / (hits + 0.3)` |
| 25 | 39.80 | 70.39 | 87.05 | 2.34 | 20.04 | 30.69 | 15.49 | 51.42 | 54.42 | 26.40 | `(age + 100) * (size + 200) / (hits * (res - age) / res + 0.15)` |
| 26 | 39.81 | 70.46 | 86.82 | 2.33 | 20.79 | 30.98 | 15.69 | 50.95 | 53.84 | 26.44 | `(age + 100) * (size + 200) / (min(hits, (res - age) / 50) + 0.2)` |
| 17 | 39.81 | 70.42 | 87.04 | 2.33 | 20.01 | 31.44 | 15.63 | 51.06 | 53.66 | 26.74 | `age * (size + 200) / (hits + 0.3)` |
| 22 | 39.82 | 70.38 | 87.26 | 2.34 | 19.23 | 31.01 | 15.56 | 51.68 | 54.09 | 26.84 | `age * (size + 200) / (hits * (res - age) / res + 0.3)` |
| 23 | 39.83 | 70.48 | 86.99 | 2.33 | 20.54 | 31.24 | 15.59 | 50.71 | 53.97 | 26.58 | `age * (size + 80) / (hits + 0.15)` |
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 19 | 39.83 | 70.42 | 87.14 | 2.34 | 18.83 | 31.97 | 16.14 | 51.21 | 52.75 | 27.70 | `age * (size + 200) / (min(hits, 4) + 0.3)` |
| 14 | 39.87 | 70.50 | 87.08 | 2.33 | 19.74 | 31.25 | 15.47 | 51.24 | 54.60 | 26.62 | `age * size / (hits + 0.3)` |
| 29 | 39.87 | 70.41 | 87.03 | 2.33 | 20.52 | 31.56 | 15.77 | 51.08 | 53.53 | 26.65 | `(age + 100) * (size + 500) / (hits + 0.3)` |
| 30 | 39.94 | 70.51 | 86.99 | 2.33 | 21.33 | 31.32 | 15.78 | 50.52 | 54.09 | 26.60 | `(age + 100) * (size + 200) / (hits + 0.1)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 21 | 40.03 | 70.41 | 87.25 | 2.35 | 18.81 | 32.28 | 16.51 | 51.51 | 52.96 | 28.16 | `age * (size + 200) / (if(gap * 8 < age, min(hits, 1), hits) + 0.3)` |
| 18 | 40.11 | 70.38 | 87.49 | 2.36 | 17.78 | 32.78 | 16.31 | 52.19 | 53.60 | 28.11 | `age * (size + 200) / (hits * gap / (age + gap) + 0.3)` |
| 16 | 40.16 | 70.59 | 87.35 | 2.36 | 19.84 | 31.39 | 15.57 | 51.95 | 55.68 | 26.66 | `(age + 1000) * size / (hits + 1)` |
| 15 | 40.25 | 70.52 | 87.45 | 2.35 | 19.91 | 32.01 | 15.64 | 51.83 | 55.28 | 27.27 | `(age + gap) * size / (hits + 1)` |
| 20 | 40.27 | 70.37 | 87.27 | 2.34 | 20.11 | 32.57 | 16.35 | 51.79 | 54.06 | 27.54 | `age * age * (size + 200) / (hits + 0.1)` |
| 13 | 40.53 | 70.36 | 87.64 | 2.35 | 19.79 | 33.10 | 16.11 | 52.28 | 55.12 | 28.03 | `age * size * res / ((hits + 1) * (hits + 1))` |
| 10 | 41.03 | 70.48 | 87.94 | 2.40 | 16.48 | 34.08 | 17.38 | 53.18 | 56.30 | 31.03 | `age * size` |
| 11 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.62 | 16.78 | 53.48 | 62.45 | 27.48 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.92 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.68 | 20.87 | 53.86 | 58.70 | 40.48 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.78 | 38.86 | 21.74 | 56.62 | 60.90 | 34.98 | `res` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.31 | 39.20 | 22.75 | 56.65 | 63.04 | 35.35 | `0` |
| 3 | 45.33 | 73.42 | 87.64 | 2.34 | 39.59 | 34.69 | 17.08 | 51.25 | 74.25 | 27.67 | `0 - hits` |
| 5 | 48.30 | 72.39 | 89.48 | 2.45 | 38.60 | 43.15 | 24.75 | 54.97 | 68.29 | 40.61 | `gap` |
| 7 | 48.67 | 75.65 | 89.38 | 2.40 | 42.20 | 39.20 | 22.55 | 54.58 | 76.72 | 35.36 | `0 - res` |
| 6 | 54.06 | 75.77 | 90.25 | 3.36 | 43.03 | 47.82 | 39.12 | 61.37 | 73.80 | 52.05 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `(age + 100) * (size + 200) / (hits * (res - age) / res + 0.15)` | mean 39.73; better on E, D, I | mean 39.80 | A -0.06, B +0.01, C +0.01, D -0.04, E -0.66, F -0.09, G +0.38, H +0.72, I -0.11 |
| 26 | `(age + 100) * (size + 200) / (min(hits, (res - age) / 50) + 0.2)` | mean 39.70; better on B, E, G | mean 39.81 | A +0.02, B -0.22, C +0.00, D +0.71, E -0.36, F +0.10, G -0.09, H +0.14, I -0.07 |
| 27 | `age * (size + 200) / (min(hits, 8 * (res - age) / age) + 0.3)` | mean 39.75; better on D, E, B | mean 39.64 | A -0.04, B -0.15, C +0.01, D -0.40, E -0.81, F +0.04, G +0.18, H -0.36, I -0.05 |
| 28 | `(age + 100) * (size + 200) / (min(hits, hits / 4 + 3) + 0.3)` | mean 39.70; better on H, D | mean 39.65 | A -0.01, B +0.05, C +0.00, D -0.88, E +0.11, F +0.14, G +0.08, H -0.82, I +0.15 |
| 29 | `(age + 100) * (size + 500) / (hits + 0.3)` | mean 39.80; better on H | mean 39.87 | A -0.03, B -0.01, C -0.00, D +0.44, E +0.21, F +0.18, G +0.04, H -0.17, I +0.15 |
| 30 | `(age + 100) * (size + 200) / (hits + 0.1)` | mean 39.77; better on G, B, E | mean 39.94 | A +0.07, B -0.05, C -0.00, D +1.25, E -0.02, F +0.19, G -0.52, H +0.39, I +0.10 |
| 31 | `(age + 100) * (size + 200) / (min(min(hits, hits / 4 + 3), (res - age) / 50) + 0.15)` | mean 39.65; better on H, D, E | mean 39.70 | A +0.04, B -0.24, C +0.00, D +0.32, E -0.28, F +0.25, G -0.17, H -0.69, I +0.01 |
| 32 | `age * (size + 200) / (min(hits, hits / 4 + 3) * (res - age) / res + 0.15)` | mean 39.70; better on H, G, D | mean 39.69 | A +0.00, B -0.18, C -0.00, D +0.16, E -0.17, F +0.05, G -0.24, H -0.69, I -0.10 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | age 121,848, res 121,848, hits 0, size 50, gap 81,582 | age 43,924, res 43,924, hits 0, size 50, gap 24,338 |
| B | 86.27% | 36% | 25% | age 14,337, res 14,340, hits 0, size 140, gap 13,855 | age 6,400, res 6,490, hits 0, size 160, gap 5,870 |
| C | 2.32% | 10% | 9% | age 14,619, res 14,622, hits 0, size 94, gap 13,770 | age 6,258, res 6,297, hits 0, size 94, gap 5,668 |
| D | 11.22% | 3% | 1% | age 7,486, res 7,601, hits 0, size 700, gap 4,726 | age 9,126, res 15,145, hits 5, size 997, gap 1,025 |
| E | 28.59% | 57% | 18% | age 11,063, res 11,100, hits 0, size 199, gap 9,200 | age 3,141, res 3,287, hits 0, size 349, gap 1,341 |
| F | 12.20% | 62% | 13% | age 11,746, res 12,182, hits 0, size 573, gap 4,847 | age 2,668, res 3,082, hits 0, size 864, gap 1,073 |
| G | 50.87% | 52% | 26% | age 52,832, res 52,854, hits 0, size 43, gap 52,134 | age 20,356, res 21,009, hits 0, size 112, gap 18,202 |
| H | 48.82% | 87% | 16% | age 9,095, res 9,112, hits 0, size 44, gap 8,765 | age 6,382, res 10,250, hits 2, size 131, gap 2,413 |
| I | 22.12% | 90% | 7% | age 1,614, res 1,622, hits 0, size 102, gap 1,306 | age 606, res 700, hits 0, size 275, gap 291 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,903, res 10,903, hits 0, size 167, gap 10,903; it was requested again 9,409 requests later. Also in the sample, never requested again: age 8,964, res 8,964, hits 0, size 178, gap 8,964.
* evicted: age 11,042, res 11,042, hits 0, size 135, gap 11,042; it was requested again 422,667 requests later. Also in the sample, never requested again: age 140,092, res 339,350, hits 12, size 144, gap 20,190.
* evicted: age 15,411, res 15,411, hits 0, size 147, gap 15,411; it was requested again 226,148 requests later. Also in the sample, never requested again: age 12,273, res 12,273, hits 0, size 160, gap 12,273.
* evicted: age 14,645, res 14,645, hits 0, size 150, gap 14,645; it was requested again 102,149 requests later. Also in the sample, never requested again: age 8,228, res 8,360, hits 1, size 150, gap 132.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
