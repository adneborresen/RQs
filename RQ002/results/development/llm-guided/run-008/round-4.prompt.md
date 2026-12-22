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
| 32 | 39.55 | 70.42 | 87.06 | 2.33 | 19.04 | 30.72 | 15.64 | 51.10 | 52.85 | 26.75 | `age * age / res * max(size, 200) / (min(hits, 4) + 0.5)` |
| 21 | 39.64 | 70.39 | 87.06 | 2.33 | 19.52 | 30.95 | 15.74 | 51.22 | 52.70 | 26.83 | `age * (size + 300) * age / res / (min(hits, 4) + 0.5)` |
| 28 | 39.65 | 70.39 | 87.11 | 2.33 | 19.38 | 30.96 | 15.72 | 51.31 | 52.85 | 26.78 | `age * age / res * (size + 300) / (hits / (hits + 6) + 0.08)` |
| 26 | 39.68 | 70.43 | 86.93 | 2.33 | 20.48 | 30.59 | 15.64 | 50.90 | 53.24 | 26.63 | `age * age / res * (size + 200) / ((min(hits, 4) + 1) * (min(hits, 4) + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 39.70 | 70.39 | 87.03 | 2.33 | 20.01 | 30.72 | 15.66 | 51.19 | 53.32 | 26.67 | `age * age / res * (size + 300) / (min(hits, 3 * res / age) + 0.5)` |
| 31 | 39.74 | 70.39 | 86.97 | 2.33 | 20.32 | 30.65 | 15.68 | 51.19 | 53.49 | 26.62 | `age * age / res * age / res * (size + 300) / (min(hits, 4) + 0.7)` |
| 25 | 39.75 | 70.42 | 86.94 | 2.33 | 20.72 | 30.71 | 15.74 | 50.87 | 53.30 | 26.68 | `age * age / res * (size + 300) / (min(hits, 8) + 0.25)` |
| 17 | 39.78 | 70.43 | 87.00 | 2.33 | 19.98 | 31.55 | 15.96 | 50.90 | 52.72 | 27.16 | `age * (size + 300) / (min(hits, 8) + 0.2)` |
| 20 | 39.80 | 70.45 | 87.02 | 2.34 | 19.50 | 31.51 | 15.81 | 51.08 | 53.22 | 27.29 | `age * (size + 100) / ((min(hits, 4) + 1) * (min(hits, 4) + 1))` |
| 11 | 39.84 | 70.38 | 87.35 | 2.34 | 18.59 | 31.92 | 15.71 | 51.68 | 53.49 | 27.13 | `age * (size + 300) / (hits + 1)` |
| 18 | 39.85 | 70.37 | 87.40 | 2.35 | 18.80 | 31.38 | 15.65 | 51.83 | 53.85 | 27.05 | `age * (size + 300) / (hits * (1 - age / res) + 0.5)` |
| 14 | 39.88 | 70.51 | 87.05 | 2.34 | 19.59 | 31.33 | 15.80 | 51.09 | 54.10 | 27.15 | `age * size / (min(hits, 8) + 0.2)` |
| 27 | 39.90 | 70.39 | 87.06 | 2.33 | 20.34 | 31.06 | 15.65 | 51.24 | 54.39 | 26.69 | `age * age / res * (size + 300) / (hits + 0.6)` |
| 10 | 39.91 | 70.46 | 87.39 | 2.35 | 18.37 | 31.64 | 15.54 | 51.85 | 54.62 | 26.99 | `age * (size + 28) / (hits + 1)` |
| 24 | 39.94 | 70.39 | 87.26 | 2.34 | 18.40 | 32.44 | 16.35 | 51.48 | 52.67 | 28.11 | `age * (size + 300) / (min(hits, 3) + 0.4)` |
| 22 | 39.96 | 70.39 | 87.06 | 2.33 | 20.31 | 32.11 | 16.20 | 51.22 | 52.54 | 27.44 | `age * (size + 1000) / (min(hits, 8) + 0.3)` |
| 19 | 40.02 | 70.37 | 86.99 | 2.35 | 19.60 | 32.10 | 16.38 | 51.62 | 52.94 | 27.80 | `age * (size + 300) / (min(hits, 8) * min(1, 8 * gap / age) + 0.3)` |
| 30 | 40.04 | 70.37 | 87.44 | 2.35 | 17.83 | 32.60 | 16.36 | 51.94 | 52.99 | 28.43 | `age * age / (age + gap) * (size + 300) / (min(hits, 4) + 0.5)` |
| 16 | 40.13 | 70.50 | 87.38 | 2.35 | 19.54 | 31.71 | 15.57 | 51.86 | 55.23 | 27.07 | `size * (age + res / (hits + 1)) / (hits + 1)` |
| 15 | 40.26 | 70.52 | 87.45 | 2.35 | 19.95 | 32.03 | 15.64 | 51.83 | 55.30 | 27.29 | `(age + gap) * size / (hits + 1)` |
| 13 | 40.59 | 70.51 | 87.02 | 2.33 | 22.90 | 31.55 | 15.29 | 51.08 | 58.21 | 26.39 | `age * size / ((hits + 1) * (hits + 1))` |
| 23 | 40.62 | 70.40 | 87.10 | 2.33 | 21.28 | 31.48 | 15.57 | 51.44 | 59.24 | 26.69 | `age * (min(size, 3000) + 100) / (hits + 0.4)` |
| 9 | 41.04 | 70.48 | 87.94 | 2.40 | 16.54 | 34.08 | 17.39 | 53.20 | 56.28 | 31.03 | `age * size` |
| 12 | 41.20 | 70.51 | 87.95 | 2.37 | 18.82 | 34.33 | 17.04 | 52.93 | 56.50 | 30.34 | `res * size / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.60 | 18.88 | 55.10 | 60.36 | 30.88 | `age` |
| 4 | 44.39 | 71.01 | 89.53 | 2.86 | 24.56 | 37.71 | 20.87 | 53.86 | 58.63 | 40.48 | `size` |
| 1 | 44.83 | 70.64 | 88.40 | 2.49 | 28.80 | 38.87 | 21.74 | 56.62 | 60.89 | 34.99 | `res` |
| 8 | 45.20 | 71.63 | 88.46 | 2.49 | 27.32 | 39.17 | 22.74 | 56.60 | 63.04 | 35.37 | `0` |
| 3 | 45.48 | 73.46 | 87.63 | 2.34 | 40.78 | 34.71 | 17.07 | 51.27 | 74.33 | 27.77 | `0 - hits` |
| 5 | 48.25 | 72.37 | 89.48 | 2.45 | 38.24 | 43.11 | 24.70 | 54.96 | 68.29 | 40.65 | `gap` |
| 7 | 48.74 | 75.57 | 89.37 | 2.40 | 42.33 | 39.47 | 22.64 | 54.62 | 76.56 | 35.74 | `0 - res` |
| 6 | 54.09 | 75.83 | 90.25 | 3.36 | 43.69 | 47.71 | 39.04 | 61.60 | 73.62 | 51.69 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * age / res * (size + 300) / (min(hits, 8) + 0.25)` | mean 39.62; better on G, B, I | mean 39.75 | A +0.03, B -0.12, C -0.00, D +1.20, E -0.25, F -0.00, G -0.35, H +0.60, I -0.15 |
| 26 | `age * age / res * (size + 200) / ((min(hits, 4) + 1) * (min(hits, 4) + 1))` | mean 39.60; better on I, G, F | mean 39.68 | A +0.04, B -0.14, C -0.00, D +0.95, E -0.36, F -0.10, G -0.32, H +0.54, I -0.20 |
| 27 | `age * age / res * (size + 300) / (hits + 0.6)` | mean 39.65; better on D, F, I | mean 39.90 | A -0.00, B -0.01, C -0.00, D +0.81, E +0.10, F -0.09, G +0.02, H +1.69, I -0.13 |
| 28 | `age * age / res * (size + 300) / (hits / (hits + 6) + 0.08)` | mean 39.58; better on I, F, E | mean 39.65 | A -0.01, B +0.04, C +0.00, D -0.14, E +0.00, F -0.01, G +0.09, H +0.15, I -0.05 |
| 29 | `age * age / res * (size + 300) / (min(hits, 3 * res / age) + 0.5)` | mean 39.58; better on F, I, D | mean 39.70 | A +0.00, B -0.03, C -0.00, D +0.49, E -0.24, F -0.08, G -0.03, H +0.62, I -0.16 |
| 30 | `age * age / (age + gap) * (size + 300) / (min(hits, 4) + 0.5)` | mean 39.70; better on D, E, B | mean 40.04 | A -0.02, B +0.38, C +0.02, D -1.70, E +1.65, F +0.62, G +0.72, H +0.29, I +1.60 |
| 31 | `age * age / res * age / res * (size + 300) / (min(hits, 4) + 0.7)` | mean 39.68; better on E, I, D | mean 39.74 | A -0.01, B -0.09, C -0.00, D +0.80, E -0.30, F -0.06, G -0.03, H +0.79, I -0.21 |
| 32 | `age * age / res * max(size, 200) / (min(hits, 4) + 0.5)` | mean 39.62; better on D, E, F | mean 39.55 | A +0.02, B +0.00, C +0.00, D -0.49, E -0.23, F -0.10, G -0.12, H +0.15, I -0.07 |

## Where rule 32 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.30% | 0% | 0% | age 88,703, res 88,703, hits 0, size 50, gap 67,829 | age 47,637, res 47,637, hits 0, size 50, gap 1,120 |
| B | 86.53% | 36% | 26% | age 13,050, res 13,050, hits 0, size 140, gap 12,318 | age 6,622, res 6,748, hits 0, size 161, gap 4,574 |
| C | 2.31% | 10% | 9% | age 13,648, res 13,648, hits 0, size 94, gap 12,768 | age 6,119, res 6,209, hits 0, size 94, gap 5,106 |
| D | 11.29% | 4% | 1% | age 6,070, res 6,170, hits 0, size 700, gap 3,954 | age 7,638, res 14,034, hits 5, size 1,013, gap 1,011 |
| E | 28.71% | 57% | 19% | age 11,293, res 11,319, hits 0, size 181, gap 8,832 | age 4,827, res 5,204, hits 1, size 296, gap 198 |
| F | 12.21% | 62% | 12% | age 11,853, res 12,246, hits 0, size 572, gap 5,074 | age 2,830, res 3,388, hits 1, size 837, gap 948 |
| G | 50.72% | 51% | 28% | age 46,926, res 46,926, hits 0, size 43, gap 46,174 | age 22,300, res 22,926, hits 0, size 119, gap 16,442 |
| H | 48.48% | 87% | 16% | age 9,212, res 9,227, hits 0, size 44, gap 8,938 | age 6,573, res 11,740, hits 2, size 119, gap 2,494 |
| I | 22.24% | 90% | 7% | age 1,529, res 1,540, hits 0, size 102, gap 1,246 | age 669, res 782, hits 1, size 241, gap 226 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 5,935, res 5,935, hits 0, size 140, gap 5,935; it was requested again 83,230 requests later. Also in the sample, never requested again: age 149, res 149, hits 0, size 149, gap 149.
* evicted: age 19,443, res 19,443, hits 0, size 133, gap 19,443; it was requested again 96,934 requests later. Also in the sample, never requested again: age 7,602, res 7,602, hits 0, size 146, gap 7,602.
* evicted: age 42,411, res 42,417, hits 1, size 165, gap 6; it was requested again 179,906 requests later. Also in the sample, never requested again: age 1,202, res 1,202, hits 0, size 171, gap 1,202.
* evicted: age 21,141, res 21,141, hits 0, size 108, gap 21,141; it was requested again 352,362 requests later. Also in the sample, never requested again: age 19,898, res 19,950, hits 1, size 133, gap 52.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
