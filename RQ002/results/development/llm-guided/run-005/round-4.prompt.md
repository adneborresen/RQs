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
| 27 | 39.61 | 70.38 | 87.13 | 2.33 | 18.53 | 31.41 | 15.85 | 51.03 | 52.57 | 27.23 | `age / (age + 100000) * (size + 500) * (1 / (hits + 0.3) + age / res)` |
| 18 | 39.71 | 70.42 | 87.34 | 2.35 | 18.01 | 31.37 | 15.74 | 51.68 | 53.40 | 27.11 | `age * (size + 100) * (1 / (hits + 0.3) + age / res)` |
| 22 | 39.73 | 70.38 | 87.18 | 2.33 | 19.35 | 31.43 | 15.89 | 51.33 | 52.59 | 27.06 | `age * (size + 500) * (1 / (hits + 0.3) + age / res / 4)` |
| 25 | 39.75 | 70.37 | 87.33 | 2.34 | 18.51 | 31.80 | 15.97 | 51.65 | 52.54 | 27.29 | `age * (size + 500) * (1 / (hits + 0.3) + age / res)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 39.82 | 70.37 | 87.31 | 2.35 | 18.51 | 31.67 | 15.92 | 51.77 | 52.98 | 27.51 | `age * (size + 300) / (min(hits, 5) * (1 - age / res) + 0.3)` |
| 17 | 39.84 | 70.42 | 87.14 | 2.34 | 18.85 | 31.97 | 16.12 | 51.22 | 52.78 | 27.70 | `age * (size + 200) / (min(hits, 4) + 0.3)` |
| 31 | 39.84 | 70.36 | 87.48 | 2.35 | 17.96 | 32.21 | 16.08 | 51.93 | 52.70 | 27.54 | `age * (size + 500) * (1 / (hits + 0.3) + age / res * 3)` |
| 21 | 39.85 | 70.41 | 86.94 | 2.35 | 19.57 | 31.48 | 15.80 | 51.53 | 53.64 | 26.97 | `age * (size + 100) / (hits * min(1, gap * 16 / age) + 0.3)` |
| 30 | 39.87 | 70.37 | 87.31 | 2.35 | 18.36 | 32.12 | 16.05 | 51.92 | 52.83 | 27.49 | `age * (size + 300) * (1 / (hits * min(1, gap * 16 / age) + 0.3) + age / res)` |
| 26 | 39.89 | 70.37 | 87.36 | 2.35 | 18.26 | 32.32 | 16.27 | 51.74 | 52.45 | 27.91 | `age * (size + 500) * (1 / (min(hits, 4) + 0.3) + age / res)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.37 | 31.67 | 15.53 | 51.81 | 54.51 | 26.99 | `age * (size + 40) / (hits + 1)` |
| 13 | 39.92 | 70.40 | 87.04 | 2.33 | 20.46 | 31.68 | 15.82 | 51.09 | 53.57 | 26.84 | `age * (size + 500) / (hits + 0.3)` |
| 32 | 39.92 | 70.38 | 86.97 | 2.34 | 20.14 | 30.98 | 15.57 | 51.00 | 54.97 | 26.92 | `age / (age + 30000) * (size + 500) / (hits * (1 - age / res) + 0.3)` |
| 28 | 39.92 | 70.35 | 87.25 | 2.34 | 19.68 | 31.33 | 15.73 | 51.67 | 54.00 | 26.96 | `age * (size + 500) / (hits * (1 - age / res) + 0.3)` |
| 24 | 39.97 | 70.55 | 87.13 | 2.33 | 20.83 | 31.91 | 15.42 | 50.16 | 54.76 | 26.63 | `age / (age + 30000) * (size + 100) / (hits + 0.3)` |
| 23 | 40.01 | 70.54 | 87.01 | 2.33 | 21.20 | 31.24 | 15.72 | 51.09 | 54.36 | 26.62 | `(size + 200) * if(hits, age / hits, age * 3 + 5000)` |
| 14 | 40.04 | 70.47 | 87.35 | 2.35 | 19.49 | 31.71 | 15.51 | 51.68 | 54.71 | 27.06 | `(age + res / (hits + 1)) * (size + 40) / (hits + 1)` |
| 15 | 40.16 | 70.48 | 87.42 | 2.35 | 19.90 | 32.01 | 15.61 | 51.66 | 54.81 | 27.25 | `(age + gap) * (size + 40) / (hits + 1)` |
| 20 | 40.20 | 70.41 | 87.05 | 2.33 | 20.65 | 31.40 | 15.60 | 51.17 | 56.53 | 26.65 | `age * (size + 100) / (size + 8000) / (hits + 0.3)` |
| 19 | 40.23 | 70.60 | 86.95 | 2.33 | 22.49 | 31.04 | 15.53 | 50.91 | 55.60 | 26.61 | `(age + 3000) * (size + 100) / (hits + 0.3)` |
| 16 | 40.29 | 70.35 | 87.35 | 2.34 | 20.15 | 32.20 | 15.91 | 51.90 | 55.30 | 27.12 | `age * age / (hits + 1) * (size + 40) / (hits + 1)` |
| 12 | 40.88 | 70.51 | 87.00 | 2.33 | 24.31 | 31.61 | 15.42 | 50.84 | 59.45 | 26.48 | `age * (size + 40) / (hits * hits + 0.3)` |
| 9 | 40.90 | 70.44 | 87.93 | 2.39 | 16.45 | 34.12 | 17.19 | 52.98 | 55.72 | 30.89 | `age * (size + 40)` |
| 11 | 41.01 | 70.48 | 87.94 | 2.36 | 18.63 | 34.31 | 16.70 | 52.64 | 55.96 | 30.10 | `res * (size + 40) / (hits + 1)` |
| 2 | 43.62 | 70.49 | 87.91 | 2.35 | 29.96 | 36.59 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.85 | 24.58 | 37.70 | 20.86 | 53.90 | 58.68 | 40.49 | `size` |
| 1 | 44.82 | 70.64 | 88.41 | 2.49 | 28.71 | 38.86 | 21.75 | 56.63 | 60.88 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.46 | 2.49 | 27.36 | 39.19 | 22.74 | 56.62 | 63.05 | 35.38 | `0` |
| 3 | 45.36 | 73.44 | 87.61 | 2.34 | 39.75 | 34.72 | 17.06 | 51.24 | 74.34 | 27.72 | `0 - hits` |
| 5 | 48.27 | 72.37 | 89.48 | 2.46 | 38.31 | 43.10 | 24.75 | 54.97 | 68.31 | 40.65 | `gap` |
| 7 | 48.75 | 75.66 | 89.38 | 2.39 | 42.43 | 39.26 | 22.61 | 54.62 | 76.70 | 35.66 | `0 - res` |
| 6 | 54.05 | 75.78 | 90.25 | 3.35 | 43.20 | 47.69 | 39.03 | 61.32 | 73.84 | 51.98 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 500) * (1 / (hits + 0.3) + age / res)` | mean 39.60; better on H, B, G | mean 39.75 | A -0.05, B -0.01, C -0.01, D +0.50, E +0.43, F +0.23, G -0.03, H -0.86, I +0.18 |
| 26 | `age * (size + 500) * (1 / (min(hits, 4) + 0.3) + age / res)` | mean 39.65; better on H, D | mean 39.89 | A -0.05, B +0.02, C -0.01, D +0.25, E +0.96, F +0.53, G +0.06, H -0.95, I +0.80 |
| 27 | `age / (age + 100000) * (size + 500) * (1 / (hits + 0.3) + age / res)` | mean 39.60; better on G, H, B | mean 39.61 | A -0.04, B -0.21, C -0.02, D +0.52, E +0.05, F +0.11, G -0.65, H -0.83, I +0.12 |
| 28 | `age * (size + 500) / (hits * (1 - age / res) + 0.3)` | mean 39.65; better on H, B, D | mean 39.92 | A -0.07, B -0.09, C -0.02, D +1.67, E -0.04, F -0.01, G -0.01, H +0.60, I -0.15 |
| 29 | `age * (size + 300) / (min(hits, 5) * (1 - age / res) + 0.3)` | mean 39.70; better on D, H | mean 39.82 | A -0.06, B +0.18, C +0.01, D -0.34, E -0.30, F -0.21, G +0.55, H +0.20, I -0.20 |
| 30 | `age * (size + 300) * (1 / (hits * min(1, gap * 16 / age) + 0.3) + age / res)` | mean 39.70; better on D, H, B | mean 39.87 | A -0.04, B -0.03, C -0.00, D +0.35, E +0.75, F +0.31, G +0.24, H -0.57, I +0.38 |
| 31 | `age * (size + 500) * (1 / (hits + 0.3) + age / res * 3)` | mean 39.70; better on D, H | mean 39.84 | A -0.06, B +0.14, C -0.01, D -0.05, E +0.84, F +0.34, G +0.25, H -0.70, I +0.44 |
| 32 | `age / (age + 30000) * (size + 500) / (hits * (1 - age / res) + 0.3)` | mean 39.70; better on D, H | mean 39.92 | A -0.17, B -0.15, C +0.01, D -0.69, E -0.93, F +0.14, G +0.83, H +0.21, I +0.29 |

## Where rule 27 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 63,650, res 63,650, hits 0, size 50, gap 51,895 | age 72,091, res 74,033, hits 1, size 50, gap 453 |
| B | 86.66% | 36% | 26% | age 13,748, res 13,748, hits 0, size 140, gap 12,971 | age 6,721, res 6,850, hits 0, size 161, gap 4,896 |
| C | 2.31% | 10% | 9% | age 13,966, res 13,966, hits 0, size 94, gap 13,011 | age 6,028, res 6,102, hits 0, size 94, gap 5,198 |
| D | 11.15% | 2% | 1% | age 10,438, res 10,520, hits 0, size 701, gap 6,675 | age 9,658, res 15,482, hits 5, size 983, gap 1,016 |
| E | 29.37% | 58% | 22% | age 10,372, res 10,382, hits 0, size 201, gap 8,168 | age 4,025, res 4,221, hits 0, size 340, gap 539 |
| F | 12.44% | 63% | 15% | age 11,610, res 12,045, hits 0, size 582, gap 5,295 | age 2,838, res 3,290, hits 0, size 890, gap 1,034 |
| G | 50.65% | 51% | 27% | age 46,103, res 46,103, hits 0, size 43, gap 45,238 | age 21,141, res 21,590, hits 0, size 118, gap 14,179 |
| H | 47.85% | 87% | 16% | age 8,880, res 8,912, hits 0, size 44, gap 8,660 | age 5,162, res 7,177, hits 1, size 110, gap 2,365 |
| I | 22.67% | 90% | 8% | age 1,630, res 1,642, hits 0, size 136, gap 1,320 | age 646, res 737, hits 0, size 277, gap 271 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,801, res 12,801, hits 0, size 127, gap 12,801; it was requested again 156,123 requests later. Also in the sample, never requested again: age 33,642, res 45,752, hits 1, size 131, gap 12,110.
* evicted: age 12,436, res 12,436, hits 0, size 159, gap 12,436; it was requested again 378,673 requests later. Also in the sample, never requested again: age 362,119, res 1,207,534, hits 37, size 169, gap 42,442.
* evicted: age 13,463, res 13,463, hits 0, size 96, gap 13,463; it was requested again 357,764 requests later. Also in the sample, never requested again: age 10,696, res 10,696, hits 0, size 102, gap 10,696.
* evicted: age 15,602, res 15,602, hits 0, size 173, gap 15,602; it was requested again 144,155 requests later. Also in the sample, never requested again: age 12,911, res 12,911, hits 0, size 189, gap 12,911.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
