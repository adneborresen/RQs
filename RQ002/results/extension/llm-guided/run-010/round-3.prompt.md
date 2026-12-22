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
| 18 | 38.27 | 70.83 | 86.92 | 2.35 | 16.66 | 30.02 | 15.19 | 50.29 | 45.41 | 26.73 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 17 | 38.33 | 70.77 | 87.45 | 2.36 | 15.52 | 30.60 | 14.97 | 51.23 | 44.82 | 27.21 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 23 | 38.43 | 70.81 | 87.39 | 2.36 | 16.26 | 30.66 | 14.91 | 51.10 | 45.94 | 26.41 | `priority: clock + if(hits + away, hits + 4, 2) * 250000 / (size + 40); renew: -1; start: past * 0.5; ghosts: 1` |
| 24 | 38.55 | 70.56 | 87.58 | 2.36 | 15.82 | 31.17 | 15.15 | 51.23 | 45.62 | 27.48 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 120); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 38.58 | 70.77 | 87.61 | 2.36 | 16.13 | 31.13 | 15.11 | 51.30 | 45.22 | 27.57 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.63 | 70.72 | 87.86 | 2.37 | 15.54 | 31.50 | 14.98 | 51.73 | 45.85 | 27.13 | `priority: clock + (hits + 4) * 250000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 22 | 38.80 | 70.91 | 87.61 | 2.36 | 16.59 | 31.35 | 15.48 | 51.18 | 45.69 | 28.03 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: if(gap * hits < 2 * res, hits * 0.5, -1); start: 0; ghosts: 0` |
| 14 | 38.83 | 71.30 | 87.02 | 2.35 | 18.70 | 30.94 | 15.75 | 49.93 | 45.94 | 27.57 | `priority: clock + if(prev - clock + away, 1, 0.2) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.97 | 70.79 | 87.71 | 2.39 | 16.20 | 32.17 | 15.68 | 51.50 | 45.28 | 29.05 | `priority: clock + 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |
| 13 | 39.03 | 70.80 | 87.83 | 2.41 | 15.55 | 32.37 | 15.88 | 51.80 | 45.24 | 29.42 | `priority: clock + 1000000 / (size + 40); renew: if(gap * hits > 3 * res, -1, hits * 0.5); start: 0; ghosts: 0` |
| 20 | 39.07 | 70.88 | 87.81 | 2.36 | 16.58 | 32.47 | 15.64 | 51.71 | 47.28 | 26.93 | `priority: clock + (hits * 4000 / (res + 4000) + 0.5) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 9 | 39.10 | 70.83 | 87.02 | 2.34 | 20.56 | 29.33 | 14.52 | 50.84 | 51.06 | 25.40 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 15 | 39.16 | 70.78 | 87.89 | 2.37 | 16.46 | 32.58 | 15.60 | 51.66 | 45.66 | 29.44 | `priority: clock + (prev - clock) * 0.9 + 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 19 | 39.19 | 70.80 | 88.15 | 2.37 | 16.07 | 33.75 | 15.98 | 52.31 | 44.99 | 28.31 | `priority: clock + (hits * 4000 / (res + 4000) + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 40.32 | 71.15 | 87.36 | 2.35 | 26.66 | 32.15 | 15.05 | 50.11 | 51.20 | 26.82 | `priority: prev + (hit + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.30; better on E, B, I | mean 38.33 | A +0.00, B -0.16, C -0.00, D -0.61, E -0.53, F -0.14, G -0.07, H -0.40, I -0.36 |
| 18 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` | mean 38.30; better on B, G, E | mean 38.27 | A +0.07, B -0.69, C -0.01, D +0.52, E -1.11, F +0.08, G -1.00, H +0.20, I -0.84 |
| 19 | `priority: clock + (hits * 4000 / (res + 4000) + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on I, F, E | mean 39.19 | A +0.03, B +0.54, C +0.01, D -0.07, E +2.62, F +0.87, G +1.01, H -0.22, I +0.74 |
| 20 | `priority: clock + (hits * 4000 / (res + 4000) + 0.5) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.10; better on G, E, B | mean 39.07 | A +0.11, B +0.20, C -0.01, D +0.45, E +1.34, F +0.53, G +0.41, H +2.06, I -0.65 |
| 21 | `priority: clock + (hits + 4) * 250000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.40; better on D, H | mean 38.63 | A -0.08, B +0.43, C +0.01, D -3.27, E +1.00, F +0.35, G +0.74, H -2.62, I +1.29 |
| 22 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: if(gap * hits < 2 * res, hits * 0.5, -1); start: 0; ghosts: 0` | mean 38.50; better on I, F, E | mean 38.80 | A +0.14, B +0.00, C -0.00, D +0.46, E +0.21, F +0.37, G -0.11, H +0.47, I +0.45 |
| 23 | `priority: clock + if(hits + away, hits + 4, 2) * 250000 / (size + 40); renew: -1; start: past * 0.5; ghosts: 1` | mean 38.20; better on I, F, D | mean 38.43 | A -0.49, B +0.38, C +0.01, D -2.43, E -0.28, F -0.84, G +1.17, H +0.00, I -1.16 |
| 24 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 120); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on I, B, F | mean 38.55 | A -0.21, B -0.02, C -0.00, D -0.32, E +0.04, F +0.04, G -0.06, H +0.40, I -0.09 |

## Where policy 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.46% | 0% | 0% | age 241,935, res 241,935, hits 0, size 50 | age 93,044, res 93,044, hits 0, size 86 |
| B | 86.40% | 36% | 25% | age 11,248, res 11,248, hits 0, size 140 | age 6,294, res 6,404, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,144, res 12,144, hits 0, size 94 | age 6,223, res 6,245, hits 0, size 94 |
| D | 12.41% | 12% | 1% | age 4,527, res 4,541, hits 0, size 701 | age 8,130, res 14,849, hits 6, size 961 |
| E | 28.01% | 56% | 16% | age 14,717, res 14,743, hits 0, size 194 | age 7,678, res 8,296, hits 1, size 288 |
| F | 11.40% | 60% | 9% | age 18,096, res 19,184, hits 1, size 569 | age 4,273, res 5,107, hits 1, size 810 |
| G | 50.32% | 52% | 26% | age 67,756, res 67,756, hits 0, size 43 | age 27,970, res 28,681, hits 0, size 67 |
| H | 38.75% | 86% | 6% | age 78,430, res 78,431, hits 0, size 44 | age 58,562, res 74,497, hits 3, size 68 |
| I | 22.04% | 90% | 6% | age 1,558, res 1,562, hits 0, size 102 | age 770, res 892, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,761, res 9,761, hits 0, size 166; it was requested again 142,625 requests later. Also in the sample, never requested again: age 8,206, res 8,206, hits 0, size 171.
* evicted: age 15,020, res 15,020, hits 0, size 93; it was requested again 352,887 requests later. Also in the sample, never requested again: age 1,370, res 1,370, hits 0, size 94.
* evicted: age 10,175, res 10,175, hits 0, size 154; it was requested again 186,188 requests later. Also in the sample, never requested again: age 272, res 272, hits 0, size 167.
* evicted: age 11,313, res 11,313, hits 0, size 136; it was requested again 385,562 requests later. Also in the sample, never requested again: age 33,647, res 33,647, hits 2, size 155.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
