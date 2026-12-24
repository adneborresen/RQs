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
| 29 | 38.08 | 70.55 | 86.45 | 2.33 | 17.18 | 29.65 | 14.76 | 50.30 | 45.40 | 26.08 | `priority: clock + (hits + min(1, 0.3 + size / 900)) / (hits + 30) * 14000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 25 | 38.11 | 70.54 | 86.50 | 2.34 | 17.00 | 29.79 | 14.85 | 50.36 | 45.30 | 26.34 | `priority: clock + (hits + min(1, 0.3 + size / 900)) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 31 | 38.14 | 70.53 | 86.46 | 2.34 | 16.74 | 29.93 | 15.02 | 50.34 | 45.46 | 26.45 | `priority: clock + min(hits + min(1, 0.3 + size / 900), 5 + hits / 5) * 1000000 / (size + 48) - 0.3 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 18 | 38.16 | 70.85 | 86.57 | 2.34 | 17.30 | 29.48 | 14.84 | 50.56 | 45.28 | 26.21 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 38.17 | 70.81 | 86.62 | 2.35 | 16.86 | 29.59 | 14.92 | 50.69 | 45.27 | 26.38 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48) - 0.3 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 27 | 38.17 | 70.87 | 86.47 | 2.34 | 17.44 | 29.53 | 14.91 | 50.43 | 45.39 | 26.17 | `priority: clock + min(hits + 0.5, 5 + hits / 5) * 1000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 32 | 38.19 | 70.52 | 86.13 | 2.34 | 17.06 | 29.86 | 14.97 | 50.61 | 45.32 | 26.86 | `priority: clock + (hits + min(1, 0.2 + size / 700)) / (hits + 20) * 10000000 / (size + 52); renew: -1; start: if(away, past / 2 + 3, 0); ghosts: 3` |
| 28 | 38.19 | 70.85 | 86.57 | 2.34 | 17.30 | 29.37 | 14.82 | 50.65 | 45.89 | 25.89 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / (1 + away / 20000) + 2, 0); ghosts: 2` |
| 30 | 38.23 | 70.84 | 86.74 | 2.35 | 16.56 | 29.73 | 15.12 | 50.91 | 45.09 | 26.70 | `priority: clock + min((hits + 0.5) / (hits + 20) * 10000000 / (size + 48), res * clock / now / 2 + 1200000 / (size + 48)); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 21 | 38.25 | 70.71 | 87.41 | 2.36 | 15.41 | 30.38 | 14.89 | 51.21 | 44.99 | 26.86 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 20 | 38.25 | 70.76 | 87.28 | 2.35 | 16.24 | 30.19 | 14.81 | 50.97 | 45.37 | 26.31 | `priority: clock + min(hits + 1, 5 + hits / 5) * 1000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 16 | 38.27 | 70.75 | 87.34 | 2.36 | 16.03 | 30.21 | 14.78 | 51.07 | 45.32 | 26.57 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 23 | 38.30 | 71.11 | 86.99 | 2.35 | 17.82 | 29.68 | 14.64 | 50.91 | 45.17 | 26.04 | `priority: clock + (hits + 0.6) / (hits + 30) * 10000000 / (size + 48) * (1 + 60 / (size + 48)); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` |
| 19 | 38.37 | 70.95 | 85.90 | 2.34 | 17.44 | 29.84 | 15.22 | 50.85 | 45.43 | 27.38 | `priority: clock + (hits + 0.4) / (hits + 25) * 10000000 / (size + 52); renew: -1; start: if(away, past / 2 + 4, 0); ghosts: 4` |
| 24 | 38.43 | 70.81 | 86.83 | 2.34 | 17.91 | 29.12 | 14.59 | 50.66 | 48.06 | 25.57 | `priority: clock + (hits + 0.6) / (hits + 35) * 15000000 / (size + 48) - 0.2 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 17 | 38.48 | 70.75 | 87.19 | 2.35 | 17.52 | 29.46 | 14.54 | 50.79 | 48.13 | 25.56 | `priority: clock + (hits + 1) / (hits + 50) * 20000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.48 | 70.76 | 87.11 | 2.35 | 16.15 | 30.38 | 15.07 | 51.24 | 46.17 | 27.11 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48) + min(away * clock / now, 2000000 / (size + 48)); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` |
| 12 | 38.53 | 70.78 | 87.53 | 2.36 | 16.83 | 30.65 | 14.85 | 51.15 | 45.81 | 26.80 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 14 | 38.78 | 70.82 | 87.71 | 2.36 | 16.18 | 31.41 | 15.51 | 51.39 | 45.59 | 28.05 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 48); renew: if(hits * gap < res, hits / 2, 0 - 1); start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 38.91 | 71.24 | 87.49 | 2.36 | 19.26 | 30.50 | 14.70 | 51.08 | 47.53 | 26.01 | `priority: clock + (hits + 1) * 1000000 / (size + 40) * (1 + 100 / (size + 40)); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.91 | 70.99 | 86.49 | 2.33 | 20.26 | 29.85 | 14.73 | 50.56 | 48.98 | 26.04 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 13 | 39.09 | 70.80 | 87.67 | 2.36 | 18.71 | 31.38 | 14.84 | 51.43 | 47.94 | 26.65 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` |
| 11 | 39.13 | 70.78 | 87.92 | 2.38 | 15.78 | 32.69 | 15.76 | 51.78 | 45.29 | 29.78 | `priority: clock + 0.8 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + min(1, 0.3 + size / 900)) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.03; better on D, B, G | mean 38.11 | A -0.31, B -0.06, C -0.01, D -0.31, E +0.31, F +0.01, G -0.20, H +0.01, I +0.12 |
| 26 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48) - 0.3 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.12; better on D, H | mean 38.17 | A -0.04, B +0.05, C +0.00, D -0.44, E +0.10, F +0.08, G +0.13, H -0.01, I +0.17 |
| 27 | `priority: clock + min(hits + 0.5, 5 + hits / 5) * 1000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.13; better on I, F, E | mean 38.17 | A +0.02, B -0.09, C -0.00, D +0.14, E +0.05, F +0.07, G -0.13, H +0.11, I -0.05 |
| 28 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / (1 + away / 20000) + 2, 0); ghosts: 2` | mean 38.12; better on I, E, F | mean 38.19 | A -0.00, B +0.00, C -0.01, D -0.01, E -0.12, F -0.02, G +0.09, H +0.61, I -0.32 |
| 29 | `priority: clock + (hits + min(1, 0.3 + size / 900)) / (hits + 30) * 14000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.05; better on I, E, F | mean 38.08 | A -0.30, B -0.11, C -0.01, D -0.12, E +0.16, F -0.08, G -0.26, H +0.12, I -0.14 |
| 30 | `priority: clock + min((hits + 0.5) / (hits + 20) * 10000000 / (size + 48), res * clock / now / 2 + 1200000 / (size + 48)); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.22; better on D, H | mean 38.23 | A -0.01, B +0.18, C +0.01, D -0.74, E +0.25, F +0.28, G +0.35, H -0.19, I +0.49 |
| 31 | `priority: clock + min(hits + min(1, 0.3 + size / 900), 5 + hits / 5) * 1000000 / (size + 48) - 0.3 * (prev - clock); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.02; better on D, H, I | mean 38.14 | A -0.32, B -0.11, C -0.00, D -0.56, E +0.44, F +0.18, G -0.22, H +0.17, I +0.24 |
| 32 | `priority: clock + (hits + min(1, 0.2 + size / 700)) / (hits + 20) * 10000000 / (size + 52); renew: -1; start: if(away, past / 2 + 3, 0); ghosts: 3` | mean 38.10; better on B, D, G | mean 38.19 | A -0.33, B -0.43, C -0.01, D -0.25, E +0.38, F +0.13, G +0.05, H +0.03, I +0.65 |

## Where policy 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.34% | 0% | 0% | age 158,937, res 158,937, hits 0, size 50 | age 116,344, res 116,589, hits 1, size 86 |
| B | 85.91% | 35% | 25% | age 9,338, res 9,338, hits 0, size 140 | age 6,052, res 6,149, hits 0, size 161 |
| C | 2.31% | 10% | 9% | age 10,535, res 10,535, hits 0, size 94 | age 5,432, res 5,482, hits 0, size 94 |
| D | 12.20% | 11% | 1% | age 7,441, res 7,522, hits 1, size 700 | age 8,570, res 15,126, hits 6, size 924 |
| E | 27.58% | 55% | 17% | age 7,181, res 7,188, hits 0, size 192 | age 6,354, res 7,316, hits 2, size 291 |
| F | 11.17% | 59% | 10% | age 15,278, res 15,694, hits 1, size 591 | age 2,838, res 3,268, hits 1, size 846 |
| G | 49.87% | 51% | 26% | age 43,636, res 43,636, hits 0, size 43 | age 23,918, res 24,394, hits 0, size 114 |
| H | 39.10% | 86% | 6% | age 25,628, res 25,648, hits 0, size 44 | age 38,472, res 79,208, hits 5, size 89 |
| I | 21.45% | 89% | 5% | age 761, res 763, hits 0, size 136 | age 441, res 521, hits 1, size 275 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,852, res 8,852, hits 0, size 159; it was requested again 5,015 requests later. Also in the sample, never requested again: age 9,154, res 9,186, hits 1, size 160.
* evicted: age 8,803, res 8,803, hits 0, size 154; it was requested again 503,893 requests later. Also in the sample, never requested again: age 6,804, res 6,804, hits 0, size 157.
* evicted: age 9,581, res 9,581, hits 0, size 127; it was requested again 199,428 requests later. Also in the sample, never requested again: age 7,745, res 7,745, hits 0, size 151.
* evicted: age 44,613, res 44,613, hits 2, size 147; it was requested again 184,108 requests later. Also in the sample, never requested again: age 6,583, res 6,583, hits 2, size 160.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
