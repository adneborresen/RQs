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
| 18 | 39.69 | 70.45 | 87.26 | 2.35 | 18.38 | 30.96 | 15.55 | 51.61 | 53.83 | 26.81 | `age * (size + 32) * (0.2 * age / res + 1 / ((hits + 1) * (hits + 1)))` |
| 20 | 39.74 | 70.46 | 87.26 | 2.35 | 18.51 | 31.03 | 15.57 | 51.59 | 54.00 | 26.92 | `age * (size + 32) * (0.2 * age / res + 1 / (hits + 0.4))` |
| 21 | 39.82 | 70.44 | 87.38 | 2.36 | 18.10 | 31.08 | 15.60 | 51.93 | 54.51 | 27.00 | `age * (size + 32) / (min(hits, 10 * (res - age) / age) + 1)` |
| 19 | 39.82 | 70.47 | 87.12 | 2.34 | 19.42 | 31.35 | 15.45 | 51.32 | 54.30 | 26.65 | `age * (size + 28) / (hits + 0.4)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 39.86 | 70.46 | 87.12 | 2.33 | 19.89 | 30.79 | 15.38 | 51.37 | 54.85 | 26.52 | `age * (size + 32) * (age / res + 1 / (hits + 1)) / (hits + 1)` |
| 17 | 39.90 | 70.45 | 87.55 | 2.36 | 17.50 | 31.66 | 15.73 | 52.11 | 54.44 | 27.30 | `age * (size + 32) * (0.3 * age / res + 1 / (hits + 1))` |
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.38 | 31.66 | 15.52 | 51.86 | 54.61 | 26.98 | `age * (size + 28) / (hits + 1)` |
| 14 | 39.98 | 70.44 | 87.62 | 2.36 | 17.23 | 31.95 | 15.89 | 52.27 | 54.52 | 27.56 | `age * (size + 32) * (age / res + 1 / (hits + 1))` |
| 15 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 22 | 40.32 | 70.44 | 87.47 | 2.37 | 17.71 | 32.68 | 16.51 | 52.37 | 54.55 | 28.81 | `age * (size + 32) / (min(hits, 30 * gap / age) + 1)` |
| 23 | 40.35 | 70.45 | 87.70 | 2.36 | 16.98 | 32.87 | 16.46 | 52.51 | 54.82 | 29.06 | `age * (size + 32) * (0.3 * age / (age + gap) + 1 / (hits + 1))` |
| 12 | 40.43 | 70.35 | 87.69 | 2.35 | 18.41 | 33.27 | 16.50 | 52.47 | 54.49 | 28.38 | `age * age * (size + 28) / (hits + 1)` |
| 13 | 40.61 | 70.49 | 87.02 | 2.33 | 22.91 | 31.57 | 15.36 | 51.00 | 58.33 | 26.45 | `age * (size + 28) / ((hits + 1) * (hits + 1))` |
| 9 | 40.95 | 70.46 | 87.94 | 2.39 | 16.51 | 34.10 | 17.23 | 53.06 | 55.91 | 30.94 | `age * (size + 24)` |
| 11 | 41.05 | 70.49 | 87.94 | 2.36 | 18.71 | 34.30 | 16.76 | 52.72 | 56.08 | 30.14 | `res * (size + 28) / (hits + 1)` |
| 16 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.46 | 27.48 | `age / (hits + 1)` |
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
| 17 | `age * (size + 32) * (0.3 * age / res + 1 / (hits + 1))` | mean 39.75; better on I, F, E | mean 39.90 | A +0.01, B -0.07, C -0.00, D +0.27, E -0.29, F -0.16, G -0.16, H -0.09, I -0.26 |
| 18 | `age * (size + 32) * (0.2 * age / res + 1 / ((hits + 1) * (hits + 1)))` | mean 39.75; better on G, B, I, E | mean 39.69 | A -0.01, B -0.13, C -0.00, D -0.01, E -0.70, F +0.03, G -0.25, H -0.78, I -0.17 |
| 19 | `age * (size + 28) / (hits + 0.4)` | mean 39.80; better on B, G, I, F | mean 39.82 | A +0.01, B -0.26, C -0.02, D +1.03, E -0.31, F -0.07, G -0.53, H -0.32, I -0.33 |
| 20 | `age * (size + 32) * (0.2 * age / res + 1 / (hits + 0.4))` | mean 39.72; better on I, G, F, E | mean 39.74 | A +0.02, B -0.36, C -0.01, D +1.28, E -0.91, F -0.32, G -0.68, H -0.52, I -0.64 |
| 21 | `age * (size + 32) / (min(hits, 10 * (res - age) / age) + 1)` | mean 39.80; better on D, H, B | mean 39.82 | A -0.02, B -0.01, C +0.00, D -0.29, E -0.58, F +0.07, G +0.08, H -0.10, I +0.02 |
| 22 | `age * (size + 32) / (min(hits, 30 * gap / age) + 1)` | mean 39.85; better on D, H, E | mean 40.32 | A -0.01, B +0.09, C +0.01, D -0.68, E +1.02, F +0.99, G +0.52, H -0.06, I +1.83 |
| 23 | `age * (size + 32) * (0.3 * age / (age + gap) + 1 / (hits + 1))` | mean 39.80; better on I, F, E | mean 40.35 | A +0.01, B +0.08, C +0.00, D -0.25, E +0.92, F +0.57, G +0.23, H +0.29, I +1.50 |
| 24 | `age * (size + 32) * (age / res + 1 / (hits + 1)) / (hits + 1)` | mean 39.90; better on I, G, E, F | mean 39.86 | A +0.02, B -0.50, C -0.03, D +2.66, E -1.16, F -0.51, G -0.90, H +0.33, I -1.03 |

## Where rule 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 104,488, res 104,488, hits 0, size 50, gap 80,710 | age 64,646, res 64,646, hits 1, size 50, gap 1,232 |
| B | 86.81% | 36% | 24% | age 14,320, res 14,320, hits 0, size 139, gap 13,433 | age 6,230, res 6,344, hits 0, size 159, gap 4,517 |
| C | 2.32% | 10% | 9% | age 14,388, res 14,388, hits 0, size 94, gap 13,292 | age 6,090, res 6,124, hits 0, size 94, gap 5,046 |
| D | 11.22% | 3% | 1% | age 9,309, res 9,459, hits 0, size 701, gap 5,079 | age 7,712, res 13,816, hits 5, size 1,053, gap 1,008 |
| E | 28.94% | 57% | 18% | age 14,048, res 14,115, hits 0, size 184, gap 10,362 | age 4,578, res 4,911, hits 1, size 309, gap 314 |
| F | 12.20% | 62% | 11% | age 14,788, res 15,905, hits 0, size 584, gap 5,688 | age 3,086, res 3,711, hits 0, size 831, gap 1,091 |
| G | 51.25% | 52% | 25% | age 62,080, res 62,082, hits 0, size 43, gap 60,728 | age 20,550, res 21,002, hits 0, size 62, gap 16,666 |
| H | 49.71% | 87% | 14% | age 16,908, res 16,928, hits 0, size 44, gap 16,642 | age 7,858, res 9,766, hits 0, size 44, gap 3,946 |
| I | 22.21% | 90% | 7% | age 2,053, res 2,082, hits 0, size 102, gap 1,616 | age 688, res 782, hits 0, size 206, gap 234 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 16,549, res 16,549, hits 0, size 145, gap 16,549; it was requested again 143,493 requests later. Also in the sample, never requested again: age 8,893, res 8,893, hits 0, size 152, gap 8,893.
* evicted: age 14,563, res 14,563, hits 0, size 137, gap 14,563; it was requested again 150,430 requests later. Also in the sample, never requested again: age 10,243, res 10,243, hits 0, size 144, gap 10,243.
* evicted: age 15,487, res 15,487, hits 0, size 156, gap 15,487; it was requested again 64,865 requests later. Also in the sample, never requested again: age 3,896, res 3,896, hits 0, size 167, gap 3,896.
* evicted: age 11,565, res 11,565, hits 0, size 143, gap 11,565; it was requested again 151,083 requests later. Also in the sample, never requested again: age 631, res 631, hits 0, size 154, gap 631.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
