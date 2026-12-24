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
| 25 | 39.68 | 70.39 | 87.05 | 2.34 | 18.79 | 31.18 | 15.52 | 51.06 | 53.88 | 26.90 | `age * (size + 100) * if(hits, age / res + 0.3, if(age > 1500, 3, 1)) / (hits + 1)` |
| 30 | 39.70 | 70.40 | 87.11 | 2.34 | 18.64 | 31.23 | 15.58 | 51.29 | 53.87 | 26.84 | `age * (size + 100) * if(hits, age / res + 0.3, 2) * if(age > 1500, 2, 1) / (hits + 1)` |
| 28 | 39.72 | 70.40 | 86.94 | 2.34 | 18.22 | 31.58 | 16.04 | 51.04 | 53.10 | 27.77 | `age * (size + 100) * if(hits, 1 + (gap * 30 < age), if(age > 1500, 4, 1.5)) / (min(hits, 8) + 1)` |
| 27 | 39.73 | 70.42 | 87.08 | 2.34 | 18.76 | 31.74 | 15.97 | 50.87 | 52.83 | 27.53 | `age * (size + 150) * if(hits, 1, if(age > 1500, 4, 2)) / (min(hits, 8) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.74 | 70.40 | 87.10 | 2.34 | 17.90 | 31.96 | 15.93 | 50.91 | 53.11 | 27.95 | `age * (size + 100) * if(hits, 1, if(age > 1500, 4, 1)) / (min(hits, 8) + 1)` |
| 21 | 39.76 | 70.43 | 87.10 | 2.33 | 19.52 | 31.02 | 15.52 | 51.29 | 53.94 | 26.67 | `age * (size + 100) * if(hits, age / res + 0.3, 2) / (hits + 1)` |
| 31 | 39.76 | 70.38 | 87.35 | 2.35 | 17.93 | 31.28 | 15.57 | 51.82 | 54.14 | 27.03 | `age * (size + 100) * if(age > 1500, 2, 1) / (hits * (res - age) / res + 0.4)` |
| 17 | 39.78 | 70.46 | 87.06 | 2.33 | 19.61 | 31.57 | 16.02 | 50.84 | 52.82 | 27.27 | `age * (size + 150) * if(hits, 1, 4) / (min(hits, 8) + 1)` |
| 20 | 39.79 | 70.42 | 86.93 | 2.35 | 19.01 | 31.29 | 16.13 | 51.25 | 53.25 | 27.45 | `age * (size + 100) * if(hits, 1 + 2 * (gap * 30 < age), 3) / (min(hits, 8) + 1)` |
| 22 | 39.79 | 70.43 | 87.13 | 2.34 | 18.87 | 31.58 | 15.81 | 51.30 | 53.31 | 27.34 | `age * (size + 100) / (min(hits, 8) + 0.4)` |
| 32 | 39.80 | 70.42 | 87.03 | 2.33 | 20.16 | 31.05 | 15.67 | 51.02 | 53.84 | 26.68 | `age * (size + 200) * if(hits, age / res + 0.3, 3) / (hits + 1)` |
| 29 | 39.80 | 70.43 | 87.08 | 2.34 | 19.09 | 31.67 | 16.00 | 50.87 | 53.08 | 27.68 | `age * (size + 100) * if(hits, 1, min(age / 400 + 1, 4)) / (min(hits, 8) + 1)` |
| 19 | 39.80 | 70.40 | 87.34 | 2.34 | 18.76 | 31.01 | 15.48 | 51.80 | 54.25 | 26.84 | `age * (size + 100) / (hits * (res - age) / res + 0.4)` |
| 26 | 39.81 | 70.38 | 87.13 | 2.35 | 17.15 | 32.27 | 16.06 | 51.22 | 53.54 | 28.21 | `age * (size + 100) * if(age > 1500, if(hits, 2, 5), 1) / (min(hits, 8) + 1)` |
| 24 | 39.82 | 70.53 | 87.07 | 2.34 | 19.81 | 31.33 | 15.89 | 50.98 | 53.55 | 26.90 | `(age + 500) * (size + 100) * if(hits, 1, 3) / (min(hits, 8) + 1)` |
| 16 | 39.83 | 70.50 | 87.08 | 2.34 | 19.42 | 31.48 | 15.91 | 50.92 | 53.54 | 27.26 | `age * (size + 30) * if(hits, 1, 4) / (min(hits, 8) + 1)` |
| 23 | 39.83 | 70.44 | 86.99 | 2.33 | 20.39 | 31.31 | 15.55 | 50.99 | 53.86 | 26.63 | `age * (size + 150) / (hits + 1) / (min(hits, 3) + 1)` |
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.71 | 51.65 | 53.49 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.39 | 31.64 | 15.55 | 51.85 | 54.59 | 26.98 | `age * (size + 30) / (hits + 1)` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.97 | 32.00 | 15.58 | 51.68 | 54.88 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |
| 13 | 40.44 | 70.34 | 87.69 | 2.35 | 18.40 | 33.28 | 16.51 | 52.47 | 54.49 | 28.38 | `age * age * (size + 30) / (hits + 1)` |
| 12 | 40.62 | 70.49 | 87.00 | 2.33 | 23.00 | 31.60 | 15.34 | 51.00 | 58.32 | 26.47 | `age / (hits + 1) * (size + 30) / (hits + 1)` |
| 11 | 40.94 | 70.45 | 87.94 | 2.39 | 16.48 | 34.12 | 17.21 | 53.05 | 55.85 | 30.93 | `age * (size + 28)` |
| 10 | 41.05 | 70.49 | 87.94 | 2.36 | 18.69 | 34.32 | 16.74 | 52.69 | 56.04 | 30.14 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.60 | 18.87 | 55.10 | 60.37 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.60 | 37.68 | 20.88 | 53.86 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.63 | 88.40 | 2.49 | 28.69 | 38.87 | 21.75 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.25 | 39.20 | 22.74 | 56.60 | 63.07 | 35.38 | `0` |
| 3 | 45.37 | 73.44 | 87.63 | 2.34 | 40.03 | 34.66 | 17.08 | 51.26 | 74.18 | 27.71 | `0 - hits` |
| 5 | 48.29 | 72.40 | 89.48 | 2.46 | 38.44 | 43.08 | 24.78 | 54.97 | 68.29 | 40.69 | `gap` |
| 7 | 48.68 | 75.65 | 89.37 | 2.40 | 41.94 | 39.29 | 22.72 | 54.75 | 76.72 | 35.24 | `0 - res` |
| 6 | 54.07 | 75.79 | 90.25 | 3.35 | 43.13 | 47.70 | 39.49 | 61.27 | 73.72 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 100) * if(hits, age / res + 0.3, if(age > 1500, 3, 1)) / (hits + 1)` | mean 39.66; better on E, I, F | mean 39.68 | A -0.01, B -0.05, C -0.01, D +0.89, E -0.78, F -0.41, G +0.14, H +0.76, I -1.05 |
| 26 | `age * (size + 100) * if(age > 1500, if(hits, 2, 5), 1) / (min(hits, 8) + 1)` | mean 39.70; better on D, H | mean 39.81 | A -0.02, B +0.03, C +0.00, D -0.75, E +0.32, F +0.13, G +0.30, H +0.43, I +0.27 |
| 27 | `age * (size + 150) * if(hits, 1, if(age > 1500, 4, 2)) / (min(hits, 8) + 1)` | mean 39.70; better on I, E, H | mean 39.73 | A +0.02, B -0.02, C -0.00, D +0.86, E -0.21, F +0.04, G -0.05, H -0.28, I -0.42 |
| 28 | `age * (size + 100) * if(hits, 1 + (gap * 30 < age), if(age > 1500, 4, 1.5)) / (min(hits, 8) + 1)` | mean 39.70; better on B, E, I | mean 39.72 | A -0.00, B -0.16, C +0.00, D +0.31, E -0.37, F +0.11, G +0.13, H -0.01, I -0.18 |
| 29 | `age * (size + 100) * if(hits, 1, min(age / 400 + 1, 4)) / (min(hits, 8) + 1)` | mean 39.71; better on I, E | mean 39.80 | A +0.03, B -0.02, C -0.01, D +1.18, E -0.29, F +0.07, G -0.05, H -0.04, I -0.27 |
| 30 | `age * (size + 100) * if(hits, age / res + 0.3, 2) * if(age > 1500, 2, 1) / (hits + 1)` | mean 39.65; better on D, H | mean 39.70 | A -0.03, B +0.01, C +0.01, D -0.88, E +0.21, F +0.05, G +0.01, H -0.07, I +0.16 |
| 31 | `age * (size + 100) * if(age > 1500, 2, 1) / (hits * (res - age) / res + 0.4)` | mean 39.69; better on D, H | mean 39.76 | A -0.03, B +0.01, C +0.00, D -0.82, E +0.27, F +0.09, G +0.02, H -0.11, I +0.19 |
| 32 | `age * (size + 200) * if(hits, age / res + 0.3, 3) / (hits + 1)` | mean 39.72; better on H, G, B | mean 39.80 | A -0.01, B -0.07, C -0.00, D +0.64, E +0.03, F +0.15, G -0.26, H -0.10, I +0.01 |

## Where rule 25 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 75,282, res 75,282, hits 0, size 50, gap 61,137 | age 45,792, res 46,199, hits 1, size 50, gap 922 |
| B | 86.57% | 36% | 25% | age 12,078, res 12,078, hits 0, size 140, gap 11,362 | age 6,454, res 6,532, hits 0, size 160, gap 3,412 |
| C | 2.31% | 10% | 9% | age 12,879, res 12,879, hits 0, size 94, gap 11,886 | age 5,751, res 5,807, hits 0, size 94, gap 4,103 |
| D | 11.31% | 4% | 1% | age 4,536, res 4,656, hits 0, size 690, gap 3,178 | age 10,373, res 17,332, hits 6, size 884, gap 997 |
| E | 29.13% | 58% | 21% | age 8,638, res 8,647, hits 0, size 185, gap 6,432 | age 7,578, res 8,672, hits 2, size 298, gap 61 |
| F | 12.19% | 62% | 12% | age 11,668, res 12,210, hits 0, size 587, gap 4,330 | age 2,600, res 3,234, hits 1, size 865, gap 914 |
| G | 50.77% | 52% | 26% | age 51,048, res 51,048, hits 0, size 43, gap 49,864 | age 21,905, res 22,551, hits 0, size 116, gap 14,166 |
| H | 49.38% | 87% | 17% | age 7,746, res 7,778, hits 0, size 44, gap 7,515 | age 9,200, res 24,694, hits 5, size 131, gap 1,881 |
| I | 22.38% | 90% | 7% | age 1,790, res 1,808, hits 0, size 102, gap 1,570 | age 648, res 737, hits 0, size 274, gap 289 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,405, res 12,405, hits 0, size 119, gap 12,405; it was requested again 8,371 requests later. Also in the sample, never requested again: age 8,812, res 8,812, hits 0, size 168, gap 8,812.
* evicted: age 7,644, res 7,644, hits 0, size 113, gap 7,644; it was requested again 361,730 requests later. Also in the sample, never requested again: age 760, res 760, hits 0, size 169, gap 760.
* evicted: age 21,331, res 21,331, hits 0, size 44, gap 21,331; it was requested again 311,498 requests later. Also in the sample, never requested again: age 8,383, res 8,383, hits 0, size 162, gap 8,383.
* evicted: age 53,066, res 53,090, hits 1, size 144, gap 24; it was requested again 63,491 requests later. Also in the sample, never requested again: age 17,533, res 17,543, hits 1, size 144, gap 10.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
