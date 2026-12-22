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
| 30 | 38.41 | 70.79 | 87.26 | 2.35 | 16.63 | 30.29 | 14.72 | 51.21 | 46.21 | 26.24 | `priority: clock + (hits + min(hits, 3) + 2) * 500000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` |
| 27 | 38.46 | 70.50 | 87.14 | 2.34 | 16.66 | 30.50 | 14.69 | 50.97 | 47.28 | 26.08 | `priority: clock + (hits + 0.6 + min(size, 600) / 400) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` |
| 28 | 38.53 | 70.75 | 87.57 | 2.35 | 16.88 | 30.34 | 14.69 | 51.57 | 46.91 | 25.72 | `priority: clock + (hits + 2) * 1000000 / (size + 48); renew: -1; start: past * 30000 / (away + 30000) + (away > 0); ghosts: 2` |
| 25 | 38.55 | 70.75 | 87.57 | 2.36 | 16.30 | 30.60 | 14.69 | 51.55 | 46.73 | 26.39 | `priority: clock + (hits + 2) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 38.58 | 70.80 | 87.19 | 2.35 | 17.94 | 30.14 | 14.60 | 51.11 | 47.17 | 25.89 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` |
| 32 | 38.62 | 70.58 | 87.31 | 2.34 | 17.69 | 30.17 | 14.65 | 51.21 | 48.01 | 25.62 | `priority: clock + (hits + 1 + min(size, 500) / 500) * 1000000 / (size + 48); renew: -1; start: past * 50000 / (away + 50000) + (away > 0); ghosts: 2` |
| 31 | 38.66 | 70.75 | 87.71 | 2.36 | 16.25 | 30.95 | 14.83 | 51.79 | 46.78 | 26.53 | `priority: clock + (hits + 2) * 1000000000 / ((res + 400000) * (size + 52)); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` |
| 17 | 38.67 | 70.74 | 87.67 | 2.36 | 16.83 | 31.01 | 14.74 | 51.41 | 46.92 | 26.36 | `priority: clock + (hits + 2) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 26 | 38.68 | 70.79 | 87.19 | 2.34 | 18.81 | 29.94 | 14.64 | 51.14 | 47.82 | 25.46 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 30000 / (away + 30000) + (away > 0); ghosts: 2` |
| 22 | 38.70 | 70.77 | 87.47 | 2.35 | 17.27 | 31.09 | 14.98 | 51.42 | 47.07 | 25.91 | `priority: clock + (hits + 1) * 1000000000 / ((res + 100000) * (size + 48)); renew: -1; start: min(past, 3) + (away > 0); ghosts: 1` |
| 24 | 38.73 | 70.73 | 87.33 | 2.36 | 18.26 | 30.64 | 14.68 | 51.16 | 47.09 | 26.29 | `priority: clock + (hits + 2) * 1000000 / (size + 56); renew: if(hits > 3, hits * 0.5, -1); start: past + (away > 0); ghosts: 2` |
| 18 | 38.79 | 70.77 | 87.08 | 2.35 | 19.61 | 30.22 | 14.56 | 50.64 | 48.33 | 25.57 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(hits > 3, hits * 0.5, -1); start: past + (away > 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past + (away > 0); ghosts: 1` |
| 15 | 38.99 | 71.02 | 86.35 | 2.33 | 21.64 | 29.99 | 14.77 | 49.93 | 49.16 | 25.74 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: if(hits > 3, hits * 0.5, -1); start: past + (away > 0); ghosts: 2` |
| 20 | 38.99 | 70.80 | 87.66 | 2.36 | 18.62 | 31.33 | 14.89 | 51.54 | 47.66 | 26.07 | `priority: clock + (hits + 1) * 1000000000 / ((res + 200000) * (size + 44)); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.00 | 70.90 | 87.47 | 2.35 | 19.42 | 30.59 | 14.85 | 50.90 | 48.40 | 26.16 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(gap * hits < res * 2, hits - 1, -1); start: 0; ghosts: 0` |
| 23 | 39.04 | 70.82 | 87.09 | 2.35 | 17.80 | 31.88 | 15.79 | 50.45 | 47.24 | 27.93 | `priority: if(hit, prev + 500000 / (size + 48), clock + (hits + 1) * 1000000 / (size + 48)); renew: hits * 0.5; start: if(away, 2, 0); ghosts: 1` |
| 13 | 39.06 | 70.77 | 87.20 | 2.36 | 17.15 | 31.88 | 15.98 | 50.59 | 47.36 | 28.29 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 48)); renew: hits * 0.5; start: if(away, 2, 0); ghosts: 1` |
| 21 | 39.19 | 70.92 | 87.53 | 2.36 | 19.40 | 31.56 | 15.13 | 50.87 | 47.23 | 27.72 | `priority: min(prev + (hit + 1) * 1000000 / (size + 36), clock + 24 * 1000000 / (size + 36)); renew: -1; start: 0; ghosts: 0` |
| 29 | 39.20 | 70.76 | 87.41 | 2.34 | 19.98 | 29.73 | 14.59 | 51.38 | 51.08 | 25.55 | `priority: clock + (hits * 100000 / (gap + 100000) + 1.5) * 1000000 / (size + 52); renew: -1; start: past + (away > 0); ghosts: 2` |
| 14 | 39.41 | 70.80 | 88.10 | 2.36 | 17.45 | 33.25 | 15.64 | 52.26 | 47.79 | 27.08 | `priority: clock + (hits + 1) * 1000000000 / ((res + 20000) * (size + 44)); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.58 | 70.95 | 87.32 | 2.35 | 22.99 | 30.86 | 14.72 | 50.60 | 50.46 | 25.96 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |
| 11 | 39.61 | 70.99 | 86.20 | 2.33 | 22.65 | 29.45 | 15.11 | 50.54 | 52.88 | 26.30 | `priority: clock + (hits + 0.3) * 1000000 / (size + 72); renew: -1; start: past + (away > 0); ghosts: 4` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 2) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` | mean 38.53; better on D, H | mean 38.55 | A -0.04, B +0.38, C +0.01, D -1.64, E +0.46, F +0.09, G +0.44, H -0.43, I +0.49 |
| 26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 30000 / (away + 30000) + (away > 0); ghosts: 2` | mean 38.50; better on E, I, F | mean 38.68 | A -0.00, B -0.00, C -0.01, D +0.86, E -0.20, F +0.04, G +0.02, H +0.66, I -0.43 |
| 27 | `priority: clock + (hits + 0.6 + min(size, 600) / 400) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` | mean 38.50; better on D, B, G | mean 38.46 | A -0.29, B -0.05, C -0.02, D -1.28, E +0.36, F +0.08, G -0.14, H +0.12, I +0.19 |
| 28 | `priority: clock + (hits + 2) * 1000000 / (size + 48); renew: -1; start: past * 30000 / (away + 30000) + (away > 0); ghosts: 2` | mean 38.48; better on D, H | mean 38.53 | A -0.04, B +0.37, C -0.00, D -1.07, E +0.20, F +0.09, G +0.45, H -0.26, I -0.18 |
| 29 | `priority: clock + (hits * 100000 / (gap + 100000) + 1.5) * 1000000 / (size + 52); renew: -1; start: past + (away > 0); ghosts: 2` | mean 38.55; better on H, E, I | mean 39.20 | A -0.04, B +0.22, C -0.01, D +2.04, E -0.41, F -0.02, G +0.27, H +3.91, I -0.34 |
| 30 | `priority: clock + (hits + min(hits, 3) + 2) * 500000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` | mean 38.60; better on D, H | mean 38.41 | A -0.01, B +0.07, C +0.00, D -1.31, E +0.15, F +0.12, G +0.10, H -0.96, I +0.35 |
| 31 | `priority: clock + (hits + 2) * 1000000000 / ((res + 400000) * (size + 52)); renew: -1; start: past * 0.5 + (away > 0); ghosts: 2` | mean 38.58; better on E, F | mean 38.66 | A -0.02, B +0.24, C +0.01, D -1.03, E -0.14, F -0.15, G +0.36, H -0.28, I +0.62 |
| 32 | `priority: clock + (hits + 1 + min(size, 500) / 500) * 1000000 / (size + 48); renew: -1; start: past * 50000 / (away + 50000) + (away > 0); ghosts: 2` | mean 38.45; better on D, E, I | mean 38.62 | A -0.21, B +0.12, C -0.01, D -0.26, E +0.03, F +0.04, G +0.10, H +0.85, I -0.28 |

## Where policy 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 262,072, res 262,072, hits 0, size 50 | age 87,694, res 87,694, hits 0, size 86 |
| B | 86.81% | 36% | 25% | age 11,984, res 11,984, hits 0, size 140 | age 6,084, res 6,162, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 12,128, res 12,128, hits 0, size 94 | age 5,750, res 5,808, hits 0, size 94 |
| D | 12.58% | 13% | 1% | age 9,177, res 9,298, hits 1, size 703 | age 8,182, res 14,856, hits 6, size 991 |
| E | 28.29% | 57% | 19% | age 15,054, res 15,086, hits 0, size 186 | age 10,449, res 11,412, hits 2, size 274 |
| F | 11.26% | 59% | 9% | age 15,886, res 17,022, hits 1, size 564 | age 3,722, res 4,320, hits 0, size 812 |
| G | 50.82% | 52% | 26% | age 68,688, res 68,690, hits 0, size 43 | age 26,178, res 26,878, hits 0, size 62 |
| H | 40.37% | 87% | 9% | age 158,869, res 158,890, hits 1, size 44 | age 60,586, res 77,324, hits 2, size 44 |
| I | 21.63% | 89% | 6% | age 1,453, res 1,461, hits 0, size 102 | age 538, res 606, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,819, res 11,819, hits 0, size 139; it was requested again 14,158 requests later. Also in the sample, never requested again: age 10,961, res 10,961, hits 0, size 142.
* evicted: age 12,041, res 12,041, hits 0, size 135; it was requested again 346,232 requests later. Also in the sample, never requested again: age 8,888, res 8,888, hits 0, size 153.
* evicted: age 10,158, res 10,158, hits 0, size 165; it was requested again 543,029 requests later. Also in the sample, never requested again: age 5,448, res 5,448, hits 0, size 168.
* evicted: age 10,892, res 10,892, hits 0, size 155; it was requested again 155,604 requests later. Also in the sample, never requested again: age 8,474, res 8,474, hits 0, size 164.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
