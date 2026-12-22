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
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.38 | 31.66 | 15.52 | 51.86 | 54.61 | 26.98 | `age * (size + 28) / (hits + 1)` |
| 14 | 39.98 | 70.44 | 87.62 | 2.36 | 17.23 | 31.95 | 15.89 | 52.27 | 54.52 | 27.56 | `age * (size + 32) * (age / res + 1 / (hits + 1))` |
| 15 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 12 | 40.43 | 70.35 | 87.69 | 2.35 | 18.41 | 33.27 | 16.50 | 52.47 | 54.49 | 28.38 | `age * age * (size + 28) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 40.61 | 70.49 | 87.02 | 2.33 | 22.91 | 31.57 | 15.36 | 51.00 | 58.33 | 26.45 | `age * (size + 28) / ((hits + 1) * (hits + 1))` |
| 9 | 40.95 | 70.46 | 87.94 | 2.39 | 16.51 | 34.10 | 17.23 | 53.06 | 55.91 | 30.94 | `age * (size + 24)` |
| 11 | 41.05 | 70.49 | 87.94 | 2.36 | 18.71 | 34.30 | 16.76 | 52.72 | 56.08 | 30.14 | `res * (size + 28) / (hits + 1)` |
| 16 | 42.54 | 70.51 | 87.35 | 2.33 | 28.89 | 33.62 | 16.77 | 53.48 | 62.46 | 27.48 | `age / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.89 | 55.09 | 60.37 | 30.88 | `age` |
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
| 9 | `age * (size + 24)` | mean 41.30; better on D, H, G, E | mean 40.95 | A -0.03, B +0.03, C +0.04, D -13.45, E -2.49, F -1.66, G -2.03, H -4.46, I +0.06 |
| 10 | `age * (size + 28) / (hits + 1)` | mean 39.80; better on I, E, F, G, H | mean 39.91 | A -0.03, B -0.52, C -0.00, D -11.58, E -4.93, F -3.36, G -3.23, H -5.75, I -3.90 |
| 11 | `res * (size + 28) / (hits + 1)` | mean 40.30; better on I, F, E, G | mean 41.05 | A -0.15, B -0.47, C -0.12, D -9.94, E -4.57, F -4.99, G -3.90, H -4.81, I -4.86 |
| 12 | `age * age * (size + 28) / (hits + 1)` | mean 40.10; better on D, H, E, I | mean 40.43 | A -0.15, B -0.22, C +0.00, D -11.55, E -3.33, F -2.39, G -2.62, H -5.88, I -2.50 |
| 13 | `age * (size + 28) / ((hits + 1) * (hits + 1))` | mean 40.10; better on I, F, E, G | mean 40.61 | A -0.00, B -0.89, C -0.02, D -7.05, E -5.02, F -3.53, G -4.09, H -2.03, I -4.43 |
| 14 | `age * (size + 32) * (age / res + 1 / (hits + 1))` | mean 39.90; better on D, H, E, I | mean 39.98 | A -0.05, B -0.29, C +0.01, D -12.73, E -4.65, F -3.00, G -2.82, H -5.84, I -3.32 |
| 15 | `(age + gap) * (size + 32) / (hits + 1)` | mean 40.00; better on E, I, F, G | mean 40.17 | A -0.00, B -0.47, C -0.00, D -10.05, E -4.57, F -3.30, G -3.41, H -5.51, I -3.65 |
| 16 | `age / (hits + 1)` | mean 42.00; better on I, F, E, G | mean 42.54 | A +0.02, B -0.56, C -0.02, D -1.08, E -2.98, F -2.12, G -1.61, H +2.09, I -3.40 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 121,993, res 121,993, hits 0, size 50, gap 91,007 | age 57,596, res 57,596, hits 1, size 50, gap 1,413 |
| B | 86.98% | 36% | 24% | age 15,350, res 15,352, hits 0, size 139, gap 14,461 | age 6,246, res 6,351, hits 0, size 159, gap 4,854 |
| C | 2.32% | 10% | 9% | age 15,186, res 15,188, hits 0, size 94, gap 14,228 | age 6,400, res 6,449, hits 0, size 94, gap 5,588 |
| D | 11.35% | 4% | 1% | age 7,866, res 8,242, hits 0, size 699, gap 4,352 | age 7,942, res 14,128, hits 6, size 1,012, gap 982 |
| E | 29.74% | 59% | 20% | age 13,956, res 14,144, hits 0, size 190, gap 10,379 | age 7,048, res 7,696, hits 2, size 297, gap 115 |
| F | 12.23% | 62% | 11% | age 14,591, res 15,647, hits 0, size 588, gap 6,360 | age 3,050, res 3,500, hits 0, size 832, gap 1,272 |
| G | 51.41% | 53% | 25% | age 68,682, res 68,782, hits 0, size 43, gap 66,957 | age 21,030, res 21,539, hits 0, size 61, gap 18,292 |
| H | 50.60% | 88% | 14% | age 19,114, res 19,144, hits 0, size 44, gap 18,700 | age 10,109, res 12,380, hits 0, size 68, gap 3,838 |
| I | 22.34% | 90% | 7% | age 2,366, res 2,414, hits 0, size 102, gap 1,854 | age 726, res 843, hits 0, size 206, gap 268 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,479, res 13,479, hits 0, size 129, gap 13,479; it was requested again 155,670 requests later. Also in the sample, never requested again: age 15,209, res 15,226, hits 1, size 151, gap 17.
* evicted: age 19,141, res 19,141, hits 0, size 129, gap 19,141; it was requested again 284,098 requests later. Also in the sample, never requested again: age 8,246, res 8,246, hits 0, size 163, gap 8,246.
* evicted: age 11,729, res 11,729, hits 0, size 139, gap 11,729; it was requested again 169,182 requests later. Also in the sample, never requested again: age 7,469, res 7,469, hits 0, size 140, gap 7,469.
* evicted: age 18,491, res 18,491, hits 0, size 89, gap 18,491; it was requested again 325,008 requests later. Also in the sample, never requested again: age 9,069, res 9,069, hits 0, size 164, gap 9,069.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
