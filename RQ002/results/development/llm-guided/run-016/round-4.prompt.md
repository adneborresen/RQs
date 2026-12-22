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
| 31 | 39.65 | 70.39 | 87.14 | 2.34 | 18.41 | 31.24 | 15.64 | 51.14 | 53.33 | 27.20 | `age * (size + 100) / (min(hits, 4 * res / age) + 0.2 + 800 / (age + 800))` |
| 27 | 39.66 | 70.45 | 87.13 | 2.33 | 19.31 | 30.89 | 15.59 | 51.14 | 53.31 | 26.78 | `age * (size + 100) / (min(hits, 4 * res / age) + 0.3)` |
| 30 | 39.68 | 70.39 | 87.01 | 2.34 | 18.04 | 31.72 | 15.57 | 50.90 | 54.03 | 27.14 | `age * (size + 100) / (hits + 0.2 + (age < 1300))` |
| 28 | 39.73 | 70.39 | 87.07 | 2.34 | 18.54 | 31.61 | 15.70 | 51.05 | 53.44 | 27.45 | `age * (size + 100) / (min(hits, 20) + 0.2 + 800 / (age + 800))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 39.75 | 70.42 | 87.08 | 2.33 | 18.84 | 31.56 | 15.52 | 50.99 | 53.90 | 27.07 | `age * (size + 100) / (hits + 0.2 + 800 / (age + 800) + age / 100000)` |
| 21 | 39.75 | 70.40 | 87.06 | 2.33 | 18.82 | 31.65 | 15.59 | 51.04 | 53.83 | 27.06 | `age * (size + 100) / (hits + 0.2 + 800 / (age + 800))` |
| 32 | 39.78 | 70.50 | 87.13 | 2.33 | 19.98 | 30.82 | 15.43 | 51.06 | 54.14 | 26.59 | `age * (size + 100) / (hits * (1.5 - age / res) + 0.25 + age / 50000)` |
| 25 | 39.78 | 70.37 | 87.13 | 2.34 | 18.69 | 31.32 | 15.55 | 51.38 | 54.11 | 27.17 | `age * (size + 100) / (hits * (1.3 - age / res) + 0.2 + 800 / (age + 800))` |
| 26 | 39.79 | 70.43 | 87.07 | 2.33 | 19.82 | 30.97 | 15.49 | 51.27 | 54.07 | 26.67 | `age * (size + 100) / (hits * (1.5 - age / res) + 0.3)` |
| 17 | 39.80 | 70.44 | 87.06 | 2.33 | 19.85 | 31.36 | 15.56 | 51.06 | 53.83 | 26.67 | `age * (size + 120) / (hits + 0.3)` |
| 23 | 39.80 | 70.44 | 87.10 | 2.34 | 19.01 | 31.62 | 15.89 | 51.19 | 53.18 | 27.40 | `age * (size + 100) / (min(hits, 6) + 0.3)` |
| 18 | 39.80 | 70.40 | 87.27 | 2.34 | 19.09 | 30.90 | 15.46 | 51.72 | 54.27 | 26.75 | `age * (size + 100) / (hits * (res - age) / res + 0.3)` |
| 16 | 39.81 | 70.47 | 87.07 | 2.33 | 19.74 | 31.27 | 15.47 | 51.13 | 54.21 | 26.62 | `age * (size + 32) / (hits + 0.3)` |
| 24 | 39.82 | 70.36 | 87.25 | 2.35 | 18.31 | 31.30 | 15.61 | 51.72 | 54.19 | 27.31 | `age * (size + 100) / (hits * (res - age) / res + 0.2 + 800 / (age + 800))` |
| 20 | 39.86 | 70.38 | 87.33 | 2.35 | 18.55 | 31.73 | 15.92 | 52.02 | 53.42 | 27.07 | `age * (size + 100) * (age / (gap + 1000) + 1) / (hits + 0.3)` |
| 15 | 39.87 | 70.37 | 87.36 | 2.33 | 18.75 | 32.00 | 15.78 | 51.69 | 53.41 | 27.16 | `age * (size + 400) / (hits + 1)` |
| 9 | 39.91 | 70.45 | 87.38 | 2.35 | 18.37 | 31.64 | 15.53 | 51.85 | 54.59 | 27.01 | `age * (size + 32) / (hits + 1)` |
| 22 | 39.98 | 70.41 | 87.67 | 2.35 | 18.68 | 32.12 | 15.94 | 52.26 | 53.43 | 26.92 | `age * (size + 100) / (hits * 4000 / (age + 4000) + 0.3)` |
| 19 | 40.04 | 70.41 | 86.94 | 2.35 | 20.02 | 31.86 | 16.01 | 51.56 | 53.73 | 27.51 | `age * (size + 100) / (if(age > gap * 100, 0, hits) + 0.3)` |
| 12 | 40.05 | 70.48 | 87.36 | 2.34 | 19.51 | 31.74 | 15.50 | 51.69 | 54.79 | 27.03 | `(age + res / (hits + 1)) * (size + 32) / (hits + 1)` |
| 14 | 40.18 | 70.49 | 87.43 | 2.35 | 19.95 | 32.00 | 15.59 | 51.69 | 54.87 | 27.23 | `(age + gap) * (size + 32) / (hits + 1)` |
| 10 | 40.44 | 70.35 | 87.69 | 2.35 | 18.42 | 33.27 | 16.52 | 52.47 | 54.50 | 28.40 | `age * age * (size + 32) / (hits + 1)` |
| 11 | 40.62 | 70.48 | 87.01 | 2.33 | 23.02 | 31.60 | 15.36 | 50.99 | 58.32 | 26.44 | `age * (size + 32) / ((hits + 1) * (hits + 1))` |
| 13 | 42.54 | 70.51 | 87.35 | 2.33 | 28.82 | 33.61 | 16.79 | 53.49 | 62.43 | 27.53 | `age / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.95 | 36.59 | 18.89 | 55.10 | 60.36 | 30.87 | `age` |
| 4 | 44.40 | 71.01 | 89.53 | 2.86 | 24.59 | 37.70 | 20.88 | 53.89 | 58.70 | 40.48 | `size` |
| 1 | 44.81 | 70.64 | 88.41 | 2.49 | 28.69 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.62 | 88.47 | 2.49 | 27.34 | 39.18 | 22.75 | 56.61 | 63.05 | 35.37 | `0` |
| 3 | 45.40 | 73.41 | 87.61 | 2.34 | 40.49 | 34.72 | 17.03 | 51.25 | 74.07 | 27.73 | `0 - hits` |
| 5 | 48.25 | 72.38 | 89.48 | 2.46 | 38.16 | 43.11 | 24.77 | 54.96 | 68.33 | 40.65 | `gap` |
| 7 | 48.76 | 75.70 | 89.39 | 2.39 | 42.30 | 39.31 | 22.53 | 54.70 | 76.78 | 35.70 | `0 - res` |
| 6 | 54.01 | 75.77 | 90.24 | 3.35 | 42.85 | 47.78 | 38.89 | 61.51 | 73.70 | 52.02 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `age * (size + 100) / (hits * (1.3 - age / res) + 0.2 + 800 / (age + 800))` | mean 39.70; better on E, D | mean 39.78 | A -0.02, B +0.06, C +0.01, D -0.13, E -0.33, F -0.04, G +0.34, H +0.28, I +0.12 |
| 26 | `age * (size + 100) / (hits * (1.5 - age / res) + 0.3)` | mean 39.71; better on G, B, H | mean 39.79 | A +0.03, B -0.20, C -0.01, D +0.73, E +0.08, F +0.03, G -0.45, H -0.20, I -0.08 |
| 27 | `age * (size + 100) / (min(hits, 4 * res / age) + 0.3)` | mean 39.70; better on I, F, E | mean 39.66 | A +0.01, B +0.03, C -0.01, D +0.30, E -0.74, F -0.29, G -0.05, H +0.13, I -0.62 |
| 28 | `age * (size + 100) / (min(hits, 20) + 0.2 + 800 / (age + 800))` | mean 39.70; better on H, D | mean 39.73 | A -0.00, B +0.00, C +0.01, D -0.28, E -0.04, F +0.11, G +0.01, H -0.39, I +0.39 |
| 29 | `age * (size + 100) / (hits + 0.2 + 800 / (age + 800) + age / 100000)` | mean 39.66; better on G, B | mean 39.75 | A +0.03, B +0.02, C +0.00, D +0.02, E -0.09, F -0.07, G -0.05, H +0.07, I +0.01 |
| 30 | `age * (size + 100) / (hits + 0.2 + (age < 1300))` | mean 39.72; better on D, A, E | mean 39.68 | A -0.00, B -0.05, C +0.01, D -0.78, E +0.07, F -0.02, G -0.13, H +0.21, I +0.09 |
| 31 | `age * (size + 100) / (min(hits, 4 * res / age) + 0.2 + 800 / (age + 800))` | mean 39.67; better on H, D | mean 39.65 | A -0.00, B +0.08, C +0.01, D -0.41, E -0.41, F +0.05, G +0.10, H -0.50, I +0.14 |
| 32 | `age * (size + 100) / (hits * (1.5 - age / res) + 0.25 + age / 50000)` | mean 39.68; better on G, B | mean 39.78 | A +0.10, B -0.13, C -0.01, D +0.90, E -0.08, F -0.03, G -0.66, H -0.13, I -0.15 |

## Where rule 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.29% | 0% | 0% | age 63,080, res 63,080, hits 0, size 50, gap 51,032 | age 41,445, res 41,830, hits 1, size 50, gap 601 |
| B | 86.67% | 36% | 25% | age 12,655, res 12,655, hits 0, size 139, gap 11,998 | age 6,608, res 6,728, hits 0, size 160, gap 3,658 |
| C | 2.31% | 10% | 9% | age 13,056, res 13,058, hits 0, size 94, gap 12,202 | age 5,712, res 5,794, hits 0, size 94, gap 4,344 |
| D | 11.26% | 3% | 1% | age 6,597, res 6,860, hits 0, size 697, gap 4,364 | age 8,241, res 14,789, hits 5, size 952, gap 1,002 |
| E | 29.17% | 58% | 20% | age 9,912, res 9,962, hits 0, size 199, gap 7,646 | age 4,398, res 4,674, hits 1, size 327, gap 177 |
| F | 12.29% | 62% | 13% | age 12,174, res 12,667, hits 0, size 586, gap 5,149 | age 2,630, res 3,150, hits 0, size 857, gap 960 |
| G | 50.77% | 51% | 27% | age 49,290, res 49,290, hits 0, size 43, gap 48,247 | age 21,046, res 21,616, hits 0, size 116, gap 13,212 |
| H | 48.83% | 87% | 16% | age 9,814, res 9,826, hits 0, size 44, gap 9,612 | age 7,118, res 10,948, hits 2, size 97, gap 2,455 |
| I | 22.57% | 90% | 8% | age 1,841, res 1,869, hits 0, size 102, gap 1,500 | age 674, res 768, hits 0, size 241, gap 246 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 22,117, res 22,135, hits 1, size 171, gap 18; it was requested again 108,410 requests later. Also in the sample, never requested again: age 3,552, res 3,552, hits 0, size 181, gap 3,552.
* evicted: age 9,224, res 9,224, hits 0, size 172, gap 9,224; it was requested again 283,926 requests later. Also in the sample, never requested again: age 4,142, res 4,142, hits 0, size 175, gap 4,142.
* evicted: age 13,548, res 13,548, hits 0, size 93, gap 13,548; it was requested again 446,612 requests later. Also in the sample, never requested again: age 4,450, res 4,450, hits 0, size 140, gap 4,450.
* evicted: age 14,940, res 14,940, hits 0, size 129, gap 14,940; it was requested again 368,900 requests later. Also in the sample, never requested again: age 47,913, res 47,915, hits 2, size 163, gap 1.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 4 of 4; you will see the results before the next round.
