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
| 28 | 39.61 | 70.43 | 86.93 | 2.35 | 19.43 | 30.27 | 15.44 | 51.35 | 53.89 | 26.41 | `age * (size + 32) / (min(hits * (hits + 2), 20 * (res - age) / age) + 1)` |
| 26 | 39.63 | 70.47 | 87.12 | 2.34 | 19.07 | 30.70 | 15.53 | 51.23 | 53.56 | 26.63 | `age * (size + 32) * (0.2 * age / res + 1 / ((hits + 0.7) * (hits + 0.7)))` |
| 25 | 39.64 | 70.45 | 87.17 | 2.34 | 18.89 | 30.53 | 15.41 | 51.50 | 53.95 | 26.54 | `age * (size + 32) * (0.3 * age / res * age / res + 1 / ((hits + 1) * (hits + 1)))` |
| 32 | 39.65 | 70.43 | 87.25 | 2.34 | 18.49 | 31.01 | 15.59 | 51.52 | 53.38 | 26.82 | `age * (size + 80) * (0.2 * age / res + 1 / ((hits + 1) * (hits + 1)))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 39.68 | 70.44 | 87.01 | 2.35 | 19.07 | 30.50 | 15.50 | 51.46 | 54.12 | 26.64 | `age * (size + 32) / (min(hits, 10 * (res - age) / age) + 0.4)` |
| 18 | 39.69 | 70.45 | 87.26 | 2.35 | 18.38 | 30.96 | 15.55 | 51.61 | 53.83 | 26.81 | `age * (size + 32) * (0.2 * age / res + 1 / ((hits + 1) * (hits + 1)))` |
| 20 | 39.74 | 70.46 | 87.26 | 2.35 | 18.51 | 31.03 | 15.57 | 51.59 | 54.00 | 26.92 | `age * (size + 32) * (0.2 * age / res + 1 / (hits + 0.4))` |
| 21 | 39.82 | 70.44 | 87.38 | 2.36 | 18.10 | 31.08 | 15.60 | 51.93 | 54.51 | 27.00 | `age * (size + 32) / (min(hits, 10 * (res - age) / age) + 1)` |
| 19 | 39.82 | 70.47 | 87.12 | 2.34 | 19.42 | 31.35 | 15.45 | 51.32 | 54.30 | 26.65 | `age * (size + 28) / (hits + 0.4)` |
| 30 | 39.85 | 70.45 | 87.27 | 2.35 | 18.17 | 31.53 | 15.90 | 51.65 | 53.88 | 27.49 | `age * (size + 32) * (age / res + 0.3) * (0.2 + 1 / ((hits + 1) * (hits + 1)))` |
| 24 | 39.86 | 70.46 | 87.12 | 2.33 | 19.89 | 30.79 | 15.38 | 51.37 | 54.85 | 26.52 | `age * (size + 32) * (age / res + 1 / (hits + 1)) / (hits + 1)` |
| 17 | 39.90 | 70.45 | 87.55 | 2.36 | 17.50 | 31.66 | 15.73 | 52.11 | 54.44 | 27.30 | `age * (size + 32) * (0.3 * age / res + 1 / (hits + 1))` |
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.38 | 31.66 | 15.52 | 51.86 | 54.61 | 26.98 | `age * (size + 28) / (hits + 1)` |
| 31 | 39.95 | 70.47 | 87.23 | 2.35 | 18.32 | 31.86 | 15.95 | 51.56 | 54.06 | 27.71 | `age * (size + 28) * (0.08 + 1 / ((hits + 1) * (hits + 1)))` |
| 14 | 39.98 | 70.44 | 87.62 | 2.36 | 17.23 | 31.95 | 15.89 | 52.27 | 54.52 | 27.56 | `age * (size + 32) * (age / res + 1 / (hits + 1))` |
| 29 | 40.07 | 70.44 | 87.49 | 2.36 | 18.11 | 31.84 | 15.89 | 52.13 | 54.57 | 27.81 | `age * (size + 32) * (0.15 + 1 / (hits * hits * (res - age) / res + 0.7))` |
| 15 | 40.17 | 70.49 | 87.44 | 2.35 | 19.91 | 32.03 | 15.58 | 51.68 | 54.85 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 22 | 40.32 | 70.44 | 87.47 | 2.37 | 17.71 | 32.68 | 16.51 | 52.37 | 54.55 | 28.81 | `age * (size + 32) / (min(hits, 30 * gap / age) + 1)` |
| 23 | 40.35 | 70.45 | 87.70 | 2.36 | 16.98 | 32.87 | 16.46 | 52.51 | 54.82 | 29.06 | `age * (size + 32) * (0.3 * age / (age + gap) + 1 / (hits + 1))` |
| 12 | 40.43 | 70.35 | 87.69 | 2.35 | 18.41 | 33.27 | 16.50 | 52.47 | 54.49 | 28.38 | `age * age * (size + 28) / (hits + 1)` |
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
| 25 | `age * (size + 32) * (0.3 * age / res * age / res + 1 / ((hits + 1) * (hits + 1)))` | mean 39.66; better on I, G, F, E | mean 39.64 | A -0.00, B -0.09, C -0.01, D +0.51, E -0.43, F -0.14, G -0.11, H +0.12, I -0.27 |
| 26 | `age * (size + 32) * (0.2 * age / res + 1 / ((hits + 0.7) * (hits + 0.7)))` | mean 39.67; better on E, I, G, B | mean 39.63 | A +0.01, B -0.14, C -0.01, D +0.69, E -0.25, F -0.02, G -0.38, H -0.27, I -0.18 |
| 27 | `age * (size + 32) / (min(hits, 10 * (res - age) / age) + 0.4)` | mean 39.73; better on D, E, H | mean 39.68 | A -0.04, B -0.11, C +0.01, D -0.34, E -0.85, F +0.05, G +0.13, H -0.18, I -0.01 |
| 28 | `age * (size + 32) / (min(hits * (hits + 2), 20 * (res - age) / age) + 1)` | mean 39.72; better on E, D, G | mean 39.61 | A -0.02, B -0.33, C -0.01, D +1.05, E -0.69, F -0.11, G -0.26, H +0.06, I -0.40 |
| 29 | `age * (size + 32) * (0.15 + 1 / (hits * hits * (res - age) / res + 0.7))` | mean 39.75; better on E, D, H | mean 40.07 | A -0.01, B +0.23, C +0.01, D -0.27, E +0.88, F +0.34, G +0.52, H +0.74, I +1.00 |
| 30 | `age * (size + 32) * (age / res + 0.3) * (0.2 + 1 / ((hits + 1) * (hits + 1)))` | mean 39.76; better on E, I, F | mean 39.85 | A +0.00, B +0.01, C -0.00, D -0.21, E +0.57, F +0.35, G +0.04, H +0.05, I +0.68 |
| 31 | `age * (size + 28) * (0.08 + 1 / ((hits + 1) * (hits + 1)))` | mean 39.76; better on B, G, I | mean 39.95 | A +0.01, B -0.03, C -0.00, D -0.05, E +0.90, F +0.40, G -0.05, H +0.23, I +0.90 |
| 32 | `age * (size + 80) * (0.2 * age / res + 1 / ((hits + 1) * (hits + 1)))` | mean 39.74; better on I, G, B | mean 39.65 | A -0.02, B -0.01, C -0.01, D +0.12, E +0.06, F +0.04, G -0.09, H -0.45, I +0.01 |

## Where rule 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 135,194, res 135,458, hits 0, size 50, gap 49,882 | age 46,557, res 46,776, hits 0, size 86, gap 19,974 |
| B | 86.36% | 36% | 24% | age 14,474, res 14,476, hits 0, size 140, gap 13,844 | age 6,054, res 6,207, hits 0, size 159, gap 5,540 |
| C | 2.32% | 10% | 9% | age 14,919, res 14,919, hits 0, size 94, gap 14,046 | age 6,632, res 6,684, hits 0, size 94, gap 6,084 |
| D | 11.21% | 3% | 1% | age 8,148, res 8,174, hits 0, size 702, gap 4,875 | age 8,390, res 14,592, hits 5, size 1,195, gap 1,017 |
| E | 28.21% | 56% | 15% | age 12,763, res 12,835, hits 0, size 197, gap 10,182 | age 3,058, res 3,248, hits 0, size 326, gap 1,275 |
| F | 12.01% | 62% | 10% | age 13,154, res 13,870, hits 0, size 580, gap 4,736 | age 2,708, res 3,308, hits 0, size 838, gap 1,178 |
| G | 51.06% | 52% | 24% | age 62,857, res 62,857, hits 0, size 43, gap 61,450 | age 19,619, res 19,983, hits 0, size 62, gap 17,780 |
| H | 49.66% | 87% | 15% | age 14,224, res 14,256, hits 0, size 44, gap 13,900 | age 7,485, res 10,072, hits 0, size 71, gap 3,784 |
| I | 21.87% | 90% | 6% | age 1,900, res 1,923, hits 0, size 102, gap 1,503 | age 563, res 651, hits 0, size 241, gap 280 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,871, res 15,871, hits 0, size 117, gap 15,871; it was requested again 210,169 requests later. Also in the sample, never requested again: age 6,885, res 6,885, hits 0, size 156, gap 6,885.
* evicted: age 15,837, res 15,837, hits 0, size 142, gap 15,837; it was requested again 117,562 requests later. Also in the sample, never requested again: age 30,687, res 43,660, hits 1, size 154, gap 12,973.
* evicted: age 13,287, res 13,287, hits 0, size 144, gap 13,287; it was requested again 195,838 requests later. Also in the sample, never requested again: age 11,141, res 11,141, hits 0, size 146, gap 11,141.
* evicted: age 19,033, res 19,033, hits 0, size 141, gap 19,033; it was requested again 122,786 requests later. Also in the sample, never requested again: age 5,698, res 5,698, hits 0, size 173, gap 5,698.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
