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
| 19 | 38.34 | 70.79 | 87.20 | 2.35 | 16.63 | 30.20 | 15.12 | 50.91 | 45.50 | 26.33 | `priority: clock + (min(hits, 4 + hits * 0.25) + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 2.5 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` |
| 22 | 38.49 | 70.90 | 86.01 | 2.33 | 18.46 | 29.89 | 14.90 | 50.66 | 46.56 | 26.65 | `priority: clock + (hits + 0.4) * 1000000 / (size + 72); renew: -1; start: min(past, 4) + 2 * (away > 0); ghosts: 4` |
| 24 | 38.50 | 70.87 | 87.09 | 2.34 | 18.04 | 29.92 | 15.18 | 50.71 | 45.95 | 26.42 | `priority: clock + (min(hits, 8) + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 4 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` |
| 10 | 38.52 | 71.03 | 86.38 | 2.33 | 19.43 | 29.54 | 14.71 | 50.00 | 47.54 | 25.71 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: min(past, 3) + (away > 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 38.52 | 70.76 | 87.21 | 2.35 | 17.77 | 30.09 | 14.62 | 50.88 | 47.29 | 25.70 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 18 | 38.58 | 70.87 | 86.94 | 2.34 | 18.60 | 29.94 | 14.72 | 50.70 | 47.20 | 25.95 | `priority: clock + (hits + 0.6) * 1000000 / (size + 64); renew: if(gap * (hits + 1) < 2 * res, hits - 1, -1); start: min(past, 3) + (away > 0); ghosts: 2` |
| 17 | 38.64 | 70.76 | 87.32 | 2.35 | 17.86 | 30.25 | 14.73 | 51.11 | 47.40 | 25.95 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 1.5 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` |
| 20 | 38.69 | 70.84 | 87.17 | 2.35 | 17.98 | 30.50 | 14.98 | 50.84 | 47.29 | 26.26 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 3 * res, hits * 0.5, -1); start: past * 0.5 + (away > 0); ghosts: 1` |
| 23 | 38.75 | 70.83 | 86.88 | 2.33 | 19.21 | 29.73 | 14.57 | 50.74 | 48.84 | 25.60 | `priority: clock + (hits + 0.6) * 1000000 / (size + 56); renew: -1; start: past * 0.7 + (away > 0); ghosts: 2` |
| 14 | 38.83 | 70.79 | 87.63 | 2.37 | 16.36 | 31.49 | 15.54 | 51.41 | 45.48 | 28.43 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 48); renew: if(gap * (hits + 1) < 1.5 * res, hits - 1, -1); start: 0; ghosts: 0` |
| 15 | 38.84 | 70.81 | 87.20 | 2.35 | 17.87 | 31.01 | 15.34 | 50.62 | 46.81 | 27.55 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 15) * 0.5; start: min(past, 3) + (away > 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 39.06 | 70.56 | 87.21 | 2.35 | 17.80 | 30.12 | 14.65 | 50.92 | 52.21 | 25.70 | `priority: clock + (hits + 1) * (1000000 / (size + 48) + 60); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` |
| 13 | 39.08 | 70.89 | 87.57 | 2.36 | 18.18 | 31.84 | 15.34 | 50.97 | 46.41 | 28.20 | `priority: clock + 0.9 * (prev - clock) + (1 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.27 | 70.84 | 87.84 | 2.36 | 18.15 | 32.12 | 15.25 | 51.49 | 46.73 | 28.65 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 15) * 0.5; start: 0; ghosts: 0` |
| 16 | 39.93 | 72.69 | 87.45 | 2.36 | 20.38 | 30.74 | 14.66 | 50.98 | 54.17 | 25.92 | `priority: clock + (hits + 1) * 1000000000 / ((size + 40) * (size + 1000)); renew: -1; start: 0; ghosts: 0` |
| 11 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 1.5 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.20; better on D, H | mean 38.64 | A +0.00, B +0.10, C +0.00, D +0.09, E +0.16, F +0.11, G +0.24, H +0.11, I +0.26 |
| 18 | `priority: clock + (hits + 0.6) * 1000000 / (size + 64); renew: if(gap * (hits + 1) < 2 * res, hits - 1, -1); start: min(past, 3) + (away > 0); ghosts: 2` | mean 38.15; better on D, H | mean 38.58 | A -0.15, B +0.56, C +0.01, D -0.83, E +0.40, F +0.01, G +0.70, H -0.34, I +0.24 |
| 19 | `priority: clock + (min(hits, 4 + hits * 0.25) + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 2.5 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.20; better on E, I, F | mean 38.34 | A +0.00, B -0.44, C -0.01, D +0.26, E -1.28, F -0.42, G -0.50, H +0.02, I -2.10 |
| 20 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 3 * res, hits * 0.5, -1); start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.25; better on H, D | mean 38.69 | A +0.08, B -0.04, C +0.00, D +0.21, E +0.40, F +0.36, G -0.04, H +0.00, I +0.57 |
| 21 | `priority: clock + (hits + 1) * (1000000 / (size + 48) + 60); renew: -1; start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.45; better on H, D | mean 39.06 | A -0.20, B -0.00, C -0.01, D +0.03, E +0.03, F +0.03, G +0.04, H +4.92, I +0.00 |
| 22 | `priority: clock + (hits + 0.4) * 1000000 / (size + 72); renew: -1; start: min(past, 4) + 2 * (away > 0); ghosts: 4` | mean 38.50; better on B, G | mean 38.49 | A -0.13, B -0.37, C +0.00, D -0.97, E +0.34, F +0.19, G +0.66, H -0.98, I +0.94 |
| 23 | `priority: clock + (hits + 0.6) * 1000000 / (size + 56); renew: -1; start: past * 0.7 + (away > 0); ghosts: 2` | mean 38.35; better on D, H | mean 38.75 | A -0.20, B +0.50, C +0.00, D -0.22, E +0.19, F -0.14, G +0.74, H +1.30, I -0.11 |
| 24 | `priority: clock + (min(hits, 8) + 1) * 1000000 / (size + 56); renew: if(gap * (hits + 1) < 4 * res, hits - 1, -1); start: past * 0.5 + (away > 0); ghosts: 1` | mean 38.25; better on E, I, F | mean 38.50 | A +0.08, B -0.54, C -0.02, D +1.68, E -1.57, F -0.36, G -0.71, H +0.47, I -2.01 |

## Where policy 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 223,302, res 223,302, hits 0, size 50 | age 133,120, res 133,921, hits 0, size 86 |
| B | 86.72% | 36% | 25% | age 11,012, res 11,012, hits 0, size 139 | age 6,240, res 6,334, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 11,510, res 11,510, hits 0, size 94 | age 5,800, res 5,893, hits 0, size 94 |
| D | 12.31% | 12% | 1% | age 5,774, res 5,817, hits 0, size 701 | age 8,563, res 14,244, hits 6, size 974 |
| E | 28.21% | 56% | 18% | age 14,322, res 14,348, hits 0, size 196 | age 7,423, res 8,061, hits 1, size 296 |
| F | 11.46% | 60% | 10% | age 18,308, res 19,402, hits 0, size 581 | age 4,540, res 5,240, hits 0, size 818 |
| G | 50.69% | 52% | 27% | age 64,528, res 64,528, hits 0, size 43 | age 27,012, res 27,496, hits 0, size 94 |
| H | 38.80% | 86% | 6% | age 77,820, res 77,824, hits 0, size 44 | age 51,277, res 65,230, hits 2, size 68 |
| I | 21.92% | 90% | 6% | age 1,447, res 1,449, hits 0, size 102 | age 696, res 797, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,148, res 11,148, hits 0, size 134; it was requested again 189,269 requests later. Also in the sample, never requested again: age 7,259, res 7,259, hits 0, size 147.
* evicted: age 9,609, res 9,609, hits 0, size 165; it was requested again 117,947 requests later. Also in the sample, never requested again: age 3,483, res 3,483, hits 0, size 174.
* evicted: age 31,112, res 31,113, hits 0, size 147; it was requested again 326,019 requests later. Also in the sample, never requested again: age 4,801, res 4,831, hits 1, size 153.
* evicted: age 10,439, res 10,439, hits 0, size 147; it was requested again 380,191 requests later. Also in the sample, never requested again: age 13,032, res 13,110, hits 1, size 153.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
