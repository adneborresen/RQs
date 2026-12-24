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
| 29 | 39.66 | 70.39 | 86.84 | 2.35 | 18.00 | 31.23 | 15.63 | 51.09 | 54.13 | 27.32 | `age * (size + 80) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` |
| 27 | 39.69 | 70.42 | 86.73 | 2.34 | 18.30 | 31.31 | 15.64 | 50.62 | 54.45 | 27.37 | `(min(age, 15000) + age / 5) * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` |
| 31 | 39.70 | 70.37 | 86.76 | 2.34 | 17.87 | 31.25 | 15.67 | 51.03 | 54.33 | 27.65 | `age * (size + 200) / (min(hits, (res - age) / 500) + 0.2 + (age < 1400))` |
| 25 | 39.70 | 70.37 | 86.83 | 2.34 | 18.06 | 31.34 | 15.71 | 51.08 | 54.12 | 27.44 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 39.72 | 70.36 | 86.99 | 2.35 | 18.16 | 31.50 | 15.74 | 51.32 | 53.67 | 27.40 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + min(1, 1500 / age))` |
| 18 | 39.75 | 70.38 | 87.06 | 2.34 | 18.17 | 31.89 | 15.68 | 50.97 | 53.99 | 27.25 | `age * (size + 200) / (hits + 0.2 + (age < 2000))` |
| 21 | 39.76 | 70.41 | 86.98 | 2.33 | 19.67 | 30.94 | 15.66 | 51.31 | 53.75 | 26.79 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.4)` |
| 24 | 39.79 | 70.44 | 87.16 | 2.33 | 19.22 | 31.72 | 15.69 | 50.54 | 54.07 | 26.90 | `age * (size + 200) / (hits + 0.05 + (age < 2000) / 2)` |
| 26 | 39.79 | 70.43 | 87.15 | 2.34 | 18.49 | 32.12 | 15.59 | 50.42 | 54.34 | 27.25 | `(min(age, 15000) + age / 5) * (size + 200) / (hits + 0.2 + (age < 2000))` |
| 17 | 39.80 | 70.41 | 87.09 | 2.33 | 19.67 | 31.49 | 15.63 | 51.20 | 53.64 | 26.78 | `age * (size + 200) / (hits + 0.4)` |
| 10 | 39.84 | 70.39 | 87.37 | 2.34 | 18.50 | 31.81 | 15.65 | 51.69 | 53.67 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 12 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.21 | 15.47 | 50.99 | 54.48 | 26.55 | `age * size / (hits + 0.2)` |
| 20 | 39.86 | 70.38 | 87.37 | 2.34 | 18.58 | 31.87 | 15.80 | 51.77 | 53.41 | 27.16 | `age * (size + 200) / (hits + 0.4) * (1 + min(age / (gap + 1000), 4))` |
| 23 | 39.87 | 70.47 | 87.02 | 2.33 | 20.15 | 31.70 | 15.51 | 50.63 | 54.25 | 26.76 | `(min(age, 15000) + age / 5) * (size + 200) / (hits + 0.4)` |
| 19 | 39.99 | 70.38 | 87.10 | 2.33 | 20.48 | 31.92 | 15.89 | 51.26 | 53.56 | 26.98 | `age * (size + 800) / (hits + 0.4)` |
| 32 | 39.99 | 70.36 | 87.24 | 2.35 | 17.41 | 32.82 | 16.48 | 51.71 | 53.24 | 28.33 | `age * (size + 200) / (min(hits, (gap + 3000) * 5 / age) + 0.2 + (age < 2000))` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.37 | 31.67 | 15.63 | 51.98 | 55.05 | 27.02 | `age * size / (hits + 1)` |
| 30 | 40.07 | 70.36 | 87.48 | 2.35 | 17.53 | 33.10 | 16.46 | 52.08 | 53.29 | 28.02 | `age * (size + 200) / (min(hits, 30000 / age) + 0.2 + (age < 2000))` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.96 | 32.03 | 15.62 | 51.84 | 55.27 | 27.29 | `(age + gap) * size / (hits + 1)` |
| 11 | 40.27 | 70.36 | 87.36 | 2.34 | 20.08 | 32.13 | 15.81 | 51.92 | 55.33 | 27.09 | `age * age * size / ((hits + 1) * (hits + 1))` |
| 16 | 40.31 | 70.61 | 87.32 | 2.36 | 20.76 | 31.34 | 15.63 | 51.94 | 56.02 | 26.77 | `(age + 2000) * size / (hits + 1)` |
| 22 | 40.41 | 70.39 | 87.03 | 2.33 | 21.45 | 32.07 | 15.57 | 50.94 | 57.03 | 26.90 | `age * (size + 200) / (hits * (hits / 5 + 1) + 0.3 + (age < 2000))` |
| 14 | 40.53 | 70.36 | 87.64 | 2.35 | 19.76 | 33.10 | 16.13 | 52.29 | 55.11 | 27.98 | `age * res * size / ((hits + 1) * (hits + 1))` |
| 13 | 40.61 | 70.51 | 87.03 | 2.33 | 22.88 | 31.55 | 15.31 | 51.10 | 58.32 | 26.41 | `age * size / ((hits + 1) * (hits + 1))` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.09 | 60.35 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.67 | 20.88 | 53.87 | 58.67 | 40.47 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.66 | 38.87 | 21.74 | 56.62 | 60.88 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.29 | 39.22 | 22.74 | 56.57 | 63.03 | 35.39 | `0` |
| 3 | 45.32 | 73.44 | 87.60 | 2.34 | 39.51 | 34.68 | 17.06 | 51.27 | 74.26 | 27.70 | `0 - hits` |
| 5 | 48.24 | 72.38 | 89.49 | 2.46 | 38.08 | 43.13 | 24.70 | 54.96 | 68.29 | 40.63 | `gap` |
| 7 | 48.80 | 75.69 | 89.38 | 2.40 | 42.71 | 39.37 | 22.50 | 54.66 | 76.65 | 35.88 | `0 - res` |
| 6 | 54.02 | 75.82 | 90.24 | 3.36 | 43.09 | 47.71 | 39.24 | 61.14 | 73.76 | 51.81 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` | mean 39.65; better on E, I | mean 39.70 | A -0.00, B -0.23, C +0.01, D -0.11, E -0.55, F +0.03, G +0.10, H +0.13, I +0.19 |
| 26 | `(min(age, 15000) + age / 5) * (size + 200) / (hits + 0.2 + (age < 2000))` | mean 39.76; better on G, F, I | mean 39.79 | A +0.05, B +0.09, C -0.00, D +0.32, E +0.23, F -0.09, G -0.56, H +0.35, I +0.00 |
| 27 | `(min(age, 15000) + age / 5) * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` | mean 39.68; better on D, G | mean 39.69 | A +0.01, B -0.25, C +0.01, D -1.37, E +0.37, F -0.03, G -0.69, H +0.70, I +0.58 |
| 28 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.2 + min(1, 1500 / age))` | mean 39.65; better on E, H, I | mean 39.72 | A -0.01, B -0.07, C +0.01, D -0.01, E -0.40, F +0.06, G +0.35, H -0.32, I +0.15 |
| 29 | `age * (size + 80) / (min(hits, (res - age) / 200) + 0.2 + (age < 2000))` | mean 39.67; better on D, G, F | mean 39.66 | A -0.02, B -0.15, C +0.02, D -1.67, E +0.28, F -0.04, G -0.22, H +0.39, I +0.52 |
| 30 | `age * (size + 200) / (min(hits, 30000 / age) + 0.2 + (age < 2000))` | mean 39.70; better on H, D, E | mean 40.07 | A -0.02, B +0.42, C +0.01, D -0.64, E +1.21, F +0.78, G +1.10, H -0.70, I +0.78 |
| 31 | `age * (size + 200) / (min(hits, (res - age) / 500) + 0.2 + (age < 1400))` | mean 39.66; better on D, E | mean 39.70 | A -0.04, B -0.22, C +0.01, D -1.80, E +0.31, F +0.01, G -0.29, H +0.59, I +0.86 |
| 32 | `age * (size + 200) / (min(hits, (gap + 3000) * 5 / age) + 0.2 + (age < 2000))` | mean 39.67; better on E, H, D | mean 39.99 | A -0.02, B +0.18, C +0.01, D -0.76, E +0.93, F +0.79, G +0.73, H -0.75, I +1.08 |

## Where rule 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 61,826, res 61,826, hits 0, size 50, gap 55,030 | age 46,895, res 47,121, hits 1, size 50, gap 536 |
| B | 86.19% | 36% | 25% | age 13,188, res 13,188, hits 0, size 139, gap 12,598 | age 6,185, res 6,337, hits 0, size 160, gap 4,980 |
| C | 2.31% | 10% | 9% | age 13,327, res 13,327, hits 0, size 94, gap 12,513 | age 5,991, res 6,027, hits 0, size 94, gap 4,803 |
| D | 11.35% | 4% | 1% | age 4,313, res 4,503, hits 0, size 678, gap 3,009 | age 10,528, res 17,301, hits 6, size 870, gap 989 |
| E | 29.12% | 58% | 19% | age 9,170, res 9,186, hits 0, size 195, gap 7,288 | age 4,400, res 4,856, hits 1, size 327, gap 323 |
| F | 12.32% | 62% | 13% | age 10,691, res 11,308, hits 0, size 606, gap 3,937 | age 2,238, res 2,719, hits 0, size 923, gap 954 |
| G | 50.77% | 52% | 26% | age 52,390, res 52,390, hits 0, size 43, gap 51,531 | age 21,518, res 22,141, hits 0, size 111, gap 14,256 |
| H | 49.52% | 87% | 17% | age 7,226, res 7,230, hits 0, size 44, gap 6,944 | age 12,766, res 32,756, hits 6, size 131, gap 1,716 |
| I | 22.76% | 90% | 8% | age 2,146, res 2,176, hits 0, size 135, gap 1,934 | age 677, res 761, hits 0, size 274, gap 412 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 73,404, res 99,864, hits 2, size 177, gap 18,666; it was requested again 45,363 requests later. Also in the sample, never requested again: age 4,065, res 4,065, hits 0, size 180, gap 4,065.
* evicted: age 14,267, res 14,267, hits 0, size 121, gap 14,267; it was requested again 142,371 requests later. Also in the sample, never requested again: age 20,253, res 21,276, hits 2, size 139, gap 1,021.
* evicted: age 11,934, res 11,934, hits 0, size 143, gap 11,934; it was requested again 48,474 requests later. Also in the sample, never requested again: age 6,209, res 6,209, hits 0, size 150, gap 6,209.
* evicted: age 12,804, res 12,804, hits 0, size 148, gap 12,804; it was requested again 322,058 requests later. Also in the sample, never requested again: age 8,563, res 8,563, hits 0, size 157, gap 8,563.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
