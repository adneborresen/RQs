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
| 27 | 39.83 | 70.50 | 87.10 | 2.34 | 19.53 | 31.31 | 15.57 | 51.11 | 54.40 | 26.65 | `age * size * (1 + 2 * (hits < 1)) / (1 + hits)` |
| 22 | 39.87 | 70.49 | 87.16 | 2.35 | 19.10 | 31.42 | 15.56 | 51.40 | 54.59 | 26.72 | `age * size * (hits < 1) + age * size / (1 + hits)` |
| 32 | 39.92 | 70.48 | 87.27 | 2.35 | 18.71 | 31.48 | 15.67 | 51.69 | 54.66 | 26.98 | `age * size * (hits < 1) + age * size / (1 + hits + gap / (1 + age))` |
| 28 | 39.95 | 70.47 | 87.25 | 2.35 | 19.10 | 31.31 | 15.76 | 51.82 | 54.54 | 26.99 | `if(hits, age - gap, age) * size / (1 + hits)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 39.99 | 70.48 | 87.39 | 2.35 | 18.39 | 31.68 | 15.62 | 51.98 | 55.02 | 26.98 | `age * size / (1 + hits)` |
| 29 | 40.13 | 70.47 | 87.62 | 2.35 | 18.58 | 32.29 | 15.71 | 52.00 | 54.80 | 27.37 | `age * size / (1 + hits) * (1 + (gap > 1000))` |
| 31 | 40.21 | 70.50 | 87.52 | 2.36 | 18.93 | 31.95 | 15.71 | 52.15 | 55.45 | 27.35 | `max(age, gap) * size / (1 + hits)` |
| 25 | 40.26 | 70.51 | 87.45 | 2.35 | 19.94 | 32.03 | 15.66 | 51.82 | 55.29 | 27.28 | `(age + gap) * size / (1 + hits)` |
| 30 | 40.41 | 70.49 | 87.55 | 2.37 | 18.39 | 32.83 | 16.07 | 52.44 | 55.10 | 28.49 | `age * size / (1 + hits) + hits * gap` |
| 23 | 40.65 | 70.62 | 87.63 | 2.36 | 18.77 | 32.47 | 16.99 | 52.59 | 56.58 | 27.87 | `age * size * size / (1 + hits)` |
| 26 | 40.76 | 70.51 | 87.02 | 2.33 | 23.60 | 31.56 | 15.31 | 51.01 | 59.13 | 26.40 | `age * size * (hits < 1) + age * size / (1 + hits * hits)` |
| 19 | 40.79 | 70.50 | 87.17 | 2.33 | 23.30 | 31.59 | 15.23 | 51.47 | 59.02 | 26.47 | `age * size / (1 + hits * hits)` |
| 20 | 40.92 | 70.46 | 87.77 | 2.39 | 17.68 | 33.60 | 17.36 | 53.07 | 55.47 | 30.47 | `if(hits, age - gap, age) * size` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.55 | 34.08 | 17.38 | 53.22 | 56.29 | 31.03 | `age * size` |
| 21 | 41.32 | 70.50 | 88.15 | 2.41 | 16.61 | 34.50 | 17.65 | 53.51 | 56.70 | 31.83 | `max(age, gap) * size` |
| 24 | 41.50 | 70.49 | 88.21 | 2.42 | 16.58 | 34.90 | 18.00 | 53.74 | 56.60 | 32.54 | `age * size * (1 + (age > gap))` |
| 17 | 41.72 | 70.63 | 88.10 | 2.53 | 16.99 | 34.55 | 18.42 | 53.94 | 57.52 | 32.84 | `age * size * size` |
| 14 | 42.01 | 70.37 | 87.94 | 2.39 | 21.49 | 34.55 | 18.07 | 53.60 | 58.66 | 31.03 | `age * min(size, 1000)` |
| 15 | 42.36 | 72.06 | 87.77 | 2.33 | 26.80 | 34.18 | 17.69 | 50.49 | 61.51 | 28.40 | `age * size * (hits < 1) + age` |
| 10 | 42.53 | 70.51 | 87.35 | 2.33 | 28.78 | 33.62 | 16.77 | 53.48 | 62.43 | 27.48 | `age / (1 + hits)` |
| 12 | 43.08 | 70.50 | 87.69 | 2.35 | 28.68 | 35.79 | 18.31 | 54.48 | 59.95 | 29.95 | `age * (1 + (hits < 1))` |
| 11 | 43.28 | 70.46 | 87.74 | 2.35 | 28.88 | 36.12 | 18.75 | 54.77 | 59.99 | 30.47 | `if(hits, age - gap, age)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.89 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.62 | 37.68 | 20.88 | 53.88 | 58.64 | 40.48 | `size` |
| 13 | 44.52 | 70.53 | 88.15 | 2.44 | 30.27 | 37.89 | 20.89 | 55.96 | 60.89 | 33.68 | `res - hits * gap` |
| 1 | 44.82 | 70.63 | 88.41 | 2.49 | 28.76 | 38.87 | 21.74 | 56.63 | 60.88 | 35.00 | `res` |
| 8 | 45.20 | 71.61 | 88.47 | 2.49 | 27.28 | 39.23 | 22.72 | 56.61 | 63.03 | 35.35 | `0` |
| 3 | 45.36 | 73.43 | 87.61 | 2.34 | 39.97 | 34.64 | 17.05 | 51.24 | 74.26 | 27.72 | `0 - hits` |
| 5 | 48.28 | 72.39 | 89.48 | 2.45 | 38.27 | 43.15 | 24.78 | 54.98 | 68.32 | 40.67 | `gap` |
| 7 | 48.75 | 75.67 | 89.39 | 2.41 | 42.47 | 39.34 | 22.77 | 54.54 | 76.82 | 35.32 | `0 - res` |
| 16 | 50.37 | 75.76 | 88.16 | 2.35 | 69.36 | 38.24 | 18.21 | 55.16 | 77.75 | 28.35 | `max(age, gap) - hits * size` |
| 6 | 54.03 | 75.79 | 90.24 | 3.36 | 43.02 | 47.73 | 39.16 | 61.43 | 73.76 | 51.82 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `(age + gap) * size / (1 + hits)` | mean 39.80; better on I, E, G | mean 40.26 | A +0.04, B +0.06, C -0.00, D +1.55, E +0.36, F +0.03, G -0.16, H +0.27, I +0.30 |
| 26 | `age * size * (hits < 1) + age * size / (1 + hits * hits)` | mean 39.90; better on I, B, F | mean 40.76 | A +0.02, B -0.14, C -0.02, D +4.50, E +0.14, F -0.25, G -0.39, H +4.54, I -0.32 |
| 27 | `age * size * (1 + 2 * (hits < 1)) / (1 + hits)` | mean 39.90; better on I, E | mean 39.83 | A +0.00, B -0.06, C -0.01, D +0.43, E -0.11, F +0.01, G -0.29, H -0.19, I -0.07 |
| 28 | `if(hits, age - gap, age) * size / (1 + hits)` | mean 40.00; better on E, G, H | mean 39.95 | A -0.01, B -0.14, C -0.00, D +0.70, E -0.37, F +0.13, G -0.16, H -0.48, I +0.00 |
| 29 | `age * size / (1 + hits) * (1 + (gap > 1000))` | mean 40.00; better on B, H, G | mean 40.13 | A -0.01, B +0.23, C -0.00, D +0.19, E +0.61, F +0.09, G +0.02, H -0.23, I +0.39 |
| 30 | `age * size / (1 + hits) + hits * gap` | mean 40.10; better on I, E, C | mean 40.41 | A +0.01, B +0.16, C +0.02, D +0.00, E +1.15, F +0.44, G +0.45, H +0.08, I +1.51 |
| 31 | `max(age, gap) * size / (1 + hits)` | mean 39.90; better on B, E, F | mean 40.21 | A +0.02, B +0.13, C +0.00, D +0.54, E +0.27, F +0.09, G +0.17, H +0.42, I +0.37 |
| 32 | `age * size * (hits < 1) + age * size / (1 + hits + gap / (1 + age))` | mean 39.80; better on D, H, B | mean 39.92 | A -0.01, B +0.10, C +0.00, D -0.39, E +0.07, F +0.11, G +0.29, H +0.07, I +0.26 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 76,481, res 76,481, hits 0, size 50, gap 61,439 | age 59,207, res 59,746, hits 1, size 50, gap 567 |
| B | 86.70% | 36% | 24% | age 12,124, res 12,124, hits 0, size 139, gap 11,330 | age 6,230, res 6,301, hits 0, size 159, gap 2,902 |
| C | 2.31% | 10% | 9% | age 12,872, res 12,872, hits 0, size 94, gap 11,961 | age 5,730, res 5,772, hits 0, size 94, gap 3,965 |
| D | 11.54% | 6% | 1% | age 3,270, res 3,314, hits 0, size 684, gap 2,104 | age 9,000, res 16,166, hits 7, size 869, gap 990 |
| E | 29.36% | 58% | 20% | age 10,415, res 10,524, hits 0, size 184, gap 7,402 | age 13,161, res 14,652, hits 2, size 273, gap 42 |
| F | 12.16% | 62% | 9% | age 14,882, res 15,940, hits 0, size 573, gap 4,999 | age 3,878, res 4,714, hits 1, size 807, gap 965 |
| G | 50.87% | 52% | 23% | age 62,986, res 62,988, hits 0, size 43, gap 61,504 | age 22,662, res 23,190, hits 0, size 61, gap 14,046 |
| H | 50.46% | 88% | 16% | age 14,758, res 14,774, hits 0, size 44, gap 14,467 | age 12,150, res 17,682, hits 2, size 89, gap 3,004 |
| I | 22.06% | 90% | 7% | age 1,818, res 1,831, hits 0, size 102, gap 1,400 | age 1,015, res 1,226, hits 1, size 206, gap 169 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,839, res 8,839, hits 0, size 170, gap 8,839; it was requested again 11,077 requests later. Also in the sample, never requested again: age 7,300, res 7,300, hits 0, size 183, gap 7,300.
* evicted: age 14,314, res 14,314, hits 0, size 173, gap 14,314; it was requested again 339,114 requests later. Also in the sample, never requested again: age 12,870, res 12,871, hits 1, size 181, gap 1.
* evicted: age 16,635, res 16,635, hits 0, size 85, gap 16,635; it was requested again 170,654 requests later. Also in the sample, never requested again: age 6,654, res 6,654, hits 0, size 150, gap 6,654.
* evicted: age 8,296, res 8,296, hits 0, size 135, gap 8,296; it was requested again 375,591 requests later. Also in the sample, never requested again: age 311, res 311, hits 0, size 148, gap 311.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
