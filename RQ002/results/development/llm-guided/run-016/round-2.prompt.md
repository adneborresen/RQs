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
| 16 | 39.81 | 70.47 | 87.07 | 2.33 | 19.74 | 31.27 | 15.47 | 51.13 | 54.21 | 26.62 | `age * (size + 32) / (hits + 0.3)` |
| 15 | 39.87 | 70.37 | 87.36 | 2.33 | 18.75 | 32.00 | 15.78 | 51.69 | 53.41 | 27.16 | `age * (size + 400) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.38 | 2.35 | 18.37 | 31.64 | 15.53 | 51.85 | 54.59 | 27.01 | `age * (size + 32) / (hits + 1)` |
| 12 | 40.05 | 70.48 | 87.36 | 2.34 | 19.51 | 31.74 | 15.50 | 51.69 | 54.79 | 27.03 | `(age + res / (hits + 1)) * (size + 32) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.95 | 32.00 | 15.59 | 51.69 | 54.87 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 10 | 40.44 | 70.35 | 87.69 | 2.35 | 18.42 | 33.27 | 16.52 | 52.47 | 54.50 | 28.40 | `age * age * (size + 32) / (hits + 1)` |
| 11 | 40.62 | 70.48 | 87.01 | 2.33 | 23.02 | 31.60 | 15.36 | 50.99 | 58.32 | 26.44 | `age * (size + 32) / ((hits + 1) * (hits + 1))` |
| 13 | 42.54 | 70.51 | 87.35 | 2.33 | 28.82 | 33.61 | 16.79 | 53.49 | 62.43 | 27.53 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.87 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.70 | 20.88 | 53.89 | 58.70 | 40.48 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.69 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.34 | 39.18 | 22.75 | 56.61 | 63.05 | 35.37 | `0` |
| 3 | 45.40 | 73.41 | 87.61 | 2.34 | 40.49 | 34.72 | 17.03 | 51.25 | 74.07 | 27.73 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.46 | 38.16 | 43.11 | 24.77 | 54.96 | 68.33 | 40.65 | `gap` |
| 7 | 48.76 | 75.70 | 89.39 | 2.39 | 42.30 | 39.31 | 22.53 | 54.70 | 76.78 | 35.70 | `0 - res` |
| 6 | 54.01 | 75.77 | 90.24 | 3.35 | 42.85 | 47.78 | 38.89 | 61.51 | 73.70 | 52.02 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 32) / (hits + 1)` | mean 39.80; better on H, G, E, F, D | mean 39.91 | A -0.04, B -0.53, C -0.00, D -11.59, E -4.96, F -3.36, G -3.25, H -5.76, I -3.86 |
| 10 | `age * age * (size + 32) / (hits + 1)` | mean 40.00; better on H, G, E, D | mean 40.44 | A -0.15, B -0.22, C -0.00, D -11.54, E -3.32, F -2.37, G -2.63, H -5.86, I -2.47 |
| 11 | `age * (size + 32) / ((hits + 1) * (hits + 1))` | mean 40.00; better on I, F, E, G | mean 40.62 | A -0.01, B -0.90, C -0.03, D -6.94, E -4.99, F -3.53, G -4.11, H -2.03, I -4.43 |
| 12 | `(age + res / (hits + 1)) * (size + 32) / (hits + 1)` | mean 40.00; better on G, E, H, F | mean 40.05 | A -0.02, B -0.55, C -0.01, D -10.44, E -4.85, F -3.39, G -3.41, H -5.57, I -3.84 |
| 13 | `age / (hits + 1)` | mean 41.80; better on I, F, E, G | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.14, E -2.99, F -2.10, G -1.61, H +2.07, I -3.35 |
| 14 | `(age + gap) * (size + 32) / (hits + 1)` | mean 40.10; better on H, G, E, F | mean 40.18 | A -0.00, B -0.48, C -0.00, D -10.01, E -4.59, F -3.30, G -3.41, H -5.49, I -3.64 |
| 15 | `age * (size + 400) / (hits + 1)` | mean 40.20; better on H, E, F, D | mean 39.87 | A -0.12, B -0.56, C -0.02, D -11.20, E -4.60, F -3.11, G -3.41, H -6.95, I -3.71 |
| 16 | `age * (size + 32) / (hits + 0.3)` | mean 39.70; better on E, G, F, I | mean 39.81 | A -0.02, B -0.85, C -0.02, D -10.21, E -5.33, F -3.42, G -3.97, H -6.15, I -4.25 |

## Where rule 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 77,166, res 77,166, hits 0, size 50, gap 65,342 | age 48,798, res 48,798, hits 1, size 86, gap 675 |
| B | 86.61% | 36% | 24% | age 12,684, res 12,684, hits 0, size 139, gap 11,999 | age 6,456, res 6,628, hits 0, size 160, gap 3,664 |
| C | 2.31% | 10% | 9% | age 13,488, res 13,488, hits 0, size 94, gap 12,472 | age 5,813, res 5,850, hits 0, size 94, gap 4,347 |
| D | 11.55% | 6% | 1% | age 3,496, res 3,591, hits 0, size 690, gap 2,197 | age 8,782, res 15,942, hits 7, size 905, gap 974 |
| E | 29.37% | 58% | 21% | age 10,268, res 10,304, hits 0, size 186, gap 7,568 | age 13,458, res 15,672, hits 3, size 281, gap 52 |
| F | 12.09% | 62% | 10% | age 14,618, res 15,574, hits 0, size 573, gap 5,237 | age 3,330, res 4,022, hits 1, size 817, gap 958 |
| G | 50.83% | 52% | 25% | age 61,483, res 61,483, hits 0, size 43, gap 60,386 | age 22,291, res 22,846, hits 0, size 67, gap 15,544 |
| H | 50.03% | 87% | 16% | age 12,464, res 12,497, hits 0, size 44, gap 12,150 | age 13,364, res 27,568, hits 4, size 95, gap 2,466 |
| I | 22.04% | 90% | 7% | age 1,790, res 1,798, hits 0, size 102, gap 1,409 | age 856, res 988, hits 1, size 206, gap 188 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,976, res 9,976, hits 0, size 144, gap 9,976; it was requested again 52,281 requests later. Also in the sample, never requested again: age 68,218, res 68,240, hits 2, size 149, gap 20.
* evicted: age 14,689, res 14,689, hits 0, size 125, gap 14,689; it was requested again 295,123 requests later. Also in the sample, never requested again: age 8,805, res 8,807, hits 1, size 152, gap 2.
* evicted: age 13,557, res 13,557, hits 0, size 136, gap 13,557; it was requested again 153,987 requests later. Also in the sample, never requested again: age 14,463, res 14,488, hits 1, size 186, gap 25.
* evicted: age 20,333, res 20,333, hits 0, size 53, gap 20,333; it was requested again 22,047 requests later. Also in the sample, never requested again: age 4,881, res 4,881, hits 0, size 75, gap 4,881.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
