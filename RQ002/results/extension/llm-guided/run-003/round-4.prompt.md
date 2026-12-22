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
| 25 | 38.17 | 71.24 | 87.01 | 2.35 | 17.39 | 29.29 | 14.61 | 50.42 | 45.50 | 25.75 | `priority: clock + (hits + 0.6) / (hits + 20) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 27 | 38.18 | 71.32 | 86.83 | 2.34 | 17.94 | 29.16 | 14.68 | 50.08 | 45.80 | 25.46 | `priority: clock + ((hits + 0.4) / (hits + 10) + hits / 100) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 24 | 38.19 | 71.30 | 86.90 | 2.35 | 17.38 | 29.37 | 14.78 | 50.20 | 45.37 | 26.02 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 32 | 38.20 | 71.16 | 86.57 | 2.34 | 18.18 | 29.39 | 14.83 | 50.35 | 44.87 | 26.07 | `priority: clock + (hits + 0.25) / (hits + 10) * 10000000 / (size + 56 + size * size / 30000); renew: -1; start: if(away, past * 0.7 + 1, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 38.20 | 71.30 | 86.73 | 2.34 | 17.51 | 29.33 | 14.76 | 50.51 | 45.24 | 26.12 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 56 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 30 | 38.29 | 71.26 | 86.90 | 2.35 | 17.49 | 29.33 | 14.75 | 50.17 | 46.36 | 26.03 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + min(size * size / 2000, size)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 31 | 38.33 | 71.41 | 86.83 | 2.34 | 18.62 | 29.32 | 14.68 | 50.05 | 46.02 | 25.71 | `priority: clock + (prev - clock) * 0.5 + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 29 | 38.33 | 71.36 | 87.03 | 2.35 | 17.49 | 29.53 | 14.86 | 50.57 | 45.52 | 26.29 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000); renew: if(gap * (hits + 2) < res, hits / 2, -1); start: if(away, past + 1, 0); ghosts: 1` |
| 23 | 38.39 | 70.92 | 86.67 | 2.34 | 17.96 | 29.77 | 14.89 | 50.80 | 45.52 | 26.60 | `priority: clock + (hits + 0.3) / (hits + 10) * 10000000 / (size + 64); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 20 | 38.39 | 70.79 | 87.00 | 2.35 | 17.44 | 29.36 | 14.66 | 50.44 | 47.72 | 25.74 | `priority: clock + (hits + 0.6) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 38.39 | 70.91 | 86.76 | 2.34 | 17.56 | 29.28 | 14.86 | 50.01 | 47.93 | 25.88 | `priority: clock + (hits + 0.3) / (hits + 10) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.49 | 70.81 | 87.17 | 2.35 | 16.66 | 30.08 | 15.12 | 50.83 | 46.47 | 26.92 | `priority: clock + (hits + 0.4) / (hits + 5) * 10000000 / (size + 56); renew: if(gap * (hits + 2) < 2 * res, hits / 2, -1); start: if(away, past + 1, 0); ghosts: 1` |
| 17 | 38.80 | 70.99 | 87.06 | 2.35 | 18.83 | 30.86 | 15.25 | 50.26 | 46.30 | 27.26 | `priority: min(prev + if(hit + away, 1, 0.3) * 1000000 / (size + 44), clock + 8000000 / (size + 44)); renew: -1; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.89 | 70.81 | 87.16 | 2.35 | 17.99 | 31.40 | 15.39 | 50.56 | 46.80 | 27.57 | `priority: if(hit, prev, clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48)); renew: hits / 2; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 19 | 38.90 | 71.02 | 86.91 | 2.35 | 18.65 | 31.22 | 15.43 | 50.75 | 45.93 | 27.80 | `priority: clock + (prev - clock) * 0.9 + if(hit + away, 1, 0.25) * 1000000 / (size + 52); renew: -1; start: 0; ghosts: 2` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.11 | 70.83 | 86.80 | 2.35 | 18.65 | 31.55 | 16.00 | 49.91 | 48.31 | 27.56 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 48)); renew: hits / 2; start: if(away, 2, 0); ghosts: 1` |
| 10 | 39.14 | 70.98 | 86.61 | 2.33 | 20.96 | 29.35 | 14.73 | 49.81 | 52.07 | 25.37 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 12 | 39.25 | 71.46 | 86.12 | 2.33 | 22.50 | 29.79 | 15.11 | 49.54 | 50.38 | 26.05 | `priority: clock + (hits + 0.1) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` |
| 28 | 39.44 | 71.06 | 86.90 | 2.35 | 21.21 | 29.52 | 14.95 | 50.25 | 49.34 | 29.36 | `priority: clock + max((hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000), 400 * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 15 | 39.54 | 71.23 | 87.44 | 2.34 | 22.26 | 30.18 | 15.51 | 50.25 | 49.53 | 27.08 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 48); renew: if(gap * hits < 3 * res, hits - 1, -1); start: 0; ghosts: 0` |
| 18 | 39.57 | 70.92 | 87.53 | 2.36 | 20.87 | 32.55 | 15.11 | 50.87 | 48.30 | 27.62 | `priority: prev + if(hit, 1, 0.5) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 13 | 40.01 | 71.08 | 87.51 | 2.34 | 25.41 | 31.38 | 14.93 | 51.04 | 50.87 | 25.55 | `priority: clock + (hits + 0.3) * 1000000000 / (size + 44) / (res + 100000); renew: -1; start: 0; ghosts: 0` |
| 11 | 40.32 | 71.15 | 87.22 | 2.33 | 27.19 | 30.09 | 14.64 | 50.02 | 54.63 | 25.58 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 0.6) / (hits + 20) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.12; better on A, F, I | mean 38.17 | A -0.06, B +0.11, C +0.00, D +0.00, E -0.08, F -0.17, G +0.22, H +0.13, I -0.28 |
| 26 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 56 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.10; better on H, B | mean 38.20 | A +0.00, B -0.17, C -0.00, D +0.12, E -0.04, F -0.02, G +0.31, H -0.13, I +0.10 |
| 27 | `priority: clock + ((hits + 0.4) / (hits + 10) + hits / 100) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.10; better on I, F, E | mean 38.18 | A +0.03, B -0.07, C -0.01, D +0.56, E -0.22, F -0.10, G -0.12, H +0.43, I -0.56 |
| 28 | `priority: clock + max((hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000), 400 * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.15; better on A, D | mean 39.44 | A -0.24, B +0.00, C -0.00, D +3.83, E +0.15, F +0.17, G +0.05, H +3.97, I +3.34 |
| 29 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000); renew: if(gap * (hits + 2) < res, hits / 2, -1); start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on D, H | mean 38.33 | A +0.06, B +0.13, C +0.00, D +0.11, E +0.15, F +0.08, G +0.37, H +0.15, I +0.27 |
| 30 | `priority: clock + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + min(size * size / 2000, size)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on A, G, E | mean 38.29 | A -0.04, B +0.00, C +0.00, D +0.11, E -0.05, F -0.03, G -0.03, H +0.99, I +0.01 |
| 31 | `priority: clock + (prev - clock) * 0.5 + (hits + 0.4) / (hits + 10) * 10000000 / (size + 48 + size * size / 10000); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.10; better on I, F, H | mean 38.33 | A +0.11, B -0.07, C -0.01, D +1.23, E -0.06, F -0.10, G -0.15, H +0.64, I -0.31 |
| 32 | `priority: clock + (hits + 0.25) / (hits + 10) * 10000000 / (size + 56 + size * size / 30000); renew: -1; start: if(away, past * 0.7 + 1, 0); ghosts: 2` | mean 38.20; better on B, G, A | mean 38.20 | A -0.14, B -0.32, C -0.01, D +0.80, E +0.02, F +0.05, G +0.15, H -0.50, I +0.05 |

## Where policy 25 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.77% | 1% | 0% | age 257,030, res 257,030, hits 0, size 50 | age 96,494, res 96,494, hits 1, size 86 |
| B | 86.50% | 36% | 25% | age 11,572, res 11,572, hits 0, size 140 | age 6,258, res 6,366, hits 0, size 159 |
| C | 2.31% | 10% | 9% | age 12,240, res 12,240, hits 0, size 94 | age 6,094, res 6,152, hits 0, size 94 |
| D | 12.89% | 16% | 1% | age 4,302, res 4,313, hits 0, size 701 | age 9,022, res 15,695, hits 6, size 916 |
| E | 27.23% | 55% | 17% | age 12,687, res 12,694, hits 0, size 181 | age 8,290, res 9,172, hits 2, size 270 |
| F | 10.98% | 58% | 8% | age 15,108, res 16,252, hits 1, size 524 | age 3,879, res 4,618, hits 0, size 786 |
| G | 50.38% | 52% | 26% | age 71,458, res 71,458, hits 0, size 43 | age 27,611, res 28,260, hits 0, size 68 |
| H | 39.21% | 87% | 5% | age 89,993, res 90,000, hits 0, size 44 | age 65,840, res 89,300, hits 3, size 71 |
| I | 21.07% | 89% | 6% | age 1,273, res 1,276, hits 0, size 102 | age 604, res 688, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,689, res 10,689, hits 0, size 152; it was requested again 175,254 requests later. Also in the sample, never requested again: age 8,818, res 8,818, hits 0, size 156.
* evicted: age 11,689, res 11,689, hits 0, size 134; it was requested again 28,071 requests later. Also in the sample, never requested again: age 5,456, res 5,542, hits 7, size 159.
* evicted: age 21,347, res 21,347, hits 0, size 53; it was requested again 334,154 requests later. Also in the sample, never requested again: age 7,313, res 7,313, hits 0, size 152.
* evicted: age 10,639, res 10,639, hits 0, size 153; it was requested again 189,418 requests later. Also in the sample, never requested again: age 4,104, res 4,104, hits 0, size 157.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
