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
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.55 | 34.08 | 17.38 | 53.22 | 56.29 | 31.03 | `age * size` |
| 14 | 42.01 | 70.37 | 87.94 | 2.39 | 21.49 | 34.55 | 18.07 | 53.60 | 58.66 | 31.03 | `age * min(size, 1000)` |
| 15 | 42.36 | 72.06 | 87.77 | 2.33 | 26.80 | 34.18 | 17.69 | 50.49 | 61.51 | 28.40 | `age * size * (hits < 1) + age` |
| 10 | 42.53 | 70.51 | 87.35 | 2.33 | 28.78 | 33.62 | 16.77 | 53.48 | 62.43 | 27.48 | `age / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 43.08 | 70.50 | 87.69 | 2.35 | 28.68 | 35.79 | 18.31 | 54.48 | 59.95 | 29.95 | `age * (1 + (hits < 1))` |
| 11 | 43.28 | 70.46 | 87.74 | 2.35 | 28.88 | 36.12 | 18.75 | 54.77 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.68 | 20.88 | 53.88 | 58.64 | 40.48 | `size` |
| 13 | 44.52 | 70.53 | 88.15 | 2.44 | 30.27 | 37.89 | 20.89 | 55.96 | 60.89 | 33.68 | `res - hits * gap` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.76 | 38.87 | 21.74 | 56.63 | 60.88 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.47 | 2.49 | 27.28 | 39.23 | 22.72 | 56.61 | 63.03 | 35.35 | `0` |
| 3 | 45.36 | 73.43 | 87.61 | 2.34 | 39.97 | 34.64 | 17.05 | 51.24 | 74.26 | 27.72 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.48 | 2.45 | 38.27 | 43.15 | 24.78 | 54.98 | 68.32 | 40.67 | `gap` |
| 7 | 48.75 | 75.67 | 89.39 | 2.41 | 42.47 | 39.34 | 22.77 | 54.54 | 76.82 | 35.32 | `0 - res` |
| 16 | 50.37 | 75.76 | 88.16 | 2.35 | 69.36 | 38.24 | 18.21 | 55.16 | 77.75 | 28.35 | `max(age, gap) - hits * size` |
| 6 | 54.03 | 75.79 | 90.24 | 3.36 | 43.02 | 47.73 | 39.16 | 61.43 | 73.76 | 51.82 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size` | mean 43.20; better on D, E, F | mean 41.04 | A -0.01, B +0.03, C +0.04, D -13.41, E -2.51, F -1.50, G -1.88, H -4.07, I +0.14 |
| 10 | `age / (1 + hits)` | mean 43.00; better on G, H, E | mean 42.53 | A +0.02, B -0.56, C -0.02, D -1.17, E -2.97, F -2.11, G -1.62, H +2.07, I -3.41 |
| 11 | `if(hits, age - gap, age)` | mean 43.50; better on E, G, F | mean 43.28 | A -0.03, B -0.17, C -0.00, D -1.07, E -0.47, F -0.13, G -0.32, H -0.36, I -0.42 |
| 12 | `age * (1 + (hits < 1))` | mean 44.00; better on A, C | mean 43.08 | A +0.01, B -0.22, C -0.01, D -1.28, E -0.79, F -0.57, G -0.61, H -0.41, I -0.94 |
| 13 | `res - hits * gap` | mean 44.00; better on D, H | mean 44.52 | A -0.11, B -0.25, C -0.05, D +1.51, E -0.98, F -0.86, G -0.67, H +0.01, I -1.32 |
| 14 | `age * min(size, 1000)` | mean 43.30; better on A, D, I | mean 42.01 | A -0.12, B +0.03, C +0.04, D -8.46, E -2.04, F -0.81, G -1.50, H -1.69, I +0.14 |
| 15 | `age * size * (hits < 1) + age` | mean 42.50; better on A, C, D | mean 42.36 | A +1.57, B -0.14, C -0.02, D -3.15, E -2.41, F -1.19, G -4.61, H +1.16, I -2.49 |
| 16 | `max(age, gap) - hits * size` | mean 43.80; better on H, I, B | mean 50.37 | A +5.27, B +0.25, C -0.01, D +39.41, E +1.65, F -0.67, G +0.06, H +17.40, I -2.54 |

## Where rule 9 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 153,798, res 159,208, hits 1, size 50, gap 49,882 | age 57,504, res 59,439, hits 0, size 50, gap 37,807 |
| B | 87.66% | 37% | 24% | age 17,010, res 17,261, hits 0, size 139, gap 16,448 | age 6,451, res 6,544, hits 0, size 159, gap 5,870 |
| C | 2.35% | 11% | 9% | age 16,954, res 17,094, hits 0, size 94, gap 16,220 | age 6,902, res 6,983, hits 0, size 94, gap 6,624 |
| D | 11.31% | 4% | 0% | age 24,324, res 26,267, hits 0, size 704, gap 16,843 | age 5,304, res 10,388, hits 4, size 966, gap 1,010 |
| E | 32.11% | 62% | 20% | age 22,039, res 24,762, hits 0, size 192, gap 15,931 | age 5,000, res 5,194, hits 0, size 321, gap 2,570 |
| F | 14.02% | 67% | 12% | age 13,856, res 17,616, hits 1, size 620, gap 4,014 | age 3,592, res 4,008, hits 0, size 918, gap 2,240 |
| G | 52.61% | 54% | 23% | age 82,902, res 83,668, hits 0, size 43, gap 81,534 | age 21,406, res 22,000, hits 0, size 45, gap 20,972 |
| H | 52.88% | 88% | 12% | age 28,536, res 28,809, hits 0, size 44, gap 28,250 | age 10,345, res 11,284, hits 0, size 44, gap 10,058 |
| I | 25.79% | 91% | 8% | age 3,920, res 4,316, hits 0, size 102, gap 3,011 | age 920, res 1,020, hits 0, size 205, gap 600 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,934, res 13,939, hits 1, size 169, gap 5; it was requested again 136,587 requests later. Also in the sample, never requested again: age 8,765, res 8,765, hits 0, size 186, gap 8,765.
* evicted: age 8,612, res 8,612, hits 0, size 164, gap 8,612; it was requested again 188,313 requests later. Also in the sample, never requested again: age 1,981, res 1,981, hits 0, size 164, gap 1,981.
* evicted: age 19,952, res 19,952, hits 0, size 102, gap 19,952; it was requested again 96,131 requests later. Also in the sample, never requested again: age 10,983, res 10,983, hits 0, size 133, gap 10,983.
* evicted: age 16,893, res 16,893, hits 0, size 125, gap 16,893; it was requested again 335,327 requests later. Also in the sample, never requested again: age 308, res 308, hits 0, size 152, gap 308.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
