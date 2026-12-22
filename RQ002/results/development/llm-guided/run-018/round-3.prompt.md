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
| 18 | 39.75 | 70.38 | 87.06 | 2.34 | 18.17 | 31.89 | 15.68 | 50.97 | 53.99 | 27.25 | `age * (size + 200) / (hits + 0.2 + (age < 2000))` |
| 21 | 39.76 | 70.41 | 86.98 | 2.33 | 19.67 | 30.94 | 15.66 | 51.31 | 53.75 | 26.79 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.4)` |
| 24 | 39.79 | 70.44 | 87.16 | 2.33 | 19.22 | 31.72 | 15.69 | 50.54 | 54.07 | 26.90 | `age * (size + 200) / (hits + 0.05 + (age < 2000) / 2)` |
| 17 | 39.80 | 70.41 | 87.09 | 2.33 | 19.67 | 31.49 | 15.63 | 51.20 | 53.64 | 26.78 | `age * (size + 200) / (hits + 0.4)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 39.84 | 70.39 | 87.37 | 2.34 | 18.50 | 31.81 | 15.65 | 51.69 | 53.67 | 27.10 | `age * (size + 200) / (hits + 1)` |
| 12 | 39.85 | 70.51 | 87.03 | 2.33 | 20.12 | 31.21 | 15.47 | 50.99 | 54.48 | 26.55 | `age * size / (hits + 0.2)` |
| 20 | 39.86 | 70.38 | 87.37 | 2.34 | 18.58 | 31.87 | 15.80 | 51.77 | 53.41 | 27.16 | `age * (size + 200) / (hits + 0.4) * (1 + min(age / (gap + 1000), 4))` |
| 23 | 39.87 | 70.47 | 87.02 | 2.33 | 20.15 | 31.70 | 15.51 | 50.63 | 54.25 | 26.76 | `(min(age, 15000) + age / 5) * (size + 200) / (hits + 0.4)` |
| 19 | 39.99 | 70.38 | 87.10 | 2.33 | 20.48 | 31.92 | 15.89 | 51.26 | 53.56 | 26.98 | `age * (size + 800) / (hits + 0.4)` |
| 9 | 40.00 | 70.48 | 87.40 | 2.35 | 18.37 | 31.67 | 15.63 | 51.98 | 55.05 | 27.02 | `age * size / (hits + 1)` |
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
| 17 | `age * (size + 200) / (hits + 0.4)` | mean 39.65; better on B, E, G, I | mean 39.80 | A +0.02, B -0.28, C -0.01, D +1.17, E -0.32, F -0.02, G -0.49, H -0.03, I -0.32 |
| 18 | `age * (size + 200) / (hits + 0.2 + (age < 2000))` | mean 39.50; better on G, E, B, I | mean 39.75 | A -0.02, B -0.31, C -0.00, D -0.33, E +0.09, F +0.03, G -0.72, H +0.32, I +0.14 |
| 19 | `age * (size + 800) / (hits + 0.4)` | mean 39.75; better on H, G, B | mean 39.99 | A -0.01, B -0.27, C -0.01, D +1.98, E +0.12, F +0.24, G -0.43, H -0.11, I -0.12 |
| 20 | `age * (size + 200) / (hits + 0.4) * (1 + min(age / (gap + 1000), 4))` | mean 39.70; better on E, D, G | mean 39.86 | A -0.02, B +0.01, C +0.00, D +0.08, E +0.07, F +0.14, G +0.08, H -0.26, I +0.06 |
| 21 | `age * (size + 200) / (min(hits, (res - age) / 200) + 0.4)` | mean 39.90; better on E, B, G | mean 39.76 | A +0.02, B -0.38, C -0.01, D +1.17, E -0.86, F +0.01, G -0.38, H +0.08, I -0.31 |
| 22 | `age * (size + 200) / (hits * (hits / 5 + 1) + 0.3 + (age < 2000))` | mean 39.55; better on I, F, G, E | mean 40.41 | A -0.01, B -0.34, C -0.01, D +2.95, E +0.26, F -0.08, G -0.76, H +3.36, I -0.21 |
| 23 | `(min(age, 15000) + age / 5) * (size + 200) / (hits + 0.4)` | mean 39.70; better on G, B, E | mean 39.87 | A +0.08, B -0.34, C -0.01, D +1.65, E -0.11, F -0.14, G -1.06, H +0.58, I -0.34 |
| 24 | `age * (size + 200) / (hits + 0.05 + (age < 2000) / 2)` | mean 39.60; better on D, H, G | mean 39.79 | A -0.07, B +0.14, C -0.00, D -0.90, E +0.51, F +0.22, G -0.45, H -0.41, I +0.35 |

## Where rule 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 54,252, res 54,252, hits 0, size 50, gap 48,254 | age 57,042, res 57,283, hits 1, size 50, gap 493 |
| B | 86.55% | 36% | 25% | age 11,610, res 11,610, hits 0, size 140, gap 10,924 | age 6,851, res 6,958, hits 0, size 161, gap 3,119 |
| C | 2.31% | 10% | 9% | age 12,227, res 12,227, hits 0, size 94, gap 11,292 | age 5,664, res 5,706, hits 0, size 94, gap 3,662 |
| D | 11.31% | 4% | 1% | age 4,714, res 4,950, hits 0, size 681, gap 3,180 | age 11,037, res 18,138, hits 7, size 873, gap 989 |
| E | 29.90% | 59% | 24% | age 7,548, res 7,595, hits 0, size 186, gap 5,724 | age 9,942, res 11,300, hits 2, size 303, gap 62 |
| F | 12.41% | 63% | 14% | age 9,632, res 10,014, hits 0, size 592, gap 3,899 | age 2,313, res 2,826, hits 1, size 916, gap 912 |
| G | 50.62% | 51% | 27% | age 46,687, res 46,687, hits 0, size 43, gap 45,844 | age 21,928, res 22,382, hits 0, size 119, gap 12,835 |
| H | 49.12% | 87% | 17% | age 5,104, res 5,126, hits 0, size 44, gap 4,937 | age 9,268, res 24,594, hits 5, size 173, gap 1,384 |
| I | 22.72% | 90% | 8% | age 2,052, res 2,084, hits 0, size 136, gap 1,656 | age 681, res 762, hits 0, size 277, gap 356 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 7,446, res 7,446, hits 0, size 140, gap 7,446; it was requested again 181,397 requests later. Also in the sample, never requested again: age 192, res 192, hits 0, size 161, gap 192.
* evicted: age 10,780, res 10,780, hits 0, size 115, gap 10,780; it was requested again 388,456 requests later. Also in the sample, never requested again: age 6,824, res 6,824, hits 0, size 152, gap 6,824.
* evicted: age 11,611, res 11,611, hits 0, size 157, gap 11,611; it was requested again 210,903 requests later. Also in the sample, never requested again: age 14,648, res 14,666, hits 1, size 183, gap 18.
* evicted: age 9,698, res 9,698, hits 0, size 167, gap 9,698; it was requested again 20,745 requests later. Also in the sample, never requested again: age 3,328, res 3,328, hits 0, size 178, gap 3,328.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 3 of 4; you will see the results before the next round.
