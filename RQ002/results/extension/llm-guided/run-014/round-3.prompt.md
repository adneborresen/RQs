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
| 24 | 38.32 | 70.79 | 86.80 | 2.35 | 16.41 | 30.16 | 15.20 | 50.90 | 45.15 | 27.11 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 17 | 38.33 | 70.80 | 87.08 | 2.35 | 16.49 | 29.91 | 14.98 | 50.54 | 46.23 | 26.61 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 23 | 38.42 | 70.77 | 87.24 | 2.36 | 15.60 | 30.52 | 15.26 | 50.85 | 45.82 | 27.36 | `priority: clock + (1 + 6 * hits / (hits + 3)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 18 | 38.47 | 70.80 | 86.67 | 2.35 | 16.67 | 30.15 | 15.23 | 51.11 | 45.85 | 27.40 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 60); renew: -1; start: if(away, min(past + 2, 40), 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 14 | 38.62 | 70.86 | 87.41 | 2.36 | 17.39 | 30.68 | 15.09 | 50.81 | 45.86 | 27.14 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.65 | 70.75 | 87.13 | 2.34 | 18.30 | 29.57 | 14.51 | 50.70 | 49.34 | 25.24 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 21 | 38.81 | 70.84 | 87.23 | 2.35 | 17.14 | 30.60 | 15.18 | 50.83 | 48.62 | 26.51 | `priority: clock + (1 + 9 * hits / (hits + 6) + 3000 * hits / (res + 3000)) * 1000000 / (size + 52); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.89 | 70.95 | 86.65 | 2.33 | 19.88 | 29.35 | 14.69 | 49.87 | 50.90 | 25.35 | `priority: clock + (hits * 3 + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 19 | 38.93 | 70.68 | 87.45 | 2.35 | 18.33 | 29.43 | 14.60 | 51.31 | 50.51 | 25.74 | `priority: clock + min((hits + 1) * 1000000 / (size + 52), 1000000 / (size + 52) + 4 * res * clock / now); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 20 | 38.94 | 70.63 | 87.10 | 2.39 | 16.63 | 31.01 | 16.18 | 51.17 | 47.18 | 28.16 | `priority: clock + 1000000 / (size + 52) + min(12000000 * hits / (hits + 6) / (size + 52), 10 * gap * clock / now); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 22 | 39.34 | 70.47 | 87.41 | 2.36 | 17.45 | 30.71 | 15.16 | 50.96 | 52.43 | 27.12 | `priority: clock + (1 + 12 * hits / (hits + 6)) * (1000000 / (size + 40) + 200); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.30; better on E, I, B, G | mean 38.33 | A -0.06, B -0.33, C -0.01, D -0.90, E -0.78, F -0.11, G -0.27, H +0.37, I -0.53 |
| 18 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 60); renew: -1; start: if(away, min(past + 2, 40), 0); ghosts: 3` | mean 38.30; better on B, G, E | mean 38.47 | A -0.06, B -0.74, C -0.01, D -0.73, E -0.53, F +0.14, G +0.30, H -0.01, I +0.26 |
| 19 | `priority: clock + min((hits + 1) * 1000000 / (size + 52), 1000000 / (size + 52) + 4 * res * clock / now); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.40; better on D, H | mean 38.93 | A -0.08, B +0.31, C +0.02, D +0.02, E -0.14, F +0.09, G +0.61, H +1.17, I +0.50 |
| 20 | `priority: clock + 1000000 / (size + 52) + min(12000000 * hits / (hits + 6) / (size + 52), 10 * gap * clock / now); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.40; better on D, E, G | mean 38.94 | A -0.22, B -0.31, C +0.03, D -0.77, E +0.33, F +1.10, G +0.36, H +1.32, I +1.02 |
| 21 | `priority: clock + (1 + 9 * hits / (hits + 6) + 3000 * hits / (res + 3000)) * 1000000 / (size + 52); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.20; better on I, F, E | mean 38.81 | A -0.02, B -0.18, C -0.01, D -0.25, E -0.08, F +0.09, G +0.02, H +2.76, I -0.63 |
| 22 | `priority: clock + (1 + 12 * hits / (hits + 6)) * (1000000 / (size + 40) + 200); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on H, D, A | mean 39.34 | A -0.39, B -0.00, C -0.00, D +0.05, E +0.03, F +0.07, G +0.15, H +6.57, I -0.02 |
| 23 | `priority: clock + (1 + 6 * hits / (hits + 3)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` | mean 38.30; better on H, D, B | mean 38.42 | A -0.09, B -0.17, C -0.00, D -1.80, E -0.16, F +0.17, G +0.04, H -0.04, I +0.22 |
| 24 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.20; better on B, G, E, I | mean 38.32 | A -0.07, B -0.61, C -0.01, D -0.99, E -0.53, F +0.11, G +0.09, H -0.71, I -0.03 |

## Where policy 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 215,026, res 215,026, hits 0, size 50 | age 85,730, res 85,730, hits 1, size 86 |
| B | 86.30% | 36% | 25% | age 10,610, res 10,610, hits 0, size 139 | age 6,002, res 6,098, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 11,423, res 11,423, hits 0, size 94 | age 5,686, res 5,746, hits 0, size 94 |
| D | 12.19% | 11% | 1% | age 9,750, res 10,034, hits 1, size 702 | age 7,635, res 13,624, hits 5, size 938 |
| E | 28.08% | 56% | 16% | age 13,484, res 13,542, hits 0, size 185 | age 6,113, res 6,586, hits 1, size 288 |
| F | 11.51% | 60% | 9% | age 21,100, res 22,364, hits 1, size 566 | age 3,797, res 4,472, hits 1, size 815 |
| G | 50.41% | 52% | 26% | age 55,967, res 55,967, hits 0, size 43 | age 25,722, res 25,996, hits 0, size 68 |
| H | 38.27% | 86% | 4% | age 55,648, res 55,668, hits 0, size 44 | age 50,474, res 74,541, hits 3, size 44 |
| I | 22.51% | 90% | 6% | age 1,720, res 1,744, hits 0, size 102 | age 616, res 716, hits 1, size 239 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,609, res 10,609, hits 0, size 136; it was requested again 107,827 requests later. Also in the sample, never requested again: age 36,554, res 36,554, hits 2, size 137.
* evicted: age 12,459, res 12,459, hits 0, size 107; it was requested again 334,212 requests later. Also in the sample, never requested again: age 11,341, res 11,341, hits 0, size 110.
* evicted: age 13,387, res 13,387, hits 0, size 94; it was requested again 327,929 requests later. Also in the sample, never requested again: age 510, res 510, hits 0, size 157.
* evicted: age 10,503, res 10,503, hits 0, size 137; it was requested again 129,322 requests later. Also in the sample, never requested again: age 2,912, res 2,912, hits 0, size 179.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
