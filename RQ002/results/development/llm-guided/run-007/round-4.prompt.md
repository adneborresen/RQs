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
| 30 | 39.73 | 70.41 | 87.06 | 2.33 | 19.48 | 31.57 | 15.85 | 51.12 | 52.74 | 27.06 | `age * (size + 300) / (min(hits, 6 + hits / 8) + 0.3)` |
| 28 | 39.74 | 70.37 | 87.06 | 2.34 | 18.21 | 31.86 | 15.79 | 51.12 | 53.38 | 27.53 | `age * (size + 300) / (min(hits, 20) + if(age < 1500, 1, 0.3))` |
| 24 | 39.76 | 70.41 | 87.04 | 2.33 | 19.86 | 31.42 | 15.78 | 51.06 | 52.97 | 26.94 | `age * (size + 300) / (min(hits, 20) + 0.3)` |
| 26 | 39.76 | 70.43 | 87.16 | 2.34 | 18.97 | 31.41 | 15.62 | 51.37 | 53.54 | 27.03 | `age * (size + 100) / (min(hits, 20) + 0.5)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 39.79 | 70.38 | 87.19 | 2.34 | 18.80 | 31.57 | 15.94 | 51.56 | 53.02 | 27.31 | `age * (size + 300) / (min(hits, 20) + 0.3) * (1 + (age > 4 * gap) * 2)` |
| 19 | 39.79 | 70.37 | 87.19 | 2.34 | 19.02 | 31.53 | 15.79 | 51.56 | 53.34 | 26.98 | `age * (size + 300) / (hits + 0.3) * (1 + (age > 4 * gap) * 2)` |
| 18 | 39.79 | 70.43 | 87.16 | 2.33 | 19.21 | 31.46 | 15.53 | 51.37 | 53.87 | 26.77 | `age * (size + 100) / (hits + 0.5)` |
| 21 | 39.81 | 70.37 | 87.33 | 2.34 | 18.76 | 31.73 | 15.75 | 51.70 | 53.21 | 27.06 | `age * (size + 300) / (hits + 0.3) * (1 + (age * hits > 3 * (res - age)) * 2)` |
| 17 | 39.85 | 70.41 | 87.04 | 2.33 | 20.15 | 31.53 | 15.71 | 51.06 | 53.64 | 26.77 | `age * (size + 300) / (hits + 0.3)` |
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 14 | 39.85 | 70.50 | 87.03 | 2.33 | 20.13 | 31.18 | 15.48 | 51.02 | 54.47 | 26.53 | `age * size / (hits + 0.2)` |
| 27 | 39.87 | 70.40 | 87.19 | 2.34 | 19.02 | 32.02 | 16.23 | 51.33 | 52.55 | 27.72 | `age * (size + 300) / (min(hits, 2 + 20 * gap / age) + 0.3)` |
| 20 | 39.93 | 70.37 | 86.97 | 2.35 | 19.77 | 31.86 | 16.05 | 51.57 | 53.27 | 27.17 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 29 | 39.96 | 70.40 | 87.32 | 2.34 | 18.57 | 32.46 | 16.48 | 51.46 | 52.36 | 28.21 | `age * (size + 300) / (min(hits, if(age * hits > 3 * (res - age), 2, 20)) + 0.3)` |
| 25 | 39.96 | 70.40 | 87.27 | 2.34 | 18.72 | 32.36 | 16.42 | 51.41 | 52.56 | 28.11 | `age * (size + 300) / (min(hits, if(age > 4 * gap, 2, 20)) + 0.3)` |
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (hits + 1)` |
| 31 | 39.99 | 70.39 | 87.29 | 2.35 | 17.33 | 32.57 | 16.32 | 51.48 | 53.38 | 28.84 | `age * (size + 100) / (min(hits, if(age > 4 * gap, 2, 20)) + if(age < 1500, 1, 0.3))` |
| 23 | 40.13 | 70.40 | 87.03 | 2.33 | 20.70 | 31.60 | 15.75 | 51.13 | 55.41 | 26.79 | `age * (size + 300) / (size + 20000) / (hits + 0.3)` |
| 22 | 40.17 | 70.55 | 86.97 | 2.33 | 22.16 | 31.19 | 15.69 | 50.91 | 55.05 | 26.67 | `(age + 2000) * (size + 300) / (hits + 0.3)` |
| 13 | 40.26 | 70.52 | 87.45 | 2.35 | 19.93 | 32.03 | 15.64 | 51.84 | 55.31 | 27.28 | `(age + gap) * size / (hits + 1)` |
| 12 | 40.60 | 70.51 | 87.03 | 2.33 | 22.92 | 31.58 | 15.31 | 51.08 | 58.22 | 26.41 | `age * size / ((hits + 1) * (hits + 1))` |
| 16 | 41.01 | 70.36 | 87.34 | 2.34 | 21.23 | 32.33 | 16.14 | 52.21 | 59.63 | 27.48 | `age / (hits + 1) * (1 + (size > 1000) * 4)` |
| 15 | 41.04 | 70.36 | 87.99 | 2.36 | 18.51 | 34.41 | 17.18 | 53.04 | 55.16 | 30.40 | `age * res * size / (hits + 1)` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.81 | 34.33 | 17.05 | 52.93 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.64 | 37.69 | 20.88 | 53.89 | 58.68 | 40.51 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.73 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.50 | 27.33 | 39.18 | 22.75 | 56.60 | 63.08 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.64 | 2.34 | 39.91 | 34.65 | 17.08 | 51.22 | 74.19 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.38 | 89.48 | 2.45 | 37.98 | 43.11 | 24.74 | 54.96 | 68.31 | 40.68 | `gap` |
| 7 | 48.69 | 75.68 | 89.36 | 2.40 | 42.16 | 39.22 | 22.60 | 54.61 | 76.70 | 35.44 | `0 - res` |
| 6 | 54.13 | 75.82 | 90.25 | 3.35 | 43.28 | 47.78 | 39.48 | 61.39 | 73.82 | 51.97 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 300) / (min(hits, if(age > 4 * gap, 2, 20)) + 0.3)` | mean 39.60; better on D, H, E | mean 39.96 | A -0.01, B +0.23, C +0.01, D -1.14, E +0.94, F +0.64, G +0.35, H -0.41, I +1.17 |
| 26 | `age * (size + 100) / (min(hits, 20) + 0.5)` | mean 39.68; better on D, F, I | mean 39.76 | A +0.02, B +0.13, C +0.01, D -0.90, E -0.01, F -0.16, G +0.31, H +0.57, I +0.09 |
| 27 | `age * (size + 300) / (min(hits, 2 + 20 * gap / age) + 0.3)` | mean 39.63; better on D, H | mean 39.87 | A -0.01, B +0.15, C +0.01, D -0.84, E +0.60, F +0.45, G +0.27, H -0.41, I +0.78 |
| 28 | `age * (size + 300) / (min(hits, 20) + if(age < 1500, 1, 0.3))` | mean 39.67; better on D, H | mean 39.74 | A -0.04, B +0.02, C +0.01, D -1.65, E +0.44, F +0.01, G +0.06, H +0.42, I +0.59 |
| 29 | `age * (size + 300) / (min(hits, if(age * hits > 3 * (res - age), 2, 20)) + 0.3)` | mean 39.60; better on D, H | mean 39.96 | A -0.01, B +0.28, C +0.02, D -1.29, E +1.04, F +0.70, G +0.40, H -0.61, I +1.27 |
| 30 | `age * (size + 300) / (min(hits, 6 + hits / 8) + 0.3)` | mean 39.72; better on H, D, I | mean 39.73 | A -0.00, B +0.02, C -0.00, D -0.38, E +0.15, F +0.07, G +0.06, H -0.23, I +0.12 |
| 31 | `age * (size + 100) / (min(hits, if(age > 4 * gap, 2, 20)) + if(age < 1500, 1, 0.3))` | mean 39.55; better on D, H, F | mean 39.99 | A -0.02, B +0.26, C +0.02, D -2.54, E +1.15, F +0.54, G +0.42, H +0.42, I +1.90 |
| 32 | `age * (size + 300) / (min(hits, 20) + 0.3) * (1 + (age > 4 * gap) * 2)` | mean 39.68; better on D, H | mean 39.79 | A -0.04, B +0.15, C +0.01, D -1.06, E +0.15, F +0.16, G +0.50, H +0.05, I +0.37 |

## Where rule 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 61,968, res 61,968, hits 0, size 50, gap 51,564 | age 40,230, res 40,230, hits 1, size 50, gap 588 |
| B | 86.58% | 36% | 25% | age 12,764, res 12,764, hits 0, size 140, gap 12,124 | age 6,898, res 7,023, hits 0, size 159, gap 3,750 |
| C | 2.31% | 10% | 9% | age 13,252, res 13,252, hits 0, size 94, gap 12,302 | age 6,041, res 6,137, hits 0, size 94, gap 4,614 |
| D | 11.39% | 4% | 1% | age 4,534, res 4,608, hits 0, size 693, gap 3,072 | age 10,300, res 16,484, hits 6, size 906, gap 995 |
| E | 29.56% | 58% | 23% | age 8,823, res 8,842, hits 0, size 197, gap 6,678 | age 6,779, res 7,670, hits 1, size 322, gap 73 |
| F | 12.41% | 63% | 13% | age 11,170, res 11,504, hits 0, size 553, gap 4,741 | age 3,126, res 3,759, hits 1, size 840, gap 850 |
| G | 50.72% | 52% | 28% | age 48,984, res 48,984, hits 0, size 43, gap 47,951 | age 22,124, res 22,610, hits 0, size 119, gap 15,148 |
| H | 48.15% | 87% | 17% | age 7,708, res 7,732, hits 0, size 44, gap 7,466 | age 7,418, res 17,250, hits 3, size 146, gap 1,935 |
| I | 22.47% | 90% | 8% | age 1,425, res 1,434, hits 0, size 102, gap 1,152 | age 754, res 918, hits 1, size 276, gap 188 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,407, res 17,407, hits 0, size 100, gap 17,407; it was requested again 141,758 requests later. Also in the sample, never requested again: age 12,582, res 12,582, hits 0, size 158, gap 12,582.
* evicted: age 11,476, res 11,476, hits 0, size 97, gap 11,476; it was requested again 318,068 requests later. Also in the sample, never requested again: age 25,142, res 39,834, hits 2, size 170, gap 14,676.
* evicted: age 10,160, res 10,160, hits 0, size 155, gap 10,160; it was requested again 148,643 requests later. Also in the sample, never requested again: age 5,171, res 5,171, hits 0, size 155, gap 5,171.
* evicted: age 12,045, res 12,045, hits 0, size 135, gap 12,045; it was requested again 264,824 requests later. Also in the sample, never requested again: age 154,298, res 154,412, hits 12, size 160, gap 64.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
