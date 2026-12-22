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
| 16 | 38.34 | 70.82 | 87.04 | 2.35 | 17.14 | 29.47 | 14.70 | 50.47 | 47.11 | 25.97 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 11 | 38.56 | 70.77 | 87.58 | 2.36 | 16.33 | 30.98 | 15.03 | 51.25 | 45.36 | 27.35 | `priority: clock + (hits + 1) / (hits + 12) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on B, G | mean 38.94 | A -0.01, B -0.30, C -0.02, D +0.69, E -0.96, F -0.12, G -0.30, H +2.26, I -0.57 |
| 10 | `priority: clock + (hits + 0.4) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.00; better on B, G, E | mean 39.27 | A +0.18, B -0.91, C -0.02, D +2.88, E -1.29, F +0.10, G -0.81, H +3.70, I -0.21 |
| 11 | `priority: clock + (hits + 1) / (hits + 12) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, I | mean 38.56 | A -0.03, B +0.15, C +0.00, D -2.48, E +0.48, F +0.41, G +0.26, H -3.10, I +1.52 |
| 12 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, F | mean 39.15 | A -0.01, B +0.46, C +0.01, D -2.32, E +2.07, F +0.98, G +0.68, H -2.94, I +3.62 |
| 13 | `priority: clock + 0.9 * (prev - clock) + if(away, 3, 1) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` | mean 38.20; better on B, G, E | mean 38.95 | A -0.02, B +0.12, C +0.01, D -3.19, E +1.46, F +1.20, G +0.21, H -2.33, I +3.24 |
| 14 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(hits * gap < res, hits - 1, -1); start: 0; ghosts: 0` | mean 38.80; better on D, H | mean 38.99 | A +0.05, B +0.13, C +0.00, D +0.05, E +0.23, F +0.25, G +0.11, H -0.18, I +0.43 |
| 15 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits / 3; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on E, B, I | mean 39.24 | A -0.02, B +0.26, C +0.01, D -2.83, E +2.15, F +1.34, G +0.52, H -1.65, I +3.59 |
| 16 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 37.90; better on B, E, G | mean 38.34 | A +0.02, B -0.39, C -0.01, D -1.67, E -1.04, F +0.07, G -0.52, H -1.35, I +0.13 |

## Where policy 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.46% | 0% | 0% | age 253,237, res 253,237, hits 0, size 50 | age 89,066, res 89,066, hits 0, size 50 |
| B | 86.55% | 36% | 25% | age 11,700, res 11,700, hits 0, size 140 | age 6,252, res 6,348, hits 0, size 159 |
| C | 2.31% | 10% | 9% | age 12,348, res 12,348, hits 0, size 94 | age 6,094, res 6,160, hits 0, size 94 |
| D | 12.30% | 11% | 1% | age 4,487, res 4,530, hits 0, size 702 | age 7,742, res 13,808, hits 6, size 982 |
| E | 27.38% | 55% | 17% | age 13,158, res 13,176, hits 0, size 184 | age 6,986, res 7,681, hits 1, size 278 |
| F | 11.07% | 59% | 9% | age 15,144, res 16,326, hits 1, size 538 | age 3,786, res 4,464, hits 0, size 798 |
| G | 50.43% | 52% | 26% | age 73,014, res 73,014, hits 0, size 43 | age 27,843, res 28,683, hits 0, size 62 |
| H | 42.87% | 86% | 10% | age 42,462, res 42,470, hits 0, size 44 | age 28,561, res 34,185, hits 2, size 68 |
| I | 21.26% | 89% | 6% | age 1,378, res 1,382, hits 0, size 102 | age 634, res 715, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,903, res 9,903, hits 0, size 169; it was requested again 74,113 requests later. Also in the sample, never requested again: age 5,619, res 5,619, hits 0, size 175.
* evicted: age 26,245, res 26,246, hits 1, size 156; it was requested again 306,864 requests later. Also in the sample, never requested again: age 7,867, res 7,867, hits 0, size 169.
* evicted: age 10,866, res 10,866, hits 0, size 149; it was requested again 1,275,688 requests later. Also in the sample, never requested again: age 10,149, res 10,149, hits 0, size 156.
* evicted: age 11,752, res 11,752, hits 0, size 136; it was requested again 175,597 requests later. Also in the sample, never requested again: age 295, res 295, hits 0, size 153.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
