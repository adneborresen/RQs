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
| 19 | 39.79 | 70.42 | 87.15 | 2.33 | 19.27 | 31.49 | 15.55 | 51.34 | 53.81 | 26.80 | `age * (1 + size / 128) / (1 + 2 * hits)` |
| 21 | 39.83 | 70.41 | 87.23 | 2.34 | 19.27 | 31.45 | 15.74 | 51.54 | 53.51 | 26.99 | `if(hits, age - gap, age) * (1 + size / 128) / (1 + hits)` |
| 16 | 39.83 | 70.41 | 87.37 | 2.34 | 18.39 | 31.77 | 15.58 | 51.70 | 53.90 | 27.05 | `age * (1 + size / 128) / (1 + hits)` |
| 20 | 39.84 | 70.51 | 87.36 | 2.35 | 18.13 | 31.65 | 15.46 | 51.68 | 54.40 | 27.00 | `age * (1 + size / 128) * (1 + size / 2048) / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 39.87 | 70.43 | 87.38 | 2.35 | 18.41 | 31.70 | 15.54 | 51.76 | 54.27 | 27.00 | `age * (1 + size / 64) / (1 + hits)` |
| 14 | 39.98 | 70.48 | 87.40 | 2.35 | 18.37 | 31.65 | 15.63 | 51.96 | 55.01 | 27.00 | `age * size / (1 + hits)` |
| 23 | 40.12 | 70.44 | 87.41 | 2.34 | 20.03 | 32.07 | 15.67 | 51.54 | 54.26 | 27.28 | `(age + gap) / 2 * (1 + size / 128) / (1 + hits)` |
| 18 | 40.29 | 70.40 | 87.93 | 2.36 | 17.58 | 33.33 | 16.44 | 52.70 | 54.06 | 27.78 | `age * (1 + size / 128) / (1 + hits / (1 + age) * 1000)` |
| 17 | 40.72 | 70.40 | 87.76 | 2.37 | 18.25 | 34.23 | 16.89 | 52.90 | 54.64 | 29.00 | `age * (1 + size / 128) * (1 + age / (1 + gap)) / (1 + hits)` |
| 11 | 41.03 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.37 | 53.21 | 56.30 | 31.04 | `age * size` |
| 15 | 41.20 | 70.52 | 87.95 | 2.37 | 18.84 | 34.32 | 17.04 | 52.94 | 56.51 | 30.33 | `res * size / (1 + hits)` |
| 10 | 41.37 | 71.12 | 88.22 | 2.37 | 25.71 | 33.22 | 16.99 | 49.96 | 57.09 | 27.66 | `size / (1 + hits)` |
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
| 17 | `age * (1 + size / 128) * (1 + age / (1 + gap)) / (1 + hits)` | mean 39.50; better on E, H, G | mean 40.72 | A -0.01, B +0.39, C +0.03, D -0.15, E +2.46, F +1.31, G +1.20, H +0.75, I +1.95 |
| 18 | `age * (1 + size / 128) / (1 + hits / (1 + age) * 1000)` | mean 39.80; better on C, F, I | mean 40.29 | A -0.01, B +0.56, C +0.02, D -0.81, E +1.56, F +0.86, G +1.00, H +0.16, I +0.73 |
| 19 | `age * (1 + size / 128) / (1 + 2 * hits)` | mean 39.80; better on C, D, I | mean 39.79 | A +0.01, B -0.21, C -0.01, D +0.87, E -0.28, F -0.03, G -0.36, H -0.09, I -0.25 |
| 20 | `age * (1 + size / 128) * (1 + size / 2048) / (1 + hits)` | mean 39.60; better on D, I | mean 39.84 | A +0.10, B -0.01, C +0.01, D -0.26, E -0.11, F -0.12, G -0.02, H +0.50, I -0.05 |
| 21 | `if(hits, age - gap, age) * (1 + size / 128) / (1 + hits)` | mean 39.70; better on H, G, B | mean 39.83 | A -0.00, B -0.13, C -0.00, D +0.88, E -0.32, F +0.16, G -0.16, H -0.39, I -0.06 |
| 22 | `age * (1 + size / 64) / (1 + hits)` | mean 39.80; better on B, E, G, H | mean 39.87 | A +0.02, B +0.01, C +0.01, D +0.01, E -0.06, F -0.04, G +0.06, H +0.37, I -0.05 |
| 23 | `(age + gap) / 2 * (1 + size / 128) / (1 + hits)` | mean 39.70; better on E, F, H | mean 40.12 | A +0.03, B +0.05, C -0.00, D +1.63, E +0.31, F +0.09, G -0.16, H +0.36, I +0.23 |
| 24 | `if(hits, gap, age) * (1 + size / 128) / (1 + hits)` | mean 39.90; better on E, H, I | mean 44.49 | A +0.57, B +1.65, C +0.02, D +1.36, E +3.63, F +1.58, G -2.46, H -1.04, I +5.58 |

## Where rule 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 85,420, res 85,420, hits 0, size 50, gap 66,094 | age 43,010, res 43,010, hits 1, size 86, gap 1,533 |
| B | 86.67% | 36% | 25% | age 13,891, res 13,891, hits 0, size 140, gap 13,120 | age 6,446, res 6,570, hits 0, size 160, gap 4,444 |
| C | 2.31% | 10% | 9% | age 14,279, res 14,279, hits 0, size 94, gap 13,284 | age 6,281, res 6,321, hits 0, size 94, gap 5,180 |
| D | 11.40% | 4% | 1% | age 5,077, res 5,330, hits 0, size 696, gap 3,339 | age 8,653, res 15,299, hits 7, size 936, gap 982 |
| E | 29.52% | 58% | 22% | age 10,245, res 10,357, hits 0, size 184, gap 7,804 | age 9,678, res 10,970, hits 2, size 290, gap 74 |
| F | 12.18% | 62% | 12% | age 13,145, res 13,866, hits 0, size 575, gap 5,602 | age 2,946, res 3,440, hits 0, size 834, gap 1,022 |
| G | 50.97% | 52% | 26% | age 56,354, res 56,376, hits 0, size 43, gap 55,193 | age 22,739, res 23,304, hits 0, size 114, gap 16,730 |
| H | 49.40% | 87% | 16% | age 11,288, res 11,297, hits 0, size 44, gap 10,962 | age 9,642, res 20,438, hits 4, size 110, gap 2,460 |
| I | 22.22% | 90% | 7% | age 1,762, res 1,776, hits 0, size 102, gap 1,410 | age 724, res 846, hits 1, size 241, gap 226 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 33,677, res 33,682, hits 1, size 142, gap 5; it was requested again 274,084 requests later. Also in the sample, never requested again: age 3,312, res 3,312, hits 0, size 170, gap 3,312.
* evicted: age 8,144, res 8,144, hits 0, size 156, gap 8,144; it was requested again 311,158 requests later. Also in the sample, never requested again: age 512, res 512, hits 0, size 165, gap 512.
* evicted: age 9,293, res 9,293, hits 0, size 121, gap 9,293; it was requested again 354,751 requests later. Also in the sample, never requested again: age 6,158, res 6,158, hits 0, size 161, gap 6,158.
* evicted: age 12,076, res 12,076, hits 0, size 158, gap 12,076; it was requested again 541,844 requests later. Also in the sample, never requested again: age 5,318, res 5,318, hits 0, size 171, gap 5,318.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
