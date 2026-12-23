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
| 11 | 39.99 | 70.48 | 87.39 | 2.35 | 18.41 | 31.66 | 15.63 | 51.98 | 54.99 | 27.03 | `age * size / (hits + 1)` |
| 15 | 40.70 | 70.66 | 87.25 | 2.34 | 23.02 | 31.30 | 15.65 | 51.54 | 57.82 | 26.70 | `(age + size * 20) / (hits + 1)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.51 | 34.07 | 17.38 | 53.25 | 56.28 | 31.03 | `age * size` |
| 14 | 41.74 | 70.60 | 87.90 | 2.74 | 16.81 | 34.71 | 18.54 | 52.80 | 56.07 | 35.52 | `age + 10 * size` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 42.55 | 70.51 | 87.34 | 2.33 | 28.93 | 33.60 | 16.79 | 53.49 | 62.47 | 27.48 | `age / (hits + 1)` |
| 12 | 43.14 | 70.49 | 87.97 | 2.35 | 29.66 | 35.89 | 18.09 | 54.94 | 60.55 | 28.30 | `age - 100 * hits` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.87 | 36.11 | 18.75 | 54.77 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.68 | 37.71 | 20.88 | 53.87 | 58.68 | 40.52 | `size` |
| 1 | 44.83 | 70.64 | 88.41 | 2.49 | 28.78 | 38.87 | 21.75 | 56.63 | 60.90 | 34.99 | `res` |
| 16 | 45.12 | 70.95 | 89.51 | 2.55 | 28.20 | 39.98 | 23.23 | 53.76 | 58.89 | 39.00 | `if(hits, gap, age) * size` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.38 | 39.20 | 22.74 | 56.60 | 63.07 | 35.35 | `0` |
| 3 | 45.36 | 73.42 | 87.63 | 2.34 | 39.87 | 34.69 | 17.06 | 51.25 | 74.27 | 27.72 | `0 - hits` |
| 5 | 48.26 | 72.37 | 89.49 | 2.45 | 38.21 | 43.09 | 24.78 | 54.96 | 68.31 | 40.66 | `gap` |
| 7 | 48.80 | 75.66 | 89.38 | 2.42 | 42.41 | 39.36 | 22.64 | 54.59 | 76.89 | 35.81 | `0 - res` |
| 6 | 53.99 | 75.74 | 90.25 | 3.35 | 43.06 | 47.69 | 39.08 | 61.41 | 73.84 | 51.45 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size` | mean 43.20; better on B, G, E | mean 41.04 | A -0.01, B +0.03, C +0.04, D -13.44, E -2.53, F -1.50, G -1.85, H -4.09, I +0.15 |
| 10 | `age / (hits + 1)` | mean 43.30; better on D, E, F | mean 42.55 | A +0.01, B -0.57, C -0.02, D -1.02, E -2.99, F -2.09, G -1.61, H +2.10, I -3.40 |
| 11 | `age * size / (hits + 1)` | mean 42.90; better on D, E, B | mean 39.99 | A -0.01, B -0.52, C +0.00, D -11.54, E -4.93, F -3.25, G -3.12, H -5.37, I -3.85 |
| 12 | `age - 100 * hits` | mean 43.40; better on D, F, I | mean 43.14 | A -0.01, B +0.06, C -0.00, D -0.29, E -0.70, F -0.79, G -0.16, H +0.18, I -2.58 |
| 13 | `if(hits, age - gap, age)` | mean 43.80; better on E, F, D | mean 43.28 | A -0.03, B -0.16, C -0.00, D -1.08, E -0.48, F -0.13, G -0.33, H -0.37, I -0.41 |
| 14 | `age + 10 * size` | mean 43.40; better on H, B, G | mean 41.74 | A +0.10, B -0.00, C +0.39, D -13.14, E -1.88, F -0.34, G -2.30, H -4.30, I +4.64 |
| 15 | `(age + size * 20) / (hits + 1)` | mean 42.70; better on D, E, F, H | mean 40.70 | A +0.17, B -0.66, C -0.02, D -6.93, E -5.29, F -3.23, G -3.55, H -2.54, I -4.19 |
| 16 | `if(hits, gap, age) * size` | mean 44.00; better on E, F | mean 45.12 | A +0.46, B +1.60, C +0.20, D -1.75, E +3.39, F +4.35, G -1.33, H -1.47, I +8.12 |

## Where rule 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 127,493, res 127,493, hits 0, size 50, gap 88,427 | age 53,992, res 53,992, hits 0, size 50, gap 3,839 |
| B | 87.02% | 36% | 24% | age 15,361, res 15,373, hits 0, size 139, gap 14,418 | age 6,068, res 6,132, hits 0, size 159, gap 4,744 |
| C | 2.32% | 10% | 9% | age 15,466, res 15,487, hits 0, size 94, gap 14,279 | age 6,313, res 6,396, hits 0, size 94, gap 5,578 |
| D | 11.36% | 4% | 1% | age 7,475, res 7,830, hits 0, size 700, gap 4,518 | age 7,432, res 13,799, hits 6, size 938, gap 981 |
| E | 29.76% | 59% | 19% | age 14,426, res 14,655, hits 0, size 189, gap 10,876 | age 7,400, res 8,156, hits 2, size 286, gap 114 |
| F | 12.31% | 63% | 10% | age 14,536, res 15,842, hits 0, size 582, gap 6,590 | age 3,228, res 3,704, hits 0, size 822, gap 1,377 |
| G | 51.63% | 53% | 23% | age 75,654, res 75,784, hits 0, size 43, gap 73,934 | age 20,968, res 21,378, hits 0, size 45, gap 18,748 |
| H | 51.20% | 88% | 14% | age 21,518, res 21,534, hits 0, size 44, gap 21,162 | age 10,445, res 12,401, hits 0, size 44, gap 4,698 |
| I | 22.34% | 90% | 7% | age 2,542, res 2,599, hits 0, size 102, gap 1,962 | age 757, res 869, hits 0, size 205, gap 268 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,085, res 17,085, hits 0, size 158, gap 17,085; it was requested again 4,128 requests later. Also in the sample, never requested again: age 6,436, res 6,436, hits 0, size 185, gap 6,436.
* evicted: age 10,181, res 10,181, hits 0, size 169, gap 10,181; it was requested again 6,638 requests later. Also in the sample, never requested again: age 6,392, res 6,392, hits 0, size 175, gap 6,392.
* evicted: age 11,700, res 11,700, hits 0, size 168, gap 11,700; it was requested again 2,245 requests later. Also in the sample, never requested again: age 6,990, res 6,990, hits 0, size 176, gap 6,990.
* evicted: age 26,226, res 26,226, hits 0, size 95, gap 26,226; it was requested again 466,014 requests later. Also in the sample, never requested again: age 992, res 992, hits 0, size 145, gap 992.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
