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
| 16 | 39.83 | 70.50 | 87.08 | 2.34 | 19.42 | 31.48 | 15.91 | 50.92 | 53.54 | 27.26 | `age * (size + 30) * if(hits, 1, 4) / (min(hits, 8) + 1)` |
| 14 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.71 | 51.65 | 53.49 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.39 | 31.64 | 15.55 | 51.85 | 54.59 | 26.98 | `age * (size + 30) / (hits + 1)` |
| 15 | 40.18 | 70.49 | 87.44 | 2.35 | 19.97 | 32.00 | 15.58 | 51.68 | 54.88 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `age * (size + 30) / (hits + 1)` | mean 39.60; better on E, G, F, I | mean 39.91 | A -0.03, B -0.52, C -0.00, D -11.57, E -4.96, F -3.32, G -3.26, H -5.79, I -3.92 |
| 10 | `res * (size + 30) / (hits + 1)` | mean 40.00; better on I, F, E, H | mean 41.05 | A -0.15, B -0.47, C -0.13, D -10.00, E -4.55, F -5.01, G -3.93, H -4.84, I -4.85 |
| 11 | `age * (size + 28)` | mean 40.60; better on H, G, D, E | mean 40.94 | A -0.04, B +0.03, C +0.03, D -13.48, E -2.48, F -1.66, G -2.06, H -4.52, I +0.03 |
| 12 | `age / (hits + 1) * (size + 30) / (hits + 1)` | mean 39.50; better on I, G, E, F | mean 40.62 | A -0.01, B -0.91, C -0.02, D -6.97, E -5.00, F -3.53, G -4.10, H -2.05, I -4.42 |
| 13 | `age * age * (size + 30) / (hits + 1)` | mean 40.10; better on E, F, G, H | mean 40.44 | A -0.15, B -0.22, C -0.00, D -11.56, E -3.32, F -2.36, G -2.64, H -5.88, I -2.51 |
| 14 | `age * (size + 300) / (hits + 1)` | mean 40.20; better on E, F, I, H | mean 39.85 | A -0.11, B -0.56, C -0.01, D -11.33, E -4.68, F -3.16, G -3.45, H -6.89, I -3.74 |
| 15 | `(age + gap) * (size + 30) / (hits + 1)` | mean 39.80; better on E, G, I, F | mean 40.18 | A -0.00, B -0.47, C -0.00, D -9.99, E -4.60, F -3.29, G -3.43, H -5.50, I -3.66 |
| 16 | `age * (size + 30) * if(hits, 1, 4) / (min(hits, 8) + 1)` | mean 39.70; better on B, E, G, I | mean 39.83 | A +0.00, B -0.83, C -0.01, D -10.54, E -5.12, F -2.96, G -4.19, H -6.83, I -3.63 |

## Where rule 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 61,704, res 61,704, hits 0, size 50, gap 55,054 | age 57,968, res 58,308, hits 1, size 50, gap 515 |
| B | 86.71% | 36% | 24% | age 11,281, res 11,281, hits 0, size 139, gap 10,510 | age 6,450, res 6,554, hits 0, size 159, gap 2,234 |
| C | 2.31% | 10% | 9% | age 12,136, res 12,136, hits 0, size 94, gap 11,264 | age 5,987, res 6,030, hits 0, size 94, gap 3,572 |
| D | 11.55% | 6% | 1% | age 3,297, res 3,340, hits 0, size 689, gap 2,363 | age 8,762, res 14,826, hits 6, size 869, gap 1,001 |
| E | 29.47% | 58% | 19% | age 9,860, res 9,868, hits 0, size 186, gap 7,429 | age 8,284, res 9,207, hits 1, size 290, gap 57 |
| F | 12.46% | 63% | 10% | age 15,125, res 15,946, hits 0, size 587, gap 4,255 | age 4,138, res 4,905, hits 1, size 820, gap 841 |
| G | 50.60% | 52% | 25% | age 54,992, res 54,992, hits 0, size 43, gap 53,660 | age 22,868, res 23,374, hits 0, size 110, gap 12,654 |
| H | 49.47% | 87% | 16% | age 12,410, res 12,421, hits 0, size 44, gap 12,061 | age 10,091, res 15,751, hits 2, size 89, gap 2,658 |
| I | 22.62% | 90% | 7% | age 1,672, res 1,677, hits 0, size 102, gap 1,296 | age 1,185, res 1,416, hits 1, size 206, gap 161 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,191, res 15,191, hits 0, size 153, gap 15,191; it was requested again 228,935 requests later. Also in the sample, never requested again: age 8,758, res 8,758, hits 0, size 164, gap 8,758.
* evicted: age 7,080, res 7,080, hits 0, size 148, gap 7,080; it was requested again 56,419 requests later. Also in the sample, never requested again: age 16,912, res 16,929, hits 1, size 166, gap 17.
* evicted: age 11,673, res 11,673, hits 0, size 94, gap 11,673; it was requested again 377,340 requests later. Also in the sample, never requested again: age 11,110, res 12,369, hits 1, size 136, gap 1,259.
* evicted: age 8,311, res 8,311, hits 0, size 136, gap 8,311; it was requested again 245,558 requests later. Also in the sample, never requested again: age 254, res 254, hits 0, size 168, gap 254.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
