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
| 14 | 38.38 | 70.89 | 86.85 | 2.34 | 17.73 | 29.41 | 14.86 | 50.13 | 47.08 | 26.15 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 38.86 | 71.55 | 85.80 | 2.33 | 21.09 | 29.57 | 15.29 | 49.33 | 48.62 | 26.17 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on H, G, I | mean 38.94 | A -0.01, B -0.30, C -0.02, D +0.69, E -0.96, F -0.12, G -0.30, H +2.26, I -0.57 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 3` | mean 38.00; better on B, G, H | mean 39.46 | A +0.31, B -1.19, C -0.03, D +3.61, E -1.26, F +0.33, G -0.62, H +4.06, I +0.15 |
| 12 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits / 2; start: 0; ghosts: 0` | mean 38.90; better on E, D, F | mean 39.49 | A +0.04, B +0.41, C +0.00, D -0.01, E +2.42, F +0.62, G +0.50, H -1.16, I +2.77 |
| 13 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits / 2; start: if(away, 2, 0); ghosts: 1` | mean 38.30; better on B, G, E | mean 39.12 | A +0.11, B -0.78, C -0.01, D +0.20, E +0.94, F +1.38, G -1.32, H +0.16, I +1.57 |
| 14 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.10; better on E, G, H | mean 38.38 | A +0.09, B -0.59, C -0.01, D -1.07, E -1.09, F +0.24, G -0.86, H -1.38, I +0.31 |
| 15 | `priority: clock + (hits + 1) * min(hits + 1, 6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on I, H, F | mean 41.02 | A +0.36, B -0.23, C -0.03, D +11.37, E -0.35, F +0.03, G -0.92, H +9.22, I -0.11 |
| 16 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.30; better on B, G, E | mean 38.86 | A +0.75, B -1.64, C -0.03, D +2.28, E -0.93, F +0.66, G -1.66, H +0.15, I +0.33 |

## Where policy 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.49% | 0% | 0% | age 224,946, res 224,946, hits 0, size 50 | age 153,778, res 153,854, hits 1, size 86 |
| B | 86.33% | 36% | 25% | age 10,754, res 10,754, hits 0, size 140 | age 6,268, res 6,398, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,778, res 11,778, hits 0, size 94 | age 6,079, res 6,125, hits 0, size 94 |
| D | 12.72% | 14% | 1% | age 3,131, res 3,153, hits 0, size 701 | age 8,297, res 14,602, hits 6, size 968 |
| E | 27.31% | 55% | 16% | age 11,334, res 11,336, hits 0, size 184 | age 7,486, res 8,302, hits 2, size 277 |
| F | 11.18% | 59% | 8% | age 15,986, res 17,088, hits 1, size 545 | age 3,744, res 4,525, hits 1, size 793 |
| G | 50.15% | 52% | 26% | age 68,640, res 68,640, hits 0, size 43 | age 27,464, res 27,988, hits 0, size 68 |
| H | 43.03% | 86% | 11% | age 36,440, res 36,442, hits 0, size 44 | age 27,706, res 33,436, hits 3, size 71 |
| I | 21.49% | 89% | 6% | age 1,170, res 1,170, hits 0, size 102 | age 694, res 808, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 102,285, res 115,477, hits 2, size 53; it was requested again 44,535 requests later. Also in the sample, never requested again: age 16,231, res 16,322, hits 1, size 93.
* evicted: age 14,545, res 14,545, hits 0, size 91; it was requested again 515,373 requests later. Also in the sample, never requested again: age 40,127, res 63,743, hits 2, size 167.
* evicted: age 9,142, res 9,142, hits 0, size 168; it was requested again 95,532 requests later. Also in the sample, never requested again: age 23,775, res 23,775, hits 1, size 172.
* evicted: age 8,762, res 8,762, hits 0, size 176; it was requested again 145,579 requests later. Also in the sample, never requested again: age 56,846, res 83,999, hits 3, size 182.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
