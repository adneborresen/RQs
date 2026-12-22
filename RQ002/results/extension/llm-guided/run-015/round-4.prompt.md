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
| 28 | 38.25 | 70.80 | 86.93 | 2.35 | 16.29 | 29.99 | 14.94 | 50.93 | 45.30 | 26.76 | `priority: clock + (1 + hits * 25 / (hits + 25)) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 2` |
| 25 | 38.28 | 70.81 | 86.79 | 2.35 | 17.44 | 29.79 | 14.67 | 50.70 | 46.06 | 25.90 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 2` |
| 27 | 38.37 | 70.69 | 87.45 | 2.36 | 16.16 | 29.65 | 14.71 | 51.38 | 46.96 | 25.93 | `priority: clock + min(hits * 1000000 / (size + 40), 2 * (res + away) * clock / now) + 1500000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` |
| 29 | 38.37 | 70.92 | 86.35 | 2.34 | 18.13 | 29.78 | 14.75 | 50.73 | 46.07 | 26.24 | `priority: clock + (hits + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 38.38 | 70.79 | 87.15 | 2.35 | 17.54 | 29.92 | 14.57 | 50.72 | 46.80 | 25.57 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` |
| 26 | 38.40 | 70.78 | 87.45 | 2.36 | 16.17 | 30.45 | 14.69 | 51.39 | 45.96 | 26.35 | `priority: clock + (hits + 2) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 2` |
| 31 | 38.51 | 70.79 | 87.33 | 2.36 | 16.21 | 30.65 | 15.04 | 51.29 | 45.53 | 27.41 | `priority: clock + (min(hits, 6) + 1.5) * 1000000 / (size + 40); renew: if(hits > 6, hits / 4, -1); start: if(away, min(past, 3) + 1, 0); ghosts: 2` |
| 30 | 38.58 | 70.81 | 87.40 | 2.35 | 17.72 | 30.34 | 14.58 | 51.05 | 47.06 | 25.89 | `priority: clock + 0.5 * (prev - clock) + (hits / 2 + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` |
| 19 | 38.66 | 71.02 | 86.77 | 2.35 | 18.41 | 30.26 | 15.46 | 50.24 | 46.27 | 27.17 | `priority: clock + 0.9 * (prev - clock) + (0.3 + (away > 0) + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 17 | 38.69 | 70.80 | 87.35 | 2.36 | 17.90 | 30.57 | 14.79 | 51.08 | 47.36 | 26.02 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 23 | 38.72 | 70.82 | 87.28 | 2.36 | 16.24 | 31.15 | 15.49 | 51.52 | 45.39 | 28.27 | `priority: clock + (min(hits, 6) + 1 + 2 * (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 2` |
| 21 | 38.75 | 70.91 | 87.15 | 2.35 | 18.51 | 30.76 | 15.11 | 50.66 | 46.09 | 27.22 | `priority: clock + 0.8 * (prev - clock) + (min(hits, 4) / 2 + 0.5 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.78 | 70.81 | 87.15 | 2.35 | 18.05 | 30.43 | 15.02 | 50.97 | 48.23 | 25.99 | `priority: clock + (hits + 0.8 + (away > 0) * 30000 / (away + 10000)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 13 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3 + (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 22 | 38.82 | 70.84 | 87.48 | 2.36 | 17.92 | 30.74 | 14.88 | 51.34 | 47.51 | 26.30 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: if((gap * hits) < (res - gap), hits / 2, -1); start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 20 | 38.87 | 70.93 | 87.19 | 2.35 | 18.06 | 31.48 | 15.36 | 50.56 | 46.20 | 27.71 | `priority: clock + 0.95 * (prev - clock) + (hit + 0.7 + 1.5 * (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 11 | 39.02 | 71.39 | 86.10 | 2.33 | 21.55 | 29.82 | 14.90 | 50.21 | 48.75 | 26.11 | `priority: clock + (hits + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 32 | 39.03 | 70.79 | 87.25 | 2.34 | 19.87 | 29.47 | 14.50 | 51.09 | 50.53 | 25.40 | `priority: clock + (hits + 1.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 14 | 39.09 | 71.06 | 87.41 | 2.35 | 20.25 | 30.54 | 15.32 | 50.53 | 47.06 | 27.32 | `priority: clock + min(hits + 0.3, 4) * 1000000 / (size + 48); renew: if((gap * hits) < (3 * (res - gap)), hits, -1); start: 0; ghosts: 0` |
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.18 | 71.07 | 87.15 | 2.35 | 21.22 | 30.48 | 15.24 | 50.40 | 47.64 | 27.10 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.47 | 71.14 | 87.37 | 2.35 | 22.38 | 31.30 | 15.26 | 50.18 | 47.89 | 27.36 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 15 | 39.60 | 70.63 | 87.21 | 2.33 | 22.42 | 30.33 | 14.70 | 50.49 | 52.77 | 25.49 | `priority: clock + (hits + 0.5) * 1000000 / (size + 150); renew: -1; start: 0; ghosts: 0` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 2` | mean 38.05; better on D, H, B | mean 38.28 | A +0.02, B -0.36, C -0.00, D -0.10, E -0.12, F +0.11, G -0.01, H -0.74, I +0.33 |
| 26 | `priority: clock + (hits + 2) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 2` | mean 38.15; better on D, H | mean 38.40 | A -0.01, B +0.30, C +0.01, D -1.36, E +0.54, F +0.13, G +0.67, H -0.84, I +0.77 |
| 27 | `priority: clock + min(hits * 1000000 / (size + 40), 2 * (res + away) * clock / now) + 1500000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` | mean 38.35; better on H, D, E | mean 38.37 | A -0.10, B +0.30, C +0.01, D -1.38, E -0.26, F +0.14, G +0.66, H +0.16, I +0.36 |
| 28 | `priority: clock + (1 + hits * 25 / (hits + 25)) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 2` | mean 38.15; better on D, H, E | mean 38.25 | A +0.01, B -0.21, C +0.00, D -1.25, E +0.07, F +0.37, G +0.21, H -1.50, I +1.18 |
| 29 | `priority: clock + (hits + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 2, 0); ghosts: 3` | mean 38.25; better on B, G, E | mean 38.37 | A +0.13, B -0.80, C -0.01, D +0.59, E -0.13, F +0.18, G +0.02, H -0.73, I +0.67 |
| 30 | `priority: clock + 0.5 * (prev - clock) + (hits / 2 + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` | mean 38.20; better on H, D, G | mean 38.58 | A +0.02, B +0.25, C +0.00, D +0.19, E +0.43, F +0.01, G +0.33, H +0.25, I +0.32 |
| 31 | `priority: clock + (min(hits, 6) + 1.5) * 1000000 / (size + 40); renew: if(hits > 6, hits / 4, -1); start: if(away, min(past, 3) + 1, 0); ghosts: 2` | mean 38.25; better on I, F, E | mean 38.51 | A -0.03, B +0.06, C -0.00, D -0.03, E -0.50, F -0.45, G -0.23, H +0.14, I -0.86 |
| 32 | `priority: clock + (hits + 1.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.10; better on E, G, D | mean 39.03 | A +0.00, B +0.11, C -0.01, D +2.33, E -0.45, F -0.07, G +0.38, H +3.73, I -0.18 |

## Where policy 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 270,305, res 270,305, hits 0, size 50 | age 115,356, res 115,356, hits 1, size 86 |
| B | 86.44% | 36% | 25% | age 11,514, res 11,514, hits 0, size 139 | age 5,756, res 5,851, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,050, res 12,050, hits 0, size 94 | age 5,948, res 6,012, hits 0, size 94 |
| D | 12.23% | 11% | 0% | age 11,128, res 11,262, hits 1, size 702 | age 8,313, res 14,069, hits 6, size 931 |
| E | 27.92% | 56% | 16% | age 15,001, res 15,078, hits 0, size 187 | age 6,432, res 6,848, hits 1, size 283 |
| F | 11.35% | 60% | 9% | age 21,364, res 23,389, hits 1, size 562 | age 3,465, res 4,068, hits 0, size 809 |
| G | 50.53% | 52% | 25% | age 64,054, res 64,066, hits 0, size 43 | age 25,562, res 26,010, hits 0, size 62 |
| H | 38.23% | 86% | 4% | age 70,510, res 70,556, hits 2, size 44 | age 57,917, res 84,426, hits 4, size 44 |
| I | 22.13% | 90% | 6% | age 1,485, res 1,498, hits 0, size 102 | age 582, res 660, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,963, res 9,963, hits 0, size 164; it was requested again 5,882 requests later. Also in the sample, never requested again: age 316, res 316, hits 0, size 171.
* evicted: age 10,715, res 10,715, hits 0, size 150; it was requested again 204,010 requests later. Also in the sample, never requested again: age 2,870, res 2,870, hits 0, size 151.
* evicted: age 9,776, res 9,776, hits 0, size 165; it was requested again 32,985 requests later. Also in the sample, never requested again: age 14,921, res 14,933, hits 1, size 176.
* evicted: age 11,743, res 11,743, hits 0, size 131; it was requested again 577,935 requests later. Also in the sample, never requested again: age 8,622, res 8,622, hits 0, size 163.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
