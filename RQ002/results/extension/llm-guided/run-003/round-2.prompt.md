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
| 14 | 38.39 | 70.91 | 86.76 | 2.34 | 17.56 | 29.28 | 14.86 | 50.01 | 47.93 | 25.88 | `priority: clock + (hits + 0.3) / (hits + 10) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.11 | 70.83 | 86.80 | 2.35 | 18.65 | 31.55 | 16.00 | 49.91 | 48.31 | 27.56 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 48)); renew: hits / 2; start: if(away, 2, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 39.14 | 70.98 | 86.61 | 2.33 | 20.96 | 29.35 | 14.73 | 49.81 | 52.07 | 25.37 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 12 | 39.25 | 71.46 | 86.12 | 2.33 | 22.50 | 29.79 | 15.11 | 49.54 | 50.38 | 26.05 | `priority: clock + (hits + 0.1) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` |
| 15 | 39.54 | 71.23 | 87.44 | 2.34 | 22.26 | 30.18 | 15.51 | 50.25 | 49.53 | 27.08 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 48); renew: if(gap * hits < 3 * res, hits - 1, -1); start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 37.90; better on H, B, G, I | mean 38.94 | A -0.05, B -0.30, C -0.02, D +0.69, E -0.94, F -0.11, G -0.29, H +2.29, I -0.59 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 37.40; better on B, E, G, I | mean 39.14 | A +0.18, B -0.82, C -0.03, D +2.16, E -1.15, F +0.11, G -1.19, H +3.61, I -0.47 |
| 11 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.10; better on E, F, G | mean 40.32 | A +0.35, B -0.21, C -0.03, D +8.38, E -0.41, F +0.01, G -0.98, H +6.16, I -0.26 |
| 12 | `priority: clock + (hits + 0.1) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` | mean 37.60; better on B, H, G | mean 39.25 | A +0.66, B -1.31, C -0.03, D +3.69, E -0.71, F +0.48, G -1.45, H +1.92, I +0.21 |
| 13 | `priority: clock + (hits + 0.3) * 1000000000 / (size + 44) / (res + 100000); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on E, I, F | mean 40.01 | A +0.28, B +0.08, C -0.02, D +6.61, E +0.88, F +0.30, G +0.05, H +2.41, I -0.28 |
| 14 | `priority: clock + (hits + 0.3) / (hits + 10) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 37.60; better on E, H, B | mean 38.39 | A +0.11, B -0.67, C -0.02, D -1.25, E -1.22, F +0.23, G -0.99, H -0.53, I +0.04 |
| 15 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 48); renew: if(gap * hits < 3 * res, hits - 1, -1); start: 0; ghosts: 0` | mean 38.40; better on E, I, F | mean 39.54 | A +0.43, B +0.00, C -0.02, D +3.45, E -0.32, F +0.88, G -0.74, H +1.07, I +1.24 |
| 16 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 48)); renew: hits / 2; start: if(away, 2, 0); ghosts: 1` | mean 38.20; better on B, E, G | mean 39.11 | A +0.03, B -0.63, C -0.01, D -0.16, E +1.04, F +1.38, G -1.08, H -0.15, I +1.72 |

## Where policy 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.51% | 0% | 0% | age 188,886, res 188,886, hits 0, size 50 | age 78,178, res 78,178, hits 1, size 50 |
| B | 86.24% | 36% | 25% | age 9,854, res 9,854, hits 0, size 140 | age 6,245, res 6,360, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,115, res 11,115, hits 0, size 94 | age 5,861, res 5,900, hits 0, size 94 |
| D | 12.63% | 14% | 1% | age 2,726, res 2,727, hits 0, size 700 | age 7,796, res 13,871, hits 6, size 958 |
| E | 27.17% | 55% | 16% | age 8,862, res 8,862, hits 0, size 180 | age 9,153, res 10,112, hits 2, size 268 |
| F | 11.14% | 59% | 8% | age 15,975, res 17,022, hits 1, size 542 | age 4,362, res 5,106, hits 1, size 799 |
| G | 49.95% | 52% | 26% | age 62,196, res 62,196, hits 0, size 43 | age 27,516, res 28,228, hits 0, size 103 |
| H | 45.20% | 87% | 15% | age 28,826, res 28,832, hits 0, size 44 | age 23,830, res 31,517, hits 3, size 89 |
| I | 21.27% | 89% | 6% | age 955, res 956, hits 0, size 102 | age 702, res 820, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,322, res 13,322, hits 0, size 90; it was requested again 299,057 requests later. Also in the sample, never requested again: age 5,855, res 5,855, hits 0, size 111.
* evicted: age 12,404, res 12,404, hits 0, size 99; it was requested again 193,631 requests later. Also in the sample, never requested again: age 27,612, res 27,617, hits 1, size 183.
* evicted: age 12,414, res 12,414, hits 0, size 97; it was requested again 24,641 requests later. Also in the sample, never requested again: age 4,922, res 4,922, hits 0, size 100.
* evicted: age 9,237, res 9,237, hits 0, size 148; it was requested again 359,827 requests later. Also in the sample, never requested again: age 3,379, res 3,379, hits 0, size 151.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
