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
| 20 | 39.84 | 70.42 | 87.37 | 2.35 | 18.39 | 31.72 | 15.56 | 51.72 | 54.04 | 27.01 | `age * (size + 100) / (hits + 1)` |
| 17 | 39.90 | 70.49 | 87.20 | 2.34 | 19.15 | 31.40 | 15.50 | 51.57 | 54.76 | 26.71 | `age * size / (2 * hits + 1)` |
| 11 | 39.99 | 70.48 | 87.40 | 2.35 | 18.40 | 31.68 | 15.63 | 51.97 | 54.98 | 27.05 | `age * size / (hits + 1)` |
| 21 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.02 | 15.65 | 51.83 | 55.29 | 27.26 | `(age + gap) * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 40.33 | 70.64 | 87.91 | 2.35 | 20.45 | 32.82 | 15.99 | 49.94 | 55.74 | 27.11 | `min(age, 8000) * size / (hits + 1)` |
| 23 | 40.54 | 70.63 | 87.36 | 2.35 | 22.11 | 31.76 | 15.68 | 51.85 | 56.53 | 26.59 | `age * size * size / (1 + hits * hits)` |
| 19 | 40.66 | 70.63 | 87.63 | 2.37 | 18.80 | 32.47 | 16.99 | 52.59 | 56.54 | 27.88 | `age * size * size / (hits + 1)` |
| 15 | 40.79 | 70.50 | 87.17 | 2.33 | 23.30 | 31.62 | 15.23 | 51.47 | 59.04 | 26.45 | `age * size / (1 + hits * hits)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.50 | 34.08 | 17.39 | 53.23 | 56.28 | 31.04 | `age * size` |
| 18 | 41.21 | 70.51 | 87.95 | 2.37 | 18.84 | 34.34 | 17.05 | 52.94 | 56.53 | 30.33 | `res * size / (hits + 1)` |
| 14 | 42.36 | 72.07 | 87.72 | 2.33 | 27.17 | 33.87 | 17.62 | 50.46 | 61.63 | 28.33 | `if(hits, age - gap, age * size)` |
| 12 | 42.55 | 70.51 | 87.35 | 2.33 | 28.93 | 33.65 | 16.80 | 53.48 | 62.42 | 27.48 | `age / (hits + 1)` |
| 10 | 43.28 | 70.46 | 87.74 | 2.35 | 28.86 | 36.11 | 18.75 | 54.77 | 59.98 | 30.48 | `if(hits, age - gap, age)` |
| 22 | 43.48 | 70.81 | 89.35 | 2.38 | 27.60 | 39.04 | 18.23 | 52.39 | 57.38 | 34.10 | `min(age, gap * 4) * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.88 | 55.10 | 60.37 | 30.87 | `age` |
| 13 | 44.14 | 70.97 | 89.59 | 2.84 | 20.28 | 38.39 | 21.21 | 54.67 | 59.10 | 40.18 | `age * size / (gap + 1)` |
| 16 | 44.22 | 70.78 | 89.42 | 2.50 | 26.22 | 39.51 | 21.30 | 53.54 | 57.42 | 37.34 | `min(age, gap * 4) * size` |
| 4 | 44.41 | 71.01 | 89.52 | 2.86 | 24.63 | 37.69 | 20.87 | 53.95 | 58.65 | 40.48 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.77 | 38.86 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.47 | 2.49 | 27.24 | 39.19 | 22.75 | 56.61 | 63.06 | 35.37 | `0` |
| 3 | 45.38 | 73.42 | 87.63 | 2.34 | 40.07 | 34.67 | 17.06 | 51.27 | 74.28 | 27.73 | `0 - hits` |
| 5 | 48.23 | 72.37 | 89.48 | 2.45 | 37.97 | 43.13 | 24.77 | 54.97 | 68.29 | 40.60 | `gap` |
| 7 | 48.74 | 75.70 | 89.40 | 2.40 | 42.21 | 39.23 | 22.66 | 54.59 | 76.77 | 35.67 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.35 | 42.98 | 47.84 | 39.01 | 61.32 | 73.83 | 51.57 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `age * size / (2 * hits + 1)` | mean 40.10; better on D, H, I | mean 39.90 | A +0.00, B -0.20, C -0.01, D +0.75, E -0.28, F -0.12, G -0.40, H -0.22, I -0.34 |
| 18 | `res * size / (hits + 1)` | mean 40.20; better on D, E | mean 41.21 | A +0.03, B +0.55, C +0.02, D +0.44, E +2.67, F +1.42, G +0.97, H +1.54, I +3.29 |
| 19 | `age * size * size / (hits + 1)` | mean 39.40; better on H, D, G | mean 40.66 | A +0.14, B +0.23, C +0.02, D +0.40, E +0.79, F +1.36, G +0.62, H +1.56, I +0.83 |
| 20 | `age * (size + 100) / (hits + 1)` | mean 40.30; better on B, E, F | mean 39.84 | A -0.07, B -0.03, C -0.01, D -0.00, E +0.04, F -0.07, G -0.25, H -0.94, I -0.04 |
| 21 | `(age + gap) * size / (hits + 1)` | mean 40.00; better on E, F | mean 40.26 | A +0.03, B +0.05, C -0.00, D +1.55, E +0.34, F +0.02, G -0.14, H +0.30, I +0.22 |
| 22 | `min(age, gap * 4) * size / (hits + 1)` | mean 39.80; better on H, I, E | mean 43.48 | A +0.32, B +1.95, C +0.02, D +9.21, E +7.36, F +2.60, G +0.42, H +2.39, I +7.05 |
| 23 | `age * size * size / (1 + hits * hits)` | mean 39.50; better on H, D | mean 40.54 | A +0.14, B -0.04, C -0.00, D +3.72, E +0.08, F +0.05, G -0.13, H +1.55, I -0.46 |
| 24 | `min(age, 8000) * size / (hits + 1)` | mean 39.90; better on A, B, G | mean 40.33 | A +0.15, B +0.51, C -0.00, D +2.05, E +1.14, F +0.36, G -2.03, H +0.76, I +0.06 |

## Where rule 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 112,402, res 112,402, hits 0, size 50, gap 87,270 | age 48,857, res 48,857, hits 0, size 50, gap 10,484 |
| B | 86.94% | 36% | 25% | age 15,426, res 15,426, hits 0, size 140, gap 14,484 | age 6,568, res 6,683, hits 0, size 160, gap 4,960 |
| C | 2.32% | 10% | 9% | age 15,392, res 15,400, hits 0, size 94, gap 14,258 | age 6,712, res 6,782, hits 0, size 94, gap 5,890 |
| D | 11.32% | 4% | 1% | age 7,790, res 8,228, hits 0, size 701, gap 4,763 | age 8,666, res 15,829, hits 7, size 980, gap 977 |
| E | 29.78% | 59% | 22% | age 12,910, res 13,018, hits 0, size 197, gap 9,703 | age 6,824, res 7,576, hits 2, size 297, gap 126 |
| F | 12.27% | 62% | 13% | age 14,300, res 15,434, hits 0, size 598, gap 6,306 | age 2,866, res 3,265, hits 0, size 864, gap 1,242 |
| G | 51.25% | 52% | 26% | age 60,319, res 60,353, hits 0, size 43, gap 59,308 | age 21,657, res 22,028, hits 0, size 102, gap 18,752 |
| H | 49.74% | 87% | 15% | age 15,308, res 15,346, hits 0, size 44, gap 14,976 | age 9,306, res 11,793, hits 1, size 72, gap 3,246 |
| I | 22.45% | 90% | 7% | age 2,170, res 2,198, hits 0, size 102, gap 1,694 | age 692, res 786, hits 0, size 240, gap 274 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 30,261, res 30,283, hits 1, size 147, gap 22; it was requested again 11,316 requests later. Also in the sample, never requested again: age 10,080, res 10,098, hits 1, size 183, gap 18.
* evicted: age 18,082, res 18,082, hits 0, size 138, gap 18,082; it was requested again 19,296 requests later. Also in the sample, never requested again: age 17,271, res 17,271, hits 0, size 138, gap 17,271.
* evicted: age 15,012, res 15,012, hits 0, size 122, gap 15,012; it was requested again 1,398,821 requests later. Also in the sample, never requested again: age 16,688, res 16,712, hits 1, size 128, gap 24.
* evicted: age 45,121, res 45,122, hits 1, size 89, gap 1; it was requested again 334,921 requests later. Also in the sample, never requested again: age 5,993, res 5,993, hits 0, size 166, gap 5,993.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
