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
| 28 | 39.61 | 70.39 | 87.11 | 2.34 | 18.34 | 31.29 | 15.68 | 50.95 | 53.19 | 27.19 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.1 + 1000 / (age + 1000))` |
| 27 | 39.63 | 70.45 | 87.12 | 2.33 | 19.14 | 30.89 | 15.61 | 51.17 | 53.19 | 26.77 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.3)` |
| 25 | 39.73 | 70.40 | 87.03 | 2.33 | 18.90 | 31.65 | 15.60 | 50.87 | 53.78 | 27.02 | `age * (size + 100) / (hits + 0.1 + 1000 / (age + 1000))` |
| 26 | 39.74 | 70.36 | 86.88 | 2.35 | 18.30 | 31.70 | 15.84 | 51.35 | 53.53 | 27.33 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.1 + 1000 / (age + 1000))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 39.75 | 70.41 | 86.99 | 2.35 | 19.05 | 31.25 | 15.78 | 51.53 | 53.54 | 26.85 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.3)` |
| 32 | 39.75 | 70.35 | 87.00 | 2.35 | 17.98 | 31.91 | 15.88 | 51.49 | 53.49 | 27.33 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.05 + 3000 / (age + 3000))` |
| 30 | 39.77 | 70.40 | 86.85 | 2.35 | 19.64 | 31.12 | 15.91 | 51.37 | 53.51 | 26.76 | `age * (size + 100) / (hits * min(3, (8 * gap + 500) / age) + 0.3)` |
| 29 | 39.77 | 70.41 | 86.93 | 2.34 | 19.98 | 30.72 | 15.53 | 51.30 | 54.14 | 26.63 | `age * (size + 100) / (hits * min(1, 4 * (res - age) / res) + 0.3)` |
| 24 | 39.78 | 70.40 | 87.17 | 2.34 | 19.03 | 31.29 | 15.77 | 51.72 | 53.38 | 26.92 | `age * (size + 100) * (age / (gap + 1000) + 4) / (hits + 0.3)` |
| 31 | 39.79 | 70.41 | 86.92 | 2.35 | 19.69 | 31.15 | 15.79 | 51.44 | 53.60 | 26.74 | `age * (size + 100) / (hits * min(hits, (8 * gap + 500) / age) + 0.3)` |
| 18 | 39.79 | 70.44 | 87.06 | 2.35 | 19.17 | 31.09 | 15.62 | 51.49 | 54.14 | 26.73 | `age * (size + 30) * if(age > 8 * gap + 500, 3, 1) / (hits + 0.3)` |
| 17 | 39.80 | 70.44 | 87.04 | 2.33 | 19.87 | 31.37 | 15.57 | 51.06 | 53.84 | 26.68 | `age * (size + 120) / (hits + 0.3)` |
| 16 | 39.81 | 70.48 | 87.06 | 2.33 | 19.74 | 31.27 | 15.46 | 51.15 | 54.24 | 26.57 | `age * (size + 30) / (hits + 0.3)` |
| 20 | 39.81 | 70.44 | 87.28 | 2.35 | 18.96 | 30.77 | 15.41 | 51.82 | 54.62 | 26.68 | `age * (size + 30) / (hits * (res - age) / res + 0.3)` |
| 10 | 39.85 | 70.38 | 87.35 | 2.34 | 18.63 | 31.93 | 15.72 | 51.67 | 53.47 | 27.12 | `age * (size + 300) / (hits + 1)` |
| 23 | 39.88 | 70.50 | 87.00 | 2.33 | 21.02 | 31.27 | 15.70 | 50.53 | 54.03 | 26.58 | `age * (size + 100) / (hits + 0.1)` |
| 9 | 39.91 | 70.46 | 87.38 | 2.35 | 18.36 | 31.66 | 15.54 | 51.83 | 54.59 | 26.99 | `age * (size + 30) / (hits + 1)` |
| 22 | 40.02 | 70.58 | 87.02 | 2.33 | 21.02 | 31.06 | 15.43 | 51.08 | 55.22 | 26.47 | `(age + 1000) * (size + 30) / (hits + 0.3)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.97 | 32.00 | 15.60 | 51.68 | 54.90 | 27.24 | `(age + gap) * (size + 30) / (hits + 1)` |
| 12 | 40.19 | 70.46 | 87.49 | 2.36 | 17.45 | 32.53 | 16.26 | 52.11 | 54.54 | 28.56 | `age * (size + 30) / (min(hits, 4) + 1)` |
| 21 | 40.28 | 70.66 | 87.14 | 2.33 | 22.95 | 31.41 | 15.36 | 50.37 | 55.93 | 26.39 | `age * (size + 30) * (size + 30) / ((hits + 0.3) * (hits + 0.3))` |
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
| 25 | `age * (size + 100) / (hits + 0.1 + 1000 / (age + 1000))` | mean 39.68; better on D, G, B | mean 39.73 | A -0.04, B -0.01, C +0.00, D -0.97, E +0.28, F +0.03, G -0.20, H -0.05, I +0.34 |
| 26 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.1 + 1000 / (age + 1000))` | mean 39.62; better on G, B, D | mean 39.74 | A -0.05, B -0.10, C +0.00, D -0.76, E +0.45, F +0.07, G -0.18, H -0.01, I +0.48 |
| 27 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.3)` | mean 39.70; better on D, E, F | mean 39.63 | A +0.04, B +0.14, C -0.01, D +0.09, E -0.36, F -0.16, G -0.36, H -0.35, I -0.08 |
| 28 | `age * (size + 100) / (min(hits, 3 * res / age) + 0.1 + 1000 / (age + 1000))` | mean 39.62; better on D, G, E | mean 39.61 | A -0.01, B +0.12, C -0.01, D -0.71, E +0.05, F -0.09, G -0.59, H -0.35, I +0.34 |
| 29 | `age * (size + 100) / (hits * min(1, 4 * (res - age) / res) + 0.3)` | mean 39.71; better on E, F, I | mean 39.77 | A -0.00, B -0.06, C -0.01, D +0.92, E -0.53, F -0.25, G -0.24, H +0.60, I -0.22 |
| 30 | `age * (size + 100) / (hits * min(3, (8 * gap + 500) / age) + 0.3)` | mean 39.72; better on G, B, I | mean 39.77 | A -0.00, B -0.13, C -0.00, D +0.59, E -0.13, F +0.13, G -0.16, H -0.03, I -0.09 |
| 31 | `age * (size + 100) / (hits * min(hits, (8 * gap + 500) / age) + 0.3)` | mean 39.78; better on G, F, I | mean 39.79 | A -0.00, B -0.07, C -0.00, D +0.63, E -0.10, F +0.01, G -0.09, H +0.07, I -0.11 |
| 32 | `age * (size + 100) / (hits * min(1, (8 * gap + 500) / age) + 0.05 + 3000 / (age + 3000))` | mean 39.67; better on D, H, G | mean 39.75 | A -0.05, B +0.01, C +0.01, D -1.07, E +0.66, F +0.11, G -0.05, H -0.05, I +0.48 |

## Where rule 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 49,773, res 49,773, hits 0, size 50, gap 41,312 | age 82,291, res 84,399, hits 1, size 50, gap 414 |
| B | 86.64% | 36% | 25% | age 12,031, res 12,031, hits 0, size 139, gap 11,304 | age 6,678, res 6,812, hits 0, size 160, gap 3,238 |
| C | 2.31% | 10% | 9% | age 12,570, res 12,570, hits 0, size 94, gap 11,667 | age 5,676, res 5,714, hits 0, size 94, gap 4,114 |
| D | 11.24% | 3% | 1% | age 6,824, res 7,042, hits 0, size 698, gap 4,094 | age 8,951, res 15,329, hits 5, size 969, gap 1,023 |
| E | 29.24% | 58% | 21% | age 9,174, res 9,210, hits 0, size 188, gap 7,248 | age 4,620, res 4,948, hits 1, size 326, gap 196 |
| F | 12.34% | 63% | 13% | age 11,465, res 11,942, hits 0, size 592, gap 4,924 | age 2,626, res 3,053, hits 1, size 867, gap 972 |
| G | 50.55% | 51% | 27% | age 45,090, res 45,090, hits 0, size 43, gap 44,021 | age 21,636, res 22,250, hits 0, size 119, gap 11,420 |
| H | 48.62% | 87% | 16% | age 8,829, res 8,844, hits 0, size 44, gap 8,602 | age 6,271, res 10,632, hits 2, size 116, gap 2,250 |
| I | 22.55% | 90% | 8% | age 1,849, res 1,869, hits 0, size 102, gap 1,502 | age 689, res 774, hits 0, size 241, gap 260 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,296, res 11,296, hits 0, size 147, gap 11,296; it was requested again 239,212 requests later. Also in the sample, never requested again: age 6,884, res 6,884, hits 0, size 147, gap 6,884.
* evicted: age 6,833, res 6,833, hits 0, size 160, gap 6,833; it was requested again 363,759 requests later. Also in the sample, never requested again: age 25,134, res 37,650, hits 1, size 177, gap 12,516.
* evicted: age 12,955, res 12,955, hits 0, size 143, gap 12,955; it was requested again 206,833 requests later. Also in the sample, never requested again: age 19,097, res 19,168, hits 1, size 143, gap 71.
* evicted: age 8,597, res 8,597, hits 0, size 169, gap 8,597; it was requested again 262,490 requests later. Also in the sample, never requested again: age 6,437, res 6,437, hits 0, size 174, gap 6,437.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
