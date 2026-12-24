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
| 17 | 39.80 | 70.41 | 87.10 | 2.33 | 19.62 | 31.49 | 15.62 | 51.21 | 53.64 | 26.77 | `age * (size + 200) / (hits + 0.4)` |
| 18 | 39.82 | 70.38 | 87.34 | 2.35 | 18.89 | 31.14 | 15.58 | 51.77 | 54.06 | 26.91 | `age * (size + 200) / (hits * (1 - age / res) + 0.4)` |
| 10 | 39.83 | 70.39 | 87.36 | 2.34 | 18.55 | 31.82 | 15.64 | 51.68 | 53.65 | 27.07 | `age * (size + 200) / (hits + 1)` |
| 11 | 39.85 | 70.51 | 87.02 | 2.33 | 20.08 | 31.21 | 15.47 | 50.98 | 54.51 | 26.51 | `age * size / (hits + 0.2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 39.86 | 70.41 | 87.24 | 2.34 | 18.43 | 32.06 | 16.07 | 51.47 | 52.96 | 27.79 | `age * (size + 200) / (min(hits, 5) + 0.5)` |
| 19 | 39.87 | 70.39 | 87.02 | 2.35 | 19.32 | 31.73 | 15.86 | 51.64 | 53.39 | 27.09 | `age * (size + 200) / (hits * min(1, 20 * gap / age) + 0.4)` |
| 22 | 39.93 | 70.38 | 87.15 | 2.33 | 19.98 | 31.88 | 15.84 | 51.37 | 53.44 | 26.99 | `age * (size + 600) / (hits + 0.5)` |
| 24 | 39.95 | 70.56 | 87.13 | 2.34 | 20.52 | 30.35 | 15.19 | 51.53 | 55.55 | 26.39 | `age * (size + 200) * (size + 200) / ((hits * (1 - age / res) + 0.6) * (hits * (1 - age / res) + 0.6))` |
| 9 | 39.99 | 70.48 | 87.39 | 2.35 | 18.39 | 31.68 | 15.62 | 51.98 | 55.02 | 26.98 | `age * size / (hits + 1)` |
| 21 | 40.09 | 70.37 | 87.08 | 2.34 | 19.15 | 32.16 | 15.91 | 51.17 | 54.47 | 28.17 | `age * (size + 200) / (hits + 0.2 + 1000 / age)` |
| 20 | 40.17 | 70.59 | 87.02 | 2.33 | 21.95 | 31.45 | 15.22 | 50.93 | 55.62 | 26.43 | `age * (size + 200) * (size + 200) / ((hits + 1) * (hits + 1))` |
| 15 | 40.43 | 70.35 | 87.69 | 2.36 | 18.30 | 33.20 | 16.45 | 52.53 | 54.65 | 28.35 | `age * age * size / (hits + 1)` |
| 16 | 40.54 | 70.36 | 87.64 | 2.35 | 19.80 | 33.11 | 16.14 | 52.28 | 55.11 | 28.02 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.61 | 70.51 | 87.03 | 2.33 | 22.90 | 31.56 | 15.31 | 51.06 | 58.30 | 26.46 | `age * size / ((hits + 1) * (hits + 1))` |
| 14 | 41.04 | 70.48 | 87.94 | 2.40 | 16.55 | 34.08 | 17.38 | 53.22 | 56.29 | 31.03 | `age * size` |
| 12 | 41.06 | 70.50 | 88.04 | 2.39 | 16.77 | 33.97 | 17.30 | 53.27 | 56.38 | 30.95 | `size * (age + res / (hits + 1))` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.68 | 20.88 | 53.88 | 58.64 | 40.48 | `size` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.76 | 38.87 | 21.74 | 56.63 | 60.88 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.47 | 2.49 | 27.28 | 39.23 | 22.72 | 56.61 | 63.03 | 35.35 | `0` |
| 3 | 45.36 | 73.43 | 87.61 | 2.34 | 39.97 | 34.64 | 17.05 | 51.24 | 74.26 | 27.72 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.48 | 2.45 | 38.27 | 43.15 | 24.78 | 54.98 | 68.32 | 40.67 | `gap` |
| 7 | 48.75 | 75.67 | 89.39 | 2.41 | 42.47 | 39.34 | 22.77 | 54.54 | 76.82 | 35.32 | `0 - res` |
| 6 | 54.03 | 75.79 | 90.24 | 3.36 | 43.02 | 47.73 | 39.16 | 61.43 | 73.76 | 51.82 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * (size + 200) / (hits + 0.4)` | mean 39.65; better on G, I, E, B | mean 39.80 | A +0.02, B -0.26, C -0.01, D +1.08, E -0.32, F -0.02, G -0.47, H -0.00, I -0.30 |
| 18 | `age * (size + 200) / (hits * (1 - age / res) + 0.4)` | mean 39.50; better on E, B, G, F | mean 39.82 | A -0.01, B -0.02, C +0.00, D +0.35, E -0.68, F -0.06, G +0.09, H +0.41, I -0.16 |
| 19 | `age * (size + 200) / (hits * min(1, 20 * gap / age) + 0.4)` | mean 39.65; better on E, G, B | mean 39.87 | A -0.00, B -0.34, C +0.01, D +0.78, E -0.09, F +0.22, G -0.05, H -0.26, I +0.02 |
| 20 | `age * (size + 200) * (size + 200) / ((hits + 1) * (hits + 1))` | mean 39.70; better on E, G, I, F | mean 40.17 | A +0.19, B -0.34, C -0.01, D +3.40, E -0.37, F -0.42, G -0.76, H +1.97, I -0.64 |
| 21 | `age * (size + 200) / (hits + 0.2 + 1000 / age)` | mean 39.55; better on G, I, E, B | mean 40.09 | A -0.03, B -0.28, C -0.00, D +0.60, E +0.34, F +0.27, G -0.52, H +0.82, I +1.10 |
| 22 | `age * (size + 600) / (hits + 0.5)` | mean 39.75; better on H, G, I | mean 39.93 | A -0.02, B -0.21, C -0.01, D +1.43, E +0.06, F +0.20, G -0.32, H -0.21, I -0.07 |
| 23 | `age * (size + 200) / (min(hits, 5) + 0.5)` | mean 39.95; better on D, H, G | mean 39.86 | A +0.01, B -0.12, C +0.00, D -0.12, E +0.25, F +0.43, G -0.21, H -0.69, I +0.72 |
| 24 | `age * (size + 200) * (size + 200) / ((hits * (1 - age / res) + 0.6) * (hits * (1 - age / res) + 0.6))` | mean 39.50; better on E, G, I, B | mean 39.95 | A +0.16, B -0.23, C -0.00, D +1.98, E -1.47, F -0.45, G -0.15, H +1.90, I -0.68 |

## Where rule 17 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 79,244, res 79,244, hits 0, size 50, gap 62,253 | age 49,935, res 50,257, hits 1, size 50, gap 944 |
| B | 86.60% | 36% | 25% | age 13,301, res 13,301, hits 0, size 139, gap 12,553 | age 6,756, res 6,888, hits 0, size 160, gap 4,120 |
| C | 2.31% | 10% | 9% | age 13,771, res 13,771, hits 0, size 94, gap 12,771 | age 6,190, res 6,229, hits 0, size 94, gap 4,913 |
| D | 11.43% | 5% | 1% | age 4,280, res 4,402, hits 0, size 693, gap 2,950 | age 10,395, res 17,928, hits 7, size 904, gap 980 |
| E | 29.53% | 58% | 23% | age 8,930, res 8,980, hits 0, size 189, gap 6,818 | age 10,492, res 12,095, hits 2, size 298, gap 63 |
| F | 12.23% | 62% | 13% | age 12,004, res 12,421, hits 0, size 567, gap 5,260 | age 2,955, res 3,445, hits 1, size 838, gap 927 |
| G | 50.85% | 52% | 27% | age 51,907, res 51,907, hits 0, size 43, gap 50,887 | age 22,934, res 23,614, hits 0, size 116, gap 16,466 |
| H | 49.13% | 87% | 17% | age 8,833, res 8,862, hits 0, size 44, gap 8,554 | age 10,464, res 27,574, hits 6, size 143, gap 1,957 |
| I | 22.23% | 90% | 8% | age 1,565, res 1,577, hits 0, size 102, gap 1,278 | age 718, res 811, hits 1, size 241, gap 215 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,041, res 15,041, hits 0, size 88, gap 15,041; it was requested again 315,919 requests later. Also in the sample, never requested again: age 8,006, res 8,006, hits 0, size 90, gap 8,006.
* evicted: age 12,161, res 12,161, hits 0, size 102, gap 12,161; it was requested again 343,308 requests later. Also in the sample, never requested again: age 213, res 222, hits 1, size 181, gap 9.
* evicted: age 12,035, res 12,035, hits 0, size 149, gap 12,035; it was requested again 264,940 requests later. Also in the sample, never requested again: age 8,578, res 8,578, hits 0, size 152, gap 8,578.
* evicted: age 8,573, res 8,573, hits 0, size 175, gap 8,573; it was requested again 216,534 requests later. Also in the sample, never requested again: age 490,340, res 555,630, hits 36, size 178, gap 107.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
