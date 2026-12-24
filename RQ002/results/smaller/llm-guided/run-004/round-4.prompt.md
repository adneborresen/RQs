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
| 32 | 39.87 | 70.49 | 87.09 | 2.34 | 19.77 | 31.10 | 15.70 | 51.32 | 54.25 | 26.80 | `if(hits, age - gap, age + gap) * size / (hits + 1)` |
| 25 | 39.88 | 70.45 | 87.24 | 2.35 | 19.10 | 31.30 | 15.69 | 51.70 | 54.08 | 26.96 | `if(hits, age - gap, age) * (size + 32) / (hits + 1)` |
| 21 | 39.95 | 70.47 | 87.26 | 2.35 | 19.05 | 31.35 | 15.76 | 51.81 | 54.55 | 26.97 | `if(hits, age - gap, age) * size / (hits + 1)` |
| 9 | 39.99 | 70.49 | 87.40 | 2.35 | 18.39 | 31.65 | 15.64 | 51.97 | 55.02 | 27.01 | `age * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 40.15 | 70.47 | 87.65 | 2.36 | 17.77 | 31.92 | 15.89 | 52.44 | 55.35 | 27.47 | `(2 * age - gap) * size / (hits + 1)` |
| 24 | 40.25 | 70.48 | 87.55 | 2.37 | 17.75 | 32.19 | 16.14 | 52.44 | 54.95 | 28.41 | `age * size / (hits + 1) + (age - gap) * hits` |
| 18 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.65 | 51.79 | 55.28 | 27.28 | `(age + gap) * size / (hits + 1)` |
| 26 | 40.43 | 70.58 | 87.48 | 2.36 | 18.80 | 31.99 | 16.80 | 52.34 | 55.82 | 27.74 | `if(hits, age - gap, age) * size * size / (hits + 1)` |
| 17 | 40.73 | 70.83 | 87.03 | 2.35 | 24.75 | 31.43 | 16.37 | 50.48 | 56.24 | 27.09 | `age * size / (hits * gap + 1)` |
| 19 | 40.77 | 70.50 | 87.17 | 2.33 | 23.28 | 31.57 | 15.23 | 51.45 | 58.97 | 26.45 | `age * size / (hits * hits + 1)` |
| 29 | 40.84 | 70.46 | 87.77 | 2.38 | 18.11 | 33.96 | 16.98 | 53.24 | 55.64 | 29.04 | `age * size / (hits + 1) * (1 + age / (gap + 1))` |
| 27 | 40.87 | 71.16 | 87.54 | 2.33 | 24.94 | 30.99 | 16.17 | 50.16 | 57.56 | 26.98 | `if(hits, age - gap, age) * size / (hits * res + 1)` |
| 31 | 40.95 | 70.85 | 87.04 | 2.34 | 25.75 | 31.55 | 16.53 | 50.49 | 56.63 | 27.37 | `if(hits, age - gap, age) * size / (hits * gap + 1)` |
| 14 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.07 | 17.38 | 53.19 | 56.29 | 31.03 | `age * size` |
| 30 | 41.13 | 70.50 | 87.87 | 2.37 | 18.47 | 34.17 | 17.22 | 52.97 | 56.18 | 30.43 | `if(hits, res - gap, age) * size / (hits + 1)` |
| 15 | 41.20 | 70.51 | 87.95 | 2.37 | 18.81 | 34.33 | 17.03 | 52.96 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 23 | 41.66 | 70.83 | 87.23 | 2.36 | 25.56 | 32.91 | 17.81 | 50.93 | 56.87 | 30.45 | `res * size / (hits * gap + 1)` |
| 16 | 42.32 | 72.07 | 87.71 | 2.33 | 26.81 | 33.85 | 17.60 | 50.50 | 61.68 | 28.34 | `if(hits, age - gap, age * size)` |
| 10 | 42.54 | 70.51 | 87.34 | 2.33 | 28.86 | 33.63 | 16.78 | 53.47 | 62.43 | 27.48 | `age / (hits + 1)` |
| 13 | 43.29 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.76 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.88 | `age` |
| 12 | 43.88 | 70.51 | 88.08 | 2.36 | 29.51 | 37.32 | 19.64 | 55.54 | 60.01 | 31.96 | `2 * age - gap` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.63 | 37.69 | 20.86 | 53.90 | 58.67 | 40.48 | `size` |
| 22 | 44.54 | 73.30 | 88.51 | 2.36 | 30.46 | 36.97 | 20.29 | 50.90 | 65.89 | 32.17 | `if(hits, 0, age * size)` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.74 | 38.87 | 21.75 | 56.61 | 60.90 | 34.99 | `res` |
| 11 | 45.13 | 72.56 | 87.55 | 2.33 | 39.71 | 34.52 | 16.88 | 51.20 | 73.84 | 27.55 | `age - 10000000 * hits` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.37 | 39.17 | 22.73 | 56.61 | 63.07 | 35.38 | `0` |
| 3 | 45.35 | 73.44 | 87.62 | 2.34 | 39.95 | 34.67 | 17.08 | 51.25 | 74.09 | 27.70 | `0 - hits` |
| 5 | 48.26 | 72.38 | 89.48 | 2.46 | 38.24 | 43.12 | 24.71 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.80 | 75.70 | 89.39 | 2.40 | 42.45 | 39.39 | 22.61 | 54.76 | 76.87 | 35.58 | `0 - res` |
| 6 | 53.97 | 75.82 | 90.25 | 3.36 | 42.63 | 47.76 | 39.02 | 61.31 | 73.80 | 51.77 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `if(hits, age - gap, age) * (size + 32) / (hits + 1)` | mean 39.85; better on B, C, I | mean 39.88 | A -0.03, B -0.02, C -0.00, D +0.06, E -0.05, F -0.07, G -0.12, H -0.46, I -0.01 |
| 26 | `if(hits, age - gap, age) * size * size / (hits + 1)` | mean 40.10; better on A, F, G | mean 40.43 | A +0.10, B +0.22, C +0.01, D -0.24, E +0.64, F +1.04, G +0.53, H +1.28, I +0.77 |
| 27 | `if(hits, age - gap, age) * size / (hits * res + 1)` | mean 39.90; better on D, H | mean 40.87 | A +0.69, B +0.28, C -0.02, D +5.89, E -0.36, F +0.41, G -1.65, H +3.02, I +0.01 |
| 28 | `if(hits, 2 * age - gap, age) * size / (hits + 1)` | mean 40.00; better on E, G, I | wasted: same decisions as #20 | - |
| 29 | `age * size / (hits + 1) * (1 + age / (gap + 1))` | mean 39.90; better on B, E, G | mean 40.84 | A -0.03, B +0.38, C +0.02, D -0.28, E +2.31, F +1.34, G +1.27, H +0.63, I +2.03 |
| 30 | `if(hits, res - gap, age) * size / (hits + 1)` | mean 40.00; better on D, H | mean 41.13 | A +0.03, B +0.61, C +0.02, D -0.58, E +2.82, F +1.46, G +1.16, H +1.63, I +3.46 |
| 31 | `if(hits, age - gap, age) * size / (hits * gap + 1)` | mean 40.20; better on G, H, I | mean 40.95 | A +0.37, B -0.21, C -0.01, D +6.71, E +0.20, F +0.77, G -1.33, H +2.08, I +0.40 |
| 32 | `if(hits, age - gap, age + gap) * size / (hits + 1)` | mean 40.00; better on E, F | mean 39.87 | A +0.01, B -0.17, C -0.01, D +0.72, E -0.25, F -0.06, G -0.49, H -0.29, I -0.17 |

## Where rule 32 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 82,547, res 82,547, hits 0, size 50, gap 65,933 | age 44,716, res 44,716, hits 1, size 86, gap 796 |
| B | 86.68% | 36% | 24% | age 12,880, res 12,880, hits 0, size 139, gap 12,014 | age 5,976, res 6,054, hits 0, size 159, gap 3,476 |
| C | 2.31% | 10% | 9% | age 13,255, res 13,255, hits 0, size 94, gap 12,394 | age 5,640, res 5,698, hits 0, size 94, gap 4,424 |
| D | 11.37% | 4% | 1% | age 4,128, res 4,160, hits 0, size 696, gap 2,660 | age 7,932, res 14,926, hits 6, size 925, gap 995 |
| E | 29.15% | 58% | 19% | age 10,866, res 10,912, hits 0, size 186, gap 7,732 | age 8,643, res 9,800, hits 2, size 281, gap 68 |
| F | 12.20% | 62% | 9% | age 14,122, res 15,044, hits 0, size 584, gap 4,801 | age 3,300, res 3,975, hits 1, size 822, gap 1,019 |
| G | 51.03% | 52% | 23% | age 65,280, res 65,280, hits 0, size 43, gap 63,250 | age 20,482, res 21,064, hits 0, size 53, gap 15,114 |
| H | 50.37% | 88% | 15% | age 13,369, res 13,386, hits 0, size 44, gap 13,083 | age 8,432, res 11,316, hits 1, size 71, gap 3,173 |
| I | 22.21% | 90% | 6% | age 1,894, res 1,906, hits 0, size 102, gap 1,417 | age 774, res 932, hits 1, size 207, gap 204 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,900, res 8,900, hits 0, size 145, gap 8,900; it was requested again 18,725 requests later. Also in the sample, never requested again: age 5,952, res 5,952, hits 0, size 159, gap 5,952.
* evicted: age 11,369, res 11,369, hits 0, size 174, gap 11,369; it was requested again 355,356 requests later. Also in the sample, never requested again: age 5,418, res 5,418, hits 0, size 175, gap 5,418.
* evicted: age 16,259, res 16,259, hits 0, size 123, gap 16,259; it was requested again 380,524 requests later. Also in the sample, never requested again: age 41,480, res 51,802, hits 1, size 155, gap 10,322.
* evicted: age 8,041, res 8,041, hits 0, size 164, gap 8,041; it was requested again 234,482 requests later. Also in the sample, never requested again: age 3,411, res 3,413, hits 1, size 178, gap 2.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
