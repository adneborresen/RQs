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
| 28 | 39.77 | 70.51 | 87.17 | 2.34 | 18.87 | 31.37 | 15.42 | 51.32 | 54.21 | 26.72 | `age * (1 + size / 128) * (1 + size / 2048) / (1 + 2 * hits)` |
| 19 | 39.79 | 70.42 | 87.15 | 2.33 | 19.27 | 31.49 | 15.55 | 51.34 | 53.81 | 26.80 | `age * (1 + size / 128) / (1 + 2 * hits)` |
| 27 | 39.80 | 70.42 | 87.07 | 2.33 | 19.96 | 31.21 | 15.70 | 51.23 | 53.43 | 26.82 | `if(hits, age - gap, age) * (1 + size / 128) / (1 + 2 * hits)` |
| 21 | 39.83 | 70.41 | 87.23 | 2.34 | 19.27 | 31.45 | 15.74 | 51.54 | 53.51 | 26.99 | `if(hits, age - gap, age) * (1 + size / 128) / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 39.83 | 70.41 | 87.37 | 2.34 | 18.39 | 31.77 | 15.58 | 51.70 | 53.90 | 27.05 | `age * (1 + size / 128) / (1 + hits)` |
| 20 | 39.84 | 70.51 | 87.36 | 2.35 | 18.13 | 31.65 | 15.46 | 51.68 | 54.40 | 27.00 | `age * (1 + size / 128) * (1 + size / 2048) / (1 + hits)` |
| 22 | 39.87 | 70.43 | 87.38 | 2.35 | 18.41 | 31.70 | 15.54 | 51.76 | 54.27 | 27.00 | `age * (1 + size / 64) / (1 + hits)` |
| 14 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (1 + hits)` |
| 26 | 39.99 | 70.43 | 87.26 | 2.34 | 19.86 | 31.75 | 15.60 | 51.46 | 54.13 | 27.03 | `max(age, gap) * (1 + size / 128) / (1 + 2 * hits)` |
| 23 | 40.12 | 70.44 | 87.41 | 2.34 | 20.03 | 32.07 | 15.67 | 51.54 | 54.26 | 27.28 | `(age + gap) / 2 * (1 + size / 128) / (1 + hits)` |
| 31 | 40.20 | 70.41 | 87.92 | 2.36 | 17.60 | 32.54 | 15.85 | 52.48 | 54.66 | 27.96 | `age * (1 + size / 128) / (1 + 2 * hits + 4 * gap / (1 + res))` |
| 18 | 40.29 | 70.40 | 87.93 | 2.36 | 17.58 | 33.33 | 16.44 | 52.70 | 54.06 | 27.78 | `age * (1 + size / 128) / (1 + hits / (1 + age) * 1000)` |
| 32 | 40.40 | 70.81 | 87.42 | 2.33 | 22.92 | 31.49 | 16.19 | 50.46 | 55.13 | 26.86 | `age * (1 + size / 128) / (1 + 2 * hits) + 100000 * (hits < 1)` |
| 30 | 40.58 | 70.40 | 88.01 | 2.36 | 17.54 | 33.90 | 16.87 | 52.86 | 54.32 | 28.92 | `age * (1 + size / 128) / (1 + 2000 * hits / (1 + res))` |
| 17 | 40.72 | 70.40 | 87.76 | 2.37 | 18.25 | 34.23 | 16.89 | 52.90 | 54.64 | 29.00 | `age * (1 + size / 128) * (1 + age / (1 + gap)) / (1 + hits)` |
| 29 | 40.97 | 70.46 | 87.03 | 2.33 | 24.51 | 31.74 | 15.47 | 50.99 | 59.54 | 26.61 | `age * (1 + size / 128) / (1 + 2 * hits * hits)` |
| 11 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.37 | 53.21 | 56.30 | 31.04 | `age * size` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.04 | 52.94 | 56.51 | 30.33 | `res * size / (1 + hits)` |
| 10 | 41.37 | 71.12 | 88.22 | 2.37 | 25.71 | 33.22 | 16.99 | 49.96 | 57.09 | 27.66 | `size / (1 + hits)` |
| 25 | 41.44 | 70.38 | 87.15 | 2.33 | 25.37 | 31.91 | 15.94 | 51.96 | 61.14 | 26.80 | `age * (1 + min(size, 1024) / 128) / (1 + 2 * hits)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.86 | 33.64 | 16.79 | 53.48 | 62.43 | 27.49 | `age / (1 + hits)` |
| 13 | 43.28 | 70.46 | 87.74 | 2.35 | 28.90 | 36.11 | 18.75 | 54.78 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 12 | 43.72 | 70.47 | 87.89 | 2.34 | 29.18 | 34.46 | 17.28 | 54.39 | 70.12 | 27.33 | `age - 1000 * hits` |
| 4 | 44.41 | 71.01 | 89.53 | 2.86 | 24.61 | 37.69 | 20.89 | 53.89 | 58.68 | 40.49 | `size` |
| 24 | 44.49 | 71.03 | 89.39 | 2.38 | 30.26 | 39.74 | 20.34 | 52.32 | 58.95 | 36.05 | `if(hits, gap, age) * (1 + size / 128) / (1 + hits)` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.68 | 38.87 | 21.74 | 56.62 | 60.90 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.29 | 39.19 | 22.74 | 56.58 | 63.08 | 35.38 | `0` |
| 3 | 45.41 | 73.46 | 87.63 | 2.34 | 40.34 | 34.70 | 17.07 | 51.27 | 74.19 | 27.70 | `0 - hits` |
| 5 | 48.28 | 72.38 | 89.48 | 2.47 | 38.37 | 43.10 | 24.75 | 54.95 | 68.37 | 40.68 | `gap` |
| 7 | 48.77 | 75.72 | 89.39 | 2.40 | 42.11 | 39.37 | 22.67 | 54.67 | 76.74 | 35.82 | `0 - res` |
| 6 | 54.05 | 75.74 | 90.25 | 3.35 | 43.34 | 47.92 | 39.01 | 61.30 | 73.85 | 51.67 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (1 + min(size, 1024) / 128) / (1 + 2 * hits)` | mean 39.70; better on A, H | mean 41.44 | A -0.04, B +0.00, C +0.00, D +6.10, E +0.42, F +0.40, G +0.62, H +7.34, I +0.00 |
| 26 | `max(age, gap) * (1 + size / 128) / (1 + 2 * hits)` | mean 39.90; better on B, G | mean 39.99 | A +0.01, B +0.11, C +0.00, D +0.60, E +0.26, F +0.05, G +0.13, H +0.33, I +0.24 |
| 27 | `if(hits, age - gap, age) * (1 + size / 128) / (1 + 2 * hits)` | mean 39.80; better on D, H | mean 39.80 | A +0.00, B -0.09, C +0.00, D +0.70, E -0.28, F +0.15, G -0.10, H -0.37, I +0.02 |
| 28 | `age * (1 + size / 128) * (1 + size / 2048) / (1 + 2 * hits)` | mean 39.80; better on D, I | mean 39.77 | A +0.09, B +0.02, C +0.00, D -0.39, E -0.12, F -0.12, G -0.01, H +0.41, I -0.08 |
| 29 | `age * (1 + size / 128) / (1 + 2 * hits * hits)` | mean 39.90; better on D, I | mean 40.97 | A +0.04, B -0.12, C -0.00, D +5.24, E +0.26, F -0.08, G -0.34, H +5.74, I -0.18 |
| 30 | `age * (1 + size / 128) / (1 + 2000 * hits / (1 + res))` | mean 39.80; better on B, E | mean 40.58 | A -0.02, B +0.86, C +0.03, D -1.72, E +2.41, F +1.32, G +1.52, H +0.52, I +2.13 |
| 31 | `age * (1 + size / 128) / (1 + 2 * hits + 4 * gap / (1 + res))` | mean 39.80; better on G, E | mean 40.20 | A -0.01, B +0.77, C +0.03, D -1.67, E +1.05, F +0.31, G +1.15, H +0.86, I +1.17 |
| 32 | `age * (1 + size / 128) / (1 + 2 * hits) + 100000 * (hits < 1)` | mean 40.30; better on C, F | mean 40.40 | A +0.39, B +0.27, C -0.00, D +3.65, E +0.00, F +0.64, G -0.87, H +1.33, I +0.06 |

## Where rule 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.35% | 0% | 0% | age 101,562, res 101,562, hits 0, size 50, gap 79,645 | age 61,996, res 62,453, hits 1, size 50, gap 637 |
| B | 86.72% | 36% | 25% | age 14,042, res 14,042, hits 0, size 140, gap 13,138 | age 6,588, res 6,707, hits 0, size 160, gap 4,542 |
| C | 2.31% | 10% | 9% | age 14,449, res 14,449, hits 0, size 94, gap 13,443 | age 6,128, res 6,199, hits 0, size 94, gap 4,885 |
| D | 11.61% | 6% | 1% | age 5,995, res 6,154, hits 0, size 696, gap 3,627 | age 9,066, res 15,767, hits 7, size 880, gap 982 |
| E | 29.43% | 58% | 21% | age 11,578, res 11,669, hits 0, size 195, gap 8,538 | age 10,683, res 11,982, hits 2, size 286, gap 60 |
| F | 12.09% | 62% | 11% | age 15,825, res 16,624, hits 0, size 549, gap 6,068 | age 3,244, res 3,864, hits 1, size 810, gap 998 |
| G | 50.95% | 52% | 26% | age 57,770, res 57,770, hits 0, size 43, gap 56,299 | age 21,750, res 22,275, hits 0, size 110, gap 16,261 |
| H | 50.41% | 88% | 16% | age 17,178, res 17,180, hits 0, size 44, gap 16,762 | age 15,015, res 26,588, hits 3, size 95, gap 3,240 |
| I | 22.14% | 90% | 7% | age 1,854, res 1,877, hits 0, size 102, gap 1,506 | age 704, res 845, hits 1, size 207, gap 220 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,591, res 13,591, hits 0, size 154, gap 13,591; it was requested again 209,566 requests later. Also in the sample, never requested again: age 64,818, res 200,447, hits 11, size 166, gap 16,165.
* evicted: age 19,339, res 19,339, hits 0, size 132, gap 19,339; it was requested again 233,314 requests later. Also in the sample, never requested again: age 9,798, res 9,798, hits 0, size 145, gap 9,798.
* evicted: age 17,684, res 17,684, hits 0, size 132, gap 17,684; it was requested again 50,580 requests later. Also in the sample, never requested again: age 34,879, res 47,466, hits 2, size 150, gap 12,561.
* evicted: age 11,449, res 11,449, hits 0, size 168, gap 11,449; it was requested again 195,767 requests later. Also in the sample, never requested again: age 11,517, res 45,855, hits 2, size 175, gap 26,483.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
