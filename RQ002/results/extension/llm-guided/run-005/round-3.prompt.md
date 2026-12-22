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
| 22 | 38.33 | 70.74 | 87.12 | 2.35 | 16.07 | 30.40 | 15.25 | 50.71 | 45.10 | 27.26 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 24 | 38.36 | 70.55 | 86.87 | 2.34 | 16.78 | 30.30 | 14.97 | 50.73 | 45.61 | 27.12 | `priority: clock + (min(hits, 8) + min(1, size / 400 + 0.2)) * 1000000 / (size + 64); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 3` |
| 18 | 38.40 | 70.82 | 86.96 | 2.35 | 17.29 | 30.05 | 15.01 | 50.85 | 45.36 | 26.91 | `priority: clock + (min(hits, 6) + 0.6) * 1000000 / (size + 56); renew: -1; start: min(past, 6) / 2 + (away > 0); ghosts: 2` |
| 13 | 38.42 | 70.99 | 86.49 | 2.33 | 19.12 | 29.35 | 14.79 | 50.56 | 45.97 | 26.17 | `priority: clock + (min(hits, 12) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 38.42 | 70.84 | 86.90 | 2.35 | 17.25 | 30.08 | 14.96 | 51.05 | 45.44 | 26.94 | `priority: clock + (hits + 0.4) / (hits + 8) * 10000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 17 | 38.45 | 70.91 | 86.74 | 2.35 | 17.85 | 30.13 | 15.06 | 50.87 | 45.21 | 26.92 | `priority: clock + (min(hits, 4) + hits / 12 + 0.4) * 1000000 / (size + 64); renew: -1; start: min(past, 24) / 3 + (away > 0); ghosts: 3` |
| 23 | 38.56 | 71.00 | 86.54 | 2.34 | 19.04 | 29.56 | 14.96 | 50.67 | 46.16 | 26.73 | `priority: clock + (min(min(hits, 10), res / 300 + 2) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 11 | 38.65 | 70.80 | 87.48 | 2.36 | 17.11 | 30.86 | 15.07 | 51.08 | 45.64 | 27.45 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.66 | 70.90 | 86.74 | 2.35 | 18.34 | 30.23 | 15.18 | 50.84 | 46.04 | 27.37 | `priority: clock + (min(hits, 5) + 0.4) * 1000000 / (size + 64); renew: min(hits, 12) / 4 - 1; start: min(past, 4) / 2 + (away > 0); ghosts: 3` |
| 15 | 38.71 | 70.94 | 86.69 | 2.34 | 19.84 | 29.72 | 15.08 | 49.80 | 47.61 | 26.37 | `priority: if(hit, prev, clock + (hits + 0.25) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 38.89 | 70.78 | 87.39 | 2.36 | 18.80 | 29.81 | 14.68 | 51.15 | 48.93 | 26.13 | `priority: clock + (min(hits, res / 300) + 1) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` |
| 20 | 38.92 | 71.30 | 86.36 | 2.34 | 20.13 | 30.25 | 15.48 | 50.15 | 46.87 | 27.38 | `priority: if(hit, prev, clock + (hits + 0.25 + (res > 0)) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 2` |
| 9 | 39.14 | 70.76 | 87.02 | 2.34 | 20.62 | 29.36 | 14.55 | 50.83 | 51.34 | 25.41 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.15 | 70.87 | 87.77 | 2.36 | 18.70 | 31.35 | 14.96 | 51.32 | 47.23 | 27.79 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 4) - 1; start: 0; ghosts: 0` |
| 14 | 39.24 | 70.80 | 87.88 | 2.36 | 18.09 | 32.43 | 15.27 | 51.94 | 47.97 | 26.44 | `priority: clock + (hits + 1) * 1000000 / ((size + 44) * (res / 50000 + 1)); renew: -1; start: 0; ghosts: 0` |
| 10 | 40.32 | 71.15 | 87.22 | 2.33 | 27.19 | 30.09 | 14.64 | 50.02 | 54.63 | 25.58 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (min(hits, 4) + hits / 12 + 0.4) * 1000000 / (size + 64); renew: -1; start: min(past, 24) / 3 + (away > 0); ghosts: 3` | mean 38.20; better on D, H, I | mean 38.45 | A -0.08, B +0.25, C +0.01, D -1.26, E +0.78, F +0.27, G +0.30, H -0.76, I +0.75 |
| 18 | `priority: clock + (min(hits, 6) + 0.6) * 1000000 / (size + 56); renew: -1; start: min(past, 6) / 2 + (away > 0); ghosts: 2` | mean 38.15; better on D, H | mean 38.40 | A -0.17, B +0.47, C +0.01, D -1.82, E +0.70, F +0.22, G +0.29, H -0.61, I +0.74 |
| 19 | `priority: clock + (hits + 0.4) / (hits + 8) * 10000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` | mean 38.25; better on H, D, I | mean 38.42 | A -0.15, B +0.41, C +0.01, D -1.87, E +0.72, F +0.17, G +0.49, H -0.52, I +0.77 |
| 20 | `priority: if(hit, prev, clock + (hits + 0.25 + (res > 0)) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 2` | mean 38.20; better on H, D, I | mean 38.92 | A +0.36, B -0.33, C -0.00, D +0.29, E +0.53, F +0.40, G +0.35, H -0.74, I +1.01 |
| 21 | `priority: clock + (min(hits, 5) + 0.4) * 1000000 / (size + 64); renew: min(hits, 12) / 4 - 1; start: min(past, 4) / 2 + (away > 0); ghosts: 3` | mean 38.35; better on I, F, H | mean 38.66 | A -0.09, B +0.25, C +0.01, D -0.78, E +0.88, F +0.39, G +0.27, H +0.07, I +1.20 |
| 22 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` | mean 38.30; better on E, B, G | mean 38.33 | A -0.05, B -0.37, C -0.00, D -1.04, E -0.47, F +0.18, G -0.37, H -0.55, I -0.20 |
| 23 | `priority: clock + (min(min(hits, 10), res / 300 + 2) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` | mean 38.40; better on E, D | mean 38.56 | A +0.01, B +0.05, C +0.01, D -0.08, E +0.21, F +0.17, G +0.10, H +0.19, I +0.56 |
| 24 | `priority: clock + (min(hits, 8) + min(1, size / 400 + 0.2)) * 1000000 / (size + 64); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 3` | mean 38.10; better on D, H | mean 38.36 | A -0.44, B +0.38, C +0.01, D -2.34, E +0.95, F +0.18, G +0.17, H -0.35, I +0.95 |

## Where policy 22 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.43% | 0% | 0% | age 276,620, res 276,620, hits 0, size 50 | age 141,807, res 141,807, hits 0, size 86 |
| B | 86.63% | 36% | 25% | age 12,407, res 12,407, hits 0, size 140 | age 6,570, res 6,712, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,879, res 12,879, hits 0, size 94 | age 6,227, res 6,268, hits 0, size 94 |
| D | 12.30% | 11% | 0% | age 6,405, res 6,416, hits 0, size 702 | age 8,735, res 15,090, hits 5, size 930 |
| E | 28.39% | 57% | 17% | age 18,390, res 18,440, hits 0, size 191 | age 6,611, res 6,957, hits 1, size 300 |
| F | 11.58% | 61% | 10% | age 17,556, res 18,625, hits 1, size 590 | age 3,882, res 4,462, hits 0, size 830 |
| G | 50.60% | 52% | 26% | age 72,482, res 72,493, hits 0, size 43 | age 26,787, res 27,393, hits 0, size 67 |
| H | 38.11% | 86% | 5% | age 95,950, res 95,977, hits 0, size 44 | age 57,178, res 75,050, hits 3, size 68 |
| I | 22.53% | 90% | 7% | age 1,958, res 1,963, hits 0, size 102 | age 752, res 857, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,184, res 12,184, hits 0, size 142; it was requested again 216,886 requests later. Also in the sample, never requested again: age 10,937, res 10,937, hits 0, size 157.
* evicted: age 10,520, res 10,520, hits 0, size 168; it was requested again 182,144 requests later. Also in the sample, never requested again: age 7,342, res 7,342, hits 0, size 176.
* evicted: age 15,983, res 15,983, hits 0, size 93; it was requested again 358,283 requests later. Also in the sample, never requested again: age 11,253, res 11,253, hits 0, size 128.
* evicted: age 11,516, res 11,516, hits 0, size 152; it was requested again 179,926 requests later. Also in the sample, never requested again: age 3,000, res 7,321, hits 1, size 170.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
