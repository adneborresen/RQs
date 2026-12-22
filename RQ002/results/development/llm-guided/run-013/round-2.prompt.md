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
| 16 | 39.81 | 70.48 | 87.06 | 2.33 | 19.74 | 31.27 | 15.46 | 51.15 | 54.24 | 26.57 | `age * (size + 30) / (hits + 0.3)` |
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.72 | 51.67 | 53.47 | 27.12 | `age * (size + 300) / (hits + 1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.66 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.97 | 32.00 | 15.60 | 51.68 | 54.90 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 40.19 | 70.46 | 87.49 | 2.36 | 17.45 | 32.53 | 16.26 | 52.11 | 54.54 | 28.56 | `age * (size + 30) / (min(hits, 4) + 1)` |
| 11 | 40.44 | 70.35 | 87.69 | 2.35 | 18.41 | 33.28 | 16.51 | 52.47 | 54.49 | 28.41 | `age * age * (size + 30) / (hits + 1)` |
| 15 | 40.93 | 70.45 | 87.94 | 2.39 | 16.52 | 34.11 | 17.20 | 53.03 | 55.83 | 30.90 | `age * (size + 30)` |
| 13 | 41.04 | 70.48 | 87.94 | 2.36 | 18.61 | 34.30 | 16.74 | 52.71 | 56.04 | 30.12 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 30) / (hits + 1)` | mean 40.20; better on G, H, E, I | mean 39.91 | A -0.04, B -0.53, C -0.00, D -11.61, E -4.92, F -3.34, G -3.27, H -5.76, I -3.89 |
| 10 | `age * (size + 300) / (hits + 1)` | mean 40.40; better on H, F, I, D | mean 39.85 | A -0.11, B -0.56, C -0.01, D -11.34, E -4.65, F -3.16, G -3.43, H -6.88, I -3.76 |
| 11 | `age * age * (size + 30) / (hits + 1)` | mean 40.50; better on D, H, G, E | mean 40.44 | A -0.14, B -0.22, C +0.00, D -11.56, E -3.30, F -2.37, G -2.63, H -5.87, I -2.47 |
| 12 | `age * (size + 30) / (min(hits, 4) + 1)` | mean 40.40; better on H, D, G, E | mean 40.19 | A -0.03, B -0.43, C +0.00, D -12.52, E -4.06, F -2.62, G -2.99, H -5.82, I -2.32 |
| 13 | `res * (size + 30) / (hits + 1)` | mean 40.90; better on I, F, E, G | mean 41.04 | A -0.15, B -0.47, C -0.13, D -10.15, E -4.56, F -4.99, G -3.91, H -4.86, I -4.86 |
| 14 | `(age + gap) * (size + 30) / (hits + 1)` | mean 40.40; better on G, E, H, I | mean 40.18 | A +0.00, B -0.48, C -0.00, D -10.00, E -4.59, F -3.28, G -3.42, H -5.46, I -3.64 |
| 15 | `age * (size + 30)` | mean 41.20; better on H, G, D, E | mean 40.93 | A -0.04, B +0.03, C +0.03, D -13.45, E -2.48, F -1.68, G -2.07, H -4.53, I +0.02 |
| 16 | `age * (size + 30) / (hits + 0.3)` | mean 40.10; better on G, E, I, F | mean 39.81 | A -0.01, B -0.85, C -0.02, D -10.23, E -5.32, F -3.42, G -3.95, H -6.12, I -4.31 |

## Where rule 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.32% | 0% | 0% | age 73,394, res 73,394, hits 0, size 50, gap 62,731 | age 40,228, res 40,228, hits 1, size 50, gap 986 |
| B | 86.62% | 36% | 24% | age 12,755, res 12,755, hits 0, size 140, gap 11,958 | age 6,180, res 6,296, hits 0, size 160, gap 3,407 |
| C | 2.31% | 10% | 9% | age 13,464, res 13,464, hits 0, size 94, gap 12,482 | age 5,997, res 6,058, hits 0, size 94, gap 4,604 |
| D | 11.56% | 6% | 1% | age 3,466, res 3,538, hits 0, size 681, gap 2,130 | age 8,886, res 16,155, hits 7, size 884, gap 981 |
| E | 29.33% | 58% | 21% | age 10,028, res 10,092, hits 0, size 187, gap 7,278 | age 13,718, res 15,324, hits 2, size 282, gap 43 |
| F | 12.06% | 62% | 10% | age 14,022, res 14,778, hits 0, size 574, gap 4,968 | age 3,274, res 3,950, hits 1, size 822, gap 972 |
| G | 50.90% | 52% | 25% | age 60,198, res 60,198, hits 0, size 43, gap 58,651 | age 21,841, res 22,538, hits 0, size 67, gap 15,306 |
| H | 50.09% | 87% | 16% | age 12,730, res 12,757, hits 0, size 44, gap 12,374 | age 12,106, res 27,078, hits 4, size 95, gap 2,515 |
| I | 22.02% | 90% | 7% | age 1,784, res 1,791, hits 0, size 102, gap 1,392 | age 833, res 989, hits 1, size 206, gap 180 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,628, res 14,628, hits 0, size 139, gap 14,628; it was requested again 59,328 requests later. Also in the sample, never requested again: age 4,845, res 4,845, hits 0, size 165, gap 4,845.
* evicted: age 14,129, res 14,129, hits 0, size 160, gap 14,129; it was requested again 156,526 requests later. Also in the sample, never requested again: age 1,789, res 1,789, hits 0, size 163, gap 1,789.
* evicted: age 13,004, res 13,004, hits 0, size 139, gap 13,004; it was requested again 30,026 requests later. Also in the sample, never requested again: age 4,452, res 4,452, hits 0, size 170, gap 4,452.
* evicted: age 10,615, res 10,615, hits 0, size 167, gap 10,615; it was requested again 194,062 requests later. Also in the sample, never requested again: age 32,711, res 155,873, hits 10, size 184, gap 11,301.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
