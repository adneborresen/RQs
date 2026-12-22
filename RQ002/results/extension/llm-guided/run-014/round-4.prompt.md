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
| 31 | 38.13 | 70.79 | 86.71 | 2.35 | 16.26 | 29.97 | 15.16 | 50.68 | 44.24 | 26.99 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 1 + 4 / (1 + away * clock * size / now / 1000000), 0); ghosts: 2` |
| 30 | 38.25 | 70.83 | 86.57 | 2.35 | 16.78 | 30.01 | 15.20 | 50.50 | 45.02 | 26.99 | `priority: clock + (1 + 2 * hits / (1 + hits * min(size, 500) / 2500)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 32 | 38.27 | 70.79 | 86.96 | 2.35 | 16.30 | 29.94 | 15.16 | 50.40 | 45.77 | 26.72 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 48); renew: -1; start: if(away, past * 0.7 + 2, 0); ghosts: 1` |
| 24 | 38.32 | 70.79 | 86.80 | 2.35 | 16.41 | 30.16 | 15.20 | 50.90 | 45.15 | 27.11 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 38.33 | 70.80 | 87.08 | 2.35 | 16.49 | 29.91 | 14.98 | 50.54 | 46.23 | 26.61 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 28 | 38.34 | 70.80 | 86.87 | 2.35 | 16.62 | 30.19 | 15.10 | 50.92 | 45.15 | 27.05 | `priority: clock + (1 + 10 * hits / (hits + 6)) * 1000000 / (size + 56) + 0.25 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 25 | 38.34 | 70.79 | 86.86 | 2.35 | 16.26 | 30.33 | 15.22 | 50.98 | 45.26 | 27.00 | `priority: clock + max(1 + 9 * hits / (hits + 4), hits / 4) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 27 | 38.39 | 70.79 | 86.86 | 2.35 | 16.18 | 30.41 | 15.35 | 50.99 | 45.17 | 27.44 | `priority: clock + (1 + 9 * hits / (hits + 4)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 23 | 38.42 | 70.77 | 87.24 | 2.36 | 15.60 | 30.52 | 15.26 | 50.85 | 45.82 | 27.36 | `priority: clock + (1 + 6 * hits / (hits + 3)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 18 | 38.47 | 70.80 | 86.67 | 2.35 | 16.67 | 30.15 | 15.23 | 51.11 | 45.85 | 27.40 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 60); renew: -1; start: if(away, min(past + 2, 40), 0); ghosts: 3` |
| 26 | 38.52 | 70.77 | 87.23 | 2.35 | 16.94 | 30.06 | 14.83 | 50.81 | 47.67 | 26.02 | `priority: clock + max(1 + 6 * hits / (hits + 3), hits / 3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 38.62 | 70.86 | 87.41 | 2.36 | 17.39 | 30.68 | 15.09 | 50.81 | 45.86 | 27.14 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.65 | 70.75 | 87.13 | 2.34 | 18.30 | 29.57 | 14.51 | 50.70 | 49.34 | 25.24 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 21 | 38.81 | 70.84 | 87.23 | 2.35 | 17.14 | 30.60 | 15.18 | 50.83 | 48.62 | 26.51 | `priority: clock + (1 + 9 * hits / (hits + 6) + 3000 * hits / (res + 3000)) * 1000000 / (size + 52); renew: -1; start: if(away, min(past + 1, 30), 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 29 | 38.87 | 70.87 | 87.30 | 2.36 | 16.83 | 31.62 | 15.59 | 51.28 | 45.50 | 28.54 | `priority: clock + 0.8 * (prev - clock) + if(hit + away, 2.5, 1) * 1000000 / (size + 52); renew: -1; start: 0; ghosts: 2` |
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
| 25 | `priority: clock + max(1 + 9 * hits / (hits + 4), hits / 4) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.10; better on I, F, D, E | mean 38.34 | A +0.00, B +0.06, C +0.00, D -0.15, E +0.17, F +0.02, G +0.08, H +0.11, I -0.11 |
| 26 | `priority: clock + max(1 + 6 * hits / (hits + 3), hits / 3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.15; better on I, F, E | mean 38.52 | A -0.00, B -0.01, C -0.00, D +1.34, E -0.47, F -0.43, G -0.04, H +1.85, I -1.34 |
| 27 | `priority: clock + (1 + 9 * hits / (hits + 4)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.25; better on D, H | mean 38.39 | A +0.00, B +0.06, C +0.00, D -0.23, E +0.25, F +0.16, G +0.09, H +0.03, I +0.33 |
| 28 | `priority: clock + (1 + 10 * hits / (hits + 6)) * 1000000 / (size + 56) + 0.25 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.25; better on I, F, E | mean 38.34 | A +0.01, B +0.07, C +0.00, D +0.22, E +0.03, F -0.10, G +0.02, H +0.00, I -0.06 |
| 29 | `priority: clock + 0.8 * (prev - clock) + if(hit + away, 2.5, 1) * 1000000 / (size + 52); renew: -1; start: 0; ghosts: 2` | mean 38.50; better on D, G, B | mean 38.87 | A +0.08, B +0.50, C +0.01, D +0.42, E +1.46, F +0.40, G +0.38, H +0.35, I +1.43 |
| 30 | `priority: clock + (1 + 2 * hits / (1 + hits * min(size, 500) / 2500)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.35; better on I, G, E | mean 38.25 | A +0.05, B -0.23, C -0.00, D +0.37, E -0.15, F +0.01, G -0.40, H -0.13, I -0.12 |
| 31 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 56); renew: -1; start: if(away, past / 2 + 1 + 4 / (1 + away * clock * size / now / 1000000), 0); ghosts: 2` | mean 38.25; better on H, E, I, D | mean 38.13 | A +0.00, B -0.09, C +0.00, D -0.15, E -0.19, F -0.03, G -0.22, H -0.90, I -0.12 |
| 32 | `priority: clock + (1 + 12 * hits / (hits + 6)) * 1000000 / (size + 48); renew: -1; start: if(away, past * 0.7 + 2, 0); ghosts: 1` | mean 38.25; better on H, B | mean 38.27 | A -0.01, B -0.11, C +0.00, D -0.19, E +0.03, F +0.18, G -0.14, H -0.46, I +0.11 |

## Where policy 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 221,658, res 221,658, hits 0, size 50 | age 119,410, res 119,410, hits 1, size 86 |
| B | 86.20% | 35% | 25% | age 10,406, res 10,406, hits 0, size 140 | age 6,122, res 6,212, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 11,350, res 11,350, hits 0, size 94 | age 5,770, res 5,826, hits 0, size 94 |
| D | 12.20% | 11% | 1% | age 9,343, res 9,393, hits 1, size 702 | age 8,050, res 14,170, hits 6, size 1,025 |
| E | 27.91% | 56% | 16% | age 14,112, res 14,152, hits 0, size 189 | age 6,144, res 6,718, hits 1, size 292 |
| F | 11.44% | 60% | 9% | age 20,336, res 22,227, hits 1, size 564 | age 4,030, res 4,777, hits 1, size 808 |
| G | 50.27% | 52% | 25% | age 52,990, res 52,990, hits 0, size 43 | age 24,565, res 25,094, hits 0, size 68 |
| H | 36.93% | 86% | 3% | age 61,726, res 61,834, hits 0, size 44 | age 58,072, res 99,670, hits 5, size 44 |
| I | 22.33% | 90% | 6% | age 1,450, res 1,474, hits 0, size 102 | age 668, res 767, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,313, res 13,313, hits 0, size 95; it was requested again 294,836 requests later. Also in the sample, never requested again: age 9,403, res 9,403, hits 0, size 154.
* evicted: age 9,914, res 9,914, hits 0, size 147; it was requested again 78,254 requests later. Also in the sample, never requested again: age 8,035, res 8,035, hits 0, size 174.
* evicted: age 8,658, res 8,658, hits 0, size 172; it was requested again 23,547 requests later. Also in the sample, never requested again: age 5,675, res 5,675, hits 0, size 175.
* evicted: age 10,423, res 10,423, hits 0, size 134; it was requested again 142,120 requests later. Also in the sample, never requested again: age 9,862, res 9,862, hits 0, size 137.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
