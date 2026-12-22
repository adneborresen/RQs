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
| 27 | 39.64 | 70.39 | 87.02 | 2.34 | 18.34 | 31.34 | 15.70 | 50.90 | 53.38 | 27.33 | `(size + 100) * age * (age / res + 0.5) / (min(hits, 10) + if(age < 1500, 1, 0.2))` |
| 32 | 39.69 | 70.39 | 87.06 | 2.34 | 17.57 | 31.89 | 15.77 | 50.99 | 53.45 | 27.74 | `(size + 100) * age / (hits / (hits + 20) + if(age < 1500, 0.05, 0.01))` |
| 19 | 39.70 | 70.39 | 87.03 | 2.34 | 18.28 | 31.70 | 15.56 | 50.93 | 53.97 | 27.13 | `(size + 100) * age / (hits + if(age < 1500, 1, 0.2))` |
| 26 | 39.71 | 70.39 | 87.02 | 2.34 | 18.84 | 31.27 | 15.54 | 50.87 | 54.19 | 26.89 | `(size + 100) * age * (age / res + 0.5) / (hits + if(age < 1500, 1, 0.2))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 39.71 | 70.39 | 87.03 | 2.34 | 17.78 | 31.86 | 15.82 | 50.95 | 53.40 | 27.83 | `(size + 100) * age / (min(hits, 10) + if(age < 1500, 1, 0.2))` |
| 28 | 39.72 | 70.41 | 87.07 | 2.34 | 17.78 | 31.91 | 15.86 | 50.62 | 53.65 | 27.85 | `(size + 100) * age / (min(hits, 10) + if(age < 1500, 1, 0.08))` |
| 22 | 39.75 | 70.44 | 87.06 | 2.34 | 19.35 | 31.39 | 15.74 | 51.08 | 53.26 | 27.10 | `(size + 100) * age / (min(hits, 10) + 0.3)` |
| 30 | 39.78 | 70.38 | 87.03 | 2.34 | 18.04 | 32.04 | 15.96 | 50.96 | 53.39 | 27.89 | `(size + 300) * age / (min(hits, 10) + if(age < 1500, 1, 0.2))` |
| 17 | 39.79 | 70.45 | 87.06 | 2.33 | 19.82 | 31.35 | 15.53 | 51.05 | 53.87 | 26.65 | `(size + 100) * age / (hits + 0.3)` |
| 21 | 39.81 | 70.45 | 87.01 | 2.33 | 20.22 | 30.99 | 15.54 | 51.02 | 54.14 | 26.62 | `(size + 100) * age * (age / res + 0.5) / (hits + 0.3)` |
| 31 | 39.83 | 70.39 | 87.11 | 2.35 | 17.27 | 32.31 | 16.12 | 51.07 | 53.37 | 28.50 | `(size + 100) * age / (min(hits, 4) + if(age < 1500, 1, 0.2))` |
| 18 | 39.84 | 70.41 | 87.04 | 2.33 | 20.16 | 31.52 | 15.71 | 51.06 | 53.58 | 26.75 | `(size + 300) * age / (hits + 0.3)` |
| 12 | 39.85 | 70.42 | 87.37 | 2.34 | 18.46 | 31.71 | 15.56 | 51.72 | 54.04 | 27.04 | `(size + 100) * age / (hits + 1)` |
| 16 | 39.86 | 70.50 | 87.08 | 2.33 | 19.66 | 31.27 | 15.46 | 51.23 | 54.62 | 26.58 | `size * age / (hits + 0.3)` |
| 29 | 39.87 | 70.38 | 87.33 | 2.35 | 17.93 | 32.35 | 15.99 | 51.70 | 53.36 | 27.46 | `(size + 100) * age / (min(hits, 100000 / age) + if(age < 1500, 1, 0.2))` |
| 24 | 39.89 | 70.50 | 87.00 | 2.33 | 21.05 | 31.28 | 15.69 | 50.54 | 54.04 | 26.61 | `(size + 100) * age / (hits + 0.1)` |
| 20 | 39.99 | 70.55 | 87.01 | 2.33 | 21.08 | 31.10 | 15.51 | 50.99 | 54.82 | 26.47 | `(size + 100) * (age + 1000) / (hits + 0.3)` |
| 10 | 39.99 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.99 | 55.00 | 27.01 | `size * age / (hits + 1)` |
| 13 | 40.26 | 70.52 | 87.46 | 2.35 | 19.95 | 32.02 | 15.64 | 51.83 | 55.30 | 27.28 | `size * (age + gap) / (hits + 1)` |
| 15 | 40.52 | 70.36 | 87.63 | 2.35 | 19.75 | 33.10 | 16.13 | 52.28 | 55.09 | 28.01 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 23 | 40.62 | 70.47 | 86.98 | 2.33 | 23.30 | 31.66 | 15.52 | 50.74 | 58.09 | 26.54 | `(size + 100) * age / ((hits + 0.3) * (hits + 3))` |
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
| 25 | `(size + 100) * age / (min(hits, 10) + if(age < 1500, 1, 0.2))` | mean 39.63; better on H, D | mean 39.71 | A -0.00, B +0.00, C +0.00, D -0.51, E +0.17, F +0.26, G +0.02, H -0.56, I +0.70 |
| 26 | `(size + 100) * age * (age / res + 0.5) / (hits + if(age < 1500, 1, 0.2))` | mean 39.65; better on E, I, G | mean 39.71 | A -0.00, B -0.01, C -0.00, D +0.56, E -0.43, F -0.02, G -0.06, H +0.22, I -0.24 |
| 27 | `(size + 100) * age * (age / res + 0.5) / (min(hits, 10) + if(age < 1500, 1, 0.2))` | mean 39.60; better on H, E, I | mean 39.64 | A -0.00, B -0.01, C +0.00, D +0.06, E -0.35, F +0.14, G -0.03, H -0.59, I +0.20 |
| 28 | `(size + 100) * age / (min(hits, 10) + if(age < 1500, 1, 0.08))` | mean 39.62; better on G, H, B | mean 39.72 | A +0.02, B +0.04, C +0.00, D -0.50, E +0.22, F +0.30, G -0.31, H -0.31, I +0.72 |
| 29 | `(size + 100) * age / (min(hits, 100000 / age) + if(age < 1500, 1, 0.2))` | mean 39.60; better on H, D | mean 39.87 | A -0.01, B +0.30, C +0.01, D -0.35, E +0.65, F +0.43, G +0.77, H -0.61, I +0.33 |
| 30 | `(size + 300) * age / (min(hits, 10) + if(age < 1500, 1, 0.2))` | mean 39.65; better on H | mean 39.78 | A -0.01, B +0.00, C +0.00, D -0.25, E +0.35, F +0.40, G +0.03, H -0.58, I +0.76 |
| 31 | `(size + 100) * age / (min(hits, 4) + if(age < 1500, 1, 0.2))` | mean 39.72; better on D, H | mean 39.83 | A -0.01, B +0.08, C +0.01, D -1.01, E +0.61, F +0.55, G +0.14, H -0.60, I +1.37 |
| 32 | `(size + 100) * age / (hits / (hits + 20) + if(age < 1500, 0.05, 0.01))` | mean 39.61; better on H, D | mean 39.69 | A -0.00, B +0.03, C +0.00, D -0.71, E +0.19, F +0.21, G +0.06, H -0.51, I +0.61 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 58,796, res 58,796, hits 0, size 50, gap 52,398 | age 46,729, res 46,729, hits 1, size 50, gap 595 |
| B | 86.53% | 36% | 25% | age 11,080, res 11,080, hits 0, size 139, gap 10,486 | age 6,582, res 6,682, hits 0, size 160, gap 3,004 |
| C | 2.31% | 10% | 9% | age 12,019, res 12,019, hits 0, size 94, gap 11,255 | age 5,738, res 5,807, hits 0, size 94, gap 3,770 |
| D | 11.31% | 4% | 1% | age 4,350, res 4,414, hits 0, size 678, gap 2,884 | age 10,412, res 16,881, hits 6, size 862, gap 998 |
| E | 29.09% | 58% | 20% | age 8,187, res 8,215, hits 0, size 187, gap 6,241 | age 6,408, res 7,310, hits 1, size 303, gap 72 |
| F | 12.31% | 62% | 12% | age 10,566, res 11,008, hits 0, size 601, gap 3,755 | age 2,476, res 3,109, hits 1, size 894, gap 902 |
| G | 50.60% | 51% | 26% | age 48,198, res 48,198, hits 0, size 43, gap 47,091 | age 21,818, res 22,452, hits 0, size 116, gap 12,724 |
| H | 48.92% | 87% | 17% | age 6,598, res 6,612, hits 0, size 44, gap 6,366 | age 9,266, res 23,516, hits 4, size 132, gap 1,852 |
| I | 22.82% | 90% | 8% | age 1,852, res 1,875, hits 0, size 102, gap 1,603 | age 700, res 789, hits 0, size 275, gap 326 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,828, res 11,828, hits 0, size 150, gap 11,828; it was requested again 179,120 requests later. Also in the sample, never requested again: age 10,267, res 10,267, hits 0, size 154, gap 10,267.
* evicted: age 5,573, res 5,573, hits 0, size 152, gap 5,573; it was requested again 386,131 requests later. Also in the sample, never requested again: age 230, res 230, hits 0, size 159, gap 230.
* evicted: age 8,002, res 8,002, hits 0, size 129, gap 8,002; it was requested again 300,726 requests later. Also in the sample, never requested again: age 24,452, res 24,473, hits 1, size 156, gap 21.
* evicted: age 9,973, res 9,973, hits 0, size 158, gap 9,973; it was requested again 469,441 requests later. Also in the sample, never requested again: age 708, res 708, hits 0, size 168, gap 708.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
