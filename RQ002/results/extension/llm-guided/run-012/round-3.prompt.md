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
| 17 | 38.23 | 70.83 | 87.12 | 2.35 | 16.83 | 30.00 | 14.84 | 50.64 | 45.07 | 26.38 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 23 | 38.29 | 71.90 | 87.05 | 2.35 | 17.32 | 29.36 | 14.61 | 50.43 | 45.63 | 25.97 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + size * size / 3000 + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 20 | 38.31 | 70.78 | 87.10 | 2.35 | 16.55 | 29.60 | 14.79 | 50.61 | 46.83 | 26.20 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 18 | 38.33 | 70.91 | 86.78 | 2.34 | 17.24 | 29.52 | 14.83 | 50.60 | 46.43 | 26.31 | `priority: clock + (hits + 0.4) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 38.34 | 70.82 | 87.04 | 2.35 | 17.14 | 29.47 | 14.70 | 50.47 | 47.11 | 25.97 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 24 | 38.42 | 70.80 | 87.20 | 2.35 | 16.53 | 30.50 | 15.07 | 50.78 | 45.48 | 27.04 | `priority: clock + (hits + 0.6) / (hits + 6) * 1000000 / (size + 40); renew: hits / 4 - 1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.42 | 70.88 | 86.46 | 2.35 | 16.93 | 30.11 | 15.25 | 51.02 | 45.32 | 27.49 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 3, 0); ghosts: 3` |
| 19 | 38.43 | 70.89 | 86.98 | 2.34 | 18.07 | 29.39 | 14.62 | 50.34 | 47.58 | 25.71 | `priority: clock + 0.4 * (prev - clock) + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 21 | 38.46 | 70.79 | 86.98 | 2.35 | 17.88 | 29.15 | 14.57 | 50.66 | 47.59 | 26.16 | `priority: max(prev, clock + (hits + 0.6) / (hits + 15) * gap / (gap + 200) * 1000000 / (size + 40)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 11 | 38.56 | 70.77 | 87.58 | 2.36 | 16.33 | 30.98 | 15.03 | 51.25 | 45.36 | 27.35 | `priority: clock + (hits + 1) / (hits + 12) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 13 | 38.95 | 70.78 | 87.55 | 2.37 | 15.62 | 31.96 | 15.82 | 51.20 | 46.13 | 29.08 | `priority: clock + 0.9 * (prev - clock) + if(away, 3, 1) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 14 | 38.99 | 70.85 | 87.56 | 2.36 | 18.85 | 30.73 | 14.87 | 51.10 | 48.28 | 26.26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(hits * gap < res, hits - 1, -1); start: 0; ghosts: 0` |
| 12 | 39.15 | 70.80 | 87.89 | 2.37 | 16.48 | 32.58 | 15.60 | 51.67 | 45.53 | 29.46 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 15 | 39.24 | 70.78 | 87.69 | 2.36 | 15.97 | 32.66 | 15.97 | 51.51 | 46.81 | 29.42 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits / 3; start: if(away, past + 1, 0); ghosts: 1` |
| 10 | 39.27 | 70.98 | 86.52 | 2.33 | 21.69 | 29.21 | 14.72 | 50.18 | 52.16 | 25.62 | `priority: clock + (hits + 0.4) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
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
| 17 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.15; better on D, H | mean 38.23 | A +0.01, B +0.08, C +0.00, D -0.30, E +0.53, F +0.14, G +0.17, H -2.04, I +0.41 |
| 18 | `priority: clock + (hits + 0.4) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.25; better on B, G, E | mean 38.33 | A +0.09, B -0.26, C -0.00, D +0.10, E +0.05, F +0.13, G +0.12, H -0.68, I +0.34 |
| 19 | `priority: clock + 0.4 * (prev - clock) + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on D, H | mean 38.43 | A +0.07, B -0.06, C -0.00, D +0.93, E -0.08, F -0.08, G -0.14, H +0.46, I -0.26 |
| 20 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.35; better on E, H, I | mean 38.31 | A -0.05, B +0.06, C +0.00, D -0.59, E +0.13, F +0.09, G +0.14, H -0.28, I +0.22 |
| 21 | `priority: max(prev, clock + (hits + 0.6) / (hits + 15) * gap / (gap + 200) * 1000000 / (size + 40)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.40; better on E, I, F | mean 38.46 | A -0.04, B -0.06, C +0.01, D +0.75, E -0.31, F -0.12, G +0.19, H +0.48, I +0.19 |
| 22 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 3, 0); ghosts: 3` | mean 38.45; better on B, G | mean 38.42 | A +0.05, B -0.58, C +0.00, D -0.20, E +0.65, F +0.56, G +0.55, H -1.79, I +1.52 |
| 23 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + size * size / 3000 + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.40; better on H, D | mean 38.29 | A +1.07, B +0.00, C +0.00, D +0.18, E -0.10, F -0.08, G -0.04, H -1.48, I -0.00 |
| 24 | `priority: clock + (hits + 0.6) / (hits + 6) * 1000000 / (size + 40); renew: hits / 4 - 1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.35; better on D, H, I | mean 38.42 | A -0.02, B +0.16, C +0.01, D -0.60, E +1.04, F +0.38, G +0.31, H -1.63, I +1.06 |

## Where policy 17 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.46% | 0% | 0% | age 252,686, res 252,686, hits 0, size 50 | age 141,554, res 141,554, hits 1, size 86 |
| B | 86.65% | 36% | 25% | age 11,814, res 11,814, hits 0, size 140 | age 6,470, res 6,588, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 12,374, res 12,374, hits 0, size 94 | age 6,223, res 6,249, hits 0, size 94 |
| D | 12.70% | 14% | 1% | age 4,678, res 4,710, hits 0, size 701 | age 9,079, res 15,633, hits 6, size 955 |
| E | 27.98% | 56% | 17% | age 15,706, res 15,726, hits 0, size 189 | age 7,866, res 8,480, hits 1, size 288 |
| F | 11.26% | 59% | 9% | age 17,190, res 18,184, hits 1, size 562 | age 4,034, res 4,665, hits 0, size 812 |
| G | 50.56% | 52% | 26% | age 73,982, res 73,982, hits 0, size 43 | age 27,395, res 28,273, hits 0, size 62 |
| H | 37.88% | 86% | 5% | age 95,980, res 95,994, hits 0, size 44 | age 64,212, res 87,240, hits 3, size 71 |
| I | 21.65% | 89% | 6% | age 1,689, res 1,694, hits 0, size 102 | age 764, res 867, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,895, res 12,895, hits 0, size 122; it was requested again 297,027 requests later. Also in the sample, never requested again: age 3,952, res 3,952, hits 0, size 165.
* evicted: age 59,405, res 59,409, hits 2, size 94; it was requested again 303,994 requests later. Also in the sample, never requested again: age 13,641, res 13,641, hits 0, size 113.
* evicted: age 10,700, res 10,700, hits 0, size 153; it was requested again 17,329 requests later. Also in the sample, never requested again: age 1,233, res 1,233, hits 0, size 176.
* evicted: age 10,419, res 10,419, hits 0, size 161; it was requested again 222,193 requests later. Also in the sample, never requested again: age 4,630, res 4,630, hits 0, size 174.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
