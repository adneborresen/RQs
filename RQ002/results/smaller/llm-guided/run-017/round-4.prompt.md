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
| 31 | 39.80 | 70.40 | 87.12 | 2.33 | 19.46 | 31.65 | 15.77 | 51.22 | 53.33 | 26.91 | `age * (size + 300) / (hits + 1) * if(hits, 1, 2)` |
| 26 | 39.83 | 70.38 | 87.42 | 2.34 | 18.34 | 31.97 | 15.75 | 51.72 | 53.34 | 27.24 | `age * (size + 300) / (hits + 1) * if(gap > age, 1, 2)` |
| 20 | 39.84 | 70.38 | 87.35 | 2.33 | 18.59 | 31.90 | 15.73 | 51.68 | 53.49 | 27.12 | `age * (size + 300) / (hits + 1)` |
| 23 | 39.87 | 70.49 | 87.17 | 2.35 | 19.10 | 31.41 | 15.54 | 51.43 | 54.58 | 26.72 | `age * size / (hits + 1) * if(hits, 1, 2)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 39.93 | 70.37 | 87.57 | 2.35 | 17.81 | 32.30 | 15.83 | 51.96 | 53.62 | 27.52 | `age * (size + 300) / (hits + 2)` |
| 30 | 39.95 | 70.37 | 87.69 | 2.36 | 17.58 | 32.32 | 15.86 | 52.13 | 53.64 | 27.60 | `age * (size + 300) / (hits + 1) * min(2, max(1, age / gap))` |
| 10 | 40.00 | 70.48 | 87.40 | 2.35 | 18.39 | 31.68 | 15.62 | 51.97 | 55.06 | 27.03 | `age * size / (hits + 1)` |
| 32 | 40.01 | 70.35 | 87.35 | 2.33 | 19.39 | 32.32 | 16.00 | 51.77 | 53.31 | 27.29 | `age * (size + 1000) / (hits + 1)` |
| 25 | 40.04 | 70.39 | 87.47 | 2.34 | 19.11 | 32.21 | 15.78 | 51.80 | 53.87 | 27.41 | `max(age, gap) * (size + 300) / (hits + 1)` |
| 28 | 40.08 | 70.51 | 87.27 | 2.35 | 19.61 | 31.70 | 15.66 | 51.60 | 54.98 | 27.07 | `max(age, gap) * size / (hits + 1) * if(hits, 1, 2)` |
| 27 | 40.15 | 70.41 | 87.39 | 2.33 | 20.30 | 32.24 | 15.81 | 51.53 | 53.93 | 27.37 | `(age + gap) * (size + 300) / (hits + 1)` |
| 21 | 40.25 | 70.52 | 87.45 | 2.35 | 19.92 | 32.01 | 15.62 | 51.82 | 55.28 | 27.28 | `size * (age + gap) / (hits + 1)` |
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
| 25 | `max(age, gap) * (size + 300) / (hits + 1)` | mean 39.70; better on E, H, I | mean 40.04 | A +0.01, B +0.11, C +0.01, D +0.52, E +0.32, F +0.05, G +0.11, H +0.39, I +0.29 |
| 26 | `age * (size + 300) / (hits + 1) * if(gap > age, 1, 2)` | mean 39.60; better on B, E, I | mean 39.83 | A -0.00, B +0.06, C +0.01, D -0.25, E +0.07, F +0.02, G +0.03, H -0.15, I +0.12 |
| 27 | `(age + gap) * (size + 300) / (hits + 1)` | mean 39.90; better on G, H | mean 40.15 | A +0.03, B +0.04, C -0.00, D +1.71, E +0.34, F +0.08, G -0.15, H +0.44, I +0.24 |
| 28 | `max(age, gap) * size / (hits + 1) * if(hits, 1, 2)` | mean 39.80; better on B, I | mean 40.08 | A +0.02, B +0.11, C +0.00, D +0.51, E +0.29, F +0.11, G +0.16, H +0.40, I +0.35 |
| 29 | `age * (size + 300) / (hits + 2)` | mean 40.00; better on D | mean 39.93 | A -0.01, B +0.21, C +0.02, D -0.78, E +0.40, F +0.10, G +0.28, H +0.13, I +0.40 |
| 30 | `age * (size + 300) / (hits + 1) * min(2, max(1, age / gap))` | mean 39.70; better on B, E, I | mean 39.95 | A -0.01, B +0.34, C +0.02, D -1.01, E +0.43, F +0.13, G +0.44, H +0.15, I +0.47 |
| 31 | `age * (size + 300) / (hits + 1) * if(hits, 1, 2)` | mean 39.70; better on B, I | mean 39.80 | A +0.02, B -0.23, C -0.00, D +0.87, E -0.24, F +0.04, G -0.46, H -0.16, I -0.21 |
| 32 | `age * (size + 1000) / (hits + 1)` | mean 39.85; better on F, G | mean 40.01 | A -0.03, B -0.00, C -0.00, D +0.80, E +0.43, F +0.27, G +0.08, H -0.17, I +0.16 |

## Where rule 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 68,202, res 68,202, hits 0, size 50, gap 58,348 | age 42,342, res 43,330, hits 1, size 86, gap 549 |
| B | 86.64% | 36% | 25% | age 13,040, res 13,040, hits 0, size 140, gap 12,396 | age 6,811, res 6,945, hits 0, size 161, gap 4,209 |
| C | 2.31% | 10% | 9% | age 13,654, res 13,654, hits 0, size 94, gap 12,686 | age 6,116, res 6,187, hits 0, size 94, gap 4,532 |
| D | 11.36% | 4% | 1% | age 4,654, res 4,718, hits 0, size 694, gap 3,180 | age 10,312, res 16,481, hits 7, size 917, gap 986 |
| E | 29.71% | 58% | 24% | age 8,765, res 8,776, hits 0, size 186, gap 6,636 | age 8,918, res 9,998, hits 2, size 304, gap 58 |
| F | 12.35% | 63% | 14% | age 11,492, res 11,820, hits 0, size 566, gap 5,024 | age 2,966, res 3,520, hits 1, size 848, gap 918 |
| G | 50.85% | 52% | 28% | age 50,050, res 50,050, hits 0, size 43, gap 49,036 | age 22,290, res 23,044, hits 0, size 119, gap 15,220 |
| H | 48.73% | 87% | 17% | age 7,857, res 7,868, hits 0, size 44, gap 7,579 | age 8,436, res 21,088, hits 5, size 152, gap 1,828 |
| I | 22.32% | 90% | 8% | age 1,474, res 1,484, hits 0, size 102, gap 1,210 | age 744, res 854, hits 1, size 274, gap 212 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,250, res 11,250, hits 0, size 120, gap 11,250; it was requested again 228,637 requests later. Also in the sample, never requested again: age 7,352, res 7,352, hits 0, size 155, gap 7,352.
* evicted: age 9,582, res 9,582, hits 0, size 154, gap 9,582; it was requested again 12,677 requests later. Also in the sample, never requested again: age 5,438, res 5,438, hits 0, size 154, gap 5,438.
* evicted: age 10,036, res 10,036, hits 0, size 143, gap 10,036; it was requested again 647,960 requests later. Also in the sample, never requested again: age 3,515, res 3,515, hits 0, size 147, gap 3,515.
* evicted: age 8,834, res 8,834, hits 0, size 125, gap 8,834; it was requested again 197,597 requests later. Also in the sample, never requested again: age 901, res 901, hits 0, size 136, gap 901.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
