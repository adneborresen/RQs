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
| 31 | 39.78 | 70.39 | 87.33 | 2.34 | 18.59 | 31.65 | 15.67 | 51.64 | 53.40 | 27.05 | `age * (size + 200) / (hits + res / (age + 1))` |
| 22 | 39.83 | 70.39 | 87.36 | 2.34 | 18.49 | 31.81 | 15.65 | 51.68 | 53.69 | 27.06 | `age * (size + 200) / (hits + 1)` |
| 25 | 39.90 | 70.36 | 87.35 | 2.34 | 18.89 | 32.10 | 15.83 | 51.69 | 53.32 | 27.19 | `age * (size + 500) / (hits + 1)` |
| 27 | 39.91 | 70.46 | 87.38 | 2.35 | 18.39 | 31.66 | 15.55 | 51.86 | 54.60 | 26.97 | `age * (size + 28) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 39.92 | 70.39 | 87.57 | 2.35 | 17.73 | 32.21 | 15.78 | 51.99 | 53.83 | 27.46 | `age * (size + 200) / (hits + 2)` |
| 32 | 39.97 | 70.38 | 87.70 | 2.36 | 17.57 | 32.26 | 15.82 | 52.16 | 53.89 | 27.60 | `age * (size + 200) * min(age / (gap + 1), 2) / (hits + 1)` |
| 30 | 39.99 | 70.39 | 87.76 | 2.36 | 17.47 | 32.30 | 15.79 | 52.17 | 53.98 | 27.67 | `age * (size + 200) / (hits + 1) * (1 + (age > gap))` |
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.38 | 31.65 | 15.63 | 51.99 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 23 | 40.21 | 70.50 | 87.51 | 2.36 | 18.88 | 31.96 | 15.72 | 52.14 | 55.44 | 27.35 | `max(age, gap) * size / (hits + 1)` |
| 29 | 40.23 | 70.61 | 87.64 | 2.34 | 21.56 | 32.81 | 15.32 | 49.24 | 55.51 | 27.01 | `min(age, 5000) * (size + 200) / (hits + 1)` |
| 15 | 40.36 | 70.46 | 87.34 | 2.35 | 17.89 | 32.83 | 16.38 | 52.14 | 54.40 | 29.41 | `age / (hits + 1) + size` |
| 24 | 40.43 | 70.51 | 87.77 | 2.36 | 19.26 | 32.38 | 15.74 | 52.38 | 55.84 | 27.68 | `if(hits, size * (age + gap) / (hits + 1), age * size)` |
| 20 | 40.74 | 70.64 | 87.34 | 2.43 | 21.62 | 31.90 | 16.32 | 51.99 | 56.67 | 27.72 | `(age + 10 * size) * size / (hits + 1)` |
| 17 | 40.77 | 70.50 | 87.16 | 2.33 | 23.27 | 31.61 | 15.24 | 51.49 | 58.93 | 26.45 | `age * size / (hits * hits + 1)` |
| 26 | 40.90 | 70.36 | 87.36 | 2.34 | 21.43 | 32.00 | 15.82 | 52.13 | 59.62 | 27.06 | `age * (min(size, 2000) + 200) / (hits + 1)` |
| 18 | 41.15 | 70.47 | 87.91 | 2.38 | 18.19 | 34.57 | 17.40 | 53.45 | 55.90 | 30.07 | `size * age * age / ((hits + 1) * gap)` |
| 19 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.33 | 17.04 | 52.94 | 56.52 | 30.33 | `res * size / (hits + 1)` |
| 13 | 41.75 | 70.59 | 87.91 | 2.75 | 16.82 | 34.71 | 18.53 | 52.82 | 56.11 | 35.53 | `age + 10 * size` |
| 21 | 42.50 | 70.63 | 87.34 | 2.82 | 22.06 | 33.79 | 19.19 | 51.74 | 56.89 | 38.01 | `age / (hits + 1) + 30 * size` |
| 9 | 42.53 | 70.51 | 87.34 | 2.33 | 28.79 | 33.61 | 16.79 | 53.49 | 62.44 | 27.47 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.97 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 10 | 43.67 | 70.48 | 87.89 | 2.34 | 28.78 | 34.42 | 17.30 | 54.38 | 70.09 | 27.32 | `age - 1000 * hits` |
| 12 | 43.89 | 70.51 | 88.08 | 2.36 | 29.56 | 37.31 | 19.65 | 55.54 | 60.00 | 31.96 | `2 * age - gap` |
| 16 | 43.92 | 70.63 | 88.12 | 2.35 | 29.16 | 36.93 | 18.95 | 54.99 | 62.48 | 31.67 | `max(age / (hits + 1), gap)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.67 | 20.85 | 53.91 | 58.67 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.77 | 38.86 | 21.74 | 56.62 | 60.91 | 34.98 | `res` |
| 8 | 45.21 | 71.64 | 88.47 | 2.49 | 27.36 | 39.19 | 22.75 | 56.61 | 63.06 | 35.36 | `0` |
| 3 | 45.36 | 73.42 | 87.62 | 2.34 | 39.82 | 34.74 | 17.06 | 51.22 | 74.26 | 27.74 | `0 - hits` |
| 5 | 48.27 | 72.38 | 89.48 | 2.46 | 38.36 | 43.12 | 24.73 | 54.97 | 68.32 | 40.61 | `gap` |
| 14 | 48.30 | 72.39 | 89.53 | 2.46 | 38.14 | 43.17 | 24.82 | 55.00 | 68.33 | 40.86 | `if(hits, gap, age)` |
| 7 | 48.72 | 75.65 | 89.37 | 2.41 | 42.70 | 39.32 | 22.66 | 54.47 | 76.70 | 35.15 | `0 - res` |
| 6 | 54.01 | 75.75 | 90.25 | 3.35 | 43.32 | 47.64 | 39.25 | 61.31 | 73.59 | 51.64 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 500) / (hits + 1)` | mean 39.80; better on H, G | mean 39.90 | A -0.03, B -0.01, C -0.01, D +0.40, E +0.29, F +0.18, G +0.01, H -0.37, I +0.13 |
| 26 | `age * (min(size, 2000) + 200) / (hits + 1)` | mean 39.80; better on H, G | mean 40.90 | A -0.03, B +0.00, C +0.00, D +2.94, E +0.19, F +0.17, G +0.46, H +5.92, I +0.00 |
| 27 | `age * (size + 28) / (hits + 1)` | mean 39.90; better on A, C, I | mean 39.91 | A +0.06, B +0.02, C +0.01, D -0.09, E -0.15, F -0.11, G +0.18, H +0.91, I -0.09 |
| 28 | `age * (size + 200) / (hits + 2)` | mean 40.00; better on D, H | mean 39.92 | A -0.00, B +0.20, C +0.01, D -0.76, E +0.40, F +0.12, G +0.31, H +0.14, I +0.40 |
| 29 | `min(age, 5000) * (size + 200) / (hits + 1)` | mean 40.30; better on B, F | mean 40.23 | A +0.21, B +0.27, C -0.00, D +3.07, E +1.00, F -0.33, G -2.44, H +1.81, I -0.05 |
| 30 | `age * (size + 200) / (hits + 1) * (1 + (age > gap))` | mean 39.90; better on E, I, F | mean 39.99 | A -0.01, B +0.39, C +0.01, D -1.01, E +0.49, F +0.14, G +0.49, H +0.29, I +0.61 |
| 31 | `age * (size + 200) / (hits + res / (age + 1))` | mean 39.70; better on E, F, I | mean 39.78 | A +0.00, B -0.04, C -0.01, D +0.10, E -0.16, F +0.02, G -0.03, H -0.29, I -0.01 |
| 32 | `age * (size + 200) * min(age / (gap + 1), 2) / (hits + 1)` | mean 39.90; better on E, H | mean 39.97 | A -0.01, B +0.33, C +0.01, D -0.92, E +0.45, F +0.17, G +0.48, H +0.20, I +0.54 |

## Where rule 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 104,235, res 104,235, hits 0, size 50, gap 83,724 | age 43,494, res 43,959, hits 0, size 50, gap 18,830 |
| B | 86.86% | 36% | 25% | age 14,704, res 14,704, hits 0, size 140, gap 13,992 | age 6,292, res 6,389, hits 0, size 160, gap 4,959 |
| C | 2.32% | 10% | 9% | age 14,630, res 14,648, hits 0, size 94, gap 13,578 | age 6,267, res 6,307, hits 0, size 94, gap 5,498 |
| D | 11.26% | 3% | 1% | age 7,430, res 7,661, hits 0, size 699, gap 4,510 | age 9,109, res 15,854, hits 7, size 951, gap 979 |
| E | 29.67% | 58% | 23% | age 11,316, res 11,350, hits 0, size 188, gap 8,866 | age 6,064, res 6,482, hits 1, size 310, gap 146 |
| F | 12.30% | 62% | 14% | age 13,088, res 13,694, hits 0, size 586, gap 5,893 | age 2,808, res 3,158, hits 0, size 868, gap 1,152 |
| G | 51.18% | 52% | 27% | age 54,478, res 54,478, hits 0, size 43, gap 53,220 | age 21,128, res 21,612, hits 0, size 114, gap 17,414 |
| H | 48.92% | 87% | 16% | age 11,503, res 11,541, hits 0, size 44, gap 11,219 | age 7,350, res 10,798, hits 2, size 95, gap 2,682 |
| I | 22.49% | 90% | 8% | age 1,813, res 1,830, hits 0, size 102, gap 1,474 | age 656, res 743, hits 0, size 258, gap 266 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,125, res 13,125, hits 0, size 166, gap 13,125; it was requested again 266,353 requests later. Also in the sample, never requested again: age 2,388, res 2,388, hits 0, size 171, gap 2,388.
* evicted: age 13,306, res 13,306, hits 0, size 102, gap 13,306; it was requested again 395,149 requests later. Also in the sample, never requested again: age 8,970, res 8,970, hits 0, size 151, gap 8,970.
* evicted: age 14,380, res 14,380, hits 0, size 128, gap 14,380; it was requested again 753,840 requests later. Also in the sample, never requested again: age 3,579, res 3,579, hits 0, size 163, gap 3,579.
* evicted: age 20,535, res 20,535, hits 0, size 139, gap 20,535; it was requested again 130,201 requests later. Also in the sample, never requested again: age 2,105, res 2,105, hits 0, size 152, gap 2,105.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
