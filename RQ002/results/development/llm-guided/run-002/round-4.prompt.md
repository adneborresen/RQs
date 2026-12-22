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
| 32 | 39.66 | 70.41 | 87.11 | 2.34 | 17.96 | 31.79 | 15.69 | 50.95 | 53.49 | 27.24 | `age * (size + 100) / if(hits, hits + 2, if(age < 1300, 1.5, 0.4))` |
| 26 | 39.68 | 70.39 | 87.09 | 2.34 | 17.60 | 31.88 | 15.76 | 51.04 | 53.31 | 27.72 | `age * (size + 100) * (0.05 + 1 / (hits + max(0.2, min(1, 1000 / age))))` |
| 24 | 39.73 | 70.41 | 87.09 | 2.33 | 19.31 | 31.57 | 15.84 | 51.16 | 52.78 | 27.08 | `age * (size + 300) * (0.05 + 1 / (hits + 0.3))` |
| 25 | 39.74 | 70.38 | 87.06 | 2.34 | 17.81 | 32.05 | 15.90 | 51.11 | 53.30 | 27.75 | `age * (size + 300) * (0.05 + 1 / (hits + if(age < 1300, 1, 0.25)))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 | 39.74 | 70.44 | 87.13 | 2.34 | 18.85 | 31.52 | 15.76 | 51.24 | 53.27 | 27.14 | `age * (size + 100) * (0.08 + 1 / (hits + 0.3))` |
| 23 | 39.77 | 70.42 | 87.12 | 2.33 | 19.49 | 31.67 | 15.88 | 51.04 | 53.10 | 26.92 | `age * (size + 300) / if(hits, hits + 2, 0.5)` |
| 27 | 39.78 | 70.40 | 87.14 | 2.34 | 18.93 | 31.87 | 16.05 | 51.22 | 52.61 | 27.44 | `age * (size + 300) * (0.15 + 1 / (hits + 0.25))` |
| 31 | 39.81 | 70.38 | 87.15 | 2.34 | 19.21 | 31.72 | 16.02 | 51.61 | 52.59 | 27.26 | `age * (size + 300) * (0.05 + 1 / (hits * min(1, 3 * (gap + 1000) / age) + 0.3))` |
| 13 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `age * (size + 300) / (hits + 1)` |
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.13 | 31.21 | 15.48 | 50.96 | 54.47 | 26.54 | `size * age / (hits + 0.2)` |
| 29 | 39.87 | 70.41 | 87.09 | 2.33 | 19.50 | 31.49 | 15.75 | 51.21 | 53.99 | 27.02 | `age * (size + 150) / (size + 20000) * (0.05 + 1 / (hits + 0.3))` |
| 17 | 39.88 | 70.43 | 86.99 | 2.33 | 20.68 | 31.49 | 15.75 | 50.84 | 53.71 | 26.73 | `age * (size + 300) / (hits + 0.2)` |
| 19 | 39.94 | 70.37 | 86.96 | 2.35 | 19.81 | 31.87 | 16.05 | 51.59 | 53.26 | 27.18 | `age * (size + 300) / (hits * min(1, 8 * gap / age) + 0.3)` |
| 21 | 39.99 | 70.42 | 86.96 | 2.33 | 21.14 | 30.97 | 15.72 | 50.94 | 54.81 | 26.67 | `age * age * (size + 300) / (res * (hits + 0.3))` |
| 9 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 18 | 40.05 | 70.38 | 87.10 | 2.33 | 20.74 | 31.97 | 15.96 | 51.31 | 53.61 | 27.03 | `age * (size + 1000) / (hits + 0.4)` |
| 30 | 40.07 | 70.37 | 87.14 | 2.34 | 19.44 | 32.19 | 16.16 | 51.32 | 53.58 | 28.07 | `age * age / (age + 1500) * (size + 300) * (0.05 + 1 / (hits + 0.3))` |
| 20 | 40.07 | 70.36 | 87.36 | 2.36 | 18.38 | 32.64 | 16.29 | 52.06 | 53.25 | 27.90 | `age * (size + 300) / (hits * gap / (age + gap) + 0.2)` |
| 12 | 40.26 | 70.51 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.31 | 27.26 | `size * (age + gap) / (hits + 1)` |
| 16 | 40.41 | 70.62 | 87.28 | 2.36 | 21.41 | 31.32 | 15.71 | 51.93 | 56.22 | 26.84 | `(age + 3000) * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.64 | 2.35 | 19.84 | 33.10 | 16.14 | 52.31 | 55.12 | 27.99 | `size * age * res / ((hits + 1) * (hits + 1))` |
| 22 | 40.59 | 70.40 | 87.02 | 2.33 | 22.70 | 32.09 | 16.05 | 51.38 | 56.42 | 26.95 | `age * age * (size + 300) / ((hits + 0.3) * (hits + 0.3))` |
| 10 | 40.63 | 70.48 | 87.01 | 2.33 | 23.11 | 31.60 | 15.37 | 50.99 | 58.28 | 26.50 | `age * (size + 40) / ((hits + 1) * (hits + 1))` |
| 11 | 41.20 | 70.51 | 87.96 | 2.37 | 18.80 | 34.33 | 17.04 | 52.93 | 56.53 | 30.33 | `size * res / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.11 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.00 | 89.52 | 2.86 | 24.59 | 37.69 | 20.86 | 53.95 | 58.63 | 40.47 | `size` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.72 | 38.86 | 21.74 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.62 | 88.47 | 2.49 | 27.30 | 39.21 | 22.73 | 56.61 | 63.03 | 35.37 | `0` |
| 3 | 45.36 | 73.44 | 87.62 | 2.34 | 39.81 | 34.71 | 17.07 | 51.22 | 74.29 | 27.71 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.45 | 38.12 | 43.11 | 24.74 | 54.98 | 68.30 | 40.67 | `gap` |
| 7 | 48.71 | 75.64 | 89.39 | 2.40 | 42.27 | 39.24 | 22.58 | 54.67 | 76.70 | 35.53 | `0 - res` |
| 6 | 53.99 | 75.79 | 90.25 | 3.36 | 42.64 | 47.72 | 39.16 | 61.63 | 73.70 | 51.68 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 300) * (0.05 + 1 / (hits + if(age < 1300, 1, 0.25)))` | mean 39.60; better on D, A | mean 39.74 | A -0.03, B -0.03, C +0.01, D -1.50, E +0.48, F +0.05, G -0.05, H +0.52, I +0.67 |
| 26 | `age * (size + 100) * (0.05 + 1 / (hits + max(0.2, min(1, 1000 / age))))` | mean 39.60; better on D, F, E, I | mean 39.68 | A -0.02, B -0.00, C +0.01, D -1.72, E +0.31, F -0.08, G -0.12, H +0.52, I +0.63 |
| 27 | `age * (size + 300) * (0.15 + 1 / (hits + 0.25))` | mean 39.72; better on H, D | mean 39.78 | A -0.00, B +0.05, C +0.01, D -0.39, E +0.30, F +0.20, G +0.06, H -0.18, I +0.36 |
| 28 | `age * (size + 100) * (0.08 + 1 / (hits + 0.3))` | mean 39.70; better on E, F, I, D | mean 39.74 | A +0.04, B +0.04, C +0.01, D -0.47, E -0.05, F -0.08, G +0.08, H +0.49, I +0.06 |
| 29 | `age * (size + 150) / (size + 20000) * (0.05 + 1 / (hits + 0.3))` | mean 39.72; better on H, F, E | mean 39.87 | A +0.01, B -0.00, C +0.00, D +0.19, E -0.08, F -0.09, G +0.04, H +1.21, I -0.07 |
| 30 | `age * age / (age + 1500) * (size + 300) * (0.05 + 1 / (hits + 0.3))` | mean 39.65; better on D, H | mean 40.07 | A -0.03, B +0.05, C +0.01, D +0.12, E +0.62, F +0.31, G +0.15, H +0.80, I +0.99 |
| 31 | `age * (size + 300) * (0.05 + 1 / (hits * min(1, 3 * (gap + 1000) / age) + 0.3))` | mean 39.75; better on D, H, B | mean 39.81 | A -0.03, B +0.06, C +0.01, D -0.10, E +0.15, F +0.18, G +0.45, H -0.20, I +0.17 |
| 32 | `age * (size + 100) / if(hits, hits + 2, if(age < 1300, 1.5, 0.4))` | mean 39.60; better on D, E, F | mean 39.66 | A -0.01, B -0.01, C +0.01, D -1.53, E +0.13, F -0.20, G -0.10, H +0.38, I +0.32 |

## Where rule 32 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.31% | 0% | 0% | age 59,254, res 59,254, hits 0, size 50, gap 51,013 | age 47,962, res 48,150, hits 1, size 50, gap 318 |
| B | 86.68% | 36% | 25% | age 11,545, res 11,545, hits 0, size 139, gap 10,796 | age 6,788, res 6,906, hits 0, size 160, gap 2,500 |
| C | 2.31% | 10% | 9% | age 12,295, res 12,295, hits 0, size 94, gap 11,365 | age 5,836, res 5,887, hits 0, size 94, gap 3,805 |
| D | 11.33% | 4% | 1% | age 4,728, res 4,781, hits 0, size 683, gap 3,324 | age 9,963, res 16,537, hits 6, size 870, gap 996 |
| E | 29.69% | 58% | 22% | age 8,487, res 8,494, hits 0, size 184, gap 6,300 | age 12,190, res 13,622, hits 2, size 286, gap 48 |
| F | 12.42% | 63% | 13% | age 12,448, res 13,105, hits 0, size 590, gap 3,772 | age 3,338, res 4,022, hits 1, size 848, gap 815 |
| G | 50.65% | 52% | 27% | age 49,223, res 49,223, hits 0, size 43, gap 47,981 | age 23,307, res 23,980, hits 0, size 119, gap 11,976 |
| H | 49.11% | 87% | 17% | age 8,446, res 8,476, hits 0, size 44, gap 8,244 | age 9,426, res 21,488, hits 3, size 119, gap 1,770 |
| I | 22.69% | 90% | 8% | age 1,792, res 1,808, hits 0, size 102, gap 1,525 | age 725, res 812, hits 0, size 242, gap 296 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 5,549, res 5,549, hits 0, size 136, gap 5,549; it was requested again 245,085 requests later. Also in the sample, never requested again: age 873, res 873, hits 0, size 157, gap 873.
* evicted: age 20,928, res 20,928, hits 0, size 157, gap 20,928; it was requested again 129,415 requests later. Also in the sample, never requested again: age 5,898, res 5,898, hits 0, size 162, gap 5,898.
* evicted: age 12,954, res 12,954, hits 0, size 162, gap 12,954; it was requested again 493,980 requests later. Also in the sample, never requested again: age 25,775, res 25,832, hits 1, size 169, gap 57.
* evicted: age 7,495, res 7,495, hits 0, size 145, gap 7,495; it was requested again 311,623 requests later. Also in the sample, never requested again: age 1,818, res 1,818, hits 0, size 167, gap 1,818.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
