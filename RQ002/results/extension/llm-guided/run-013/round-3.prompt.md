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
| 22 | 38.43 | 70.84 | 86.74 | 2.34 | 17.47 | 29.80 | 14.69 | 51.06 | 46.86 | 26.11 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 19 | 38.46 | 70.85 | 87.39 | 2.36 | 16.01 | 30.57 | 14.97 | 51.55 | 45.10 | 27.38 | `priority: clock + (hits * 12 / (hits + 12) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 24 | 38.55 | 70.95 | 86.45 | 2.34 | 18.38 | 29.94 | 14.71 | 51.03 | 46.71 | 26.47 | `priority: clock + (hits + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2, 0); ghosts: 4` |
| 20 | 38.61 | 70.83 | 87.28 | 2.36 | 17.74 | 29.60 | 14.71 | 51.43 | 47.32 | 26.26 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 8 * (res + away) * clock / now); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 38.64 | 70.95 | 87.20 | 2.35 | 18.52 | 30.14 | 14.81 | 51.18 | 45.72 | 26.90 | `priority: clock + (prev - clock) * 0.5 + (min(hits, 8) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 17 | 38.68 | 70.87 | 87.23 | 2.35 | 18.12 | 30.24 | 14.63 | 51.31 | 47.16 | 26.17 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 23 | 38.77 | 70.66 | 87.22 | 2.34 | 17.99 | 30.29 | 14.69 | 51.23 | 48.35 | 26.12 | `priority: clock + (hits + 1) * 1000000 / (size + 100); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 11 | 38.83 | 71.11 | 86.50 | 2.33 | 20.37 | 29.84 | 14.70 | 50.57 | 48.09 | 25.96 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 18 | 39.10 | 70.83 | 87.02 | 2.34 | 20.56 | 29.33 | 14.52 | 50.84 | 51.06 | 25.40 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.29 | 71.24 | 86.71 | 2.34 | 20.97 | 32.09 | 15.26 | 50.43 | 47.18 | 27.34 | `priority: prev + if(hit + away, 1.3, 0.25) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 2` |
| 12 | 39.58 | 70.95 | 87.32 | 2.35 | 22.99 | 30.86 | 14.72 | 50.60 | 50.46 | 25.96 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 40.06 | 71.06 | 87.44 | 2.34 | 25.74 | 30.88 | 14.79 | 50.58 | 51.85 | 25.88 | `priority: clock + (min(hits, res / gap) + 0.3) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` |
| 14 | 40.24 | 71.13 | 87.41 | 2.33 | 26.23 | 30.33 | 14.77 | 50.32 | 53.80 | 25.81 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: if(gap * hits < res, hits * 0.5, -1); start: 0; ghosts: 0` |
| 13 | 40.32 | 71.18 | 87.36 | 2.35 | 26.66 | 32.16 | 15.04 | 50.11 | 51.17 | 26.83 | `priority: prev + (hit + 0.3) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` | mean 38.50; better on D, H | mean 38.68 | A -0.25, B +0.73, C +0.02, D -2.25, E +0.40, F -0.07, G +0.74, H -0.93, I +0.21 |
| 18 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.50; better on D, H | mean 39.10 | A -0.20, B +0.41, C +0.00, D -0.42, E -0.01, F -0.20, G +1.07, H -0.88, I +0.04 |
| 19 | `priority: clock + (hits * 12 / (hits + 12) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` | mean 38.50; better on D, H, E | mean 38.46 | A -0.27, B +0.90, C +0.03, D -4.36, E +0.72, F +0.27, G +0.98, H -2.99, I +1.42 |
| 20 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 8 * (res + away) * clock / now); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` | mean 38.60; better on D, H, E | mean 38.61 | A -0.28, B +0.78, C +0.02, D -2.63, E -0.25, F +0.01, G +0.87, H -0.77, I +0.30 |
| 21 | `priority: clock + (prev - clock) * 0.5 + (min(hits, 8) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` | mean 38.70; better on H, D | mean 38.64 | A -0.16, B +0.70, C +0.02, D -1.85, E +0.30, F +0.11, G +0.61, H -2.37, I +0.94 |
| 22 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.60; better on D, H | mean 38.43 | A -0.28, B +0.24, C +0.00, D -2.90, E -0.05, F -0.01, G +0.49, H -1.24, I +0.15 |
| 23 | `priority: clock + (hits + 1) * 1000000 / (size + 100); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` | mean 38.80; better on B, G, H | mean 38.77 | A -0.14, B -0.21, C -0.01, D -0.81, E -0.21, F +0.06, G +0.24, H -0.11, I +0.28 |
| 24 | `priority: clock + (hits + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2, 0); ghosts: 4` | mean 38.60; better on H, D, B | mean 38.55 | A -0.16, B -0.04, C +0.00, D -1.99, E +0.10, F +0.01, G +0.47, H -1.39, I +0.51 |

## Where policy 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.46% | 0% | 0% | age 248,870, res 248,870, hits 0, size 68 | age 94,576, res 94,576, hits 0, size 86 |
| B | 86.25% | 35% | 25% | age 10,356, res 10,356, hits 0, size 140 | age 5,746, res 5,835, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,127, res 11,127, hits 0, size 94 | age 5,523, res 5,589, hits 0, size 94 |
| D | 12.44% | 12% | 1% | age 5,838, res 5,954, hits 0, size 704 | age 8,187, res 15,710, hits 8, size 1,131 |
| E | 27.78% | 56% | 17% | age 10,646, res 10,704, hits 0, size 179 | age 20,246, res 27,141, hits 29, size 266 |
| F | 11.02% | 58% | 8% | age 17,542, res 19,042, hits 1, size 537 | age 3,101, res 3,716, hits 0, size 798 |
| G | 50.69% | 52% | 25% | age 60,826, res 60,828, hits 0, size 43 | age 22,762, res 23,085, hits 0, size 67 |
| H | 40.93% | 87% | 9% | age 88,375, res 88,402, hits 1, size 44 | age 39,963, res 55,324, hits 3, size 68 |
| I | 21.65% | 89% | 4% | age 1,096, res 1,110, hits 0, size 102 | age 382, res 435, hits 2, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,951, res 9,951, hits 0, size 140; it was requested again 73,431 requests later. Also in the sample, never requested again: age 36,620, res 36,620, hits 3, size 152.
* evicted: age 19,149, res 19,150, hits 1, size 151; it was requested again 338,004 requests later. Also in the sample, never requested again: age 5,870, res 5,870, hits 0, size 172.
* evicted: age 21,807, res 21,808, hits 1, size 126; it was requested again 364,536 requests later. Also in the sample, never requested again: age 2,721, res 2,721, hits 0, size 131.
* evicted: age 19,276, res 19,276, hits 0, size 53; it was requested again 61,225 requests later. Also in the sample, never requested again: age 15,242, res 15,242, hits 0, size 53.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
