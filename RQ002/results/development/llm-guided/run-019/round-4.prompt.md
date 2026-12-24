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
| 28 | 39.70 | 70.42 | 87.14 | 2.33 | 19.30 | 31.37 | 15.73 | 51.16 | 52.91 | 26.89 | `age * (size + 200) / (hits + 0.3) * (1 + 2 * (age * hits > 4 * res))` |
| 32 | 39.74 | 70.38 | 87.30 | 2.34 | 18.59 | 31.21 | 15.67 | 51.73 | 53.40 | 27.02 | `age * (size + 200) / (min(hits, 3 + hits / 4) * (1 - age / res) + 0.3)` |
| 27 | 39.74 | 70.38 | 87.04 | 2.34 | 19.13 | 31.23 | 15.76 | 51.48 | 53.43 | 26.86 | `age * (size + 200) / (hits + 0.3) * (10 + min(age / gap, 40))` |
| 19 | 39.75 | 70.39 | 87.09 | 2.34 | 19.17 | 31.32 | 15.74 | 51.43 | 53.43 | 26.87 | `age * (size + 200) / (hits + 0.3) * (1 + 2 * (age > 6 * gap))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 39.79 | 70.39 | 87.15 | 2.35 | 18.68 | 31.58 | 15.96 | 51.57 | 53.17 | 27.24 | `age * (size + 200) / (min(hits, 3 + hits / 4) + 0.3) * (1 + 2 * (age > 6 * gap))` |
| 20 | 39.81 | 70.38 | 87.26 | 2.34 | 19.23 | 31.01 | 15.54 | 51.67 | 54.11 | 26.78 | `age * (size + 200) / (hits * (1 - age / res) + 0.3)` |
| 17 | 39.84 | 70.44 | 86.99 | 2.33 | 20.47 | 31.38 | 15.68 | 50.84 | 53.76 | 26.69 | `age * (size + 200) / (hits + 0.2)` |
| 21 | 39.84 | 70.42 | 87.14 | 2.34 | 18.88 | 31.98 | 16.12 | 51.23 | 52.79 | 27.69 | `age * (size + 200) / (min(hits, 4) + 0.3)` |
| 12 | 39.84 | 70.40 | 87.36 | 2.34 | 18.52 | 31.84 | 15.65 | 51.69 | 53.71 | 27.09 | `age * (size + 200) / (hits + 1)` |
| 14 | 39.85 | 70.51 | 87.03 | 2.33 | 20.11 | 31.21 | 15.48 | 50.99 | 54.48 | 26.52 | `age * size / (hits + 0.2)` |
| 24 | 39.89 | 70.38 | 87.15 | 2.33 | 19.78 | 31.79 | 15.79 | 51.36 | 53.45 | 26.95 | `age * (size + 500) / (hits + 0.5)` |
| 18 | 39.90 | 70.41 | 86.98 | 2.36 | 19.46 | 31.61 | 15.88 | 51.63 | 53.65 | 27.09 | `age * (size + 100) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 29 | 39.90 | 70.38 | 87.41 | 2.35 | 18.78 | 31.36 | 15.80 | 51.97 | 53.92 | 27.11 | `age * (size + 200) / (hits * (1 - age / res) + 0.3) * (1 + 2 * (age > 6 * gap))` |
| 31 | 39.91 | 70.40 | 86.98 | 2.34 | 19.44 | 31.63 | 16.15 | 51.38 | 53.34 | 27.49 | `age * (size + 200) / (if(age > 30 * gap, min(hits, 4) / 4, hits) + 0.3)` |
| 22 | 39.96 | 70.55 | 87.09 | 2.33 | 21.51 | 31.25 | 15.74 | 50.33 | 54.30 | 26.58 | `age * (size + 50) / (hits + 0.05)` |
| 11 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (hits + 1)` |
| 23 | 40.00 | 70.53 | 87.01 | 2.33 | 21.22 | 31.17 | 15.61 | 50.97 | 54.61 | 26.56 | `(age + 1000) * (size + 200) / (hits + 0.3)` |
| 25 | 40.09 | 70.37 | 87.04 | 2.34 | 19.32 | 32.17 | 15.92 | 50.98 | 54.51 | 28.19 | `age * (size + 200) / (hits + 0.1 + 1000 / age)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.64 | 51.82 | 55.29 | 27.27 | `(age + gap) * size / (hits + 1)` |
| 13 | 40.26 | 70.36 | 87.35 | 2.34 | 20.02 | 32.11 | 15.80 | 51.94 | 55.32 | 27.12 | `age * age * size / (hits + 1) / (hits + 1)` |
| 30 | 40.28 | 70.35 | 87.09 | 2.35 | 18.75 | 32.47 | 16.44 | 51.48 | 54.23 | 29.33 | `age * (size + 200) / (min(hits, 3 + hits / 4) + 0.1 + 1000 / age) * (1 + 2 * (age > 6 * gap))` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.37 | 53.21 | 56.30 | 31.04 | `age * size` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.04 | 52.94 | 56.51 | 30.33 | `res * size / (hits + 1)` |
| 10 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.64 | 16.79 | 53.48 | 62.43 | 27.49 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.69 | 20.89 | 53.89 | 58.68 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.68 | 38.87 | 21.74 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.29 | 39.19 | 22.74 | 56.58 | 63.08 | 35.38 | `0` |
| 3 | 45.41 | 73.46 | 87.63 | 2.34 | 40.34 | 34.70 | 17.07 | 51.27 | 74.19 | 27.70 | `0 - hits` |
| 5 | 48.28 | 72.38 | 89.48 | 2.47 | 38.37 | 43.10 | 24.75 | 54.95 | 68.37 | 40.68 | `gap` |
| 7 | 48.77 | 75.72 | 89.39 | 2.40 | 42.11 | 39.37 | 22.67 | 54.67 | 76.74 | 35.82 | `0 - res` |
| 6 | 54.05 | 75.74 | 90.25 | 3.35 | 43.34 | 47.92 | 39.01 | 61.30 | 73.85 | 51.67 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 200) / (hits + 0.1 + 1000 / age)` | mean 39.70; better on D, H, G | mean 40.09 | A -0.07, B +0.06, C +0.01, D -1.15, E +0.79, F +0.24, G +0.14, H +0.76, I +1.50 |
| 26 | `age * (size + 200) / (min(hits, 3 + hits / 4) + 0.3) * (1 + 2 * (age > 6 * gap))` | mean 39.60; better on H, D | mean 39.79 | A -0.00, B +0.06, C +0.01, D -0.49, E +0.26, F +0.22, G +0.14, H -0.26, I +0.37 |
| 27 | `age * (size + 200) / (hits + 0.3) * (10 + min(age / gap, 40))` | mean 39.75; better on E, B, G | mean 39.74 | A -0.00, B -0.05, C +0.00, D -0.03, E -0.08, F +0.02, G +0.05, H -0.00, I -0.01 |
| 28 | `age * (size + 200) / (hits + 0.3) * (1 + 2 * (age * hits > 4 * res))` | mean 39.75; better on F, I, B | mean 39.70 | A +0.04, B +0.05, C -0.01, D +0.13, E +0.06, F -0.01, G -0.27, H -0.52, I +0.02 |
| 29 | `age * (size + 200) / (hits * (1 - age / res) + 0.3) * (1 + 2 * (age > 6 * gap))` | mean 39.72; better on E, B | mean 39.90 | A -0.01, B +0.32, C +0.01, D -0.39, E +0.04, F +0.06, G +0.54, H +0.49, I +0.24 |
| 30 | `age * (size + 200) / (min(hits, 3 + hits / 4) + 0.1 + 1000 / age) * (1 + 2 * (age > 6 * gap))` | mean 39.50; better on D, H, G | mean 40.28 | A -0.04, B +0.00, C +0.01, D -0.41, E +1.16, F +0.70, G +0.04, H +0.80, I +2.47 |
| 31 | `age * (size + 200) / (if(age > 30 * gap, min(hits, 4) / 4, hits) + 0.3)` | mean 39.75; better on B, H, E | mean 39.91 | A +0.01, B -0.11, C +0.01, D +0.27, E +0.31, F +0.40, G -0.05, H -0.09, I +0.63 |
| 32 | `age * (size + 200) / (min(hits, 3 + hits / 4) * (1 - age / res) + 0.3)` | mean 39.65; better on H, D | mean 39.74 | A +0.00, B +0.05, C -0.00, D -0.64, E +0.20, F +0.12, G +0.05, H -0.72, I +0.24 |

## Where rule 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 70,160, res 70,160, hits 0, size 50, gap 56,119 | age 49,209, res 49,209, hits 1, size 86, gap 728 |
| B | 86.68% | 36% | 25% | age 12,531, res 12,531, hits 0, size 140, gap 11,742 | age 6,462, res 6,590, hits 0, size 160, gap 3,412 |
| C | 2.31% | 10% | 9% | age 12,900, res 12,900, hits 0, size 94, gap 12,027 | age 5,830, res 5,891, hits 0, size 94, gap 4,518 |
| D | 11.31% | 4% | 1% | age 5,606, res 5,840, hits 0, size 697, gap 3,600 | age 9,254, res 15,726, hits 5, size 966, gap 1,004 |
| E | 29.39% | 58% | 22% | age 9,245, res 9,259, hits 0, size 185, gap 7,099 | age 7,797, res 8,728, hits 2, size 303, gap 71 |
| F | 12.31% | 62% | 13% | age 11,701, res 12,180, hits 0, size 566, gap 5,060 | age 3,068, res 3,700, hits 1, size 840, gap 892 |
| G | 50.80% | 52% | 27% | age 49,454, res 49,454, hits 0, size 43, gap 48,580 | age 21,524, res 22,178, hits 0, size 117, gap 14,532 |
| H | 48.36% | 87% | 16% | age 9,166, res 9,175, hits 0, size 44, gap 8,878 | age 7,306, res 13,552, hits 3, size 122, gap 2,158 |
| I | 22.33% | 90% | 8% | age 1,463, res 1,470, hits 0, size 102, gap 1,192 | age 751, res 870, hits 1, size 274, gap 200 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 6,912, res 6,912, hits 0, size 154, gap 6,912; it was requested again 280,185 requests later. Also in the sample, never requested again: age 4,595, res 4,595, hits 0, size 166, gap 4,595.
* evicted: age 11,700, res 11,700, hits 0, size 135, gap 11,700; it was requested again 601,650 requests later. Also in the sample, never requested again: age 3,234, res 3,234, hits 0, size 177, gap 3,234.
* evicted: age 12,931, res 12,931, hits 0, size 151, gap 12,931; it was requested again 346,728 requests later. Also in the sample, never requested again: age 34,129, res 34,147, hits 1, size 170, gap 18.
* evicted: age 12,734, res 12,734, hits 0, size 160, gap 12,734; it was requested again 156,531 requests later. Also in the sample, never requested again: age 8,945, res 8,986, hits 1, size 170, gap 41.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
