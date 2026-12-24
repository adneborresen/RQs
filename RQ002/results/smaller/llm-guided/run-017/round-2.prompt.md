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
| 10 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 13 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.37 | 53.21 | 56.28 | 31.04 | `age * size` |
| 14 | 41.37 | 71.12 | 88.23 | 2.37 | 25.63 | 33.25 | 16.96 | 49.89 | 57.12 | 27.74 | `size / (hits + 1)` |
| 9 | 42.54 | 70.51 | 87.34 | 2.33 | 28.88 | 33.64 | 16.78 | 53.48 | 62.44 | 27.47 | `age / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 43.26 | 73.05 | 88.25 | 2.34 | 28.07 | 35.28 | 18.32 | 51.73 | 63.09 | 29.26 | `if(hits, age + gap, age + 1000000)` |
| 11 | 43.42 | 70.54 | 87.97 | 2.35 | 28.72 | 36.42 | 18.63 | 54.89 | 60.42 | 30.83 | `age + gap` |
| 16 | 43.45 | 70.45 | 87.38 | 2.35 | 30.50 | 34.90 | 17.37 | 53.96 | 65.78 | 28.40 | `age - hits * gap` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 15 | 43.94 | 72.73 | 87.07 | 2.35 | 32.76 | 34.78 | 18.77 | 52.12 | 65.10 | 29.77 | `if(hits, age / gap, age)` |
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
| 9 | `age / (hits + 1)` | mean 43.10; better on C, F, I, E | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.08, E -2.95, F -2.10, G -1.63, H +2.09, I -3.42 |
| 10 | `age * size / (hits + 1)` | mean 42.90; better on D, H, G | mean 40.00 | A -0.01, B -0.51, C +0.00, D -11.58, E -4.92, F -3.27, G -3.14, H -5.29, I -3.86 |
| 11 | `age + gap` | mean 43.00; better on E, F, I | mean 43.42 | A +0.05, B +0.07, C -0.00, D -1.24, E -0.18, F -0.25, G -0.22, H +0.08, I -0.05 |
| 12 | `if(hits, age + gap, age + 1000000)` | mean 43.00; better on C, F, I, E | mean 43.26 | A +2.56, B +0.34, C -0.02, D -1.89, E -1.32, F -0.56, G -3.38, H +2.74, I -1.63 |
| 13 | `age * size` | mean 43.20; better on D, H, G | mean 41.04 | A -0.01, B +0.04, C +0.04, D -13.44, E -2.52, F -1.51, G -1.90, H -4.06, I +0.15 |
| 14 | `size / (hits + 1)` | mean 44.00; better on D, H, G, F | mean 41.37 | A +0.12, B -1.31, C -0.49, D +1.00, E -4.42, F -3.91, G -3.96, H -1.60, I -12.76 |
| 15 | `if(hits, age / gap, age)` | mean 43.50; better on C, F, I | mean 43.94 | A +2.24, B -0.83, C -0.01, D +2.79, E -1.81, F -0.12, G -2.99, H +4.75, I -1.11 |
| 16 | `age - hits * gap` | mean 43.60; better on F, C, E, I | mean 43.45 | A -0.04, B -0.52, C -0.01, D +0.54, E -1.70, F -1.51, G -1.15, H +5.44, I -2.48 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 119,723, res 119,723, hits 0, size 50, gap 83,490 | age 42,798, res 43,356, hits 0, size 50, gap 6,283 |
| B | 87.03% | 36% | 24% | age 15,582, res 15,586, hits 0, size 138, gap 14,612 | age 6,090, res 6,198, hits 0, size 159, gap 4,702 |
| C | 2.32% | 10% | 9% | age 15,314, res 15,314, hits 0, size 94, gap 14,212 | age 6,276, res 6,374, hits 0, size 94, gap 5,645 |
| D | 11.36% | 4% | 1% | age 7,442, res 7,846, hits 0, size 700, gap 4,455 | age 7,746, res 14,618, hits 6, size 964, gap 987 |
| E | 29.78% | 59% | 19% | age 14,792, res 15,033, hits 0, size 182, gap 10,859 | age 7,838, res 8,683, hits 2, size 280, gap 104 |
| F | 12.31% | 63% | 10% | age 14,882, res 16,164, hits 0, size 592, gap 6,298 | age 3,194, res 3,649, hits 0, size 826, gap 1,372 |
| G | 51.63% | 53% | 23% | age 75,405, res 75,458, hits 0, size 43, gap 73,542 | age 21,320, res 21,654, hits 0, size 45, gap 18,564 |
| H | 51.22% | 88% | 14% | age 21,866, res 21,884, hits 0, size 44, gap 21,338 | age 10,738, res 12,663, hits 0, size 44, gap 4,643 |
| I | 22.33% | 90% | 7% | age 2,560, res 2,620, hits 0, size 102, gap 1,986 | age 726, res 850, hits 0, size 206, gap 263 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 19,595, res 19,595, hits 0, size 137, gap 19,595; it was requested again 58,238 requests later. Also in the sample, never requested again: age 5,619, res 5,619, hits 0, size 170, gap 5,619.
* evicted: age 6,933, res 6,933, hits 0, size 144, gap 6,933; it was requested again 139,812 requests later. Also in the sample, never requested again: age 5,316, res 5,316, hits 0, size 163, gap 5,316.
* evicted: age 15,208, res 15,208, hits 0, size 136, gap 15,208; it was requested again 674,298 requests later. Also in the sample, never requested again: age 4,873, res 4,873, hits 0, size 142, gap 4,873.
* evicted: age 16,738, res 16,738, hits 0, size 111, gap 16,738; it was requested again 367,072 requests later. Also in the sample, never requested again: age 68,556, res 88,139, hits 27, size 111, gap 19,429.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
