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
| 13 | 39.81 | 70.49 | 87.01 | 2.33 | 20.17 | 31.21 | 15.50 | 50.91 | 54.17 | 26.54 | `age * (size + 32) / (hits + 0.2)` |
| 16 | 39.89 | 70.37 | 87.35 | 2.33 | 18.88 | 32.06 | 15.83 | 51.69 | 53.30 | 27.20 | `age * (size + 500) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.39 | 2.35 | 18.37 | 31.66 | 15.54 | 51.83 | 54.58 | 27.01 | `age * (size + 32) / (hits + 1)` |
| 14 | 40.18 | 70.49 | 87.42 | 2.35 | 19.94 | 32.01 | 15.58 | 51.69 | 54.86 | 27.28 | `(age + gap) * (size + 32) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 40.27 | 70.45 | 87.52 | 2.36 | 17.33 | 32.72 | 16.39 | 52.22 | 54.59 | 28.84 | `age * (size + 32) / (min(hits, 3) + 1)` |
| 15 | 40.44 | 70.35 | 87.69 | 2.35 | 18.43 | 33.28 | 16.51 | 52.48 | 54.48 | 28.42 | `age * age * (size + 32) / (hits + 1)` |
| 10 | 40.92 | 70.45 | 87.94 | 2.39 | 16.50 | 34.10 | 17.19 | 53.01 | 55.82 | 30.91 | `age * (size + 32)` |
| 11 | 41.04 | 70.48 | 87.94 | 2.36 | 18.67 | 34.30 | 16.73 | 52.69 | 56.03 | 30.12 | `res * (size + 32) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.10 | 60.34 | 30.88 | `age` |
| 4 | 44.40 | 71.01 | 89.52 | 2.86 | 24.63 | 37.68 | 20.89 | 53.90 | 58.70 | 40.46 | `size` |
| 1 | 44.82 | 70.63 | 88.40 | 2.49 | 28.70 | 38.88 | 21.75 | 56.62 | 60.89 | 35.00 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.28 | 39.21 | 22.73 | 56.61 | 63.06 | 35.35 | `0` |
| 3 | 45.34 | 73.44 | 87.62 | 2.34 | 39.74 | 34.69 | 17.09 | 51.27 | 74.15 | 27.70 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.49 | 2.46 | 38.18 | 43.09 | 24.75 | 54.97 | 68.25 | 40.66 | `gap` |
| 7 | 48.67 | 75.62 | 89.38 | 2.41 | 42.03 | 39.39 | 22.64 | 54.51 | 76.66 | 35.41 | `0 - res` |
| 6 | 54.07 | 75.71 | 90.25 | 3.35 | 43.05 | 47.64 | 39.40 | 61.46 | 74.04 | 51.72 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 32) / (hits + 1)` | mean 39.60; better on H, G, D, F | mean 39.91 | A -0.04, B -0.52, C -0.00, D -11.57, E -4.93, F -3.34, G -3.27, H -5.76, I -3.87 |
| 10 | `age * (size + 32)` | mean 40.80; better on H, D, G | mean 40.92 | A -0.04, B +0.03, C +0.03, D -13.44, E -2.49, F -1.70, G -2.09, H -4.53, I +0.04 |
| 11 | `res * (size + 32) / (hits + 1)` | mean 40.20; better on G, H, I, F | mean 41.04 | A -0.15, B -0.46, C -0.13, D -10.03, E -4.57, F -5.02, G -3.94, H -4.86, I -4.88 |
| 12 | `age * (size + 32) / (min(hits, 3) + 1)` | mean 39.90; better on H, D, G | mean 40.27 | A -0.04, B -0.39, C +0.01, D -12.61, E -3.87, F -2.49, G -2.88, H -5.75, I -2.04 |
| 13 | `age * (size + 32) / (hits + 0.2)` | mean 39.50; better on E, G, F, H | mean 39.81 | A -0.00, B -0.90, C -0.03, D -9.77, E -5.38, F -3.38, G -4.19, H -6.17, I -4.34 |
| 14 | `(age + gap) * (size + 32) / (hits + 1)` | mean 39.70; better on G, H, E, F | mean 40.18 | A -0.00, B -0.49, C -0.00, D -10.01, E -4.57, F -3.31, G -3.41, H -5.48, I -3.60 |
| 15 | `age * age * (size + 32) / (hits + 1)` | mean 39.80; better on H, F, I, G | mean 40.44 | A -0.14, B -0.22, C +0.00, D -11.51, E -3.31, F -2.37, G -2.62, H -5.86, I -2.46 |
| 16 | `age * (size + 500) / (hits + 1)` | mean 40.30; better on H, F, E, I | mean 39.89 | A -0.12, B -0.56, C -0.02, D -11.07, E -4.53, F -3.05, G -3.42, H -7.04, I -3.68 |

## Where rule 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 66,995, res 66,995, hits 0, size 50, gap 51,988 | age 54,956, res 56,015, hits 1, size 50, gap 528 |
| B | 86.59% | 36% | 24% | age 11,776, res 11,776, hits 0, size 140, gap 11,071 | age 6,388, res 6,530, hits 0, size 160, gap 2,929 |
| C | 2.31% | 10% | 9% | age 12,648, res 12,648, hits 0, size 94, gap 11,720 | age 5,800, res 5,872, hits 0, size 94, gap 4,035 |
| D | 11.68% | 7% | 2% | age 1,938, res 1,968, hits 0, size 550, gap 1,129 | age 10,181, res 17,507, hits 7, size 853, gap 982 |
| E | 29.26% | 58% | 21% | age 8,889, res 8,936, hits 0, size 189, gap 6,516 | age 16,018, res 18,394, hits 3, size 279, gap 36 |
| F | 12.08% | 62% | 10% | age 13,667, res 14,214, hits 0, size 577, gap 4,792 | age 3,573, res 4,249, hits 1, size 820, gap 892 |
| G | 50.64% | 52% | 25% | age 57,521, res 57,521, hits 0, size 43, gap 56,106 | age 22,664, res 23,380, hits 0, size 68, gap 13,442 |
| H | 49.92% | 87% | 17% | age 10,432, res 10,446, hits 0, size 44, gap 10,168 | age 18,260, res 41,890, hits 7, size 110, gap 2,215 |
| I | 21.97% | 90% | 7% | age 1,574, res 1,584, hits 0, size 102, gap 1,251 | age 898, res 1,076, hits 1, size 206, gap 164 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 44,863, res 45,119, hits 1, size 164, gap 256; it was requested again 9,180 requests later. Also in the sample, never requested again: age 6,237, res 6,237, hits 0, size 175, gap 6,237.
* evicted: age 10,834, res 10,834, hits 0, size 89, gap 10,834; it was requested again 316,721 requests later. Also in the sample, never requested again: age 4,670, res 4,670, hits 0, size 108, gap 4,670.
* evicted: age 8,320, res 8,320, hits 0, size 144, gap 8,320; it was requested again 1,330,975 requests later. Also in the sample, never requested again: age 4,210, res 4,236, hits 1, size 153, gap 26.
* evicted: age 11,198, res 11,198, hits 0, size 92, gap 11,198; it was requested again 351,025 requests later. Also in the sample, never requested again: age 1,111, res 1,111, hits 0, size 143, gap 1,111.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
