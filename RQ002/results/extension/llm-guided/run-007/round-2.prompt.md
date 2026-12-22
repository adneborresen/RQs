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
| 13 | 38.58 | 71.17 | 86.32 | 2.34 | 19.66 | 29.96 | 15.02 | 49.77 | 46.29 | 26.68 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 16 | 38.97 | 70.61 | 87.19 | 2.34 | 18.90 | 30.48 | 14.62 | 50.12 | 50.76 | 25.71 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 3000)); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 39.07 | 70.94 | 87.35 | 2.35 | 20.05 | 31.01 | 15.06 | 50.66 | 47.02 | 27.20 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: hits / 2; start: 0; ghosts: 0` |
| 15 | 39.09 | 71.20 | 86.80 | 2.33 | 19.96 | 29.51 | 14.93 | 49.91 | 51.50 | 25.64 | `priority: clock + (hits + 0.3 + 3000 / (gap + 3000)) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 11 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 14 | 40.45 | 71.26 | 87.51 | 2.35 | 26.87 | 32.25 | 15.15 | 50.34 | 51.02 | 27.26 | `priority: if(hit, prev, clock + (hits + (res > 0) + 0.3) * 1000000 / (size + 40)); renew: hits / 2; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 10 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.20; better on H, I, F | mean 38.94 | A -0.01, B -0.30, C -0.02, D +0.69, E -0.96, F -0.12, G -0.30, H +2.26, I -0.57 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 37.60; better on E, G, I | mean 39.12 | A +0.22, B -0.82, C -0.03, D +2.18, E -1.17, F +0.10, G -1.23, H +3.48, I -0.48 |
| 12 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: hits / 2; start: 0; ghosts: 0` | mean 38.50; better on E, D, F | mean 39.07 | A +0.14, B -0.08, C -0.00, D +1.24, E +0.51, F +0.43, G -0.33, H -1.45, I +1.36 |
| 13 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` | mean 37.70; better on E, G, B | mean 38.58 | A +0.37, B -1.11, C -0.02, D +0.85, E -0.54, F +0.39, G -1.22, H -2.17, I +0.84 |
| 14 | `priority: if(hit, prev, clock + (hits + (res > 0) + 0.3) * 1000000 / (size + 40)); renew: hits / 2; start: 0; ghosts: 0` | mean 38.60; better on E, G, B | mean 40.45 | A +0.46, B +0.08, C -0.01, D +8.07, E +1.74, F +0.52, G -0.65, H +2.56, I +1.42 |
| 15 | `priority: clock + (hits + 0.3 + 3000 / (gap + 3000)) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 37.80; better on G, E, I | mean 39.09 | A +0.40, B -0.64, C -0.02, D +1.16, E -0.99, F +0.31, G -1.09, H +3.04, I -0.20 |
| 16 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 3000)); renew: -1; start: 0; ghosts: 0` | mean 38.40; better on G, H, B | mean 38.97 | A -0.19, B -0.24, C -0.02, D +0.09, E -0.02, F -0.01, G -0.88, H +2.30, I -0.13 |

## Where policy 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.62% | 1% | 0% | age 140,932, res 140,932, hits 0, size 50 | age 51,974, res 52,187, hits 1, size 86 |
| B | 85.79% | 35% | 25% | age 7,554, res 7,554, hits 0, size 140 | age 5,806, res 5,885, hits 0, size 161 |
| C | 2.31% | 10% | 9% | age 9,339, res 9,339, hits 0, size 94 | age 5,321, res 5,392, hits 0, size 94 |
| D | 14.51% | 25% | 3% | age 995, res 998, hits 0, size 713 | age 9,296, res 15,233, hits 4, size 956 |
| E | 27.87% | 56% | 16% | age 6,222, res 6,226, hits 0, size 184 | age 20,358, res 23,546, hits 2, size 262 |
| F | 11.47% | 60% | 7% | age 20,468, res 20,662, hits 1, size 554 | age 3,952, res 4,579, hits 1, size 810 |
| G | 49.48% | 51% | 25% | age 48,238, res 48,238, hits 0, size 43 | age 25,814, res 26,672, hits 0, size 103 |
| H | 39.64% | 87% | 5% | age 28,208, res 28,215, hits 0, size 44 | age 74,240, res 121,854, hits 3, size 95 |
| I | 22.28% | 90% | 5% | age 821, res 821, hits 0, size 102 | age 904, res 1,080, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 29,214, res 29,224, hits 1, size 161; it was requested again 152,546 requests later. Also in the sample, never requested again: age 5,924, res 5,982, hits 1, size 170.
* evicted: age 6,423, res 6,423, hits 0, size 164; it was requested again 375,279 requests later. Also in the sample, never requested again: age 4,136, res 4,136, hits 0, size 167.
* evicted: age 7,582, res 7,582, hits 0, size 136; it was requested again 157,608 requests later. Also in the sample, never requested again: age 3,129, res 3,129, hits 0, size 165.
* evicted: age 7,402, res 7,402, hits 0, size 136; it was requested again 359,644 requests later. Also in the sample, never requested again: age 2,955, res 2,955, hits 0, size 179.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
