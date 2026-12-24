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
| 29 | 39.85 | 70.42 | 87.37 | 2.35 | 18.41 | 31.73 | 15.56 | 51.73 | 54.02 | 27.04 | `age * (size + 100) / (hits + 1)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.03 | 27.00 | `age * size / (hits + 1)` |
| 30 | 40.01 | 70.54 | 87.44 | 2.35 | 18.88 | 32.39 | 15.76 | 50.48 | 55.23 | 27.02 | `min(age, 40000) * size / (hits + 1)` |
| 20 | 40.09 | 70.57 | 87.58 | 2.35 | 19.33 | 32.61 | 15.86 | 50.11 | 55.33 | 27.05 | `min(age, 20000) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 40.20 | 70.48 | 87.79 | 2.36 | 17.46 | 32.15 | 15.89 | 52.58 | 55.47 | 27.62 | `age * size * (1 + (gap < age)) / (hits + 1)` |
| 32 | 40.20 | 70.48 | 87.72 | 2.36 | 17.70 | 32.10 | 15.91 | 52.54 | 55.44 | 27.57 | `age * size / (hits + 1 + gap / (age + 1))` |
| 26 | 40.22 | 70.48 | 87.70 | 2.36 | 17.32 | 32.34 | 16.02 | 52.50 | 55.56 | 27.65 | `age * size / (hits + 3)` |
| 19 | 40.26 | 70.52 | 87.44 | 2.35 | 19.95 | 32.03 | 15.63 | 51.83 | 55.32 | 27.29 | `(age + gap) * size / (hits + 1)` |
| 31 | 40.44 | 70.51 | 87.77 | 2.36 | 19.27 | 32.37 | 15.73 | 52.38 | 55.89 | 27.63 | `if(hits, (age + gap) * size / (hits + 1), age * size)` |
| 23 | 40.65 | 70.62 | 87.62 | 2.37 | 18.80 | 32.46 | 16.97 | 52.55 | 56.54 | 27.94 | `age * size * size / (hits + 1)` |
| 17 | 40.78 | 70.50 | 87.17 | 2.33 | 23.27 | 31.62 | 15.23 | 51.47 | 59.00 | 26.46 | `age * size / (hits * hits + 1)` |
| 28 | 40.85 | 70.51 | 87.77 | 2.36 | 18.65 | 33.63 | 16.63 | 52.66 | 56.10 | 29.39 | `(age + res) * size / (hits + 1)` |
| 12 | 41.03 | 70.48 | 87.94 | 2.40 | 16.49 | 34.08 | 17.37 | 53.19 | 56.29 | 31.04 | `age * size` |
| 27 | 41.08 | 70.47 | 87.90 | 2.38 | 18.05 | 34.50 | 17.34 | 53.43 | 55.82 | 29.84 | `age * size / (hits + 1) * max(1, age / (gap + 1))` |
| 21 | 41.17 | 70.49 | 88.07 | 2.40 | 16.66 | 34.22 | 17.50 | 53.44 | 56.33 | 31.40 | `age * size / (1 + hits / res)` |
| 24 | 41.17 | 70.37 | 87.40 | 2.35 | 23.26 | 32.00 | 16.02 | 52.28 | 59.89 | 27.00 | `age * min(size, 1000) / (hits + 1)` |
| 13 | 41.40 | 71.13 | 88.23 | 2.37 | 25.70 | 33.28 | 17.00 | 49.98 | 57.10 | 27.78 | `size / (hits + 1)` |
| 25 | 41.56 | 70.53 | 88.03 | 2.38 | 20.69 | 34.90 | 17.07 | 52.88 | 56.35 | 31.22 | `age * size / (hits + 1) + gap * size` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.46 | 27.48 | `age / (hits + 1)` |
| 16 | 42.64 | 70.64 | 87.91 | 2.90 | 19.02 | 34.79 | 19.53 | 52.85 | 57.33 | 38.81 | `age + 50 * size` |
| 15 | 42.96 | 73.05 | 87.88 | 2.34 | 28.11 | 34.29 | 17.92 | 51.51 | 62.96 | 28.55 | `if(hits, age - gap, age + 1000000000)` |
| 11 | 42.99 | 73.05 | 87.94 | 2.33 | 27.96 | 34.63 | 18.00 | 51.55 | 62.82 | 28.61 | `if(hits, age, age + 1000000000)` |
| 14 | 43.45 | 70.45 | 87.38 | 2.35 | 30.50 | 34.92 | 17.38 | 53.96 | 65.72 | 28.37 | `age - hits * gap` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `age` |
| 18 | 44.38 | 71.00 | 89.38 | 2.38 | 29.53 | 39.50 | 20.11 | 52.51 | 58.88 | 36.16 | `if(hits, gap, age) * size / (hits + 1)` |
| 4 | 44.41 | 71.00 | 89.53 | 2.86 | 24.66 | 37.69 | 20.88 | 53.92 | 58.66 | 40.49 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.65 | 38.87 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.46 | 2.49 | 27.26 | 39.20 | 22.73 | 56.63 | 63.05 | 35.37 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.76 | 34.68 | 17.07 | 51.27 | 74.29 | 27.68 | `0 - hits` |
| 5 | 48.29 | 72.39 | 89.48 | 2.46 | 38.51 | 43.10 | 24.80 | 54.98 | 68.27 | 40.63 | `gap` |
| 7 | 48.75 | 75.62 | 89.38 | 2.40 | 42.43 | 39.16 | 22.63 | 54.73 | 76.75 | 35.64 | `0 - res` |
| 6 | 54.00 | 75.74 | 90.25 | 3.37 | 43.20 | 47.64 | 39.15 | 61.31 | 73.73 | 51.58 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * size / (hits + 1) + gap * size` | mean 40.10; better on E, G, I | mean 41.56 | A +0.05, B +0.63, C +0.02, D +2.30, E +3.22, F +1.44, G +0.90, H +1.32, I +4.22 |
| 26 | `age * size / (hits + 3)` | mean 40.30; better on D, H | mean 40.22 | A -0.00, B +0.30, C +0.01, D -1.07, E +0.66, F +0.40, G +0.52, H +0.54, I +0.65 |
| 27 | `age * size / (hits + 1) * max(1, age / (gap + 1))` | mean 40.10; better on E, G, I | mean 41.08 | A -0.01, B +0.50, C +0.03, D -0.35, E +2.83, F +1.72, G +1.45, H +0.79, I +2.84 |
| 28 | `(age + res) * size / (hits + 1)` | mean 40.30; better on D, H | mean 40.85 | A +0.03, B +0.37, C +0.01, D +0.25, E +1.95, F +1.01, G +0.67, H +1.08, I +2.39 |
| 29 | `age * (size + 100) / (hits + 1)` | mean 40.00; better on A, C | mean 39.85 | A -0.06, B -0.03, C -0.01, D +0.02, E +0.05, F -0.06, G -0.25, H -1.01, I +0.04 |
| 30 | `min(age, 40000) * size / (hits + 1)` | mean 39.90; better on G, D | mean 40.01 | A -0.04, B -0.15, C +0.00, D -0.45, E -0.22, F -0.10, G +0.37, H -0.10, I -0.04 |
| 31 | `if(hits, (age + gap) * size / (hits + 1), age * size)` | mean 40.30; better on B, E | mean 40.44 | A +0.03, B +0.37, C +0.00, D +0.88, E +0.69, F +0.11, G +0.40, H +0.87, I +0.63 |
| 32 | `age * size / (hits + 1 + gap / (age + 1))` | mean 40.10; better on B, E, F | mean 40.20 | A -0.00, B +0.32, C +0.01, D -0.70, E +0.42, F +0.28, G +0.55, H +0.42, I +0.57 |

## Where rule 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 114,165, res 114,165, hits 0, size 50, gap 92,354 | age 60,288, res 60,288, hits 1, size 50, gap 1,122 |
| B | 86.94% | 36% | 25% | age 15,438, res 15,443, hits 0, size 139, gap 14,594 | age 6,656, res 6,728, hits 0, size 159, gap 5,190 |
| C | 2.31% | 10% | 9% | age 15,292, res 15,297, hits 0, size 94, gap 14,088 | age 6,426, res 6,460, hits 0, size 94, gap 5,738 |
| D | 11.31% | 4% | 1% | age 7,792, res 8,196, hits 0, size 700, gap 4,677 | age 8,308, res 14,955, hits 7, size 948, gap 990 |
| E | 29.78% | 59% | 22% | age 12,980, res 13,146, hits 0, size 182, gap 9,910 | age 7,233, res 7,992, hits 2, size 294, gap 122 |
| F | 12.26% | 62% | 13% | age 13,980, res 15,185, hits 0, size 587, gap 6,135 | age 2,932, res 3,389, hits 0, size 862, gap 1,194 |
| G | 51.29% | 52% | 26% | age 60,032, res 60,073, hits 0, size 43, gap 58,168 | age 21,834, res 22,140, hits 0, size 68, gap 18,313 |
| H | 49.72% | 87% | 15% | age 15,310, res 15,338, hits 0, size 44, gap 15,000 | age 9,424, res 11,966, hits 1, size 89, gap 3,268 |
| I | 22.43% | 90% | 7% | age 2,138, res 2,180, hits 0, size 102, gap 1,683 | age 696, res 788, hits 0, size 239, gap 275 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 20,814, res 20,814, hits 0, size 103, gap 20,814; it was requested again 289,650 requests later. Also in the sample, never requested again: age 9,647, res 9,647, hits 0, size 155, gap 9,647.
* evicted: age 12,526, res 12,526, hits 0, size 162, gap 12,526; it was requested again 501,416 requests later. Also in the sample, never requested again: age 11,842, res 11,842, hits 0, size 165, gap 11,842.
* evicted: age 17,023, res 17,023, hits 0, size 102, gap 17,023; it was requested again 199,251 requests later. Also in the sample, never requested again: age 11,056, res 11,056, hits 0, size 158, gap 11,056.
* evicted: age 13,024, res 13,024, hits 0, size 149, gap 13,024; it was requested again 41,294 requests later. Also in the sample, never requested again: age 11,281, res 11,281, hits 0, size 149, gap 11,281.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
