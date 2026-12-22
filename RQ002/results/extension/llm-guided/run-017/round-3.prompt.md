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
| 19 | 38.34 | 70.78 | 87.12 | 2.35 | 16.36 | 29.95 | 14.96 | 50.62 | 46.28 | 26.66 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 20 | 38.36 | 71.25 | 86.86 | 2.35 | 17.87 | 29.35 | 14.85 | 49.95 | 46.50 | 26.24 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48) * (1 + 100 / (size + 48)); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 15 | 38.40 | 70.85 | 86.85 | 2.34 | 17.72 | 29.42 | 14.88 | 50.17 | 47.21 | 26.14 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 21 | 38.42 | 70.79 | 87.26 | 2.36 | 16.22 | 30.43 | 15.05 | 51.23 | 45.12 | 27.30 | `priority: clock + (min(hits, 6) + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past / 2 + 1); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 18 | 38.44 | 70.88 | 86.88 | 2.35 | 18.00 | 30.03 | 15.09 | 50.17 | 45.79 | 26.73 | `priority: clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48); renew: min(hits, 8) / 2 - 1; start: min(away, past + 1); ghosts: 1` |
| 23 | 38.44 | 70.83 | 86.98 | 2.35 | 17.64 | 29.87 | 15.16 | 50.54 | 45.62 | 26.98 | `priority: clock + (min(min(hits, 1 + res / 500), 6) + 0.5) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 17 | 38.46 | 70.81 | 87.05 | 2.35 | 16.67 | 30.26 | 15.25 | 50.48 | 46.12 | 27.13 | `priority: clock + (min(hits, 4) + 0.6) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 12 | 38.65 | 70.82 | 87.11 | 2.35 | 17.70 | 30.48 | 15.31 | 50.49 | 46.29 | 27.31 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 3) - 1; start: min(away, 1); ghosts: 1` |
| 22 | 38.69 | 70.89 | 87.21 | 2.35 | 16.79 | 31.26 | 15.57 | 50.60 | 45.51 | 27.98 | `priority: clock + 0.75 * (prev - clock) + (hit + 0.5 + (away > 0)) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.81 | 70.88 | 87.02 | 2.35 | 19.74 | 30.10 | 14.96 | 50.37 | 47.33 | 26.57 | `priority: if(hit, prev, clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48)); renew: min(hits, 5) - 1; start: min(away, past + 1); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.92 | 70.76 | 87.13 | 2.34 | 19.28 | 29.56 | 14.52 | 50.70 | 50.77 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 14 | 39.19 | 70.78 | 87.09 | 2.36 | 20.72 | 29.11 | 14.56 | 50.66 | 51.09 | 26.35 | `priority: clock + (min(hits, res / 1000) + 0.5) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.20 | 71.00 | 87.42 | 2.35 | 20.01 | 31.51 | 15.27 | 50.54 | 46.97 | 27.68 | `priority: prev - 0.1 * (prev - clock) + (hit + 0.5) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 10 | 39.39 | 70.99 | 86.25 | 2.33 | 21.72 | 29.30 | 14.98 | 50.38 | 52.62 | 25.97 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: min(away, past + 1); ghosts: 3` |
| 16 | 39.51 | 71.26 | 86.97 | 2.33 | 21.05 | 30.07 | 15.11 | 50.13 | 52.94 | 25.71 | `priority: clock + (hits + 0.5) * (1 + 10000 / (gap + 5000)) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` |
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
| 17 | `priority: clock + (min(hits, 4) + 0.6) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.20; better on D, H | mean 38.46 | A -0.05, B +0.20, C +0.01, D -1.05, E +0.84, F +0.37, G +0.32, H -1.09, I +0.99 |
| 18 | `priority: clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48); renew: min(hits, 8) / 2 - 1; start: min(away, past + 1); ghosts: 1` | mean 38.30; better on H, I, F | mean 38.44 | A +0.03, B +0.03, C +0.00, D +0.28, E +0.61, F +0.22, G +0.00, H -1.42, I +0.59 |
| 19 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.20; better on D, H, I | mean 38.34 | A -0.07, B +0.27, C +0.01, D -1.36, E +0.53, F +0.09, G +0.46, H -0.93, I +0.51 |
| 20 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48) * (1 + 100 / (size + 48)); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.40; better on G, B, H | mean 38.36 | A +0.39, B +0.02, C +0.01, D +0.15, E -0.07, F -0.03, G -0.21, H -0.71, I +0.09 |
| 21 | `priority: clock + (min(hits, 6) + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past / 2 + 1); ghosts: 2` | mean 38.20; better on D, H | mean 38.42 | A -0.06, B +0.42, C +0.01, D -1.50, E +1.01, F +0.17, G +1.07, H -2.09, I +1.16 |
| 22 | `priority: clock + 0.75 * (prev - clock) + (hit + 0.5 + (away > 0)) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 1` | mean 38.60; better on H, D | mean 38.69 | A +0.04, B +0.37, C +0.01, D -0.93, E +1.85, F +0.70, G +0.44, H -1.70, I +1.83 |
| 23 | `priority: clock + (min(min(hits, 1 + res / 500), 6) + 0.5) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.30; better on E, F | mean 38.44 | A -0.02, B +0.14, C +0.01, D -0.08, E +0.45, F +0.29, G +0.38, H -1.60, I +0.84 |
| 24 | `priority: if(hit, prev, clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48)); renew: min(hits, 5) - 1; start: min(away, past + 1); ghosts: 1` | mean 38.30; better on E, I, F | mean 38.81 | A +0.05, B -0.09, C -0.00, D +2.04, E -0.38, F -0.35, G -0.12, H +1.03, I -0.74 |

## Where policy 19 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.45% | 0% | 0% | age 249,163, res 249,163, hits 0, size 50 | age 106,520, res 106,520, hits 1, size 86 |
| B | 86.64% | 36% | 25% | age 11,868, res 11,868, hits 0, size 141 | age 6,482, res 6,578, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,434, res 12,434, hits 0, size 94 | age 6,278, res 6,342, hits 0, size 94 |
| D | 12.15% | 10% | 1% | age 5,784, res 5,870, hits 0, size 702 | age 7,778, res 14,348, hits 6, size 954 |
| E | 27.89% | 56% | 17% | age 15,231, res 15,238, hits 0, size 186 | age 6,314, res 6,712, hits 1, size 282 |
| F | 11.36% | 60% | 10% | age 18,006, res 19,266, hits 1, size 560 | age 4,110, res 4,872, hits 1, size 805 |
| G | 50.51% | 52% | 27% | age 71,602, res 71,602, hits 0, size 43 | age 27,330, res 27,910, hits 0, size 67 |
| H | 41.37% | 86% | 9% | age 53,338, res 53,342, hits 0, size 44 | age 32,630, res 39,336, hits 2, size 44 |
| I | 21.93% | 90% | 7% | age 1,630, res 1,632, hits 0, size 102 | age 722, res 834, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,345, res 11,345, hits 0, size 148; it was requested again 152,969 requests later. Also in the sample, never requested again: age 8,035, res 8,035, hits 0, size 171.
* evicted: age 16,164, res 16,164, hits 0, size 87; it was requested again 430,944 requests later. Also in the sample, never requested again: age 8,781, res 8,781, hits 0, size 147.
* evicted: age 10,456, res 10,456, hits 0, size 158; it was requested again 794,813 requests later. Also in the sample, never requested again: age 2,450, res 2,450, hits 0, size 170.
* evicted: age 13,624, res 13,624, hits 0, size 114; it was requested again 166,727 requests later. Also in the sample, never requested again: age 63,280, res 157,359, hits 7, size 170.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
