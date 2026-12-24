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
| 24 | 39.85 | 70.42 | 87.37 | 2.35 | 18.37 | 31.73 | 15.57 | 51.74 | 54.05 | 27.01 | `age * (size + 100) / (hits + 1)` |
| 10 | 39.98 | 70.48 | 87.40 | 2.36 | 18.39 | 31.65 | 15.63 | 51.97 | 54.99 | 26.97 | `age * size / (hits + 1)` |
| 23 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.04 | 15.65 | 51.82 | 55.30 | 27.29 | `size * (age + gap) / (hits + 1)` |
| 19 | 40.65 | 70.62 | 87.63 | 2.36 | 18.82 | 32.46 | 16.98 | 52.55 | 56.56 | 27.86 | `age * size * size / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 40.77 | 70.65 | 87.20 | 2.34 | 23.73 | 31.34 | 15.62 | 51.50 | 57.80 | 26.74 | `(age + 30 * size) / (hits + 1)` |
| 17 | 41.15 | 70.47 | 87.90 | 2.38 | 18.22 | 34.59 | 17.39 | 53.45 | 55.90 | 30.08 | `size * age * age / (gap * (hits + 1))` |
| 12 | 41.39 | 71.13 | 88.22 | 2.36 | 25.72 | 33.27 | 16.94 | 49.97 | 57.10 | 27.77 | `size / (hits + 1)` |
| 22 | 41.76 | 70.36 | 87.40 | 2.34 | 26.65 | 32.44 | 16.16 | 52.56 | 60.88 | 27.02 | `age * min(size, 500) / (hits + 1)` |
| 9 | 42.54 | 70.51 | 87.35 | 2.33 | 28.82 | 33.61 | 16.79 | 53.49 | 62.43 | 27.53 | `age / (hits + 1)` |
| 15 | 42.69 | 70.51 | 87.46 | 2.33 | 29.04 | 33.86 | 16.87 | 53.60 | 62.76 | 27.75 | `max(age, gap) / (hits + 1)` |
| 20 | 42.76 | 70.53 | 89.17 | 2.36 | 27.24 | 37.88 | 17.46 | 52.45 | 55.81 | 31.92 | `age * gap * size / (hits + 1)` |
| 16 | 43.09 | 70.64 | 88.39 | 2.90 | 18.07 | 36.46 | 20.72 | 53.97 | 57.32 | 39.36 | `res + 30 * size` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.87 | `age` |
| 13 | 43.67 | 70.47 | 87.89 | 2.34 | 28.77 | 34.45 | 17.29 | 54.40 | 70.18 | 27.30 | `age - 1000 * hits` |
| 18 | 43.90 | 70.95 | 89.33 | 2.38 | 28.95 | 39.21 | 18.96 | 52.10 | 58.12 | 35.11 | `min(age, gap) * size / (hits + 1)` |
| 11 | 43.95 | 73.17 | 87.41 | 2.35 | 32.32 | 34.74 | 18.70 | 51.58 | 65.64 | 29.68 | `if(hits, age / gap, 1e9 + age)` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.70 | 20.88 | 53.89 | 58.70 | 40.48 | `size` |
| 14 | 44.53 | 73.27 | 88.51 | 2.37 | 30.30 | 37.03 | 20.22 | 51.23 | 65.57 | 32.30 | `if(hits, 0, age + size)` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.69 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.34 | 39.18 | 22.75 | 56.61 | 63.05 | 35.37 | `0` |
| 3 | 45.40 | 73.41 | 87.61 | 2.34 | 40.49 | 34.72 | 17.03 | 51.25 | 74.07 | 27.73 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.46 | 38.16 | 43.11 | 24.77 | 54.96 | 68.33 | 40.65 | `gap` |
| 7 | 48.76 | 75.70 | 89.39 | 2.39 | 42.30 | 39.31 | 22.53 | 54.70 | 76.78 | 35.70 | `0 - res` |
| 6 | 54.01 | 75.77 | 90.24 | 3.35 | 42.85 | 47.78 | 38.89 | 61.51 | 73.70 | 52.02 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `size * age * age / (gap * (hits + 1))` | mean 39.50; better on B, E, I, H | mean 41.15 | A -0.01, B +0.50, C +0.03, D -0.16, E +2.93, F +1.76, G +1.47, H +0.91, I +3.12 |
| 18 | `min(age, gap) * size / (hits + 1)` | mean 40.00; better on E, I, F | mean 43.90 | A +0.47, B +1.93, C +0.02, D +10.57, E +7.56, F +3.33, G +0.13, H +3.13, I +8.14 |
| 19 | `age * size * size / (hits + 1)` | mean 40.30; better on D, F | mean 40.65 | A +0.14, B +0.23, C +0.01, D +0.44, E +0.80, F +1.35, G +0.58, H +1.57, I +0.89 |
| 20 | `age * gap * size / (hits + 1)` | mean 40.50; better on E, I, B | mean 42.76 | A +0.05, B +1.77, C +0.00, D +8.85, E +6.23, F +1.82, G +0.47, H +0.82, I +4.95 |
| 21 | `(age + 30 * size) / (hits + 1)` | mean 41.50; better on D, A, G | mean 40.77 | A +0.15, B -0.14, C +0.01, D -5.08, E -2.27, F -1.17, G -1.99, H -4.63, I -0.78 |
| 22 | `age * min(size, 500) / (hits + 1)` | mean 40.00; better on A, D, H | mean 41.76 | A -0.12, B +0.00, C -0.01, D +8.26, E +0.79, F +0.53, G +0.59, H +5.89, I +0.06 |
| 23 | `size * (age + gap) / (hits + 1)` | mean 40.50; better on G, H, I | mean 40.26 | A -0.61, B -0.77, C -0.00, D -5.78, E -1.23, F -1.30, G +1.85, H -1.81, I -0.48 |
| 24 | `age * (size + 100) / (hits + 1)` | mean 40.50; better on C, I, B | mean 39.85 | A -0.07, B -0.04, C -0.00, D -0.01, E +0.08, F -0.07, G -0.23, H -0.94, I +0.04 |

## Where rule 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 119,545, res 119,545, hits 0, size 50, gap 87,137 | age 50,941, res 51,282, hits 1, size 50, gap 2,064 |
| B | 86.93% | 36% | 25% | age 15,358, res 15,359, hits 0, size 139, gap 14,424 | age 6,531, res 6,598, hits 0, size 160, gap 4,884 |
| C | 2.32% | 10% | 9% | age 15,305, res 15,305, hits 0, size 94, gap 14,153 | age 6,369, res 6,432, hits 0, size 94, gap 5,721 |
| D | 11.32% | 4% | 1% | age 8,080, res 8,338, hits 0, size 700, gap 4,909 | age 9,187, res 15,165, hits 7, size 966, gap 983 |
| E | 29.79% | 59% | 22% | age 12,901, res 13,113, hits 0, size 186, gap 9,903 | age 7,092, res 7,726, hits 2, size 295, gap 117 |
| F | 12.27% | 62% | 13% | age 14,080, res 15,126, hits 0, size 589, gap 5,734 | age 2,958, res 3,426, hits 0, size 862, gap 1,178 |
| G | 51.28% | 52% | 26% | age 59,632, res 59,655, hits 0, size 43, gap 58,174 | age 22,082, res 22,541, hits 0, size 103, gap 18,616 |
| H | 49.72% | 87% | 15% | age 15,166, res 15,194, hits 0, size 44, gap 14,878 | age 9,138, res 11,550, hits 1, size 72, gap 3,256 |
| I | 22.41% | 90% | 7% | age 2,147, res 2,201, hits 0, size 102, gap 1,702 | age 698, res 778, hits 0, size 241, gap 268 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 17,273, res 17,273, hits 0, size 146, gap 17,273; it was requested again 258,676 requests later. Also in the sample, never requested again: age 7,044, res 7,044, hits 0, size 181, gap 7,044.
* evicted: age 11,325, res 11,325, hits 0, size 161, gap 11,325; it was requested again 348,379 requests later. Also in the sample, never requested again: age 981, res 981, hits 0, size 163, gap 981.
* evicted: age 17,608, res 17,608, hits 0, size 159, gap 17,608; it was requested again 374,015 requests later. Also in the sample, never requested again: age 8,401, res 8,405, hits 1, size 160, gap 4.
* evicted: age 10,452, res 10,452, hits 0, size 154, gap 10,452; it was requested again 114,851 requests later. Also in the sample, never requested again: age 233, res 233, hits 0, size 161, gap 233.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
