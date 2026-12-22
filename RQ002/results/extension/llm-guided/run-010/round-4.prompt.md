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
| 30 | 38.14 | 70.52 | 86.83 | 2.34 | 15.68 | 30.30 | 14.80 | 50.30 | 45.98 | 26.54 | `priority: clock + (hits + if(size > 200, 1.2, 0.4)) / (hits + 18) * 18000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 1.5; ghosts: 1` |
| 25 | 38.21 | 70.83 | 86.89 | 2.35 | 16.69 | 29.71 | 15.03 | 50.23 | 45.72 | 26.41 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 1` |
| 27 | 38.21 | 70.86 | 86.78 | 2.35 | 17.44 | 29.63 | 14.97 | 50.06 | 45.77 | 26.01 | `priority: clock + (hits + 0.5) / (hits + 25) * 25000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 31 | 38.24 | 70.48 | 86.85 | 2.34 | 15.44 | 30.66 | 15.22 | 49.97 | 46.02 | 27.17 | `priority: clock + (hits + min(size, 400) / 400 + 0.1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 38.27 | 70.83 | 86.92 | 2.35 | 16.66 | 30.02 | 15.19 | 50.29 | 45.41 | 26.73 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 26 | 38.27 | 70.54 | 86.92 | 2.35 | 15.22 | 30.91 | 15.25 | 50.44 | 45.33 | 27.47 | `priority: clock + (hits + if(size > 200, 1.2, 0.5)) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 28 | 38.29 | 70.67 | 87.00 | 2.35 | 16.30 | 30.58 | 14.88 | 50.34 | 46.22 | 26.29 | `priority: clock + if(hits + away, hits + 4, 1 + (size > 200)) * 250000 / (size + 40); renew: -1; start: past * 0.5; ghosts: 1` |
| 32 | 38.31 | 70.83 | 86.91 | 2.35 | 16.96 | 30.11 | 15.12 | 50.28 | 45.66 | 26.56 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: if(hits > 15, hits * 0.25, -1); start: (away > 0) * 2; ghosts: 1` |
| 17 | 38.33 | 70.77 | 87.45 | 2.36 | 15.52 | 30.60 | 14.97 | 51.23 | 44.82 | 27.21 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 29 | 38.37 | 70.87 | 86.78 | 2.35 | 16.80 | 30.23 | 15.23 | 50.92 | 44.92 | 27.21 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 2` |
| 23 | 38.43 | 70.81 | 87.39 | 2.36 | 16.26 | 30.66 | 14.91 | 51.10 | 45.94 | 26.41 | `priority: clock + if(hits + away, hits + 4, 2) * 250000 / (size + 40); renew: -1; start: past * 0.5; ghosts: 1` |
| 24 | 38.55 | 70.56 | 87.58 | 2.36 | 15.82 | 31.17 | 15.15 | 51.23 | 45.62 | 27.48 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 120); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 1` | mean 38.17; better on D, F, I | mean 38.21 | A -0.00, B -0.03, C -0.00, D +0.03, E -0.31, F -0.16, G -0.06, H +0.31, I -0.32 |
| 26 | `priority: clock + (hits + if(size > 200, 1.2, 0.5)) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` | mean 38.15; better on D, H | mean 38.27 | A -0.30, B -0.00, C -0.00, D -1.43, E +0.88, F +0.05, G +0.15, H -0.08, I +0.74 |
| 27 | `priority: clock + (hits + 0.5) / (hits + 25) * 25000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` | mean 38.22; better on I, F, E | mean 38.21 | A +0.03, B -0.14, C -0.00, D +0.79, E -0.39, F -0.22, G -0.23, H +0.36, I -0.72 |
| 28 | `priority: clock + if(hits + away, hits + 4, 1 + (size > 200)) * 250000 / (size + 40); renew: -1; start: past * 0.5; ghosts: 1` | mean 38.20; better on G, B, E, I | mean 38.29 | A -0.14, B -0.39, C -0.01, D +0.03, E -0.08, F -0.03, G -0.76, H +0.28, I -0.11 |
| 29 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 2` | mean 38.25; better on B, E, G | mean 38.37 | A +0.04, B -0.13, C +0.00, D +0.14, E +0.21, F +0.04, G +0.63, H -0.49, I +0.48 |
| 30 | `priority: clock + (hits + if(size > 200, 1.2, 0.4)) / (hits + 18) * 18000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 1.5; ghosts: 1` | mean 38.05; better on D, I, F, E | mean 38.14 | A -0.31, B -0.09, C -0.01, D -0.97, E +0.28, F -0.39, G +0.00, H +0.57, I -0.19 |
| 31 | `priority: clock + (hits + min(size, 400) / 400 + 0.1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` | mean 38.30; better on D, G | mean 38.24 | A -0.35, B -0.07, C -0.01, D -1.22, E +0.64, F +0.02, G -0.32, H +0.61, I +0.44 |
| 32 | `priority: clock + (hits + 0.5) / (hits + 10) * 10000000 / (size + 40); renew: if(hits > 15, hits * 0.25, -1); start: (away > 0) * 2; ghosts: 1` | mean 38.23; better on I, F, E | mean 38.31 | A +0.00, B -0.01, C -0.00, D +0.30, E +0.09, F -0.07, G -0.01, H +0.25, I -0.16 |

## Where policy 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.33% | 0% | 0% | age 186,256, res 186,256, hits 0, size 50 | age 109,370, res 109,370, hits 1, size 86 |
| B | 86.31% | 36% | 25% | age 10,488, res 10,488, hits 0, size 139 | age 6,360, res 6,460, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,470, res 11,470, hits 0, size 94 | age 5,934, res 6,002, hits 0, size 94 |
| D | 12.19% | 11% | 0% | age 8,186, res 8,260, hits 0, size 702 | age 8,581, res 15,002, hits 6, size 939 |
| E | 28.24% | 56% | 20% | age 11,288, res 11,312, hits 0, size 192 | age 6,858, res 7,210, hits 1, size 303 |
| F | 11.42% | 60% | 12% | age 16,575, res 17,674, hits 1, size 593 | age 3,529, res 3,926, hits 0, size 850 |
| G | 50.23% | 52% | 27% | age 63,434, res 63,434, hits 0, size 43 | age 25,688, res 26,346, hits 0, size 92 |
| H | 40.38% | 86% | 10% | age 41,642, res 41,649, hits 0, size 44 | age 35,256, res 48,096, hits 3, size 89 |
| I | 21.76% | 89% | 7% | age 1,153, res 1,156, hits 0, size 136 | age 590, res 666, hits 1, size 275 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,927, res 10,927, hits 0, size 130; it was requested again 154,347 requests later. Also in the sample, never requested again: age 6,199, res 6,199, hits 0, size 170.
* evicted: age 10,950, res 10,950, hits 0, size 129; it was requested again 195,811 requests later. Also in the sample, never requested again: age 7,500, res 7,500, hits 1, size 167.
* evicted: age 11,152, res 11,152, hits 0, size 125; it was requested again 159,650 requests later. Also in the sample, never requested again: age 1,446, res 1,446, hits 0, size 166.
* evicted: age 10,928, res 10,928, hits 0, size 128; it was requested again 337,918 requests later. Also in the sample, never requested again: age 11,053, res 11,069, hits 1, size 167.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
