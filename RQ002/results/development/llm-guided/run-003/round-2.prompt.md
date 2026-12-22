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
| 12 | 39.85 | 70.42 | 87.37 | 2.34 | 18.46 | 31.71 | 15.56 | 51.72 | 54.04 | 27.04 | `(size + 100) * age / (hits + 1)` |
| 16 | 39.86 | 70.50 | 87.08 | 2.33 | 19.66 | 31.27 | 15.46 | 51.23 | 54.62 | 26.58 | `size * age / (hits + 0.3)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `size * age / (hits + 1)` |
| 13 | 40.26 | 70.52 | 87.46 | 2.35 | 19.95 | 32.02 | 15.64 | 51.83 | 55.30 | 27.28 | `size * (age + gap) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 40.52 | 70.36 | 87.63 | 2.35 | 19.75 | 33.10 | 16.13 | 52.28 | 55.09 | 28.01 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 14 | 40.88 | 70.46 | 87.77 | 2.38 | 18.19 | 34.02 | 17.04 | 53.24 | 55.59 | 29.21 | `size * age * (1 + age / gap) / (hits + 1)` |
| 9 | 41.03 | 70.48 | 87.94 | 2.40 | 16.53 | 34.08 | 17.38 | 53.20 | 56.27 | 31.03 | `size * age` |
| 11 | 41.20 | 70.51 | 87.95 | 2.37 | 18.88 | 34.33 | 17.05 | 52.91 | 56.50 | 30.33 | `size * res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.89 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.71 | 20.91 | 53.88 | 58.67 | 40.48 | `size` |
| 1 | 44.83 | 70.63 | 88.41 | 2.49 | 28.79 | 38.87 | 21.75 | 56.62 | 60.88 | 35.00 | `res` |
| 8 | 45.22 | 71.62 | 88.47 | 2.49 | 27.37 | 39.22 | 22.75 | 56.61 | 63.04 | 35.38 | `0` |
| 3 | 45.40 | 73.45 | 87.63 | 2.34 | 40.17 | 34.70 | 17.08 | 51.30 | 74.22 | 27.75 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.47 | 2.46 | 38.06 | 43.13 | 24.77 | 54.97 | 68.34 | 40.64 | `gap` |
| 7 | 48.73 | 75.60 | 89.41 | 2.40 | 42.14 | 39.27 | 22.77 | 54.59 | 76.76 | 35.64 | `0 - res` |
| 6 | 54.02 | 75.78 | 90.25 | 3.36 | 43.09 | 47.79 | 39.15 | 61.28 | 73.67 | 51.83 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `size * age` | mean 41.60; better on H, D, G | mean 41.03 | A -0.01, B +0.03, C +0.04, D -13.41, E -2.51, F -1.50, G -1.90, H -4.09, I +0.15 |
| 10 | `size * age / (hits + 1)` | mean 40.40; better on E, G, I, H | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.56, E -4.91, F -3.26, G -3.11, H -5.37, I -3.88 |
| 11 | `size * res / (hits + 1)` | mean 41.00; better on I, F, E, G | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.91, E -4.55, F -4.70, G -3.70, H -4.38, I -4.67 |
| 12 | `(size + 100) * age / (hits + 1)` | mean 40.60; better on E, G, H, F | mean 39.85 | A -0.07, B -0.54, C -0.01, D -11.49, E -4.88, F -3.32, G -3.37, H -6.33, I -3.84 |
| 13 | `size * (age + gap) / (hits + 1)` | mean 40.70; better on G, E, H, I | mean 40.26 | A +0.03, B -0.45, C -0.00, D -10.00, E -4.57, F -3.24, G -3.26, H -5.07, I -3.61 |
| 14 | `size * age * (1 + age / gap) / (hits + 1)` | mean 40.60; better on D, H, E, G | mean 40.88 | A -0.03, B -0.14, C +0.02, D -11.76, E -2.57, F -1.85, G -1.86, H -4.78, I -1.68 |
| 15 | `size * age * res / ((hits + 1) * (hits + 1))` | mean 40.50; better on I, E, G, F | mean 40.52 | A -0.13, B -0.28, C -0.00, D -10.20, E -3.49, F -2.75, G -2.82, H -5.27, I -2.87 |
| 16 | `size * age / (hits + 0.3)` | mean 40.30; better on E, G, I, F | mean 39.86 | A +0.01, B -0.83, C -0.02, D -10.29, E -5.32, F -3.42, G -3.86, H -5.74, I -4.31 |

## Where rule 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 107,878, res 107,878, hits 0, size 50, gap 77,648 | age 52,812, res 53,660, hits 0, size 50, gap 2,841 |
| B | 86.94% | 36% | 25% | age 15,344, res 15,344, hits 0, size 139, gap 14,526 | age 6,620, res 6,674, hits 0, size 160, gap 5,150 |
| C | 2.32% | 10% | 9% | age 15,338, res 15,354, hits 0, size 94, gap 14,250 | age 6,401, res 6,510, hits 0, size 94, gap 5,651 |
| D | 11.31% | 4% | 1% | age 7,851, res 8,205, hits 0, size 700, gap 4,898 | age 8,488, res 15,430, hits 7, size 950, gap 981 |
| E | 29.75% | 59% | 22% | age 12,838, res 12,946, hits 0, size 192, gap 9,748 | age 6,821, res 7,285, hits 1, size 298, gap 138 |
| F | 12.25% | 62% | 13% | age 14,246, res 15,302, hits 0, size 585, gap 6,246 | age 2,986, res 3,426, hits 0, size 840, gap 1,191 |
| G | 51.26% | 52% | 26% | age 60,368, res 60,436, hits 0, size 43, gap 59,161 | age 22,315, res 22,892, hits 0, size 68, gap 19,064 |
| H | 49.75% | 87% | 15% | age 15,246, res 15,280, hits 0, size 44, gap 14,912 | age 8,982, res 11,624, hits 1, size 72, gap 3,165 |
| I | 22.43% | 90% | 8% | age 2,150, res 2,191, hits 0, size 102, gap 1,724 | age 716, res 808, hits 0, size 240, gap 262 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 33,598, res 33,602, hits 2, size 145, gap 1; it was requested again 298,350 requests later. Also in the sample, never requested again: age 4,719, res 4,719, hits 0, size 156, gap 4,719.
* evicted: age 11,617, res 11,617, hits 0, size 129, gap 11,617; it was requested again 394,387 requests later. Also in the sample, never requested again: age 3,550, res 3,550, hits 0, size 133, gap 3,550.
* evicted: age 15,063, res 15,063, hits 0, size 150, gap 15,063; it was requested again 309,867 requests later. Also in the sample, never requested again: age 1,224, res 1,224, hits 0, size 173, gap 1,224.
* evicted: age 36,346, res 36,347, hits 1, size 110, gap 1; it was requested again 334,310 requests later. Also in the sample, never requested again: age 7,764, res 7,764, hits 0, size 173, gap 7,764.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
