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
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.65 | 31.93 | 15.71 | 51.67 | 53.47 | 27.16 | `age * (size + 300) / (hits + 1)` |
| 14 | 39.85 | 70.50 | 87.03 | 2.33 | 20.13 | 31.18 | 15.48 | 51.02 | 54.47 | 26.53 | `age * size / (hits + 0.2)` |
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.40 | 31.66 | 15.62 | 51.96 | 55.00 | 27.02 | `age * size / (hits + 1)` |
| 13 | 40.26 | 70.52 | 87.45 | 2.35 | 19.93 | 32.03 | 15.64 | 51.84 | 55.31 | 27.28 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `age * size / (hits + 1)` | mean 40.40; better on I, D, G, E | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.94, F -3.26, G -3.13, H -5.36, I -3.85 |
| 10 | `age * (size + 300) / (hits + 1)` | mean 40.30; better on I, F, E, G | mean 39.85 | A -0.11, B -0.56, C -0.02, D -11.30, E -4.67, F -3.17, G -3.42, H -6.89, I -3.72 |
| 11 | `res * size / (hits + 1)` | mean 40.90; better on I, F, E, G | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.92, E -4.54, F -4.70, G -3.69, H -4.39, I -4.66 |
| 12 | `age * size / ((hits + 1) * (hits + 1))` | mean 40.50; better on I, F, E, G | mean 40.60 | A +0.01, B -0.88, C -0.03, D -7.02, E -5.01, F -3.58, G -4.01, H -2.14, I -4.46 |
| 13 | `(age + gap) * size / (hits + 1)` | mean 40.50; better on I, E, F, G | mean 40.26 | A +0.02, B -0.46, C -0.00, D -10.02, E -4.56, F -3.25, G -3.26, H -5.05, I -3.60 |
| 14 | `age * size / (hits + 0.2)` | mean 40.40; better on E, I, F, G | mean 39.85 | A +0.01, B -0.88, C -0.02, D -9.82, E -5.41, F -3.41, G -4.08, H -5.89, I -4.35 |
| 15 | `age * res * size / (hits + 1)` | mean 40.70; better on I, E, F, D | mean 41.04 | A -0.14, B +0.08, C +0.01, D -11.43, E -2.19, F -1.71, G -2.05, H -5.20, I -0.48 |
| 16 | `age / (hits + 1) * (1 + (size > 1000) * 4)` | mean 41.30; better on I, F, H, E | mean 41.01 | A -0.13, B -0.57, C -0.02, D -8.72, E -4.27, F -2.74, G -2.88, H -0.73, I -3.39 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 96,720, res 96,720, hits 0, size 50, gap 70,956 | age 49,254, res 49,254, hits 0, size 86, gap 3,257 |
| B | 86.90% | 36% | 26% | age 15,078, res 15,078, hits 0, size 139, gap 14,350 | age 6,774, res 6,894, hits 0, size 160, gap 5,230 |
| C | 2.32% | 10% | 9% | age 15,178, res 15,184, hits 0, size 94, gap 14,076 | age 6,550, res 6,589, hits 0, size 94, gap 5,917 |
| D | 11.27% | 3% | 1% | age 8,128, res 8,421, hits 0, size 700, gap 4,947 | age 9,791, res 16,288, hits 7, size 966, gap 984 |
| E | 29.95% | 59% | 24% | age 10,925, res 11,024, hits 0, size 191, gap 8,539 | age 5,946, res 6,512, hits 1, size 310, gap 132 |
| F | 12.39% | 63% | 15% | age 12,657, res 13,290, hits 0, size 593, gap 5,950 | age 2,740, res 3,084, hits 0, size 878, gap 1,178 |
| G | 51.20% | 52% | 27% | age 54,309, res 54,330, hits 0, size 43, gap 52,734 | age 21,234, res 21,662, hits 0, size 115, gap 17,671 |
| H | 48.85% | 87% | 16% | age 11,006, res 11,015, hits 0, size 44, gap 10,700 | age 7,226, res 10,754, hits 2, size 119, gap 2,590 |
| I | 22.52% | 90% | 8% | age 1,820, res 1,850, hits 0, size 102, gap 1,480 | age 649, res 724, hits 0, size 276, gap 294 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,906, res 13,906, hits 0, size 148, gap 13,906; it was requested again 318,985 requests later. Also in the sample, never requested again: age 4,672, res 4,672, hits 0, size 148, gap 4,672.
* evicted: age 10,889, res 10,889, hits 0, size 143, gap 10,889; it was requested again 142,425 requests later. Also in the sample, never requested again: age 10,307, res 10,307, hits 0, size 159, gap 10,307.
* evicted: age 14,834, res 14,834, hits 0, size 102, gap 14,834; it was requested again 1,086,795 requests later. Also in the sample, never requested again: age 13,078, res 13,078, hits 0, size 150, gap 13,078.
* evicted: age 10,243, res 10,243, hits 0, size 139, gap 10,243; it was requested again 21,500 requests later. Also in the sample, never requested again: age 3,071, res 3,071, hits 0, size 168, gap 3,071.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
