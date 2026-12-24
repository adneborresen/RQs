You design the eviction policy of an in-memory object cache.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The cache

* Read-only cache with a fixed memory budget in bytes. A request for a resident object is
  a hit. A miss loads the object and always stores it.
* Every resident has a priority. When memory is short, the resident with the LOWEST
  priority is the next victim. This repeats until the new object fits.
* Goal: the lowest object miss ratio, misses divided by requests. Every miss counts the
  same, whatever the size of the object.

## What a policy is

Three expressions and one number.

| part | evaluated | meaning |
|---|---|---|
| `priority` | when an object is inserted, hit or renewed | its new priority; between these moments it does not change |
| `renew` | for the next victim, if its counter is at least 1 | a value of 0 or more keeps the object: the value, rounded down and capped at counter - 1, becomes its counter, `priority` is evaluated again and the next victim is chosen. A negative value evicts it. |
| `start` | on insertion, before `priority` | the counter of the new object, rounded down, 0 to 255 |
| `ghosts` | a constant from 0 to 4 | how many evicted keys are remembered per resident |

## What the expressions can use

Time is counted in requests.

| name | meaning |
|---|---|
| `now` | number of the current request |
| `clock` | priority that the last evicted object had; 0 at the start |
| `prev` | priority the object had until now; equals `clock` for a new object |
| `hits` | the object's counter: its start value plus one for every hit, the current one included, unless lowered by a renewal; 0 while `start` is evaluated |
| `size` | payload in bytes |
| `gap` | requests since the previous access of this object; for a new one, requests since it was last evicted, or `now` if it is not remembered |
| `res` | requests since insertion |
| `hit` | 1 when `priority` is evaluated because of a hit, 0 on insertion and renewal |
| `past` | on insertion: the counter the object had when it was last evicted, at most 255, 0 if it is not remembered; otherwise 0 |
| `away` | on insertion: requests since that eviction, 0 if it is not remembered; otherwise 0 |

Metadata is paid from the same memory budget: 36 bytes per resident, plus 4 bytes each if
any expression reads `hits` or `past`, `gap`, `res`, and 8 bytes per remembered key.
Nothing is remembered unless `past` or `away` is read.

## Language

* Numbers, the ten names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most 31 nodes per expression and 47 in total. Every name, number and operator
  is one node; `min`, `max` and `if` are one node each. `max(size, 3) - gap * gap` has 7.
  Constants up to 1e9.
* Only the order of the priorities matters. Between equal ones, the object whose priority
  changed longest ago goes first.
* A policy that is invalid, too long or makes the same decisions as an earlier one is wasted.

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


## Starting policies

| id | known as |
|---|---|
| 1 | FIFO |
| 2 | LRU |
| 3 | CLOCK |
| 4 | LFU |
| 5 | LFU with aging |
| 6 | GDSF, size with metadata |
| 7 | LRU-2 without history |
| 8 | close to S3-FIFO |

## The four best policies so far (miss ratio in percent, lower is better)

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 38.31 | 70.80 | 87.16 | 2.35 | 16.49 | 29.76 | 14.80 | 50.69 | 46.34 | 26.38 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 20 | 38.48 | 70.92 | 86.67 | 2.35 | 16.75 | 30.37 | 15.31 | 51.18 | 45.05 | 27.69 | `priority: clock + (hits * 5 / (hits + 5) + 0.4) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 3` |
| 17 | 38.57 | 70.78 | 87.57 | 2.36 | 16.35 | 31.01 | 15.07 | 51.23 | 45.32 | 27.43 | `priority: clock + (hits * 10 / (hits + 10) + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 24 | 38.62 | 71.14 | 87.49 | 2.36 | 17.41 | 30.71 | 15.12 | 51.04 | 45.14 | 27.20 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / size; renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 38.66 | 70.80 | 87.58 | 2.36 | 16.02 | 31.41 | 15.44 | 51.19 | 44.98 | 28.14 | `priority: clock + (hits * 3 / (hits + 3) + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 23 | 38.71 | 70.93 | 87.20 | 2.35 | 17.12 | 31.23 | 15.52 | 50.55 | 45.60 | 27.89 | `priority: clock + (prev - clock) * 0.8 + (hit + (away > 0) + 0.5) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 14 | 38.86 | 71.01 | 87.24 | 2.35 | 20.50 | 29.98 | 14.85 | 50.29 | 47.36 | 26.16 | `priority: clock + (hits * 10 / (hits + 10) + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.88 | 70.94 | 87.56 | 2.36 | 16.86 | 31.29 | 15.70 | 51.08 | 45.88 | 28.25 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: if(gap * hits < 2 * res, hits - 1, -1); start: 0; ghosts: 0` |
| 10 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 22 | 39.00 | 70.91 | 87.49 | 2.36 | 18.16 | 31.59 | 15.44 | 50.75 | 46.25 | 28.08 | `priority: clock + (prev - clock) * 0.8 + (hit + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.07 | 70.90 | 86.95 | 2.35 | 19.51 | 31.74 | 15.27 | 50.09 | 47.80 | 27.02 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits * 0.5; start: away > 0; ghosts: 1` |
| 11 | 39.32 | 71.07 | 86.38 | 2.33 | 22.04 | 29.21 | 14.82 | 49.98 | 52.33 | 25.72 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.49 | 70.84 | 87.84 | 2.36 | 18.79 | 32.92 | 15.25 | 51.49 | 47.30 | 28.61 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits * 0.5; start: 0; ghosts: 0` |
| 15 | 39.68 | 70.57 | 87.20 | 2.33 | 22.48 | 30.38 | 14.76 | 50.50 | 53.33 | 25.54 | `priority: clock + (hits + 0.5) * 1000000 / (size + 200); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.74 | 71.63 | 85.39 | 2.33 | 23.82 | 29.75 | 15.58 | 50.15 | 52.47 | 26.52 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 2, 0); ghosts: 4` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 8 | 42.28 | 70.82 | 86.60 | 2.33 | 30.86 | 32.43 | 16.75 | 52.35 | 61.25 | 27.13 | `priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1` |
| 5 | 42.71 | 70.48 | 87.49 | 2.34 | 30.25 | 33.09 | 16.20 | 53.36 | 64.88 | 26.30 | `priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0` |
| 3 | 43.34 | 70.51 | 87.93 | 2.35 | 29.09 | 36.17 | 18.42 | 54.69 | 60.37 | 30.57 | `priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0` |
| 2 | 43.84 | 70.48 | 88.06 | 2.36 | 30.70 | 36.58 | 18.78 | 55.13 | 61.36 | 31.06 | `priority: now; renew: -1; start: 0; ghosts: 0` |
| 1 | 45.13 | 70.63 | 88.57 | 2.51 | 30.77 | 38.97 | 21.77 | 56.70 | 60.87 | 35.40 | `priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0` |
| 7 | 53.08 | 95.08 | 95.12 | 2.39 | 54.26 | 37.39 | 19.39 | 50.97 | 92.86 | 30.24 | `priority: now - gap; renew: -1; start: 0; ghosts: 0` |
| 4 | 55.29 | 95.18 | 95.05 | 2.39 | 68.33 | 38.10 | 19.45 | 50.80 | 95.47 | 32.79 | `priority: hits; renew: -1; start: 0; ghosts: 0` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `priority: clock + (hits * 10 / (hits + 10) + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on D, H, F | mean 38.57 | A -0.23, B +0.33, C +0.01, D -4.16, E +1.03, F +0.22, G +0.94, H -2.04, I +1.28 |
| 18 | `priority: clock + (hits * 3 / (hits + 3) + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on D, H | mean 38.66 | A -0.21, B +0.34, C +0.01, D -4.48, E +1.43, F +0.58, G +0.91, H -2.37, I +1.98 |
| 19 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.35; better on E, I, B, F | mean 38.31 | A -0.21, B -0.08, C +0.00, D -4.02, E -0.22, F -0.06, G +0.40, H -1.01, I +0.22 |
| 20 | `priority: clock + (hits * 5 / (hits + 5) + 0.4) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 3` | mean 38.70; better on B, E, G | mean 38.48 | A -0.08, B -0.57, C +0.00, D -3.76, E +0.39, F +0.46, G +0.89, H -2.31, I +1.53 |
| 21 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: if(gap * hits < 2 * res, hits - 1, -1); start: 0; ghosts: 0` | mean 38.80; better on H, D, E | mean 38.88 | A +0.13, B +0.13, C +0.01, D -1.95, E +0.79, F +1.08, G +0.08, H -2.58, I +2.41 |
| 22 | `priority: clock + (prev - clock) * 0.8 + (hit + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on D, H, I | mean 39.00 | A -0.09, B +0.25, C +0.01, D -2.35, E +1.61, F +0.58, G +0.46, H -1.11, I +1.93 |
| 23 | `priority: clock + (prev - clock) * 0.8 + (hit + (away > 0) + 0.5) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.40; better on B, E, I | mean 38.71 | A -0.08, B -0.04, C +0.00, D -3.38, E +1.25, F +0.66, G +0.26, H -1.76, I +1.73 |
| 24 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / size; renew: -1; start: 0; ghosts: 0` | mean 38.60; better on H, G, B | mean 38.62 | A +0.34, B +0.06, C +0.00, D -1.40, E +0.21, F +0.50, G +0.05, H -3.32, I +1.36 |

## Where policy 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 268,312, res 268,312, hits 0, size 50 | age 164,320, res 164,320, hits 1, size 86 |
| B | 86.68% | 36% | 25% | age 12,125, res 12,125, hits 0, size 140 | age 6,279, res 6,428, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,638, res 12,638, hits 0, size 94 | age 5,994, res 6,069, hits 0, size 94 |
| D | 12.16% | 10% | 0% | age 5,622, res 5,663, hits 0, size 702 | age 8,055, res 14,437, hits 6, size 933 |
| E | 27.70% | 56% | 17% | age 15,718, res 15,749, hits 0, size 186 | age 6,160, res 6,612, hits 1, size 292 |
| F | 11.22% | 59% | 9% | age 15,996, res 17,139, hits 1, size 556 | age 3,713, res 4,294, hits 0, size 815 |
| G | 50.57% | 52% | 26% | age 74,714, res 74,720, hits 0, size 43 | age 28,246, res 28,916, hits 0, size 62 |
| H | 41.79% | 86% | 9% | age 54,090, res 54,093, hits 0, size 44 | age 31,488, res 38,020, hits 1, size 44 |
| I | 21.64% | 89% | 6% | age 1,651, res 1,657, hits 0, size 102 | age 716, res 800, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,207, res 12,207, hits 0, size 137; it was requested again 105,876 requests later. Also in the sample, never requested again: age 4,734, res 4,734, hits 0, size 153.
* evicted: age 11,378, res 11,378, hits 0, size 148; it was requested again 214,252 requests later. Also in the sample, never requested again: age 933, res 933, hits 0, size 152.
* evicted: age 11,038, res 11,038, hits 0, size 152; it was requested again 165,449 requests later. Also in the sample, never requested again: age 5,700, res 5,700, hits 0, size 161.
* evicted: age 11,863, res 11,863, hits 0, size 141; it was requested again 141,746 requests later. Also in the sample, never requested again: age 3,109, res 3,109, hits 0, size 157.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
