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
| 22 | 39.87 | 70.49 | 87.16 | 2.35 | 19.10 | 31.42 | 15.56 | 51.40 | 54.59 | 26.72 | `age * size * (hits < 1) + age * size / (1 + hits)` |
| 18 | 39.99 | 70.48 | 87.39 | 2.35 | 18.39 | 31.68 | 15.62 | 51.98 | 55.02 | 26.98 | `age * size / (1 + hits)` |
| 23 | 40.65 | 70.62 | 87.63 | 2.36 | 18.77 | 32.47 | 16.99 | 52.59 | 56.58 | 27.87 | `age * size * size / (1 + hits)` |
| 19 | 40.79 | 70.50 | 87.17 | 2.33 | 23.30 | 31.59 | 15.23 | 51.47 | 59.02 | 26.47 | `age * size / (1 + hits * hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 40.92 | 70.46 | 87.77 | 2.39 | 17.68 | 33.60 | 17.36 | 53.07 | 55.47 | 30.47 | `if(hits, age - gap, age) * size` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.55 | 34.08 | 17.38 | 53.22 | 56.29 | 31.03 | `age * size` |
| 21 | 41.32 | 70.50 | 88.15 | 2.41 | 16.61 | 34.50 | 17.65 | 53.51 | 56.70 | 31.83 | `max(age, gap) * size` |
| 24 | 41.50 | 70.49 | 88.21 | 2.42 | 16.58 | 34.90 | 18.00 | 53.74 | 56.60 | 32.54 | `age * size * (1 + (age > gap))` |
| 17 | 41.72 | 70.63 | 88.10 | 2.53 | 16.99 | 34.55 | 18.42 | 53.94 | 57.52 | 32.84 | `age * size * size` |
| 14 | 42.01 | 70.37 | 87.94 | 2.39 | 21.49 | 34.55 | 18.07 | 53.60 | 58.66 | 31.03 | `age * min(size, 1000)` |
| 15 | 42.36 | 72.06 | 87.77 | 2.33 | 26.80 | 34.18 | 17.69 | 50.49 | 61.51 | 28.40 | `age * size * (hits < 1) + age` |
| 10 | 42.53 | 70.51 | 87.35 | 2.33 | 28.78 | 33.62 | 16.77 | 53.48 | 62.43 | 27.48 | `age / (1 + hits)` |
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
| 17 | `age * size * size` | mean 40.70; better on D, H, A | mean 41.72 | A +0.14, B +0.16, C +0.13, D +0.44, E +0.46, F +1.04, G +0.72, H +1.23, I +1.82 |
| 18 | `age * size / (1 + hits)` | mean 40.90; better on B, E | mean 39.99 | A -0.00, B -0.55, C -0.04, D +1.84, E -2.41, F -1.76, G -1.23, H -1.27, I -4.05 |
| 19 | `age * size / (1 + hits * hits)` | mean 40.90; better on I, F, G | mean 40.79 | A +0.02, B -0.77, C -0.06, D +6.75, E -2.49, F -2.15, G -1.74, H +2.73, I -4.56 |
| 20 | `if(hits, age - gap, age) * size` | mean 41.20; better on E, G, H | mean 40.92 | A -0.02, B -0.17, C -0.01, D +1.13, E -0.48, F -0.02, G -0.14, H -0.82, I -0.56 |
| 21 | `max(age, gap) * size` | mean 41.10; better on B, E, F | mean 41.32 | A +0.02, B +0.21, C +0.02, D +0.06, E +0.42, F +0.27, G +0.29, H +0.40, I +0.80 |
| 22 | `age * size * (hits < 1) + age * size / (1 + hits)` | mean 41.30; better on I, E | mean 39.87 | A +0.01, B -0.78, C -0.05, D +2.55, E -2.67, F -1.82, G -1.82, H -1.70, I -4.30 |
| 23 | `age * size * size / (1 + hits)` | mean 40.70; better on D, I | mean 40.65 | A +0.14, B -0.31, C -0.03, D +2.22, E -1.62, F -0.39, G -0.63, H +0.29, I -3.16 |
| 24 | `age * size * (1 + (age > gap))` | mean 41.00; better on B, E, H | mean 41.50 | A +0.01, B +0.27, C +0.03, D +0.03, E +0.82, F +0.62, G +0.53, H +0.31, I +1.51 |

## Where rule 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 89,538, res 89,538, hits 0, size 50, gap 71,406 | age 46,090, res 46,567, hits 1, size 50, gap 768 |
| B | 86.75% | 36% | 24% | age 13,224, res 13,224, hits 0, size 139, gap 12,462 | age 6,168, res 6,312, hits 0, size 159, gap 3,724 |
| C | 2.31% | 10% | 9% | age 13,831, res 13,831, hits 0, size 94, gap 12,838 | age 6,054, res 6,119, hits 0, size 94, gap 4,482 |
| D | 11.46% | 5% | 1% | age 4,988, res 5,190, hits 0, size 697, gap 3,249 | age 9,078, res 15,526, hits 7, size 966, gap 989 |
| E | 29.47% | 58% | 19% | age 11,808, res 11,854, hits 0, size 189, gap 8,426 | age 10,579, res 11,950, hits 2, size 280, gap 53 |
| F | 12.20% | 62% | 9% | age 14,877, res 15,937, hits 0, size 589, gap 5,491 | age 3,554, res 4,172, hits 0, size 824, gap 1,056 |
| G | 51.14% | 52% | 23% | age 69,752, res 69,806, hits 0, size 43, gap 67,878 | age 20,981, res 21,574, hits 0, size 53, gap 15,338 |
| H | 50.69% | 88% | 15% | age 17,306, res 17,316, hits 0, size 44, gap 17,017 | age 11,195, res 13,724, hits 1, size 68, gap 3,689 |
| I | 22.13% | 90% | 7% | age 2,078, res 2,093, hits 0, size 102, gap 1,582 | age 858, res 1,019, hits 1, size 205, gap 191 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,371, res 8,371, hits 0, size 129, gap 8,371; it was requested again 59,787 requests later. Also in the sample, never requested again: age 23,679, res 23,684, hits 2, size 157, gap 2.
* evicted: age 10,642, res 10,642, hits 0, size 130, gap 10,642; it was requested again 410,982 requests later. Also in the sample, never requested again: age 6,301, res 6,312, hits 1, size 146, gap 11.
* evicted: age 10,198, res 10,198, hits 0, size 141, gap 10,198; it was requested again 238,713 requests later. Also in the sample, never requested again: age 3,914, res 3,914, hits 0, size 143, gap 3,914.
* evicted: age 15,203, res 15,203, hits 0, size 102, gap 15,203; it was requested again 234,551 requests later. Also in the sample, never requested again: age 22,059, res 22,085, hits 1, size 104, gap 26.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
