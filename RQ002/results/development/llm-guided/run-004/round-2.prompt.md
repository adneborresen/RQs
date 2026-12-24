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
| 14 | 39.84 | 70.47 | 87.26 | 2.35 | 18.42 | 31.65 | 15.70 | 51.51 | 54.13 | 27.03 | `age * (size + 30) / if(hits, hits + 3, 1)` |
| 9 | 39.91 | 70.46 | 87.39 | 2.35 | 18.40 | 31.67 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 15 | 40.18 | 70.49 | 87.43 | 2.35 | 19.90 | 32.00 | 15.59 | 51.69 | 54.90 | 27.22 | `(age + gap) * (size + 30) / (hits + 1)` |
| 13 | 40.28 | 70.35 | 87.35 | 2.34 | 20.09 | 32.15 | 15.88 | 51.90 | 55.29 | 27.14 | `age / (hits + 1) * (age / (hits + 1)) * (size + 30)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.63 | 70.48 | 87.02 | 2.33 | 23.05 | 31.58 | 15.34 | 50.99 | 58.39 | 26.45 | `age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 12 | 40.93 | 70.47 | 88.03 | 2.38 | 16.72 | 33.96 | 17.07 | 53.06 | 55.91 | 30.78 | `(size + 30) * (age + res / (hits + 1))` |
| 11 | 40.93 | 70.45 | 87.94 | 2.39 | 16.54 | 34.11 | 17.21 | 53.03 | 55.82 | 30.91 | `age * (size + 30)` |
| 10 | 41.04 | 70.48 | 87.94 | 2.36 | 18.68 | 34.30 | 16.74 | 52.69 | 56.08 | 30.13 | `(size + 30) * res / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 30) / (hits + 1)` | mean 39.90; better on H, G, D, E | mean 39.91 | A -0.03, B -0.53, C -0.00, D -11.55, E -4.92, F -3.35, G -3.27, H -5.78, I -3.89 |
| 10 | `(size + 30) * res / (hits + 1)` | mean 40.20; better on H, G, I, E | mean 41.04 | A -0.15, B -0.47, C -0.13, D -10.06, E -4.56, F -5.01, G -3.92, H -4.82, I -4.87 |
| 11 | `age * (size + 30)` | mean 41.30; better on H, D, G | mean 40.93 | A -0.04, B +0.03, C +0.03, D -13.41, E -2.48, F -1.68, G -2.07, H -4.54, I +0.03 |
| 12 | `(size + 30) * (age + res / (hits + 1))` | mean 40.40; better on H, D, G, E | mean 40.93 | A -0.03, B +0.12, C +0.03, D -13.23, E -2.63, F -1.82, G -2.03, H -4.46, I -0.10 |
| 13 | `age / (hits + 1) * (age / (hits + 1)) * (size + 30)` | mean 40.10; better on E, F, I, G | mean 40.28 | A -0.14, B -0.56, C -0.02, D -9.86, E -4.43, F -3.01, G -3.19, H -5.07, I -3.74 |
| 14 | `age * (size + 30) / if(hits, hits + 3, 1)` | mean 39.80; better on E, G, F, H | mean 39.84 | A -0.02, B -0.65, C -0.00, D -11.53, E -4.94, F -3.19, G -3.58, H -6.23, I -3.85 |
| 15 | `(age + gap) * (size + 30) / (hits + 1)` | mean 40.00; better on H, G, E, I | mean 40.18 | A -0.00, B -0.48, C -0.00, D -10.05, E -4.58, F -3.30, G -3.41, H -5.47, I -3.66 |
| 16 | `age * (size + 30) / ((hits + 1) * (hits + 1))` | mean 39.90; better on E, F, G, I | mean 40.63 | A -0.01, B -0.89, C -0.03, D -6.90, E -5.00, F -3.55, G -4.11, H -1.98, I -4.43 |

## Where rule 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 97,270, res 97,270, hits 0, size 50, gap 67,906 | age 47,500, res 47,500, hits 1, size 50, gap 707 |
| B | 86.85% | 36% | 24% | age 13,756, res 13,756, hits 0, size 139, gap 12,858 | age 6,485, res 6,548, hits 0, size 159, gap 3,824 |
| C | 2.31% | 10% | 9% | age 14,166, res 14,166, hits 0, size 94, gap 13,155 | age 6,255, res 6,329, hits 0, size 94, gap 4,825 |
| D | 11.33% | 4% | 1% | age 7,337, res 7,631, hits 0, size 699, gap 4,094 | age 7,538, res 13,760, hits 6, size 926, gap 997 |
| E | 29.71% | 59% | 20% | age 12,852, res 12,941, hits 0, size 184, gap 9,424 | age 8,430, res 9,338, hits 1, size 287, gap 75 |
| F | 12.34% | 63% | 11% | age 16,036, res 17,430, hits 0, size 582, gap 5,434 | age 3,760, res 4,462, hits 1, size 821, gap 1,020 |
| G | 51.17% | 52% | 25% | age 63,960, res 63,960, hits 0, size 43, gap 62,291 | age 22,128, res 22,656, hits 0, size 62, gap 16,243 |
| H | 50.13% | 88% | 15% | age 16,762, res 16,782, hits 0, size 44, gap 16,359 | age 9,522, res 11,580, hits 0, size 68, gap 3,759 |
| I | 22.38% | 90% | 7% | age 2,104, res 2,122, hits 0, size 102, gap 1,645 | age 807, res 958, hits 1, size 206, gap 208 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,027, res 10,027, hits 0, size 163, gap 10,027; it was requested again 231,958 requests later. Also in the sample, never requested again: age 1,920, res 1,920, hits 0, size 181, gap 1,920.
* evicted: age 11,113, res 11,113, hits 0, size 100, gap 11,113; it was requested again 236,836 requests later. Also in the sample, never requested again: age 16,689, res 16,694, hits 1, size 129, gap 5.
* evicted: age 9,631, res 9,631, hits 0, size 154, gap 9,631; it was requested again 32,912 requests later. Also in the sample, never requested again: age 8,811, res 8,811, hits 0, size 161, gap 8,811.
* evicted: age 15,085, res 15,085, hits 0, size 93, gap 15,085; it was requested again 326,265 requests later. Also in the sample, never requested again: age 10,273, res 10,273, hits 0, size 147, gap 10,273.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
