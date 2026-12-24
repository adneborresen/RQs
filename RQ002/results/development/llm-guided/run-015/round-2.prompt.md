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
| 15 | 39.81 | 70.49 | 87.01 | 2.33 | 20.16 | 31.22 | 15.49 | 50.88 | 54.15 | 26.55 | `age * (size + 32) / (hits + 0.2)` |
| 14 | 39.85 | 70.38 | 87.36 | 2.34 | 18.64 | 31.92 | 15.70 | 51.69 | 53.48 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.36 | 31.65 | 15.53 | 51.82 | 54.60 | 26.96 | `age * (size + 32) / (hits + 1)` |
| 13 | 40.16 | 70.48 | 87.43 | 2.35 | 19.89 | 32.00 | 15.59 | 51.66 | 54.84 | 27.25 | `(age + gap) * (size + 36) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 40.44 | 70.35 | 87.69 | 2.35 | 18.43 | 33.28 | 16.51 | 52.48 | 54.49 | 28.38 | `age * age * (size + 32) / (hits + 1)` |
| 16 | 40.55 | 70.36 | 87.63 | 2.35 | 19.90 | 33.19 | 16.21 | 52.25 | 55.02 | 28.06 | `age * res * (size + 36) / ((hits + 1) * (hits + 1))` |
| 9 | 40.94 | 70.45 | 87.94 | 2.39 | 16.53 | 34.11 | 17.22 | 53.04 | 55.83 | 30.92 | `age * (size + 28)` |
| 11 | 41.04 | 70.48 | 87.93 | 2.36 | 18.67 | 34.30 | 16.74 | 52.68 | 56.03 | 30.12 | `res * (size + 32) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.87 | `age` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.63 | 37.69 | 20.87 | 53.95 | 58.65 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.77 | 38.86 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.24 | 39.19 | 22.75 | 56.61 | 63.06 | 35.37 | `0` |
| 3 | 45.38 | 73.42 | 87.63 | 2.34 | 40.07 | 34.67 | 17.06 | 51.27 | 74.28 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.37 | 89.48 | 2.45 | 37.97 | 43.13 | 24.77 | 54.97 | 68.29 | 40.60 | `gap` |
| 7 | 48.74 | 75.70 | 89.40 | 2.40 | 42.21 | 39.23 | 22.66 | 54.59 | 76.77 | 35.67 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.35 | 42.98 | 47.84 | 39.01 | 61.32 | 73.83 | 51.57 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 28)` | mean 41.60; better on D, G, H, E | mean 40.94 | A -0.04, B +0.03, C +0.03, D -13.42, E -2.48, F -1.67, G -2.05, H -4.54, I +0.05 |
| 10 | `age * (size + 32) / (hits + 1)` | mean 40.10; better on E, F, G, I | mean 39.90 | A -0.04, B -0.54, C -0.00, D -11.59, E -4.94, F -3.35, G -3.28, H -5.78, I -3.91 |
| 11 | `res * (size + 32) / (hits + 1)` | mean 40.90; better on E, F, G, I | mean 41.04 | A -0.15, B -0.47, C -0.13, D -10.10, E -4.56, F -5.01, G -3.94, H -4.85, I -4.88 |
| 12 | `age * age * (size + 32) / (hits + 1)` | mean 40.40; better on D, E, G, H | mean 40.44 | A -0.15, B -0.22, C -0.00, D -11.52, E -3.31, F -2.37, G -2.62, H -5.88, I -2.49 |
| 13 | `(age + gap) * (size + 36) / (hits + 1)` | mean 40.10; better on E, F, G, I | mean 40.16 | A -0.01, B -0.49, C -0.01, D -10.06, E -4.59, F -3.30, G -3.43, H -5.54, I -3.62 |
| 14 | `age * (size + 300) / (hits + 1)` | mean 40.60; better on F, I, E, D | mean 39.85 | A -0.11, B -0.56, C -0.02, D -11.31, E -4.67, F -3.18, G -3.41, H -6.89, I -3.74 |
| 15 | `age * (size + 32) / (hits + 0.2)` | mean 40.00; better on E, F, G, I | mean 39.81 | A -0.00, B -0.90, C -0.03, D -9.79, E -5.37, F -3.40, G -4.22, H -6.22, I -4.31 |
| 16 | `age * res * (size + 36) / ((hits + 1) * (hits + 1))` | mean 40.20; better on E, F, G, I | mean 40.55 | A -0.13, B -0.28, C -0.00, D -10.05, E -3.40, F -2.67, G -2.85, H -5.35, I -2.81 |

## Where rule 15 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 67,630, res 67,630, hits 0, size 50, gap 55,833 | age 53,766, res 53,766, hits 1, size 50, gap 597 |
| B | 86.59% | 36% | 24% | age 11,752, res 11,752, hits 0, size 140, gap 10,965 | age 6,634, res 6,724, hits 0, size 160, gap 3,081 |
| C | 2.31% | 10% | 9% | age 12,672, res 12,672, hits 0, size 94, gap 11,717 | age 5,915, res 5,989, hits 0, size 94, gap 3,938 |
| D | 11.68% | 7% | 2% | age 1,835, res 1,870, hits 0, size 544, gap 1,087 | age 9,650, res 16,443, hits 7, size 853, gap 984 |
| E | 29.31% | 58% | 21% | age 8,853, res 8,878, hits 0, size 182, gap 6,562 | age 16,300, res 18,592, hits 3, size 271, gap 43 |
| F | 12.05% | 62% | 10% | age 13,417, res 14,146, hits 0, size 572, gap 4,540 | age 3,578, res 4,344, hits 1, size 817, gap 912 |
| G | 50.63% | 52% | 25% | age 57,058, res 57,058, hits 0, size 43, gap 55,736 | age 22,308, res 23,030, hits 0, size 108, gap 13,464 |
| H | 49.90% | 87% | 17% | age 10,594, res 10,600, hits 0, size 44, gap 10,312 | age 17,840, res 42,655, hits 7, size 110, gap 2,204 |
| I | 21.99% | 90% | 7% | age 1,562, res 1,567, hits 0, size 102, gap 1,256 | age 933, res 1,140, hits 1, size 207, gap 164 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,553, res 10,553, hits 0, size 165, gap 10,553; it was requested again 24,578 requests later. Also in the sample, never requested again: age 175,331, res 701,014, hits 18, size 194, gap 30,105.
* evicted: age 11,361, res 11,361, hits 0, size 149, gap 11,361; it was requested again 386,068 requests later. Also in the sample, never requested again: age 1,778, res 1,778, hits 0, size 161, gap 1,778.
* evicted: age 11,768, res 11,768, hits 0, size 150, gap 11,768; it was requested again 252,739 requests later. Also in the sample, never requested again: age 380, res 380, hits 0, size 158, gap 380.
* evicted: age 4,397, res 4,397, hits 0, size 140, gap 4,397; it was requested again 27,963 requests later. Also in the sample, never requested again: age 3,355, res 3,366, hits 1, size 173, gap 11.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
