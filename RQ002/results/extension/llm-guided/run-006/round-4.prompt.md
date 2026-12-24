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
| 18 | 38.20 | 71.06 | 86.16 | 2.34 | 17.89 | 29.28 | 15.13 | 50.01 | 45.39 | 26.52 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 26 | 38.21 | 70.93 | 86.49 | 2.34 | 17.37 | 29.56 | 14.98 | 50.46 | 45.25 | 26.48 | `priority: clock + (hits + 0.4) / (hits + 14) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 12) / 2 + 2, 0); ghosts: 2` |
| 27 | 38.21 | 71.06 | 86.16 | 2.34 | 18.06 | 29.34 | 15.05 | 50.00 | 45.52 | 26.36 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 40); renew: if(hits > 20, 8, -1); start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 25 | 38.22 | 70.98 | 86.44 | 2.34 | 17.28 | 29.63 | 15.11 | 50.40 | 45.17 | 26.66 | `priority: clock + (hits + 0.3) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 38.28 | 71.06 | 86.32 | 2.34 | 17.83 | 29.28 | 15.09 | 50.19 | 45.92 | 26.48 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1 + 20000 / (away + 10000), 0); ghosts: 2` |
| 30 | 38.28 | 70.83 | 86.16 | 2.33 | 17.75 | 29.35 | 15.22 | 50.05 | 46.33 | 26.49 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 100); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 28 | 38.29 | 70.97 | 86.43 | 2.34 | 17.52 | 29.85 | 15.07 | 50.39 | 45.43 | 26.62 | `priority: clock + (hits + 0.3) / (hits + 8) * 1000000 / (size + 40); renew: if(hits > 15, hits / 3, -1); start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 32 | 38.31 | 71.08 | 86.26 | 2.34 | 17.28 | 29.79 | 15.36 | 50.15 | 45.53 | 26.99 | `priority: clock + (min(hits, 3) + min(hits, 30) / 6 + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 20 | 38.31 | 70.83 | 87.06 | 2.35 | 16.74 | 29.70 | 14.86 | 50.48 | 46.42 | 26.36 | `priority: clock + (hits + 0.5) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 38.38 | 70.89 | 86.85 | 2.34 | 17.73 | 29.41 | 14.86 | 50.13 | 47.08 | 26.15 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 17 | 38.44 | 70.87 | 86.96 | 2.35 | 17.00 | 30.10 | 15.24 | 50.28 | 46.17 | 27.00 | `priority: clock + (min(hits, 4) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.47 | 70.88 | 86.88 | 2.35 | 17.94 | 29.34 | 14.93 | 50.35 | 47.08 | 26.49 | `priority: clock + (min(min(hits, 8), if(hit, 1 + res / 500, 8)) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 21 | 38.49 | 70.92 | 86.87 | 2.35 | 18.39 | 30.19 | 15.00 | 50.12 | 46.02 | 26.59 | `priority: clock + (min(hits, 4) + 0.5) * 1000000 / (size + 40); renew: hits / 2 - 1; start: if(away, past + 1, 0); ghosts: 1` |
| 31 | 38.50 | 71.23 | 86.67 | 2.34 | 17.63 | 30.14 | 15.41 | 50.43 | 45.77 | 26.89 | `priority: clock + (hits + 0.3) / (hits + 8) * (1 + 2000 / (gap + 2000)) * 1000000 / (size + 44); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 24 | 38.54 | 71.32 | 85.99 | 2.34 | 17.83 | 29.91 | 15.86 | 49.69 | 46.27 | 27.63 | `priority: clock + (min(hits, 4) + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 2, 0); ghosts: 2` |
| 19 | 38.64 | 71.00 | 87.01 | 2.35 | 18.10 | 30.60 | 15.23 | 50.24 | 46.03 | 27.24 | `priority: clock + 0.75 * (prev - clock) + (min(hits, 2) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 38.86 | 71.55 | 85.80 | 2.33 | 21.09 | 29.57 | 15.29 | 49.33 | 48.62 | 26.17 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 23 | 39.02 | 70.95 | 87.46 | 2.35 | 18.64 | 31.50 | 15.42 | 50.62 | 46.34 | 27.94 | `priority: clock + 0.8 * (prev - clock) + (hit + 0.5) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.12 | 70.91 | 86.65 | 2.35 | 19.00 | 31.44 | 16.01 | 49.67 | 48.62 | 27.41 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits / 2; start: if(away, 2, 0); ghosts: 1` |
| 11 | 39.46 | 71.11 | 86.25 | 2.33 | 22.42 | 29.24 | 14.96 | 50.38 | 52.53 | 25.98 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 3` |
| 12 | 39.49 | 70.84 | 87.84 | 2.36 | 18.79 | 32.92 | 15.25 | 51.49 | 47.30 | 28.61 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits / 2; start: 0; ghosts: 0` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 41.02 | 71.16 | 87.21 | 2.33 | 30.18 | 30.16 | 14.65 | 50.07 | 57.68 | 25.73 | `priority: clock + (hits + 1) * min(hits + 1, 6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 0.3) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.05; better on D, F, I | mean 38.22 | A -0.08, B +0.28, C +0.01, D -0.61, E +0.36, F -0.03, G +0.39, H -0.22, I +0.15 |
| 26 | `priority: clock + (hits + 0.4) / (hits + 14) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 12) / 2 + 2, 0); ghosts: 2` | mean 38.10; better on B, G, E | mean 38.21 | A +0.10, B -0.57, C -0.01, D +0.63, E -0.14, F +0.12, G -0.02, H -1.17, I +0.13 |
| 27 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 40); renew: if(hits > 20, 8, -1); start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.10; better on I, F, E | mean 38.21 | A +0.00, B -0.00, C -0.00, D +0.17, E +0.06, F -0.09, G -0.01, H +0.13, I -0.15 |
| 28 | `priority: clock + (hits + 0.3) / (hits + 8) * 1000000 / (size + 40); renew: if(hits > 15, hits / 3, -1); start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.05; better on B, G, I | mean 38.29 | A +0.14, B -0.62, C -0.01, D +0.78, E +0.14, F +0.21, G -0.09, H -0.98, I +0.26 |
| 29 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1 + 20000 / (away + 10000), 0); ghosts: 2` | mean 38.15; better on H, B, E | mean 38.28 | A -0.00, B +0.16, C +0.00, D -0.06, E +0.00, F -0.05, G +0.17, H +0.53, I -0.03 |
| 30 | `priority: clock + (min(hits, 8) + 0.3) * 1000000 / (size + 100); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.30; better on I, E, A | mean 38.28 | A -0.23, B +0.00, C -0.00, D -0.13, E +0.07, F +0.09, G +0.04, H +0.94, I -0.02 |
| 31 | `priority: clock + (hits + 0.3) / (hits + 8) * (1 + 2000 / (gap + 2000)) * 1000000 / (size + 44); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.15; better on I, E, H | mean 38.50 | A +0.40, B -0.39, C -0.01, D +0.89, E +0.43, F +0.56, G -0.05, H -0.65, I +0.53 |
| 32 | `priority: clock + (min(hits, 3) + min(hits, 30) / 6 + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.05; better on H, D, I | mean 38.31 | A +0.03, B +0.10, C +0.00, D -0.60, E +0.51, F +0.22, G +0.14, H +0.14, I +0.48 |

## Where policy 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.58% | 0% | 0% | age 162,620, res 162,620, hits 0, size 50 | age 63,814, res 63,814, hits 1, size 86 |
| B | 85.64% | 35% | 25% | age 7,746, res 7,746, hits 0, size 140 | age 5,857, res 5,973, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 9,694, res 9,694, hits 0, size 94 | age 5,227, res 5,276, hits 0, size 94 |
| D | 13.16% | 17% | 2% | age 1,867, res 1,869, hits 0, size 705 | age 8,677, res 15,060, hits 6, size 1,025 |
| E | 27.14% | 55% | 13% | age 6,698, res 6,698, hits 0, size 179 | age 8,128, res 9,352, hits 2, size 266 |
| F | 11.47% | 60% | 7% | age 19,334, res 19,564, hits 1, size 552 | age 3,806, res 4,472, hits 1, size 813 |
| G | 49.50% | 51% | 24% | age 42,940, res 42,940, hits 0, size 43 | age 24,634, res 25,828, hits 0, size 68 |
| H | 39.02% | 86% | 5% | age 25,640, res 25,650, hits 0, size 44 | age 45,607, res 91,472, hits 5, size 72 |
| I | 22.08% | 90% | 5% | age 806, res 809, hits 0, size 102 | age 687, res 796, hits 2, size 240 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 6,805, res 6,805, hits 0, size 164; it was requested again 12,786 requests later. Also in the sample, never requested again: age 43,015, res 162,277, hits 12, size 183.
* evicted: age 8,424, res 8,424, hits 0, size 121; it was requested again 166,359 requests later. Also in the sample, never requested again: age 17,520, res 17,540, hits 1, size 124.
* evicted: age 8,269, res 8,269, hits 0, size 125; it was requested again 370,165 requests later. Also in the sample, never requested again: age 2,865, res 2,865, hits 0, size 158.
* evicted: age 9,707, res 9,707, hits 0, size 97; it was requested again 666,715 requests later. Also in the sample, never requested again: age 418, res 418, hits 0, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
