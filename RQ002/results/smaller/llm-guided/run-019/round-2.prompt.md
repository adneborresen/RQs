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
| 16 | 39.83 | 70.41 | 87.37 | 2.34 | 18.39 | 31.77 | 15.58 | 51.70 | 53.90 | 27.05 | `age * (1 + size / 128) / (1 + hits)` |
| 14 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (1 + hits)` |
| 11 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.37 | 53.21 | 56.30 | 31.04 | `age * size` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.04 | 52.94 | 56.51 | 30.33 | `res * size / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 41.37 | 71.12 | 88.22 | 2.37 | 25.71 | 33.22 | 16.99 | 49.96 | 57.09 | 27.66 | `size / (1 + hits)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.64 | 16.79 | 53.48 | 62.43 | 27.49 | `age / (1 + hits)` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.75 | 54.78 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 12 | 43.72 | 70.47 | 87.89 | 2.34 | 29.18 | 34.46 | 17.28 | 54.39 | 70.12 | 27.33 | `age - 1000 * hits` |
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
| 9 | `age / (1 + hits)` | mean 43.00; better on B, E, F | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.10, E -2.95, F -2.09, G -1.62, H +2.07, I -3.39 |
| 10 | `size / (1 + hits)` | mean 43.80; better on D, I | mean 41.37 | A +0.12, B -1.31, C -0.49, D +1.10, E -4.47, F -3.90, G -3.93, H -1.59, I -12.83 |
| 11 | `age * size` | mean 44.00; better on D, I | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.46, E -2.52, F -1.51, G -1.89, H -4.06, I +0.16 |
| 12 | `age - 1000 * hits` | mean 43.40; better on B, E | mean 43.72 | A -0.02, B -0.02, C -0.01, D -0.78, E -2.13, F -1.60, G -0.71, H +9.77, I -3.55 |
| 13 | `if(hits, age - gap, age)` | mean 43.70; better on B, G, H | mean 43.28 | A -0.03, B -0.17, C +0.00, D -1.07, E -0.48, F -0.13, G -0.32, H -0.37, I -0.41 |
| 14 | `age * size / (1 + hits)` | mean 43.20; better on D, I, E | mean 39.98 | A -0.01, B -0.52, C -0.00, D -11.59, E -4.95, F -3.25, G -3.13, H -5.34, I -3.88 |
| 15 | `res * size / (1 + hits)` | mean 43.40; better on B, F | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.84, E -4.55, F -4.70, G -3.69, H -4.38, I -4.66 |
| 16 | `age * (1 + size / 128) / (1 + hits)` | mean 43.00; better on A, B, E | mean 39.83 | A -0.08, B -0.55, C -0.01, D -11.57, E -4.83, F -3.30, G -3.40, H -6.46, I -3.83 |

## Where rule 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 110,083, res 110,083, hits 0, size 50, gap 80,483 | age 45,085, res 45,085, hits 0, size 86, gap 4,260 |
| B | 86.92% | 36% | 25% | age 15,292, res 15,306, hits 0, size 140, gap 14,393 | age 6,692, res 6,816, hits 0, size 159, gap 5,185 |
| C | 2.31% | 10% | 9% | age 15,304, res 15,316, hits 0, size 94, gap 14,184 | age 6,345, res 6,424, hits 0, size 94, gap 5,584 |
| D | 11.31% | 4% | 1% | age 7,668, res 7,819, hits 0, size 699, gap 4,702 | age 8,754, res 15,139, hits 7, size 936, gap 997 |
| E | 29.82% | 59% | 22% | age 12,168, res 12,264, hits 0, size 189, gap 9,626 | age 6,758, res 7,276, hits 1, size 303, gap 133 |
| F | 12.27% | 62% | 13% | age 14,476, res 15,346, hits 0, size 571, gap 6,634 | age 2,994, res 3,404, hits 0, size 834, gap 1,222 |
| G | 51.25% | 52% | 26% | age 58,022, res 58,039, hits 0, size 43, gap 56,992 | age 21,636, res 22,061, hits 0, size 109, gap 18,077 |
| H | 49.50% | 87% | 15% | age 14,260, res 14,294, hits 0, size 44, gap 13,979 | age 8,780, res 11,234, hits 1, size 89, gap 3,278 |
| I | 22.41% | 90% | 8% | age 2,066, res 2,102, hits 0, size 102, gap 1,665 | age 708, res 804, hits 0, size 241, gap 265 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,703, res 10,703, hits 0, size 133, gap 10,703; it was requested again 302,994 requests later. Also in the sample, never requested again: age 6,285, res 6,285, hits 0, size 148, gap 6,285.
* evicted: age 12,668, res 12,668, hits 0, size 131, gap 12,668; it was requested again 556,785 requests later. Also in the sample, never requested again: age 12,163, res 12,163, hits 0, size 136, gap 12,163.
* evicted: age 40,062, res 40,067, hits 2, size 155, gap 1; it was requested again 332,064 requests later. Also in the sample, never requested again: age 6,911, res 6,911, hits 0, size 173, gap 6,911.
* evicted: age 18,522, res 18,522, hits 0, size 134, gap 18,522; it was requested again 333,674 requests later. Also in the sample, never requested again: age 10,410, res 10,410, hits 0, size 167, gap 10,410.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
