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
| 13 | 39.82 | 70.49 | 87.01 | 2.33 | 20.15 | 31.21 | 15.49 | 50.89 | 54.20 | 26.56 | `age * (size + 30) / (hits + 0.2)` |
| 10 | 39.90 | 70.45 | 87.38 | 2.35 | 18.35 | 31.65 | 15.53 | 51.85 | 54.57 | 26.97 | `age * (size + 30) / (hits + 1)` |
| 16 | 40.18 | 70.49 | 87.43 | 2.35 | 19.92 | 32.02 | 15.57 | 51.69 | 54.91 | 27.23 | `(age + gap) * (size + 30) / (hits + 1)` |
| 11 | 40.28 | 70.35 | 87.35 | 2.34 | 20.10 | 32.17 | 15.89 | 51.91 | 55.29 | 27.13 | `age * age * (size + 30) / ((hits + 1) * (hits + 1))` |

## All other distinct rules tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 40.62 | 70.48 | 87.01 | 2.33 | 23.00 | 31.58 | 15.37 | 51.01 | 58.31 | 26.45 | `age * (size + 30) / ((hits + 1) * (hits + 1))` |
| 9 | 40.92 | 70.45 | 87.94 | 2.39 | 16.49 | 34.10 | 17.20 | 53.03 | 55.80 | 30.90 | `age * (size + 30)` |
| 14 | 40.93 | 70.47 | 88.02 | 2.38 | 16.74 | 33.97 | 17.06 | 53.05 | 55.92 | 30.78 | `(age + res / (hits + 1)) * (size + 30)` |
| 12 | 41.04 | 70.49 | 87.94 | 2.36 | 18.65 | 34.31 | 16.74 | 52.71 | 56.08 | 30.13 | `res * (size + 30) / (hits + 1)` |
| 2 | 43.61 | 70.49 | 87.91 | 2.35 | 29.94 | 36.59 | 18.88 | 55.09 | 60.36 | 30.88 | `age` |
| 4 | 44.41 | 71.01 | 89.53 | 2.87 | 24.63 | 37.71 | 20.88 | 53.90 | 58.68 | 40.51 | `size` |
| 1 | 44.82 | 70.64 | 88.40 | 2.49 | 28.71 | 38.87 | 21.74 | 56.61 | 60.89 | 34.99 | `res` |
| 8 | 45.21 | 71.63 | 88.47 | 2.49 | 27.35 | 39.23 | 22.73 | 56.60 | 63.03 | 35.39 | `0` |
| 3 | 45.34 | 73.45 | 87.62 | 2.34 | 39.79 | 34.66 | 17.05 | 51.23 | 74.23 | 27.73 | `0 - hits` |
| 5 | 48.27 | 72.37 | 89.49 | 2.46 | 38.36 | 43.10 | 24.76 | 54.97 | 68.31 | 40.64 | `gap` |
| 7 | 48.78 | 75.67 | 89.39 | 2.40 | 42.32 | 39.34 | 22.69 | 54.53 | 76.97 | 35.75 | `0 - res` |
| 6 | 53.96 | 75.74 | 90.24 | 3.37 | 42.66 | 47.76 | 39.05 | 61.26 | 73.70 | 51.90 | `0 - age` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 9 | `age * (size + 30)` | mean 41.30; better on H, G, E, D | mean 40.92 | A -0.04, B +0.02, C +0.03, D -13.45, E -2.49, F -1.68, G -2.06, H -4.55, I +0.02 |
| 10 | `age * (size + 30) / (hits + 1)` | mean 40.00; better on G, E, H, I, F | mean 39.90 | A -0.04, B -0.53, C -0.00, D -11.59, E -4.94, F -3.35, G -3.24, H -5.78, I -3.91 |
| 11 | `age * age * (size + 30) / ((hits + 1) * (hits + 1))` | mean 40.10; better on E, G, F, I | mean 40.28 | A -0.14, B -0.56, C -0.01, D -9.84, E -4.43, F -2.99, G -3.18, H -5.06, I -3.75 |
| 12 | `res * (size + 30) / (hits + 1)` | mean 40.60; better on I, F, E, G | mean 41.04 | A -0.15, B -0.47, C -0.13, D -10.06, E -4.56, F -5.00, G -3.91, H -4.81, I -4.85 |
| 13 | `age * (size + 30) / (hits + 0.2)` | mean 40.00; better on E, F, G, I | mean 39.82 | A -0.00, B -0.90, C -0.02, D -9.79, E -5.38, F -3.39, G -4.20, H -6.16, I -4.31 |
| 14 | `(age + res / (hits + 1)) * (size + 30)` | mean 40.60; better on H, G, E, D | mean 40.93 | A -0.02, B +0.11, C +0.03, D -13.20, E -2.62, F -1.82, G -2.05, H -4.44, I -0.10 |
| 15 | `age * (size + 30) / ((hits + 1) * (hits + 1))` | mean 40.20; better on I, F, E, G | mean 40.62 | A -0.01, B -0.90, C -0.03, D -6.93, E -5.01, F -3.51, G -4.08, H -2.05, I -4.43 |
| 16 | `(age + gap) * (size + 30) / (hits + 1)` | mean 40.20; better on G, E, H, F | mean 40.18 | A -0.00, B -0.48, C -0.00, D -10.01, E -4.57, F -3.31, G -3.40, H -5.45, I -3.65 |

## Where rule 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although the same sample held
an object of at least the same size that was never requested again.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 60,658, res 60,805, hits 0, size 50, gap 50,056 | age 67,754, res 69,021, hits 1, size 50, gap 354 |
| B | 86.58% | 36% | 24% | age 11,653, res 11,653, hits 0, size 140, gap 10,902 | age 6,518, res 6,663, hits 0, size 160, gap 2,874 |
| C | 2.31% | 10% | 9% | age 12,592, res 12,592, hits 0, size 94, gap 11,626 | age 5,964, res 6,031, hits 0, size 94, gap 3,904 |
| D | 11.71% | 7% | 2% | age 1,926, res 1,949, hits 0, size 542, gap 1,154 | age 9,434, res 16,464, hits 7, size 853, gap 981 |
| E | 29.25% | 58% | 21% | age 8,856, res 8,900, hits 0, size 187, gap 6,563 | age 17,482, res 20,308, hits 3, size 276, gap 34 |
| F | 12.08% | 62% | 10% | age 13,522, res 14,180, hits 0, size 563, gap 4,798 | age 3,709, res 4,356, hits 1, size 813, gap 925 |
| G | 50.64% | 52% | 25% | age 58,162, res 58,162, hits 0, size 43, gap 56,614 | age 22,396, res 22,834, hits 0, size 94, gap 13,861 |
| H | 50.04% | 87% | 17% | age 10,702, res 10,716, hits 0, size 44, gap 10,438 | age 17,523, res 39,554, hits 6, size 110, gap 2,454 |
| I | 21.97% | 90% | 7% | age 1,612, res 1,621, hits 0, size 102, gap 1,236 | age 906, res 1,110, hits 1, size 206, gap 166 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,757, res 9,757, hits 0, size 165, gap 9,757; it was requested again 21,582 requests later. Also in the sample, never requested again: age 5,705, res 5,705, hits 0, size 174, gap 5,705.
* evicted: age 7,069, res 7,069, hits 0, size 152, gap 7,069; it was requested again 101,936 requests later. Also in the sample, never requested again: age 215,906, res 1,432,001, hits 30, size 169, gap 54,609.
* evicted: age 46,902, res 46,903, hits 1, size 110, gap 1; it was requested again 414,499 requests later. Also in the sample, never requested again: age 4,271, res 4,271, hits 0, size 144, gap 4,271.
* evicted: age 18,595, res 18,595, hits 0, size 94, gap 18,595; it was requested again 350,341 requests later. Also in the sample, never requested again: age 79,713, res 79,727, hits 5, size 134, gap 1.

## Your task

Propose exactly 8 new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round 2 of 4; you will see the results before the next round.
