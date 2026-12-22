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
| 14 | 38.62 | 70.86 | 87.41 | 2.36 | 17.39 | 30.68 | 15.09 | 50.81 | 45.86 | 27.14 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.65 | 70.75 | 87.13 | 2.34 | 18.30 | 29.57 | 14.51 | 50.70 | 49.34 | 25.24 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.89 | 70.95 | 86.65 | 2.33 | 19.88 | 29.35 | 14.69 | 49.87 | 50.90 | 25.35 | `priority: clock + (hits * 3 + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 39.40 | 71.46 | 86.04 | 2.33 | 22.67 | 29.40 | 15.29 | 49.34 | 52.12 | 25.98 | `priority: clock + (hits + 0.1) * 1000000 / (size + 56); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 2` |
| 13 | 39.65 | 70.91 | 87.94 | 2.36 | 20.22 | 33.01 | 15.52 | 51.93 | 48.49 | 26.47 | `priority: clock + (hits + 0.5) * 1000000000 / ((res + 20000) * (size + 44)); renew: -1; start: 0; ghosts: 0` |
| 9 | 39.91 | 71.04 | 87.21 | 2.33 | 25.34 | 30.11 | 14.60 | 50.20 | 52.84 | 25.50 | `priority: clock + (hits * 3 + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.93 | 72.69 | 87.45 | 2.36 | 20.38 | 30.74 | 14.66 | 50.98 | 54.17 | 25.92 | `priority: clock + (hits + 1) * 1000000000 / ((size + 40) * (size + 1000)); renew: -1; start: 0; ghosts: 0` |
| 12 | 40.23 | 71.09 | 87.35 | 2.33 | 26.23 | 30.27 | 14.70 | 50.39 | 53.86 | 25.81 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: if(gap * (hits + 1) < res, hits / 2, -1); start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits * 3 + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on B, E, G | mean 39.91 | A +0.24, B -0.23, C -0.02, D +6.53, E -0.39, F -0.03, G -0.80, H +4.38, I -0.34 |
| 10 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.30; better on H, I, F | mean 38.65 | A -0.05, B -0.30, C -0.02, D -0.50, E -0.93, F -0.12, G -0.29, H +0.88, I -0.59 |
| 11 | `priority: clock + (hits * 3 + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 37.80; better on E, F, I, G | mean 38.89 | A +0.15, B -0.78, C -0.03, D +1.08, E -1.15, F +0.06, G -1.12, H +2.44, I -0.49 |
| 12 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: if(gap * (hits + 1) < res, hits / 2, -1); start: 0; ghosts: 0` | mean 38.20; better on E, D, F | mean 40.23 | A +0.29, B -0.08, C -0.02, D +7.43, E -0.24, F +0.07, G -0.60, H +5.40, I -0.03 |
| 13 | `priority: clock + (hits + 0.5) * 1000000000 / ((res + 20000) * (size + 44)); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on E, D, I | mean 39.65 | A +0.11, B +0.51, C +0.00, D +1.41, E +2.50, F +0.89, G +0.94, H +0.03, I +0.63 |
| 14 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on E, D, G | mean 38.62 | A +0.06, B -0.02, C +0.00, D -1.41, E +0.18, F +0.46, G -0.19, H -2.60, I +1.30 |
| 15 | `priority: clock + (hits + 0.1) * 1000000 / (size + 56); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 2` | mean 38.00; better on B, G, E | mean 39.40 | A +0.66, B -1.40, C -0.03, D +3.87, E -1.10, F +0.67, G -1.65, H +3.66, I +0.15 |
| 16 | `priority: clock + (hits + 1) * 1000000000 / ((size + 40) * (size + 1000)); renew: -1; start: 0; ghosts: 0` | mean 39.10; better on H, D, F | mean 39.93 | A +1.89, B +0.02, C +0.00, D +1.58, E +0.24, F +0.03, G -0.01, H +5.71, I +0.08 |

## Where policy 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.47% | 0% | 0% | age 263,225, res 263,225, hits 0, size 50 | age 107,252, res 111,050, hits 0, size 86 |
| B | 87.04% | 36% | 25% | age 12,668, res 12,668, hits 0, size 139 | age 6,846, res 6,939, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 13,172, res 13,172, hits 0, size 94 | age 6,523, res 6,568, hits 0, size 94 |
| D | 13.10% | 17% | 1% | age 5,689, res 5,724, hits 0, size 702 | age 9,359, res 15,744, hits 6, size 960 |
| E | 28.61% | 57% | 18% | age 17,988, res 18,042, hits 0, size 196 | age 8,968, res 9,600, hits 1, size 294 |
| F | 11.66% | 61% | 10% | age 19,588, res 20,762, hits 0, size 593 | age 5,062, res 5,716, hits 0, size 823 |
| G | 50.60% | 53% | 27% | age 83,542, res 83,542, hits 0, size 43 | age 29,268, res 29,862, hits 0, size 68 |
| H | 39.88% | 87% | 9% | age 163,684, res 163,684, hits 0, size 44 | age 99,374, res 122,672, hits 1, size 44 |
| I | 22.30% | 90% | 8% | age 2,286, res 2,288, hits 0, size 102 | age 1,004, res 1,138, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,488, res 12,488, hits 0, size 139; it was requested again 149,081 requests later. Also in the sample, never requested again: age 9,035, res 9,035, hits 0, size 166.
* evicted: age 33,987, res 44,643, hits 1, size 139; it was requested again 351,069 requests later. Also in the sample, never requested again: age 1,285, res 1,285, hits 0, size 167.
* evicted: age 36,378, res 37,653, hits 1, size 127; it was requested again 434,511 requests later. Also in the sample, never requested again: age 2,363, res 2,363, hits 0, size 160.
* evicted: age 12,667, res 12,667, hits 0, size 138; it was requested again 262,341 requests later. Also in the sample, never requested again: age 8,551, res 8,581, hits 1, size 178.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
