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
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.38 | 31.67 | 15.54 | 51.83 | 54.50 | 27.01 | `age * (size + 40) / (hits + 1)` |
| 9 | 39.99 | 70.48 | 87.39 | 2.35 | 18.41 | 31.66 | 15.63 | 51.98 | 54.99 | 27.03 | `age * size / (hits + 1)` |
| 14 | 40.16 | 70.48 | 87.42 | 2.35 | 19.93 | 32.01 | 15.59 | 51.64 | 54.80 | 27.23 | `(age + gap) * (size + 40) / (hits + 1)` |
| 12 | 40.25 | 70.45 | 87.53 | 2.36 | 17.29 | 32.72 | 16.37 | 52.18 | 54.50 | 28.83 | `age * (size + 40) / (min(hits, 3) + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 40.29 | 70.45 | 87.49 | 2.36 | 17.30 | 32.92 | 16.72 | 51.99 | 54.30 | 29.09 | `age * (size + 40) * if(hits, 1, 4)` |
| 16 | 40.44 | 70.34 | 87.69 | 2.35 | 18.39 | 33.31 | 16.53 | 52.46 | 54.45 | 28.41 | `age * age * (size + 40) / (hits + 1)` |
| 13 | 40.56 | 70.36 | 87.64 | 2.35 | 19.95 | 33.19 | 16.22 | 52.24 | 55.02 | 28.04 | `age * res * (size + 40) / ((hits + 1) * (hits + 1))` |
| 11 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.25 | 56.28 | 31.03 | `age * size` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `size` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - hits` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `gap` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - res` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 40.30; better on G, E, H, F | mean 39.99 | A -0.01, B -0.52, C +0.00, D -11.54, E -4.93, F -3.25, G -3.12, H -5.37, I -3.85 |
| 10 | `age * (size + 40) / (hits + 1)` | mean 40.10; better on G, E, F, H | mean 39.90 | A -0.05, B -0.53, C -0.00, D -11.57, E -4.92, F -3.33, G -3.26, H -5.87, I -3.88 |
| 11 | `age * size` | mean 41.30; better on H, D, G | mean 41.04 | A -0.01, B +0.03, C +0.04, D -13.44, E -2.53, F -1.50, G -1.85, H -4.09, I +0.15 |
| 12 | `age * (size + 40) / (min(hits, 3) + 1)` | mean 40.40; better on H, D, E, G | mean 40.25 | A -0.04, B -0.38, C +0.00, D -12.66, E -3.87, F -2.51, G -2.92, H -5.87, I -2.06 |
| 13 | `age * res * (size + 40) / ((hits + 1) * (hits + 1))` | mean 40.30; better on E, G, F, I | mean 40.56 | A -0.14, B -0.27, C -0.00, D -10.00, E -3.40, F -2.65, G -2.85, H -5.34, I -2.84 |
| 14 | `(age + gap) * (size + 40) / (hits + 1)` | mean 40.60; better on G, E, F | mean 40.16 | A -0.01, B -0.49, C -0.00, D -10.02, E -4.59, F -3.29, G -3.46, H -5.57, I -3.66 |
| 15 | `age * (size + 40) * if(hits, 1, 4)` | mean 40.70; better on E, G, F, H | mean 40.29 | A -0.04, B -0.41, C +0.00, D -12.65, E -3.67, F -2.16, G -3.11, H -6.06, I -1.80 |
| 16 | `age * age * (size + 40) / (hits + 1)` | mean 40.80; better on E, G, F, I | mean 40.44 | A -0.15, B -0.22, C -0.00, D -11.56, E -3.28, F -2.35, G -2.63, H -5.91, I -2.48 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 119,103, res 119,103, hits 0, size 50, gap 88,313 | age 58,562, res 58,562, hits 0, size 50, gap 3,854 |
| B | 86.96% | 36% | 25% | age 15,612, res 15,624, hits 0, size 139, gap 14,454 | age 6,349, res 6,468, hits 0, size 159, gap 5,081 |
| C | 2.32% | 10% | 9% | age 15,326, res 15,334, hits 0, size 94, gap 14,284 | age 6,392, res 6,464, hits 0, size 94, gap 5,656 |
| D | 11.35% | 4% | 1% | age 7,838, res 8,275, hits 0, size 699, gap 4,510 | age 8,497, res 15,297, hits 7, size 931, gap 983 |
| E | 29.73% | 59% | 21% | age 13,708, res 13,880, hits 0, size 192, gap 10,268 | age 7,798, res 8,718, hits 2, size 289, gap 110 |
| F | 12.24% | 62% | 11% | age 14,476, res 15,688, hits 0, size 589, gap 6,114 | age 3,166, res 3,606, hits 0, size 832, gap 1,273 |
| G | 51.38% | 53% | 25% | age 65,986, res 66,154, hits 0, size 43, gap 64,479 | age 20,860, res 21,566, hits 0, size 67, gap 17,638 |
| H | 50.45% | 88% | 15% | age 18,310, res 18,349, hits 0, size 44, gap 17,970 | age 10,116, res 12,445, hits 0, size 68, gap 3,848 |
| I | 22.40% | 90% | 7% | age 2,350, res 2,390, hits 0, size 102, gap 1,832 | age 721, res 824, hits 0, size 206, gap 258 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,390, res 13,390, hits 0, size 146, gap 13,390; it was requested again 187,478 requests later. Also in the sample, never requested again: age 3,779, res 3,779, hits 0, size 152, gap 3,779.
* evicted: age 21,148, res 21,148, hits 0, size 124, gap 21,148; it was requested again 568,259 requests later. Also in the sample, never requested again: age 6,922, res 6,922, hits 0, size 126, gap 6,922.
* evicted: age 16,927, res 16,927, hits 0, size 139, gap 16,927; it was requested again 720,809 requests later. Also in the sample, never requested again: age 6,606, res 6,606, hits 0, size 151, gap 6,606.
* evicted: age 16,464, res 16,464, hits 0, size 128, gap 16,464; it was requested again 64,142 requests later. Also in the sample, never requested again: age 2, res 2, hits 0, size 177, gap 2.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
