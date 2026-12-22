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
| 18 | 38.16 | 70.85 | 86.57 | 2.34 | 17.30 | 29.48 | 14.84 | 50.56 | 45.28 | 26.21 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` |
| 21 | 38.25 | 70.71 | 87.41 | 2.36 | 15.41 | 30.38 | 14.89 | 51.21 | 44.99 | 26.86 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 20 | 38.25 | 70.76 | 87.28 | 2.35 | 16.24 | 30.19 | 14.81 | 50.97 | 45.37 | 26.31 | `priority: clock + min(hits + 1, 5 + hits / 5) * 1000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 16 | 38.27 | 70.75 | 87.34 | 2.36 | 16.03 | 30.21 | 14.78 | 51.07 | 45.32 | 26.57 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 17 | `priority: clock + (hits + 1) / (hits + 50) * 20000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on I, E, F | mean 38.48 | A +0.00, B -0.15, C -0.01, D +1.49, E -0.74, F -0.24, G -0.28, H +2.81, I -1.01 |
| 18 | `priority: clock + (hits + 0.5) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 2, 0); ghosts: 2` | mean 38.10; better on B, G, E | mean 38.16 | A +0.11, B -0.77, C -0.01, D +1.27, E -0.72, F +0.06, G -0.50, H -0.04, I -0.35 |
| 19 | `priority: clock + (hits + 0.4) / (hits + 25) * 10000000 / (size + 52); renew: -1; start: if(away, past / 2 + 4, 0); ghosts: 4` | mean 38.30; better on B, G | mean 38.37 | A +0.21, B -1.44, C -0.02, D +1.41, E -0.36, F +0.44, G -0.21, H +0.11, I +0.81 |
| 20 | `priority: clock + min(hits + 1, 5 + hits / 5) * 1000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` | mean 38.20; better on I, F, E | mean 38.25 | A +0.01, B -0.06, C -0.00, D +0.21, E -0.01, F +0.03, G -0.10, H +0.05, I -0.26 |
| 21 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` | mean 38.20; better on H, D, B | mean 38.25 | A -0.04, B +0.07, C +0.00, D -0.62, E +0.17, F +0.11, G +0.15, H -0.33, I +0.30 |
| 22 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48) + min(away * clock / now, 2000000 / (size + 48)); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` | mean 38.15; better on B, G, H | mean 38.48 | A +0.01, B -0.23, C -0.00, D +0.12, E +0.17, F +0.29, G +0.17, H +0.85, I +0.55 |
| 23 | `priority: clock + (hits + 0.6) / (hits + 30) * 10000000 / (size + 48) * (1 + 60 / (size + 48)); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 2` | mean 38.25; better on H, B, G | mean 38.30 | A +0.36, B -0.35, C -0.00, D +1.79, E -0.53, F -0.14, G -0.16, H -0.15, I -0.52 |
| 24 | `priority: clock + (hits + 0.6) / (hits + 35) * 15000000 / (size + 48) - 0.2 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.05; better on E, I, B | mean 38.43 | A +0.07, B -0.51, C -0.02, D +1.88, E -1.09, F -0.19, G -0.41, H +2.75, I -1.00 |

## Where policy 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.47% | 0% | 0% | age 210,819, res 210,819, hits 0, size 50 | age 60,009, res 60,641, hits 1, size 86 |
| B | 86.04% | 35% | 25% | age 9,878, res 9,878, hits 0, size 140 | age 5,864, res 5,914, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,068, res 11,068, hits 0, size 94 | age 5,649, res 5,713, hits 0, size 94 |
| D | 12.52% | 13% | 1% | age 4,548, res 4,616, hits 0, size 701 | age 7,415, res 13,670, hits 6, size 980 |
| E | 27.40% | 55% | 15% | age 10,308, res 10,327, hits 0, size 184 | age 7,530, res 8,211, hits 2, size 274 |
| F | 11.14% | 59% | 8% | age 19,633, res 20,854, hits 1, size 536 | age 3,550, res 4,280, hits 1, size 801 |
| G | 50.13% | 52% | 25% | age 53,718, res 53,718, hits 0, size 43 | age 24,531, res 24,982, hits 0, size 68 |
| H | 38.45% | 86% | 5% | age 42,814, res 42,898, hits 0, size 44 | age 47,582, res 78,104, hits 4, size 68 |
| I | 21.67% | 89% | 5% | age 1,026, res 1,032, hits 0, size 102 | age 551, res 632, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 41,990, res 60,687, hits 2, size 150; it was requested again 181,148 requests later. Also in the sample, never requested again: age 27,525, res 27,525, hits 2, size 155.
* evicted: age 8,695, res 8,695, hits 0, size 164; it was requested again 357,948 requests later. Also in the sample, never requested again: age 7,648, res 7,648, hits 0, size 169.
* evicted: age 11,339, res 11,339, hits 0, size 112; it was requested again 358,985 requests later. Also in the sample, never requested again: age 13,156, res 13,159, hits 1, size 123.
* evicted: age 9,539, res 9,539, hits 0, size 140; it was requested again 145,335 requests later. Also in the sample, never requested again: age 5,233, res 5,233, hits 0, size 157.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
