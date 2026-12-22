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
| 10 | 39.84 | 70.38 | 87.35 | 2.34 | 18.61 | 31.91 | 15.72 | 51.68 | 53.46 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.19 | 15.47 | 50.99 | 54.51 | 26.55 | `age * size / (hits + 0.2)` |
| 9 | 39.99 | 70.48 | 87.40 | 2.35 | 18.45 | 31.66 | 15.61 | 51.99 | 55.00 | 26.98 | `age * size / (hits + 1)` |
| 16 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.63 | 51.82 | 55.31 | 27.27 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 40.44 | 70.35 | 87.69 | 2.35 | 18.36 | 33.20 | 16.45 | 52.51 | 54.65 | 28.38 | `age * age * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.63 | 2.35 | 19.84 | 33.11 | 16.14 | 52.28 | 55.13 | 28.01 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.60 | 70.51 | 87.02 | 2.33 | 22.93 | 31.51 | 15.30 | 51.10 | 58.27 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 11 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.03 | 52.95 | 56.50 | 30.33 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.87 | 55.10 | 60.37 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.69 | 20.88 | 53.90 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.70 | 38.87 | 21.73 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.46 | 2.49 | 27.33 | 39.16 | 22.73 | 56.60 | 63.04 | 35.36 | `0` |
| 3 | 45.41 | 73.44 | 87.63 | 2.34 | 40.29 | 34.70 | 17.09 | 51.25 | 74.29 | 27.69 | `0 - hits` |
| 5 | 48.24 | 72.37 | 89.47 | 2.46 | 38.07 | 43.10 | 24.77 | 54.96 | 68.31 | 40.67 | `gap` |
| 7 | 48.70 | 75.66 | 89.38 | 2.39 | 42.33 | 39.20 | 22.49 | 54.51 | 76.84 | 35.45 | `0 - res` |
| 6 | 54.05 | 75.75 | 90.24 | 3.37 | 43.61 | 47.69 | 39.20 | 61.37 | 73.60 | 51.61 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * size / (hits + 1)` | mean 40.30; better on D, E, F, G, H | mean 39.99 | A -0.01, B -0.51, C +0.00, D -11.50, E -4.93, F -3.26, G -3.12, H -5.37, I -3.90 |
| 10 | `age * (size + 300) / (hits + 1)` | mean 40.20; better on E, F, G, I | mean 39.84 | A -0.11, B -0.56, C -0.01, D -11.33, E -4.68, F -3.15, G -3.43, H -6.91, I -3.75 |
| 11 | `res * size / (hits + 1)` | mean 40.60; better on E, F, G, H, I | mean 41.20 | A -0.12, B -0.46, C -0.12, D -9.86, E -4.55, F -4.71, G -3.67, H -4.40, I -4.66 |
| 12 | `age * age * size / (hits + 1)` | mean 40.40; better on D, E, F, H | mean 40.44 | A -0.14, B -0.22, C +0.00, D -11.59, E -3.39, F -2.42, G -2.60, H -5.72, I -2.50 |
| 13 | `age * size / ((hits + 1) * (hits + 1))` | mean 40.20; better on B, E, F, G, I | mean 40.60 | A +0.02, B -0.89, C -0.03, D -7.02, E -5.08, F -3.58, G -4.00, H -2.10, I -4.48 |
| 14 | `age * res * size / ((hits + 1) * (hits + 1))` | mean 40.00; better on E, F, G, I | mean 40.54 | A -0.13, B -0.28, C -0.00, D -10.10, E -3.48, F -2.73, G -2.83, H -5.24, I -2.87 |
| 15 | `age * size / (hits + 0.2)` | mean 40.20; better on B, E, F, G | mean 39.85 | A +0.02, B -0.88, C -0.02, D -9.82, E -5.41, F -3.41, G -4.11, H -5.86, I -4.33 |
| 16 | `(age + gap) * size / (hits + 1)` | mean 40.30; better on E, F, G, H | mean 40.26 | A +0.02, B -0.46, C -0.00, D -9.99, E -4.56, F -3.24, G -3.29, H -5.06, I -3.61 |

## Where rule 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.28% | 0% | 0% | age 93,710, res 93,710, hits 0, size 50, gap 76,025 | age 49,994, res 49,994, hits 0, size 50, gap 6,696 |
| B | 86.90% | 36% | 26% | age 15,247, res 15,248, hits 0, size 140, gap 14,552 | age 7,022, res 7,104, hits 0, size 160, gap 5,352 |
| C | 2.32% | 10% | 9% | age 15,106, res 15,106, hits 0, size 94, gap 14,041 | age 6,380, res 6,417, hits 0, size 94, gap 5,677 |
| D | 11.27% | 3% | 1% | age 7,884, res 8,176, hits 0, size 698, gap 4,723 | age 9,115, res 15,536, hits 7, size 983, gap 981 |
| E | 29.93% | 59% | 24% | age 10,920, res 11,056, hits 0, size 188, gap 8,754 | age 6,336, res 6,894, hits 1, size 320, gap 158 |
| F | 12.40% | 63% | 15% | age 12,990, res 13,646, hits 0, size 574, gap 5,919 | age 2,833, res 3,192, hits 0, size 873, gap 1,141 |
| G | 51.17% | 52% | 27% | age 54,254, res 54,278, hits 0, size 43, gap 53,183 | age 21,872, res 22,350, hits 0, size 116, gap 18,095 |
| H | 48.85% | 87% | 16% | age 10,869, res 10,894, hits 0, size 44, gap 10,598 | age 7,022, res 10,106, hits 2, size 110, gap 2,504 |
| I | 22.52% | 90% | 8% | age 1,814, res 1,842, hits 0, size 102, gap 1,496 | age 663, res 742, hits 0, size 275, gap 272 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,542, res 10,542, hits 0, size 126, gap 10,542; it was requested again 45,358 requests later. Also in the sample, never requested again: age 3,237, res 3,237, hits 0, size 167, gap 3,237.
* evicted: age 18,309, res 18,309, hits 0, size 138, gap 18,309; it was requested again 467,251 requests later. Also in the sample, never requested again: age 7,888, res 7,888, hits 0, size 156, gap 7,888.
* evicted: age 13,802, res 13,802, hits 0, size 138, gap 13,802; it was requested again 68,300 requests later. Also in the sample, never requested again: age 10,513, res 10,513, hits 0, size 140, gap 10,513.
* evicted: age 13,502, res 13,502, hits 0, size 172, gap 13,502; it was requested again 281,023 requests later. Also in the sample, never requested again: age 8,342, res 8,342, hits 0, size 187, gap 8,342.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
