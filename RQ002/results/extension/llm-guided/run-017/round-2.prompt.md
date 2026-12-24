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
| 15 | 38.40 | 70.85 | 86.85 | 2.34 | 17.72 | 29.42 | 14.88 | 50.17 | 47.21 | 26.14 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 12 | 38.65 | 70.82 | 87.11 | 2.35 | 17.70 | 30.48 | 15.31 | 50.49 | 46.29 | 27.31 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 3) - 1; start: min(away, 1); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.92 | 70.76 | 87.13 | 2.34 | 19.28 | 29.56 | 14.52 | 50.70 | 50.77 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.10; better on H, I, G, E | mean 38.92 | A -0.05, B -0.30, C -0.02, D +0.47, E -0.94, F -0.11, G -0.29, H +2.30, I -0.58 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: min(away, past + 1); ghosts: 3` | mean 37.80; better on B, H, G | mean 39.39 | A +0.19, B -1.19, C -0.03, D +2.91, E -1.20, F +0.35, G -0.61, H +4.16, I +0.13 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 12 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 3) - 1; start: min(away, 1); ghosts: 1` | mean 38.30; better on E, B, H | mean 38.65 | A +0.02, B -0.32, C -0.00, D -1.11, E -0.02, F +0.69, G -0.50, H -2.17, I +1.47 |
| 13 | `priority: prev - 0.1 * (prev - clock) + (hit + 0.5) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, D, C | mean 39.20 | A +0.20, B -0.01, C -0.00, D +1.21, E +1.01, F +0.64, G -0.45, H -1.50, I +1.84 |
| 14 | `priority: clock + (min(hits, res / 1000) + 0.5) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` | mean 38.80; better on E, F, B | mean 39.19 | A -0.02, B -0.34, C +0.00, D +1.91, E -1.39, F -0.06, G -0.34, H +2.63, I +0.52 |
| 15 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.00; better on H, E, I | mean 38.40 | A +0.05, B -0.59, C -0.01, D -1.09, E -1.08, F +0.25, G -0.83, H -1.25, I +0.31 |
| 16 | `priority: clock + (hits + 0.5) * (1 + 10000 / (gap + 5000)) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.00; better on H, I, F | mean 39.51 | A +0.46, B -0.46, C -0.03, D +2.24, E -0.44, F +0.48, G -0.87, H +4.48, I -0.13 |

## Where policy 15 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.47% | 0% | 0% | age 219,019, res 219,019, hits 0, size 50 | age 88,319, res 89,516, hits 1, size 86 |
| B | 86.32% | 36% | 25% | age 10,703, res 10,703, hits 0, size 141 | age 6,294, res 6,386, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,774, res 11,774, hits 0, size 94 | age 6,099, res 6,158, hits 0, size 94 |
| D | 12.70% | 14% | 1% | age 3,109, res 3,114, hits 0, size 702 | age 8,171, res 14,252, hits 6, size 1,000 |
| E | 27.32% | 55% | 16% | age 11,127, res 11,139, hits 0, size 179 | age 7,635, res 8,477, hits 2, size 272 |
| F | 11.19% | 59% | 9% | age 15,420, res 16,440, hits 1, size 540 | age 3,722, res 4,482, hits 1, size 801 |
| G | 50.15% | 52% | 26% | age 67,493, res 67,493, hits 0, size 43 | age 28,020, res 28,762, hits 0, size 68 |
| H | 43.52% | 86% | 12% | age 34,186, res 34,192, hits 0, size 44 | age 25,960, res 31,924, hits 3, size 89 |
| I | 21.49% | 89% | 6% | age 1,152, res 1,152, hits 0, size 102 | age 670, res 762, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 14,106, res 14,106, hits 0, size 93; it was requested again 296,980 requests later. Also in the sample, never requested again: age 2,591, res 2,591, hits 0, size 155.
* evicted: age 10,964, res 10,964, hits 0, size 134; it was requested again 246,000 requests later. Also in the sample, never requested again: age 5,904, res 5,904, hits 0, size 139.
* evicted: age 10,182, res 10,182, hits 0, size 147; it was requested again 125,819 requests later. Also in the sample, never requested again: age 1,645, res 1,645, hits 0, size 176.
* evicted: age 10,297, res 10,297, hits 0, size 144; it was requested again 387,843 requests later. Also in the sample, never requested again: age 7,603, res 122,696, hits 11, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
