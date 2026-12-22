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
| 13 | 39.84 | 70.38 | 87.36 | 2.34 | 18.59 | 31.91 | 15.71 | 51.67 | 53.49 | 27.11 | `age * (size + 300) / (hits + 1)` |
| 15 | 39.85 | 70.51 | 87.03 | 2.33 | 20.13 | 31.21 | 15.48 | 50.96 | 54.47 | 26.54 | `size * age / (hits + 0.2)` |
| 9 | 40.00 | 70.49 | 87.40 | 2.35 | 18.42 | 31.66 | 15.63 | 51.98 | 55.02 | 27.02 | `age * size / (hits + 1)` |
| 12 | 40.26 | 70.51 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.31 | 27.26 | `size * (age + gap) / (hits + 1)` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 40.41 | 70.62 | 87.28 | 2.36 | 21.41 | 31.32 | 15.71 | 51.93 | 56.22 | 26.84 | `(age + 3000) * size / (hits + 1)` |
| 14 | 40.54 | 70.36 | 87.64 | 2.35 | 19.84 | 33.10 | 16.14 | 52.31 | 55.12 | 27.99 | `size * age * res / ((hits + 1) * (hits + 1))` |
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
| 9 | `age * size / (hits + 1)` | mean 39.80; better on G, H, E, I | mean 40.00 | A -0.00, B -0.51, C +0.00, D -11.53, E -4.93, F -3.26, G -3.13, H -5.34, I -3.87 |
| 10 | `age * (size + 40) / ((hits + 1) * (hits + 1))` | mean 39.60; better on F, I, E, G | mean 40.63 | A -0.01, B -0.90, C -0.02, D -6.84, E -5.00, F -3.52, G -4.11, H -2.08, I -4.39 |
| 11 | `size * res / (hits + 1)` | mean 40.30; better on H, G, E, I | mean 41.20 | A -0.12, B -0.45, C -0.12, D -9.92, E -4.53, F -4.70, G -3.69, H -4.36, I -4.66 |
| 12 | `size * (age + gap) / (hits + 1)` | mean 39.80; better on G, H, E, I | mean 40.26 | A +0.02, B -0.46, C -0.00, D -9.99, E -4.56, F -3.24, G -3.28, H -5.05, I -3.64 |
| 13 | `age * (size + 300) / (hits + 1)` | mean 40.40; better on H, F, E, G | mean 39.84 | A -0.11, B -0.55, C -0.01, D -11.36, E -4.68, F -3.18, G -3.43, H -6.87, I -3.78 |
| 14 | `size * age * res / ((hits + 1) * (hits + 1))` | mean 39.90; better on H, G, I, E | mean 40.54 | A -0.13, B -0.28, C -0.00, D -10.10, E -3.49, F -2.75, G -2.80, H -5.24, I -2.90 |
| 15 | `size * age / (hits + 0.2)` | mean 39.50; better on E, G, F, I | mean 39.85 | A +0.02, B -0.88, C -0.02, D -9.81, E -5.39, F -3.41, G -4.14, H -5.89, I -4.35 |
| 16 | `(age + 3000) * size / (hits + 1)` | mean 40.20; better on G, E, B, H | mean 40.41 | A +0.13, B -0.63, C +0.00, D -8.54, E -5.27, F -3.18, G -3.17, H -4.14, I -4.05 |

## Where rule 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 104,755, res 104,755, hits 0, size 50, gap 75,306 | age 42,830, res 42,830, hits 0, size 50, gap 2,483 |
| B | 86.92% | 36% | 26% | age 15,236, res 15,236, hits 0, size 140, gap 14,396 | age 6,906, res 7,042, hits 0, size 160, gap 5,358 |
| C | 2.31% | 10% | 9% | age 15,224, res 15,242, hits 0, size 94, gap 14,170 | age 6,538, res 6,606, hits 0, size 94, gap 5,838 |
| D | 11.27% | 3% | 1% | age 8,052, res 8,292, hits 0, size 700, gap 4,865 | age 9,636, res 16,204, hits 7, size 1,026, gap 990 |
| E | 29.95% | 59% | 24% | age 11,027, res 11,136, hits 0, size 189, gap 8,604 | age 6,396, res 6,918, hits 1, size 316, gap 114 |
| F | 12.40% | 63% | 15% | age 12,906, res 13,644, hits 0, size 582, gap 6,138 | age 2,906, res 3,300, hits 0, size 888, gap 1,130 |
| G | 51.18% | 52% | 27% | age 54,614, res 54,638, hits 0, size 43, gap 53,752 | age 21,641, res 22,248, hits 0, size 116, gap 17,936 |
| H | 48.90% | 87% | 16% | age 10,924, res 10,946, hits 0, size 44, gap 10,696 | age 6,701, res 9,610, hits 2, size 110, gap 2,394 |
| I | 22.55% | 90% | 8% | age 1,842, res 1,867, hits 0, size 136, gap 1,501 | age 690, res 782, hits 0, size 275, gap 288 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,562, res 15,562, hits 0, size 146, gap 15,562; it was requested again 162,310 requests later. Also in the sample, never requested again: age 7,927, res 16,428, hits 1, size 147, gap 8,501.
* evicted: age 14,719, res 14,719, hits 0, size 131, gap 14,719; it was requested again 125,031 requests later. Also in the sample, never requested again: age 12,295, res 12,295, hits 0, size 137, gap 12,295.
* evicted: age 17,121, res 17,121, hits 0, size 110, gap 17,121; it was requested again 1,005,739 requests later. Also in the sample, never requested again: age 7,276, res 7,276, hits 0, size 151, gap 7,276.
* evicted: age 12,701, res 12,701, hits 0, size 142, gap 12,701; it was requested again 153,993 requests later. Also in the sample, never requested again: age 8,316, res 8,316, hits 0, size 147, gap 8,316.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
