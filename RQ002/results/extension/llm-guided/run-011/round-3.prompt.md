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
| 18 | 38.27 | 71.05 | 86.45 | 2.34 | 18.03 | 29.46 | 14.84 | 50.07 | 46.22 | 25.98 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 24 | 38.44 | 71.07 | 86.06 | 2.33 | 18.31 | 29.24 | 14.94 | 49.82 | 48.27 | 25.90 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 22 | 38.47 | 71.06 | 86.48 | 2.34 | 18.24 | 29.99 | 15.15 | 50.12 | 45.91 | 26.90 | `priority: clock + (min(hits, 3) + 0.3) * 1000000 / (size + 40); renew: if(hits > 3, hits / 3, -1); start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 11 | 38.55 | 71.07 | 86.38 | 2.33 | 19.54 | 29.34 | 14.70 | 49.98 | 48.04 | 25.61 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 38.63 | 70.88 | 87.00 | 2.35 | 18.18 | 30.27 | 15.29 | 50.24 | 46.34 | 27.12 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 2) + 1, 0); ghosts: 1` |
| 20 | 38.65 | 71.14 | 86.21 | 2.33 | 19.81 | 29.69 | 14.80 | 50.55 | 46.92 | 26.39 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 4` |
| 23 | 38.75 | 71.13 | 86.26 | 2.34 | 19.38 | 30.18 | 15.55 | 50.04 | 46.41 | 27.45 | `priority: if(hit, prev, clock + (hits + if(prev > clock, 0.8, 0.2)) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 3) + 1, 0); ghosts: 2` |
| 15 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (0.3 + max(hit, away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 21 | 38.79 | 71.06 | 86.59 | 2.33 | 19.77 | 29.93 | 14.76 | 50.26 | 48.47 | 25.92 | `priority: clock + (0.3 + if(hit, min(hits, 2 * res / gap), hits)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 17 | 38.90 | 70.91 | 86.93 | 2.35 | 18.27 | 30.95 | 15.42 | 51.04 | 46.27 | 27.97 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 8) / 2; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 19 | 38.91 | 71.15 | 86.73 | 2.34 | 19.03 | 31.00 | 15.24 | 50.31 | 47.10 | 27.32 | `priority: clock + 0.97 * (prev - clock) + (0.3 + if(hit, 1, min(hits, 4))) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 39.47 | 71.14 | 87.37 | 2.35 | 22.38 | 31.30 | 15.26 | 50.18 | 47.89 | 27.36 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.61 | 70.93 | 87.37 | 2.34 | 22.74 | 30.39 | 14.67 | 50.74 | 51.50 | 25.77 | `priority: clock + (hits + 0.5) * 1000000 / (size + 48); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: 0; ghosts: 0` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 12 | 41.41 | 71.17 | 87.23 | 2.33 | 31.55 | 30.27 | 14.71 | 50.07 | 59.47 | 25.90 | `priority: clock + (hits + 1) * min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 8) / 2; start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 38.20; better on I, F, E, B | mean 38.90 | A +0.03, B -0.07, C +0.00, D +0.10, E +0.67, F +0.13, G +0.79, H -0.07, I +0.85 |
| 18 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 38.20; better on H, D, E | mean 38.27 | A -0.02, B +0.07, C +0.00, D -1.51, E +0.11, F +0.15, G +0.09, H -1.82, I +0.37 |
| 19 | `priority: clock + 0.97 * (prev - clock) + (0.3 + if(hit, 1, min(hits, 4))) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 38.20; better on I, F, E, B | mean 38.91 | A +0.07, B -0.23, C -0.00, D +0.32, E +0.03, F -0.17, G +0.33, H +0.87, I -0.03 |
| 20 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 4` | mean 38.50; better on B, G, H | mean 38.65 | A +0.08, B -0.17, C +0.00, D +0.28, E +0.35, F +0.10, G +0.57, H -1.12, I +0.77 |
| 21 | `priority: clock + (0.3 + if(hit, min(hits, 2 * res / gap), hits)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 38.40; better on H, D, E | mean 38.79 | A -0.00, B +0.21, C +0.00, D +0.24, E +0.59, F +0.06, G +0.28, H +0.43, I +0.31 |
| 22 | `priority: clock + (min(hits, 3) + 0.3) * 1000000 / (size + 40); renew: if(hits > 3, hits / 3, -1); start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 38.20; better on H, D, E | mean 38.47 | A -0.01, B +0.11, C +0.01, D -1.29, E +0.65, F +0.45, G +0.14, H -2.13, I +1.29 |
| 23 | `priority: if(hit, prev, clock + (hits + if(prev > clock, 0.8, 0.2)) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 3) + 1, 0); ghosts: 2` | mean 38.30; better on B, G, E, I | mean 38.75 | A +0.25, B -0.74, C -0.01, D +1.20, E -0.10, F +0.26, G -0.20, H +0.07, I +0.33 |
| 24 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.40; better on D, H, E | mean 38.44 | A +0.00, B -0.32, C -0.00, D -1.22, E -0.10, F +0.25, G -0.16, H +0.23, I +0.29 |

## Where policy 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.58% | 0% | 0% | age 163,969, res 163,969, hits 0, size 68 | age 88,438, res 91,490, hits 1, size 86 |
| B | 85.95% | 35% | 25% | age 8,441, res 8,441, hits 0, size 140 | age 5,736, res 5,812, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 9,978, res 9,978, hits 0, size 94 | age 5,375, res 5,457, hits 0, size 94 |
| D | 13.11% | 17% | 1% | age 2,460, res 2,460, hits 0, size 700 | age 9,039, res 15,771, hits 6, size 957 |
| E | 27.39% | 55% | 16% | age 6,777, res 6,777, hits 0, size 180 | age 14,520, res 16,140, hits 3, size 265 |
| F | 11.31% | 60% | 7% | age 20,594, res 21,689, hits 1, size 544 | age 4,053, res 4,732, hits 1, size 798 |
| G | 49.73% | 51% | 25% | age 50,842, res 50,842, hits 0, size 43 | age 25,147, res 25,641, hits 0, size 95 |
| H | 40.55% | 87% | 7% | age 26,886, res 26,901, hits 0, size 44 | age 40,590, res 70,372, hits 4, size 89 |
| I | 21.59% | 89% | 4% | age 778, res 780, hits 0, size 102 | age 578, res 688, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 62,369, res 71,714, hits 2, size 145; it was requested again 47,098 requests later. Also in the sample, never requested again: age 875, res 875, hits 0, size 150.
* evicted: age 8,376, res 8,376, hits 0, size 139; it was requested again 153,621 requests later. Also in the sample, never requested again: age 1,627, res 1,627, hits 0, size 159.
* evicted: age 8,402, res 8,402, hits 0, size 136; it was requested again 1,045,786 requests later. Also in the sample, never requested again: age 4,984, res 4,984, hits 0, size 148.
* evicted: age 7,310, res 7,310, hits 0, size 160; it was requested again 1,364 requests later. Also in the sample, never requested again: age 345, res 345, hits 0, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
