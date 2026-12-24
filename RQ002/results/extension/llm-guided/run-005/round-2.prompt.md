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
| 13 | 38.42 | 70.99 | 86.49 | 2.33 | 19.12 | 29.35 | 14.79 | 50.56 | 45.97 | 26.17 | `priority: clock + (min(hits, 12) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 11 | 38.65 | 70.80 | 87.48 | 2.36 | 17.11 | 30.86 | 15.07 | 51.08 | 45.64 | 27.45 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 38.71 | 70.94 | 86.69 | 2.34 | 19.84 | 29.72 | 15.08 | 49.80 | 47.61 | 26.37 | `priority: if(hit, prev, clock + (hits + 0.25) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 38.89 | 70.78 | 87.39 | 2.36 | 18.80 | 29.81 | 14.68 | 51.15 | 48.93 | 26.13 | `priority: clock + (min(hits, res / 300) + 1) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` |
| 9 | 39.14 | 70.76 | 87.02 | 2.34 | 20.62 | 29.36 | 14.55 | 50.83 | 51.34 | 25.41 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.15 | 70.87 | 87.77 | 2.36 | 18.70 | 31.35 | 14.96 | 51.32 | 47.23 | 27.79 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 4) - 1; start: 0; ghosts: 0` |
| 14 | 39.24 | 70.80 | 87.88 | 2.36 | 18.09 | 32.43 | 15.27 | 51.94 | 47.97 | 26.44 | `priority: clock + (hits + 1) * 1000000 / ((size + 44) * (res / 50000 + 1)); renew: -1; start: 0; ghosts: 0` |
| 10 | 40.32 | 71.15 | 87.22 | 2.33 | 27.19 | 30.09 | 14.64 | 50.02 | 54.63 | 25.58 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: -1; start: past + (away > 0); ghosts: 2` | mean 38.20; better on B, G, E | mean 39.14 | A -0.05, B -0.41, C -0.02, D +1.82, E -1.14, F -0.08, G -0.16, H +2.88, I -0.42 |
| 10 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on B, C, G, E | mean 40.32 | A +0.35, B -0.21, C -0.03, D +8.38, E -0.41, F +0.01, G -0.98, H +6.16, I -0.26 |
| 11 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, H, I | mean 38.65 | A -0.00, B +0.05, C +0.00, D -1.70, E +0.36, F +0.45, G +0.09, H -2.82, I +1.62 |
| 12 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 4) - 1; start: 0; ghosts: 0` | mean 38.50; better on E, F, B | mean 39.15 | A +0.07, B +0.34, C +0.00, D -0.11, E +0.84, F +0.34, G +0.33, H -1.23, I +1.96 |
| 13 | `priority: clock + (min(hits, 12) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` | mean 37.80; better on B, G, E | mean 38.42 | A +0.19, B -0.94, C -0.02, D +0.31, E -1.15, F +0.16, G -0.43, H -2.49, I +0.33 |
| 14 | `priority: clock + (hits + 1) * 1000000 / ((size + 44) * (res / 50000 + 1)); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, H, G | mean 39.24 | A -0.00, B +0.45, C +0.01, D -0.72, E +1.92, F +0.64, G +0.94, H -0.50, I +0.60 |
| 15 | `priority: if(hit, prev, clock + (hits + 0.25) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 1` | mean 38.10; better on H, D, I, E | mean 38.71 | A +0.12, B +0.09, C +0.01, D -11.02, E -2.71, F -1.68, G -2.55, H -13.63, I -0.76 |
| 16 | `priority: clock + (min(hits, res / 300) + 1) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, F, C | mean 38.89 | A -0.02, B -0.05, C +0.01, D -0.01, E -0.70, F +0.05, G +0.16, H +0.47, I +0.29 |

## Where policy 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.54% | 0% | 0% | age 146,008, res 146,008, hits 0, size 50 | age 87,281, res 87,281, hits 1, size 86 |
| B | 85.97% | 35% | 25% | age 7,788, res 7,788, hits 0, size 139 | age 5,587, res 5,716, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 9,308, res 9,308, hits 0, size 94 | age 5,088, res 5,148, hits 0, size 94 |
| D | 13.74% | 21% | 2% | age 2,143, res 2,144, hits 0, size 699 | age 9,356, res 16,008, hits 7, size 960 |
| E | 27.18% | 55% | 15% | age 6,810, res 6,810, hits 0, size 174 | age 10,250, res 11,550, hits 2, size 265 |
| F | 11.23% | 59% | 7% | age 15,377, res 15,457, hits 1, size 535 | age 3,520, res 4,114, hits 1, size 802 |
| G | 50.03% | 51% | 26% | age 44,134, res 44,134, hits 0, size 43 | age 22,858, res 23,427, hits 0, size 110 |
| H | 40.17% | 86% | 9% | age 107,212, res 107,224, hits 1, size 44 | age 58,646, res 86,138, hits 4, size 71 |
| I | 21.71% | 89% | 4% | age 811, res 812, hits 0, size 102 | age 560, res 664, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 7,322, res 7,322, hits 0, size 146; it was requested again 260,107 requests later. Also in the sample, never requested again: age 3,926, res 3,926, hits 0, size 149.
* evicted: age 7,481, res 7,481, hits 0, size 143; it was requested again 161,057 requests later. Also in the sample, never requested again: age 3,196, res 3,196, hits 0, size 155.
* evicted: age 32,264, res 32,264, hits 1, size 145; it was requested again 794,111 requests later. Also in the sample, never requested again: age 8,817, res 8,819, hits 2, size 156.
* evicted: age 32,549, res 32,571, hits 1, size 139; it was requested again 269,982 requests later. Also in the sample, never requested again: age 4,715, res 4,715, hits 0, size 157.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
