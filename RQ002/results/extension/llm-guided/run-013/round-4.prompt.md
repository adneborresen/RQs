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
| 28 | 38.09 | 70.83 | 86.83 | 2.35 | 16.06 | 29.88 | 14.92 | 51.15 | 43.95 | 26.88 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 4 / (1 + away * clock / now * (size + 40) / 2000000), 0); ghosts: 3` |
| 31 | 38.27 | 70.80 | 86.83 | 2.35 | 16.58 | 29.21 | 14.75 | 51.22 | 46.47 | 26.19 | `priority: max(prev, clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 8 * gap * clock / now)); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 30 | 38.30 | 70.77 | 86.81 | 2.35 | 16.60 | 29.79 | 14.85 | 51.23 | 45.94 | 26.41 | `priority: clock + (hits + 2) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2 + 120000 / (away + 20000), 0); ghosts: 3` |
| 25 | 38.36 | 70.82 | 86.93 | 2.35 | 16.31 | 30.01 | 14.97 | 51.26 | 45.50 | 27.04 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 38.36 | 70.83 | 86.79 | 2.35 | 16.84 | 29.85 | 14.90 | 51.12 | 45.86 | 26.73 | `priority: clock + (min(hits, hits * 0.3 + 5) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 32 | 38.37 | 70.81 | 86.97 | 2.35 | 16.05 | 30.03 | 15.02 | 51.27 | 45.62 | 27.16 | `priority: clock + (hits * 12 / (hits + 12) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.8 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 27 | 38.42 | 70.92 | 86.36 | 2.35 | 17.15 | 29.91 | 15.12 | 51.10 | 45.50 | 27.42 | `priority: clock + (hits * 20 / (hits + 20) + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2 + 60000 / (away + 20000), 0); ghosts: 4` |
| 22 | 38.43 | 70.84 | 86.74 | 2.34 | 17.47 | 29.80 | 14.69 | 51.06 | 46.86 | 26.11 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 26 | 38.44 | 70.80 | 86.86 | 2.35 | 17.26 | 29.28 | 14.79 | 51.24 | 47.14 | 26.22 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 4 * (res + away) * clock / now); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` |
| 19 | 38.46 | 70.85 | 87.39 | 2.36 | 16.01 | 30.57 | 14.97 | 51.55 | 45.10 | 27.38 | `priority: clock + (hits * 12 / (hits + 12) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 24 | 38.55 | 70.95 | 86.45 | 2.34 | 18.38 | 29.94 | 14.71 | 51.03 | 46.71 | 26.47 | `priority: clock + (hits + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2, 0); ghosts: 4` |
| 20 | 38.61 | 70.83 | 87.28 | 2.36 | 17.74 | 29.60 | 14.71 | 51.43 | 47.32 | 26.26 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 8 * (res + away) * clock / now); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 21 | 38.64 | 70.95 | 87.20 | 2.35 | 18.52 | 30.14 | 14.81 | 51.18 | 45.72 | 26.90 | `priority: clock + (prev - clock) * 0.5 + (min(hits, 8) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 17 | 38.68 | 70.87 | 87.23 | 2.35 | 18.12 | 30.24 | 14.63 | 51.31 | 47.16 | 26.17 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 23 | 38.77 | 70.66 | 87.22 | 2.34 | 17.99 | 30.29 | 14.69 | 51.23 | 48.35 | 26.12 | `priority: clock + (hits + 1) * 1000000 / (size + 100); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 11 | 38.83 | 71.11 | 86.50 | 2.33 | 20.37 | 29.84 | 14.70 | 50.57 | 48.09 | 25.96 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1, 0); ghosts: 3` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 18 | 39.10 | 70.83 | 87.02 | 2.34 | 20.56 | 29.33 | 14.52 | 50.84 | 51.06 | 25.40 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.29 | 71.24 | 86.71 | 2.34 | 20.97 | 32.09 | 15.26 | 50.43 | 47.18 | 27.34 | `priority: prev + if(hit + away, 1.3, 0.25) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 2` |
| 12 | 39.58 | 70.95 | 87.32 | 2.35 | 22.99 | 30.86 | 14.72 | 50.60 | 50.46 | 25.96 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 40.06 | 71.06 | 87.44 | 2.34 | 25.74 | 30.88 | 14.79 | 50.58 | 51.85 | 25.88 | `priority: clock + (min(hits, res / gap) + 0.3) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` |
| 14 | 40.24 | 71.13 | 87.41 | 2.33 | 26.23 | 30.33 | 14.77 | 50.32 | 53.80 | 25.81 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: if(gap * hits < res, hits * 0.5, -1); start: 0; ghosts: 0` |
| 13 | 40.32 | 71.18 | 87.36 | 2.35 | 26.66 | 32.16 | 15.04 | 50.11 | 51.17 | 26.83 | `priority: prev + (hit + 0.3) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.25; better on D, H | mean 38.36 | A -0.01, B +0.19, C +0.02, D -1.16, E +0.22, F +0.29, G +0.20, H -1.35, I +0.94 |
| 26 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 4 * (res + away) * clock / now); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.35; better on D, E, H | mean 38.44 | A -0.04, B +0.12, C +0.01, D -0.21, E -0.52, F +0.10, G +0.18, H +0.28, I +0.12 |
| 27 | `priority: clock + (hits * 20 / (hits + 20) + 0.6) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2 + 60000 / (away + 20000), 0); ghosts: 4` | mean 38.25; better on D, H | mean 38.42 | A -0.03, B -0.09, C +0.01, D -1.23, E -0.03, F +0.40, G +0.06, H -1.21, I +0.95 |
| 28 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 4 / (1 + away * clock / now * (size + 40) / 2000000), 0); ghosts: 3` | mean 38.20; better on D, H, B | mean 38.09 | A -0.01, B +0.09, C +0.02, D -1.42, E +0.08, F +0.23, G +0.09, H -2.91, I +0.77 |
| 29 | `priority: clock + (min(hits, hits * 0.3 + 5) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.25; better on D, H | mean 38.36 | A -0.00, B +0.05, C +0.01, D -0.64, E +0.05, F +0.21, G +0.07, H -1.00, I +0.62 |
| 30 | `priority: clock + (hits + 2) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.5 + 2 + 120000 / (away + 20000), 0); ghosts: 3` | mean 38.35; better on D, H | mean 38.30 | A -0.06, B +0.07, C +0.01, D -0.88, E -0.00, F +0.16, G +0.17, H -0.92, I +0.30 |
| 31 | `priority: max(prev, clock + min((hits + 1) * 1000000 / (size + 40), 2000000 / (size + 40) + 8 * gap * clock / now)); renew: -1; start: if(away, past * 0.5 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.45; better on D, H, B | mean 38.27 | A -0.04, B -0.45, C -0.01, D -1.15, E -0.39, F +0.04, G -0.21, H -0.86, I -0.07 |
| 32 | `priority: clock + (hits * 12 / (hits + 12) + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past * 0.8 + 1 + 60000 / (away + 20000), 0); ghosts: 3` | mean 38.25; better on E, I, B | mean 38.37 | A -0.03, B -0.42, C -0.01, D +0.04, E -0.54, F +0.05, G -0.28, H +0.52, I -0.22 |

## Where policy 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.46% | 0% | 0% | age 257,356, res 257,356, hits 0, size 50 | age 136,319, res 136,319, hits 0, size 86 |
| B | 86.35% | 36% | 25% | age 10,605, res 10,605, hits 0, size 140 | age 5,764, res 5,833, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 11,270, res 11,270, hits 0, size 94 | age 5,560, res 5,615, hits 0, size 94 |
| D | 12.15% | 10% | 0% | age 13,376, res 13,432, hits 1, size 702 | age 8,062, res 14,533, hits 6, size 944 |
| E | 27.85% | 56% | 15% | age 15,913, res 15,974, hits 1, size 186 | age 5,374, res 6,022, hits 1, size 285 |
| F | 11.29% | 60% | 8% | age 20,078, res 21,696, hits 1, size 564 | age 3,107, res 3,751, hits 0, size 820 |
| G | 50.60% | 52% | 25% | age 55,577, res 55,612, hits 0, size 43 | age 22,552, res 22,930, hits 0, size 62 |
| H | 36.22% | 86% | 3% | age 79,865, res 79,904, hits 0, size 44 | age 71,124, res 126,515, hits 5, size 44 |
| I | 22.20% | 90% | 5% | age 1,508, res 1,550, hits 0, size 102 | age 515, res 590, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 10,027, res 10,027, hits 0, size 144; it was requested again 130,555 requests later. Also in the sample, never requested again: age 11,570, res 11,570, hits 2, size 156.
* evicted: age 9,271, res 9,271, hits 0, size 163; it was requested again 391,320 requests later. Also in the sample, never requested again: age 5,292, res 5,306, hits 1, size 175.
* evicted: age 10,832, res 10,832, hits 0, size 129; it was requested again 163,809 requests later. Also in the sample, never requested again: age 6,986, res 6,986, hits 0, size 142.
* evicted: age 10,006, res 10,006, hits 0, size 144; it was requested again 95,076 requests later. Also in the sample, never requested again: age 9,115, res 9,115, hits 0, size 145.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
