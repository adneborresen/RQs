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
| 26 | 39.70 | 70.38 | 86.94 | 2.34 | 18.78 | 31.52 | 15.80 | 51.01 | 53.33 | 27.19 | `age * (size + 200) * if(hits, if(age > gap * 100, 2, 1), min(4, 1 + age / 2000)) / (hits + 1)` |
| 24 | 39.70 | 70.37 | 87.14 | 2.34 | 18.30 | 31.35 | 15.70 | 51.29 | 53.62 | 27.24 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / res + 1)` |
| 28 | 39.72 | 70.37 | 87.21 | 2.34 | 18.05 | 31.46 | 15.73 | 51.39 | 53.60 | 27.35 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / (res + age) + 1)` |
| 21 | 39.73 | 70.40 | 87.08 | 2.33 | 18.90 | 31.75 | 15.72 | 50.88 | 53.43 | 27.05 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 31 | 39.74 | 70.37 | 87.16 | 2.35 | 18.16 | 31.91 | 16.03 | 51.37 | 52.92 | 27.36 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * min(1, (gap * 2 + 1000) / age) + 1)` |
| 29 | 39.74 | 70.38 | 87.14 | 2.33 | 18.64 | 31.62 | 15.71 | 51.12 | 53.48 | 27.23 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age / 2) / res + 1)` |
| 27 | 39.75 | 70.37 | 87.32 | 2.34 | 17.96 | 31.54 | 15.76 | 51.66 | 53.60 | 27.16 | `age * (size + 200) * if(hits, 1, 2) * max(1, min(2, age / 1500)) / (hits * (res - age) / res + 1)` |
| 19 | 39.76 | 70.43 | 86.90 | 2.33 | 19.98 | 31.19 | 15.85 | 50.92 | 53.36 | 26.85 | `age * (size + 200) * if(hits, if(age > gap * 100, 2, 1), 4) / (hits + 1)` |
| 32 | 39.76 | 70.43 | 87.05 | 2.33 | 19.66 | 31.54 | 15.76 | 50.81 | 53.41 | 26.89 | `age * (size + 200) * if(hits, 1, min(2, 1 + age / 2000)) / ((hits + 1) * min(hits + 1, 2))` |
| 20 | 39.80 | 70.42 | 87.03 | 2.33 | 19.97 | 31.43 | 15.64 | 51.04 | 53.57 | 26.73 | `age * (size + 200) / ((hits + 1) * min(hits + 1, 3))` |
| 18 | 39.80 | 70.40 | 87.27 | 2.35 | 19.08 | 30.88 | 15.47 | 51.72 | 54.25 | 26.75 | `age * (size + 100) / (hits * (res - age) / res + 0.3)` |
| 17 | 39.80 | 70.45 | 87.05 | 2.33 | 20.11 | 31.45 | 15.79 | 50.78 | 53.46 | 26.77 | `age * (size + 200) * if(hits, 1, 4) / (hits + 1)` |
| 25 | 39.81 | 70.35 | 87.23 | 2.35 | 18.13 | 31.39 | 15.65 | 51.66 | 54.19 | 27.31 | `age * (size + 200) / (hits * (res - age) / res + max(0.25, 1 - age / 4000))` |
| 15 | 39.83 | 70.51 | 87.08 | 2.33 | 19.76 | 31.29 | 15.58 | 50.93 | 54.31 | 26.68 | `age * size * if(hits, 1, 4) / (hits + 1)` |
| 12 | 39.83 | 70.39 | 87.36 | 2.34 | 18.50 | 31.84 | 15.65 | 51.67 | 53.64 | 27.08 | `age * (size + 200) / (hits + 1)` |
| 23 | 39.86 | 70.39 | 87.12 | 2.33 | 19.74 | 31.83 | 15.88 | 51.25 | 53.24 | 26.99 | `age * (size + 500) * if(hits, 1, 2) / (hits + 1)` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.96 | 32.02 | 15.61 | 51.63 | 54.70 | 27.24 | `(age + gap) * (size + 50) / (hits + 1)` |
| 22 | 40.25 | 70.40 | 87.06 | 2.33 | 21.35 | 31.74 | 15.83 | 51.18 | 55.54 | 26.80 | `age * age * size * if(hits, 1, 8) / ((hits + 1) * (hits + 1))` |
| 30 | 40.47 | 70.36 | 87.14 | 2.34 | 19.85 | 31.43 | 15.74 | 51.61 | 58.52 | 27.24 | `age * (min(size, 4000) + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / res + 1)` |
| 13 | 40.58 | 70.51 | 87.02 | 2.33 | 22.83 | 31.51 | 15.29 | 51.08 | 58.26 | 26.42 | `age * size / ((hits + 1) * (hits + 1))` |
| 16 | 41.02 | 70.51 | 88.01 | 2.38 | 17.15 | 33.80 | 17.16 | 53.14 | 56.42 | 30.62 | `size * (age + 4 * res / (hits + 1))` |
| 10 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.37 | 53.21 | 56.28 | 31.04 | `age * size` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.03 | 52.93 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.67 | 20.87 | 53.85 | 58.72 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.75 | 38.87 | 21.74 | 56.62 | 60.90 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.19 | 22.74 | 56.57 | 63.04 | 35.37 | `0` |
| 3 | 45.36 | 73.46 | 87.61 | 2.34 | 39.92 | 34.68 | 17.07 | 51.26 | 74.20 | 27.76 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.49 | 2.46 | 38.38 | 43.13 | 24.70 | 54.97 | 68.33 | 40.67 | `gap` |
| 7 | 48.71 | 75.62 | 89.40 | 2.39 | 42.60 | 39.26 | 22.47 | 54.43 | 76.64 | 35.59 | `0 - res` |
| 6 | 54.03 | 75.76 | 90.25 | 3.36 | 43.14 | 47.67 | 39.05 | 61.37 | 73.83 | 51.85 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 200) / (hits * (res - age) / res + max(0.25, 1 - age / 4000))` | mean 39.68; better on E, D, F | mean 39.81 | A -0.02, B +0.09, C +0.01, D -0.16, E +0.04, F -0.05, G +0.36, H +0.58, I +0.07 |
| 26 | `age * (size + 200) * if(hits, if(age > gap * 100, 2, 1), min(4, 1 + age / 2000)) / (hits + 1)` | mean 39.68; better on E, B, D | mean 39.70 | A -0.01, B -0.13, C +0.01, D -0.12, E -0.23, F +0.08, G +0.14, H -0.10, I +0.14 |
| 27 | `age * (size + 200) * if(hits, 1, 2) * max(1, min(2, age / 1500)) / (hits * (res - age) / res + 1)` | mean 39.63; better on D, I, E | mean 39.75 | A -0.00, B +0.18, C +0.01, D -0.34, E +0.19, F +0.06, G +0.36, H -0.01, I -0.08 |
| 28 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / (res + age) + 1)` | mean 39.70; better on D, E | mean 39.72 | A +0.00, B +0.07, C +0.00, D -0.25, E +0.11, F +0.03, G +0.09, H -0.02, I +0.11 |
| 29 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age / 2) / res + 1)` | mean 39.67; better on G, H, I | mean 39.74 | A +0.02, B -0.00, C -0.00, D +0.35, E +0.26, F +0.01, G -0.18, H -0.14, I -0.01 |
| 30 | `age * (min(size, 4000) + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * (res - age) / res + 1)` | mean 39.70; better on H | mean 40.47 | A -0.00, B +0.00, C +0.00, D +1.56, E +0.08, F +0.04, G +0.31, H +4.90, I +0.00 |
| 31 | `age * (size + 200) * if(hits, 1, min(4, 1 + age / 2000)) / (hits * min(1, (gap * 2 + 1000) / age) + 1)` | mean 39.62; better on D, I, H | mean 39.74 | A +0.00, B +0.02, C +0.01, D -0.13, E +0.56, F +0.33, G +0.08, H -0.70, I +0.12 |
| 32 | `age * (size + 200) * if(hits, 1, min(2, 1 + age / 2000)) / ((hits + 1) * min(hits + 1, 2))` | mean 39.73; better on I, E, B | mean 39.76 | A +0.03, B -0.02, C -0.00, D +0.76, E -0.21, F +0.04, G -0.06, H -0.01, I -0.16 |

## Where rule 26 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 64,440, res 64,440, hits 0, size 50, gap 54,812 | age 55,187, res 55,588, hits 1, size 50, gap 445 |
| B | 86.39% | 36% | 25% | age 12,130, res 12,130, hits 0, size 140, gap 11,364 | age 6,552, res 6,664, hits 0, size 161, gap 3,880 |
| C | 2.31% | 10% | 9% | age 12,476, res 12,476, hits 0, size 94, gap 11,528 | age 5,836, res 5,866, hits 0, size 94, gap 4,267 |
| D | 11.32% | 4% | 1% | age 5,225, res 5,342, hits 0, size 694, gap 3,429 | age 9,984, res 16,928, hits 6, size 879, gap 1,008 |
| E | 29.58% | 58% | 23% | age 8,195, res 8,210, hits 0, size 192, gap 6,478 | age 5,572, res 6,146, hits 1, size 324, gap 154 |
| F | 12.46% | 63% | 14% | age 10,200, res 10,476, hits 0, size 590, gap 4,380 | age 2,794, res 3,228, hits 1, size 879, gap 900 |
| G | 50.63% | 51% | 27% | age 45,752, res 45,752, hits 0, size 43, gap 44,830 | age 21,023, res 21,561, hits 0, size 118, gap 13,870 |
| H | 48.56% | 87% | 17% | age 6,635, res 6,652, hits 0, size 44, gap 6,433 | age 7,150, res 17,952, hits 4, size 152, gap 1,983 |
| I | 22.57% | 90% | 8% | age 1,701, res 1,710, hits 0, size 102, gap 1,398 | age 627, res 707, hits 0, size 275, gap 279 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 48,422, res 48,456, hits 1, size 154, gap 34; it was requested again 38,226 requests later. Also in the sample, never requested again: age 64,284, res 90,032, hits 2, size 154, gap 15,147.
* evicted: age 10,168, res 10,168, hits 0, size 107, gap 10,168; it was requested again 332,925 requests later. Also in the sample, never requested again: age 4,852, res 4,852, hits 0, size 152, gap 4,852.
* evicted: age 38,423, res 38,434, hits 1, size 124, gap 11; it was requested again 176,996 requests later. Also in the sample, never requested again: age 7,114, res 7,114, hits 0, size 158, gap 7,114.
* evicted: age 45,589, res 45,803, hits 1, size 130, gap 214; it was requested again 60,125 requests later. Also in the sample, never requested again: age 3,956, res 3,956, hits 0, size 159, gap 3,956.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
