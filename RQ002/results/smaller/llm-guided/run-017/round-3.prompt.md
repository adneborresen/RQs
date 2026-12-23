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
| 20 | 39.84 | 70.38 | 87.35 | 2.33 | 18.59 | 31.90 | 15.73 | 51.68 | 53.49 | 27.12 | `age * (size + 300) / (hits + 1)` |
| 23 | 39.87 | 70.49 | 87.17 | 2.35 | 19.10 | 31.41 | 15.54 | 51.43 | 54.58 | 26.72 | `age * size / (hits + 1) * if(hits, 1, 2)` |
| 10 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 21 | 40.25 | 70.52 | 87.45 | 2.35 | 19.92 | 32.01 | 15.62 | 51.82 | 55.28 | 27.28 | `size * (age + gap) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 40.65 | 70.62 | 87.63 | 2.37 | 18.80 | 32.47 | 16.99 | 52.56 | 56.55 | 27.87 | `age * size * size / (hits + 1)` |
| 17 | 40.78 | 70.50 | 87.17 | 2.33 | 23.24 | 31.62 | 15.24 | 51.47 | 58.92 | 26.52 | `age * size / (hits * hits + 1)` |
| 13 | 41.04 | 70.48 | 87.94 | 2.40 | 16.53 | 34.07 | 17.37 | 53.21 | 56.28 | 31.04 | `age * size` |
| 24 | 41.13 | 70.54 | 87.25 | 2.33 | 24.89 | 31.96 | 15.32 | 51.30 | 59.84 | 26.77 | `size * (age + gap) / (hits * hits + 1)` |
| 18 | 41.15 | 70.47 | 87.91 | 2.38 | 18.19 | 34.56 | 17.39 | 53.48 | 55.89 | 30.09 | `age * age * size / ((hits + 1) * gap)` |
| 19 | 41.20 | 70.51 | 87.95 | 2.37 | 18.85 | 34.33 | 17.03 | 52.93 | 56.50 | 30.33 | `size * res / (hits + 1)` |
| 14 | 41.37 | 71.12 | 88.23 | 2.37 | 25.63 | 33.25 | 16.96 | 49.89 | 57.12 | 27.74 | `size / (hits + 1)` |
| 9 | 42.54 | 70.51 | 87.34 | 2.33 | 28.88 | 33.64 | 16.78 | 53.48 | 62.44 | 27.47 | `age / (hits + 1)` |
| 12 | 43.26 | 73.05 | 88.25 | 2.34 | 28.07 | 35.28 | 18.32 | 51.73 | 63.09 | 29.26 | `if(hits, age + gap, age + 1000000)` |
| 11 | 43.42 | 70.54 | 87.97 | 2.35 | 28.72 | 36.42 | 18.63 | 54.89 | 60.42 | 30.83 | `age + gap` |
| 16 | 43.45 | 70.45 | 87.38 | 2.35 | 30.50 | 34.90 | 17.37 | 53.96 | 65.78 | 28.40 | `age - hits * gap` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.11 | 60.35 | 30.88 | `age` |
| 15 | 43.94 | 72.73 | 87.07 | 2.35 | 32.76 | 34.78 | 18.77 | 52.12 | 65.10 | 29.77 | `if(hits, age / gap, age)` |
| 4 | 44.40 | 71.00 | 89.53 | 2.86 | 24.63 | 37.67 | 20.87 | 53.85 | 58.72 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.75 | 38.87 | 21.74 | 56.62 | 60.90 | 34.99 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.19 | 22.74 | 56.57 | 63.04 | 35.37 | `0` |
| 3 | 45.36 | 73.46 | 87.61 | 2.34 | 39.92 | 34.68 | 17.07 | 51.26 | 74.20 | 27.76 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.49 | 2.46 | 38.38 | 43.13 | 24.70 | 54.97 | 68.33 | 40.67 | `gap` |
| 7 | 48.71 | 75.62 | 89.40 | 2.39 | 42.60 | 39.26 | 22.47 | 54.43 | 76.64 | 35.59 | `0 - res` |
| 6 | 54.03 | 75.76 | 90.25 | 3.36 | 43.14 | 47.67 | 39.05 | 61.37 | 73.83 | 51.85 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (hits * hits + 1)` | mean 39.60; better on E, F, I | mean 40.78 | A +0.01, B -0.24, C -0.02, D +4.86, E -0.05, F -0.38, G -0.50, H +3.86, I -0.51 |
| 18 | `age * age * size / ((hits + 1) * gap)` | mean 39.40; better on B, E, H | mean 41.15 | A -0.02, B +0.51, C +0.03, D -0.20, E +2.88, F +1.77, G +1.52, H +0.83, I +3.07 |
| 19 | `size * res / (hits + 1)` | mean 40.60; better on G, H | mean 41.20 | A +0.03, B +0.55, C +0.02, D +0.46, E +2.66, F +1.41, G +0.96, H +1.44, I +3.30 |
| 20 | `age * (size + 300) / (hits + 1)` | mean 39.80; better on B, C, I | mean 39.84 | A -0.10, B -0.05, C -0.02, D +0.20, E +0.22, F +0.11, G -0.28, H -1.57, I +0.10 |
| 21 | `size * (age + gap) / (hits + 1)` | mean 39.70; better on G, H | mean 40.25 | A +0.04, B +0.05, C -0.00, D +1.53, E +0.34, F +0.01, G -0.14, H +0.22, I +0.25 |
| 22 | `age * size * size / (hits + 1)` | mean 41.00; better on D, H | mean 40.65 | A +0.14, B +0.23, C +0.01, D +0.41, E +0.80, F +1.37, G +0.59, H +1.49, I +0.84 |
| 23 | `age * size / (hits + 1) * if(hits, 1, 2)` | mean 40.30; better on B, I | mean 39.87 | A +0.01, B -0.24, C -0.01, D +0.71, E -0.27, F -0.07, G -0.53, H -0.48, I -0.31 |
| 24 | `size * (age + gap) / (hits * hits + 1)` | mean 39.20; better on E, F, H | mean 41.13 | A -0.00, B -0.73, C -0.02, D -3.84, E -4.46, F -3.32, G -3.60, H -0.59, I -4.06 |

## Where rule 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | age 100,323, res 100,323, hits 0, size 50, gap 74,536 | age 44,089, res 44,250, hits 0, size 50, gap 2,096 |
| B | 86.91% | 36% | 26% | age 15,241, res 15,242, hits 0, size 140, gap 14,421 | age 6,758, res 6,855, hits 0, size 160, gap 5,195 |
| C | 2.31% | 10% | 9% | age 14,997, res 15,004, hits 0, size 94, gap 13,988 | age 6,524, res 6,552, hits 0, size 94, gap 5,700 |
| D | 11.28% | 3% | 1% | age 7,733, res 8,191, hits 0, size 700, gap 4,941 | age 9,687, res 16,537, hits 7, size 1,015, gap 978 |
| E | 29.94% | 59% | 24% | age 10,834, res 10,911, hits 0, size 193, gap 8,570 | age 6,260, res 7,063, hits 1, size 310, gap 133 |
| F | 12.41% | 63% | 15% | age 12,942, res 13,658, hits 0, size 589, gap 5,720 | age 2,682, res 3,081, hits 0, size 894, gap 1,188 |
| G | 51.21% | 52% | 27% | age 53,991, res 54,008, hits 0, size 43, gap 52,875 | age 20,936, res 21,284, hits 0, size 116, gap 17,618 |
| H | 48.87% | 87% | 16% | age 11,026, res 11,062, hits 0, size 44, gap 10,755 | age 6,996, res 9,926, hits 2, size 119, gap 2,464 |
| I | 22.52% | 90% | 8% | age 1,819, res 1,851, hits 0, size 102, gap 1,492 | age 688, res 763, hits 0, size 274, gap 284 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,102, res 14,102, hits 0, size 162, gap 14,102; it was requested again 225,843 requests later. Also in the sample, never requested again: age 12,197, res 16,561, hits 1, size 181, gap 4,364.
* evicted: age 18,427, res 18,427, hits 0, size 140, gap 18,427; it was requested again 355,960 requests later. Also in the sample, never requested again: age 2,349, res 2,349, hits 0, size 150, gap 2,349.
* evicted: age 16,029, res 16,029, hits 0, size 159, gap 16,029; it was requested again 546,016 requests later. Also in the sample, never requested again: age 1,666, res 1,666, hits 0, size 177, gap 1,666.
* evicted: age 14,998, res 14,998, hits 0, size 140, gap 14,998; it was requested again 3,704 requests later. Also in the sample, never requested again: age 4,059, res 4,059, hits 0, size 151, gap 4,059.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
