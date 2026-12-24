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
| 10 | 38.52 | 71.03 | 86.38 | 2.33 | 19.43 | 29.54 | 14.71 | 50.00 | 47.54 | 25.71 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: min(past, 3) + (away > 0); ghosts: 2` |
| 9 | 38.52 | 70.76 | 87.21 | 2.35 | 17.77 | 30.09 | 14.62 | 50.88 | 47.29 | 25.70 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 14 | 38.83 | 70.79 | 87.63 | 2.37 | 16.36 | 31.49 | 15.54 | 51.41 | 45.48 | 28.43 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 48); renew: if(gap * (hits + 1) < 1.5 * res, hits - 1, -1); start: 0; ghosts: 0` |
| 15 | 38.84 | 70.81 | 87.20 | 2.35 | 17.87 | 31.01 | 15.34 | 50.62 | 46.81 | 27.55 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 15) * 0.5; start: min(past, 3) + (away > 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.08 | 70.89 | 87.57 | 2.36 | 18.18 | 31.84 | 15.34 | 50.97 | 46.41 | 28.20 | `priority: clock + 0.9 * (prev - clock) + (1 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.27 | 70.84 | 87.84 | 2.36 | 18.15 | 32.12 | 15.25 | 51.49 | 46.73 | 28.65 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 15) * 0.5; start: 0; ghosts: 0` |
| 16 | 39.93 | 72.69 | 87.45 | 2.36 | 20.38 | 30.74 | 14.66 | 50.98 | 54.17 | 25.92 | `priority: clock + (hits + 1) * 1000000000 / ((size + 40) * (size + 1000)); renew: -1; start: 0; ghosts: 0` |
| 11 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.50; better on B, G, E | mean 38.52 | A -0.04, B -0.22, C -0.00, D -1.04, E -0.41, F -0.01, G -0.12, H -1.17, I -0.14 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: min(past, 3) + (away > 0); ghosts: 2` | mean 38.30; better on B, G, E | mean 38.52 | A +0.22, B -1.05, C -0.03, D +0.63, E -0.96, F +0.09, G -1.00, H -0.92, I -0.13 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on G, B, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 12 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 15) * 0.5; start: 0; ghosts: 0` | mean 38.50; better on E, I, F | mean 39.27 | A +0.04, B +0.41, C +0.00, D -0.66, E +1.62, F +0.62, G +0.50, H -1.74, I +2.81 |
| 13 | `priority: clock + 0.9 * (prev - clock) + (1 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, D, I | mean 39.08 | A +0.09, B +0.13, C +0.00, D -0.63, E +1.33, F +0.71, G -0.03, H -2.05, I +2.36 |
| 14 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 48); renew: if(gap * (hits + 1) < 1.5 * res, hits - 1, -1); start: 0; ghosts: 0` | mean 38.80; better on E, D, F | mean 38.83 | A -0.01, B +0.20, C +0.01, D -2.44, E +0.98, F +0.91, G +0.42, H -2.99, I +2.59 |
| 15 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 15) * 0.5; start: min(past, 3) + (away > 0); ghosts: 1` | mean 38.20; better on B, G, E | mean 38.84 | A +0.01, B -0.24, C -0.00, D -0.94, E +0.51, F +0.72, G -0.37, H -1.65, I +1.71 |
| 16 | `priority: clock + (hits + 1) * 1000000000 / ((size + 40) * (size + 1000)); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on H, D, F | mean 39.93 | A +1.89, B +0.02, C +0.00, D +1.58, E +0.24, F +0.03, G -0.01, H +5.71, I +0.08 |

## Where policy 10 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.56% | 0% | 0% | age 160,198, res 160,198, hits 0, size 50 | age 95,345, res 95,345, hits 1, size 86 |
| B | 85.86% | 35% | 25% | age 8,033, res 8,033, hits 0, size 140 | age 6,048, res 6,126, hits 0, size 161 |
| C | 2.31% | 10% | 9% | age 9,760, res 9,760, hits 0, size 94 | age 5,212, res 5,320, hits 0, size 94 |
| D | 14.06% | 23% | 2% | age 1,024, res 1,031, hits 0, size 714 | age 10,510, res 18,019, hits 8, size 1,018 |
| E | 27.49% | 55% | 18% | age 4,424, res 4,424, hits 0, size 178 | age 109,362, res 131,977, hits 53, size 260 |
| F | 11.22% | 59% | 7% | age 13,624, res 14,240, hits 1, size 543 | age 3,694, res 4,346, hits 1, size 807 |
| G | 49.71% | 51% | 26% | age 49,864, res 49,864, hits 0, size 43 | age 25,361, res 25,908, hits 0, size 105 |
| H | 41.68% | 87% | 8% | age 21,510, res 21,518, hits 0, size 44 | age 60,868, res 120,077, hits 7, size 114 |
| I | 21.26% | 89% | 3% | age 493, res 493, hits 0, size 102 | age 440, res 513, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 6,459, res 6,459, hits 0, size 177; it was requested again 276,785 requests later. Also in the sample, never requested again: age 359, res 359, hits 0, size 186.
* evicted: age 9,962, res 9,962, hits 0, size 99; it was requested again 185,848 requests later. Also in the sample, never requested again: age 2,592, res 2,592, hits 0, size 154.
* evicted: age 7,408, res 7,408, hits 0, size 154; it was requested again 178,722 requests later. Also in the sample, never requested again: age 2,131, res 2,131, hits 0, size 164.
* evicted: age 7,589, res 7,589, hits 0, size 142; it was requested again 236,049 requests later. Also in the sample, never requested again: age 3,661, res 3,661, hits 0, size 161.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
