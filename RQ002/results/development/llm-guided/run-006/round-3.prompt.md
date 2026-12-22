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
| 24 | 39.78 | 70.44 | 87.04 | 2.33 | 20.08 | 31.34 | 15.59 | 51.04 | 53.69 | 26.50 | `(age + 100) * (size + 200) / (hits + 0.3)` |
| 17 | 39.81 | 70.42 | 87.04 | 2.33 | 20.01 | 31.44 | 15.63 | 51.06 | 53.66 | 26.74 | `age * (size + 200) / (hits + 0.3)` |
| 22 | 39.82 | 70.38 | 87.26 | 2.34 | 19.23 | 31.01 | 15.56 | 51.68 | 54.09 | 26.84 | `age * (size + 200) / (hits * (res - age) / res + 0.3)` |
| 23 | 39.83 | 70.48 | 86.99 | 2.33 | 20.54 | 31.24 | 15.59 | 50.71 | 53.97 | 26.58 | `age * (size + 80) / (hits + 0.15)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 19 | 39.83 | 70.42 | 87.14 | 2.34 | 18.83 | 31.97 | 16.14 | 51.21 | 52.75 | 27.70 | `age * (size + 200) / (min(hits, 4) + 0.3)` |
| 14 | 39.87 | 70.50 | 87.08 | 2.33 | 19.74 | 31.25 | 15.47 | 51.24 | 54.60 | 26.62 | `age * size / (hits + 0.3)` |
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
| 17 | `age * (size + 200) / (hits + 0.3)` | mean 39.70; better on B, E, G, I | mean 39.81 | A +0.03, B -0.32, C -0.01, D +1.50, E -0.39, F -0.03, G -0.61, H +0.01, I -0.36 |
| 18 | `age * (size + 200) / (hits * gap / (age + gap) + 0.3)` | mean 39.60; better on D, E, H | mean 40.11 | A -0.02, B +0.13, C +0.02, D -0.73, E +0.96, F +0.65, G +0.52, H -0.06, I +1.01 |
| 19 | `age * (size + 200) / (min(hits, 4) + 0.3)` | mean 39.70; better on D, E, H | mean 39.83 | A +0.03, B -0.22, C -0.00, D +0.32, E +0.14, F +0.49, G -0.45, H -0.90, I +0.61 |
| 20 | `age * age * (size + 200) / (hits + 0.1)` | mean 40.00; better on H, E, I | mean 40.27 | A -0.03, B -0.10, C -0.01, D +1.60, E +0.75, F +0.70, G +0.12, H +0.40, I +0.44 |
| 21 | `age * (size + 200) / (if(gap * 8 < age, min(hits, 1), hits) + 0.3)` | mean 39.60; better on D, E, H | mean 40.03 | A +0.01, B -0.11, C +0.00, D +0.30, E +0.46, F +0.86, G -0.15, H -0.70, I +1.06 |
| 22 | `age * (size + 200) / (hits * (res - age) / res + 0.3)` | mean 39.65; better on E, G, D | mean 39.82 | A -0.02, B -0.11, C -0.00, D +0.72, E -0.82, F -0.09, G +0.01, H +0.43, I -0.26 |
| 23 | `age * (size + 80) / (hits + 0.15)` | mean 39.75; better on H, G, B | mean 39.83 | A -0.02, B -0.09, C -0.01, D +0.80, E -0.01, F +0.12, G -0.53, H -0.63, I -0.03 |
| 24 | `(age + 100) * (size + 200) / (hits + 0.3)` | mean 39.70; better on I, E, G | mean 39.78 | A +0.05, B -0.33, C -0.01, D +1.57, E -0.48, F -0.07, G -0.63, H +0.04, I -0.59 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 66,653, res 66,653, hits 0, size 50, gap 54,112 | age 50,167, res 50,942, hits 1, size 50, gap 531 |
| B | 86.55% | 36% | 25% | age 12,505, res 12,505, hits 0, size 140, gap 11,757 | age 6,643, res 6,752, hits 0, size 160, gap 3,670 |
| C | 2.31% | 10% | 9% | age 13,185, res 13,185, hits 0, size 94, gap 12,175 | age 5,926, res 5,980, hits 0, size 94, gap 4,336 |
| D | 11.55% | 6% | 1% | age 3,004, res 3,062, hits 0, size 676, gap 1,923 | age 9,634, res 16,657, hits 7, size 880, gap 978 |
| E | 29.45% | 58% | 23% | age 8,255, res 8,274, hits 0, size 186, gap 6,298 | age 12,240, res 13,843, hits 2, size 297, gap 49 |
| F | 12.19% | 62% | 12% | age 11,110, res 11,520, hits 0, size 561, gap 5,094 | age 3,100, res 3,749, hits 1, size 820, gap 880 |
| G | 50.70% | 52% | 27% | age 51,309, res 51,309, hits 0, size 43, gap 50,112 | age 22,080, res 22,566, hits 0, size 117, gap 15,210 |
| H | 49.19% | 87% | 17% | age 8,260, res 8,284, hits 0, size 44, gap 7,931 | age 13,711, res 33,504, hits 6, size 144, gap 1,917 |
| I | 22.05% | 90% | 7% | age 1,418, res 1,422, hits 0, size 102, gap 1,150 | age 818, res 982, hits 1, size 241, gap 176 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,677, res 15,677, hits 0, size 90, gap 15,677; it was requested again 312,003 requests later. Also in the sample, never requested again: age 5,214, res 5,214, hits 0, size 167, gap 5,214.
* evicted: age 17,549, res 17,549, hits 0, size 150, gap 17,549; it was requested again 285,553 requests later. Also in the sample, never requested again: age 16,304, res 16,310, hits 1, size 160, gap 6.
* evicted: age 9,331, res 9,331, hits 0, size 99, gap 9,331; it was requested again 378,544 requests later. Also in the sample, never requested again: age 18,839, res 18,843, hits 1, size 139, gap 4.
* evicted: age 11,416, res 11,416, hits 0, size 44, gap 11,416; it was requested again 60,190 requests later. Also in the sample, never requested again: age 3,602, res 3,602, hits 0, size 153, gap 3,602.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
