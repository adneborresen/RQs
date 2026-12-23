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
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.38 | 31.65 | 15.63 | 51.99 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 15 | 40.36 | 70.46 | 87.34 | 2.35 | 17.89 | 32.83 | 16.38 | 52.14 | 54.40 | 29.41 | `age / (hits + 1) + size` |
| 13 | 41.75 | 70.59 | 87.91 | 2.75 | 16.82 | 34.71 | 18.53 | 52.82 | 56.11 | 35.53 | `age + 10 * size` |
| 9 | 42.53 | 70.51 | 87.34 | 2.33 | 28.79 | 33.61 | 16.79 | 53.49 | 62.44 | 27.47 | `age / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 10 | 43.67 | 70.48 | 87.89 | 2.34 | 28.78 | 34.42 | 17.30 | 54.38 | 70.09 | 27.32 | `age - 1000 * hits` |
| 12 | 43.89 | 70.51 | 88.08 | 2.36 | 29.56 | 37.31 | 19.65 | 55.54 | 60.00 | 31.96 | `2 * age - gap` |
| 16 | 43.92 | 70.63 | 88.12 | 2.35 | 29.16 | 36.93 | 18.95 | 54.99 | 62.48 | 31.67 | `max(age / (hits + 1), gap)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 14 | 48.30 | 72.39 | 89.53 | 2.46 | 38.14 | 43.17 | 24.82 | 55.00 | 68.33 | 40.86 | `if(hits, gap, age)` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age / (hits + 1)` | mean 43.00; better on E, F, I, H | mean 42.53 | A +0.02, B -0.57, C -0.02, D -1.19, E -2.98, F -2.09, G -1.61, H +2.09, I -3.41 |
| 10 | `age - 1000 * hits` | mean 43.40; better on E, F, I | mean 43.67 | A -0.02, B -0.02, C -0.01, D -1.19, E -2.16, F -1.58, G -0.72, H +9.73, I -3.57 |
| 11 | `age * size / (hits + 1)` | mean 42.60; better on D, E, F, I | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.59, E -4.93, F -3.25, G -3.11, H -5.33, I -3.86 |
| 12 | `2 * age - gap` | mean 43.50; better on B, G, H | mean 43.89 | A +0.02, B +0.16, C +0.01, D -0.41, E +0.72, F +0.77, G +0.44, H -0.36, I +1.08 |
| 13 | `age + 10 * size` | mean 44.00; better on D, E | mean 41.75 | A +0.10, B -0.01, C +0.39, D -13.15, E -1.88, F -0.35, G -2.28, H -4.24, I +4.65 |
| 14 | `if(hits, gap, age)` | mean 44.20; better on G, H, B | mean 48.30 | A +1.90, B +1.62, C +0.11, D +8.17, E +6.59, F +5.94, G -0.10, H +7.98, I +9.97 |
| 15 | `age / (hits + 1) + size` | mean 43.20; better on D, E, F | mean 40.36 | A -0.03, B -0.57, C +0.00, D -12.08, E -3.75, F -2.50, G -2.96, H -5.96, I -1.47 |
| 16 | `max(age / (hits + 1), gap)` | mean 43.10; better on E, G, H | mean 43.92 | A +0.14, B +0.21, C -0.00, D -0.81, E +0.35, F +0.07, G -0.10, H +2.12, I +0.79 |

## Where rule 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 131,822, res 131,822, hits 0, size 50, gap 85,085 | age 50,244, res 50,514, hits 1, size 50, gap 940 |
| B | 87.03% | 36% | 24% | age 15,360, res 15,362, hits 0, size 139, gap 14,298 | age 5,932, res 6,052, hits 0, size 159, gap 4,564 |
| C | 2.32% | 10% | 9% | age 15,304, res 15,309, hits 0, size 94, gap 14,173 | age 6,518, res 6,578, hits 0, size 94, gap 5,751 |
| D | 11.36% | 4% | 1% | age 7,619, res 8,106, hits 0, size 699, gap 4,302 | age 6,840, res 13,873, hits 6, size 1,002, gap 995 |
| E | 29.72% | 59% | 19% | age 14,596, res 14,874, hits 0, size 189, gap 10,752 | age 7,064, res 7,724, hits 1, size 278, gap 126 |
| F | 12.31% | 63% | 10% | age 14,824, res 16,034, hits 0, size 586, gap 6,512 | age 3,056, res 3,622, hits 0, size 828, gap 1,303 |
| G | 51.62% | 53% | 23% | age 75,496, res 75,700, hits 0, size 43, gap 73,644 | age 20,398, res 20,914, hits 0, size 45, gap 18,374 |
| H | 51.20% | 88% | 14% | age 21,596, res 21,616, hits 0, size 44, gap 21,191 | age 10,592, res 12,330, hits 0, size 44, gap 4,584 |
| I | 22.32% | 90% | 7% | age 2,543, res 2,598, hits 0, size 102, gap 1,961 | age 762, res 872, hits 0, size 205, gap 256 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,919, res 11,919, hits 0, size 164, gap 11,919; it was requested again 52,917 requests later. Also in the sample, never requested again: age 2,896, res 2,896, hits 0, size 172, gap 2,896.
* evicted: age 11,021, res 11,021, hits 0, size 122, gap 11,021; it was requested again 229,928 requests later. Also in the sample, never requested again: age 3,122, res 3,122, hits 0, size 137, gap 3,122.
* evicted: age 22,271, res 22,271, hits 0, size 99, gap 22,271; it was requested again 577,702 requests later. Also in the sample, never requested again: age 740, res 740, hits 0, size 146, gap 740.
* evicted: age 14,626, res 14,626, hits 0, size 138, gap 14,626; it was requested again 205 requests later. Also in the sample, never requested again: age 1,473, res 1,473, hits 0, size 145, gap 1,473.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
