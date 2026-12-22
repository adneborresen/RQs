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
| 12 | 39.83 | 70.40 | 87.36 | 2.34 | 18.51 | 31.83 | 15.65 | 51.67 | 53.66 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 14 | 39.87 | 70.50 | 87.08 | 2.33 | 19.74 | 31.25 | 15.47 | 51.24 | 54.60 | 26.62 | `age * size / (hits + 0.3)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.64 | 51.98 | 55.01 | 27.01 | `age * size / (hits + 1)` |
| 16 | 40.16 | 70.59 | 87.35 | 2.36 | 19.84 | 31.39 | 15.57 | 51.95 | 55.68 | 26.66 | `(age + 1000) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 40.25 | 70.52 | 87.45 | 2.35 | 19.91 | 32.01 | 15.64 | 51.83 | 55.28 | 27.27 | `(age + gap) * size / (hits + 1)` |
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
| 9 | `age * size / (hits + 1)` | mean 39.30; better on E, F, G, H, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.55, E -4.95, F -3.24, G -3.12, H -5.35, I -3.87 |
| 10 | `age * size` | mean 40.60; better on D, E, G, H | mean 41.03 | A -0.01, B +0.02, C +0.04, D -13.47, E -2.52, F -1.49, G -1.92, H -4.06, I +0.15 |
| 11 | `age / (hits + 1)` | mean 41.60; better on B, E, F, G, I | mean 42.54 | A +0.02, B -0.57, C -0.02, D -1.09, E -2.98, F -2.10, G -1.62, H +2.08, I -3.41 |
| 12 | `age * (size + 200) / (hits + 1)` | mean 39.30; better on E, F, I, G | mean 39.83 | A -0.10, B -0.55, C -0.01, D -11.44, E -4.77, F -3.22, G -3.43, H -6.70, I -3.79 |
| 13 | `age * size * res / ((hits + 1) * (hits + 1))` | mean 39.40; better on E, F, G, I | mean 40.53 | A -0.13, B -0.28, C -0.00, D -10.16, E -3.50, F -2.76, G -2.82, H -5.24, I -2.85 |
| 14 | `age * size / (hits + 0.3)` | mean 39.20; better on B, E, F, G, I | mean 39.87 | A +0.01, B -0.84, C -0.02, D -10.20, E -5.35, F -3.41, G -3.86, H -5.77, I -4.27 |
| 15 | `(age + gap) * size / (hits + 1)` | mean 39.30; better on E, F, G, H, I | mean 40.25 | A +0.02, B -0.46, C -0.00, D -10.04, E -4.59, F -3.24, G -3.28, H -5.08, I -3.61 |
| 16 | `(age + 1000) * size / (hits + 1)` | mean 39.50; better on B, G, H, E | mean 40.16 | A +0.10, B -0.56, C +0.00, D -10.10, E -5.21, F -3.30, G -3.15, H -4.68, I -4.22 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 99,282, res 99,282, hits 0, size 50, gap 74,481 | age 50,040, res 50,140, hits 0, size 86, gap 4,482 |
| B | 86.92% | 36% | 25% | age 15,257, res 15,260, hits 0, size 140, gap 14,402 | age 6,694, res 6,756, hits 0, size 160, gap 5,176 |
| C | 2.32% | 10% | 9% | age 15,238, res 15,238, hits 0, size 94, gap 14,070 | age 6,413, res 6,466, hits 0, size 94, gap 5,680 |
| D | 11.29% | 4% | 1% | age 8,063, res 8,314, hits 0, size 700, gap 4,756 | age 9,970, res 16,888, hits 6, size 1,017, gap 992 |
| E | 29.87% | 59% | 23% | age 11,928, res 12,062, hits 0, size 183, gap 9,176 | age 6,558, res 7,058, hits 1, size 295, gap 136 |
| F | 12.35% | 63% | 14% | age 13,445, res 14,305, hits 0, size 589, gap 5,808 | age 2,744, res 3,153, hits 0, size 872, gap 1,184 |
| G | 51.19% | 52% | 27% | age 56,708, res 56,737, hits 0, size 43, gap 55,408 | age 21,871, res 22,603, hits 0, size 112, gap 17,898 |
| H | 49.19% | 87% | 16% | age 12,702, res 12,721, hits 0, size 44, gap 12,413 | age 8,023, res 11,212, hits 2, size 97, gap 2,627 |
| I | 22.49% | 90% | 8% | age 1,946, res 1,982, hits 0, size 102, gap 1,594 | age 697, res 791, hits 0, size 241, gap 285 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 16,165, res 16,165, hits 0, size 161, gap 16,165; it was requested again 117,833 requests later. Also in the sample, never requested again: age 4,286, res 19,255, hits 1, size 161, gap 14,969.
* evicted: age 15,322, res 15,322, hits 0, size 130, gap 15,322; it was requested again 302,537 requests later. Also in the sample, never requested again: age 11,293, res 11,293, hits 0, size 171, gap 11,293.
* evicted: age 12,429, res 12,429, hits 0, size 147, gap 12,429; it was requested again 48,109 requests later. Also in the sample, never requested again: age 1,079, res 1,079, hits 0, size 152, gap 1,079.
* evicted: age 16,251, res 16,251, hits 0, size 131, gap 16,251; it was requested again 458,345 requests later. Also in the sample, never requested again: age 2,085, res 2,085, hits 0, size 154, gap 2,085.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
