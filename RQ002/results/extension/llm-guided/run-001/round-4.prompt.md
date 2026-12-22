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
| 31 | 38.22 | 70.74 | 87.33 | 2.36 | 15.86 | 30.08 | 14.75 | 51.28 | 44.95 | 26.60 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 56); renew: -1; start: if(away, 1 + past / (1 + away * clock / now * size / 500000), 0); ghosts: 2` |
| 30 | 38.31 | 70.73 | 87.51 | 2.36 | 15.26 | 30.62 | 14.94 | 51.32 | 45.09 | 26.99 | `priority: clock + ((hits + 1) / (hits + 6) + hits / 150) * 1000000 / (size + 48); renew: -1; start: if(away, 0.75 * past + 1, 0); ghosts: 1` |
| 29 | 38.37 | 70.73 | 87.41 | 2.36 | 15.62 | 30.41 | 14.87 | 51.40 | 45.49 | 27.01 | `priority: clock + (hits + 1) / (hits + 10) * 1000000 / (size + 56); renew: -1; start: if(away, 0.75 * past + 1, 0); ghosts: 2` |
| 17 | 38.37 | 70.74 | 87.21 | 2.35 | 16.40 | 29.75 | 14.68 | 51.11 | 46.82 | 26.28 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 56); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 19 | 38.39 | 70.74 | 87.24 | 2.35 | 16.84 | 29.63 | 14.63 | 50.87 | 47.40 | 25.76 | `priority: clock + ((hits + 1) / (hits + 16) + hits / 200) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 18 | 38.43 | 70.72 | 87.55 | 2.36 | 15.13 | 30.91 | 15.12 | 51.40 | 44.99 | 27.65 | `priority: clock + (hits + 1) / (hits + 6) * 1000000 / (size + 48); renew: -1; start: if(away, 0.75 * past + 1, 0); ghosts: 1` |
| 20 | 38.46 | 70.74 | 87.22 | 2.35 | 16.50 | 29.85 | 14.76 | 51.26 | 47.00 | 26.46 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 64); renew: -1; start: if(away, (past + 2) * 100000 / (away + 100000), 0); ghosts: 3` |
| 25 | 38.49 | 70.69 | 87.33 | 2.36 | 16.24 | 29.81 | 14.87 | 51.35 | 47.15 | 26.59 | `priority: clock + min((hits + 1) / (hits + 16) * 1000000 / (size + 64), 100000 / (size + 64) + 4 * (res + gap) * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 27 | 38.51 | 70.69 | 87.31 | 2.35 | 17.05 | 29.40 | 14.73 | 51.14 | 47.96 | 25.95 | `priority: clock + min((hits + 1) / (hits + 40) * 2500000 / (size + 56), 100000 / (size + 56) + 4 * (res + gap) * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 28 | 38.52 | 70.74 | 87.34 | 2.35 | 16.19 | 30.11 | 14.81 | 51.29 | 47.17 | 26.67 | `priority: clock + (hits + 1) / (hits + 16 + res * clock / now * size / 60000) * 1000000 / (size + 60); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 15 | 38.54 | 70.78 | 87.55 | 2.36 | 16.62 | 30.78 | 14.92 | 51.19 | 45.59 | 27.05 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 24 | 38.57 | 70.96 | 87.57 | 2.36 | 16.80 | 30.81 | 14.99 | 51.24 | 45.28 | 27.16 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 12); renew: -1; start: 0; ghosts: 0` |
| 16 | 38.59 | 70.93 | 86.79 | 2.34 | 19.24 | 29.26 | 14.71 | 50.62 | 47.62 | 25.84 | `priority: clock + min(hits + 0.4, 20) * 1000000 / (size + 60); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: if(away, 0.75 * past + 1, 0); ghosts: 2` |
| 26 | 38.62 | 70.69 | 87.36 | 2.37 | 15.74 | 30.59 | 15.28 | 51.30 | 47.01 | 27.23 | `priority: clock + min((hits + 1) / (hits + 16) * 1000000 / (size + 52), 100000 / (size + 52) + 25 * gap * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 23 | 38.91 | 70.68 | 87.53 | 2.40 | 15.60 | 31.89 | 16.03 | 51.68 | 45.48 | 28.93 | `priority: clock + 1000000 / (size + 44) + min(hits * 1000000 / (size + 44), 8 * gap * clock / now); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 32 | 38.97 | 70.78 | 87.73 | 2.36 | 15.84 | 32.38 | 15.43 | 51.59 | 46.05 | 28.60 | `priority: clock + (hits + 1) / (16 + res * clock / now * size / 6000) * 1000000 / (size + 52); renew: -1; start: if(away, 0.5 * past + 1, 0); ghosts: 1` |
| 11 | 38.99 | 70.82 | 87.56 | 2.36 | 18.91 | 30.66 | 14.72 | 51.25 | 48.58 | 26.07 | `priority: clock + (hits + 1) * 1000000 / (size + 44); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: 0; ghosts: 0` |
| 14 | 39.12 | 70.47 | 87.39 | 2.34 | 18.38 | 30.75 | 14.84 | 50.96 | 51.12 | 25.82 | `priority: clock + (hits + 1) * 1000000 / (size + 250); renew: -1; start: 0; ghosts: 0` |
| 22 | 39.12 | 70.75 | 87.46 | 2.36 | 16.00 | 32.17 | 15.82 | 51.69 | 46.47 | 29.35 | `priority: clock + 0.95 * (prev - clock) + if(away, 3, 1) * 1000000 / (size + 52); renew: -1; start: 0; ghosts: 2` |
| 21 | 39.15 | 70.80 | 87.89 | 2.37 | 16.48 | 32.58 | 15.60 | 51.67 | 45.53 | 29.46 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.61 | 70.99 | 86.20 | 2.33 | 22.65 | 29.45 | 15.11 | 50.54 | 52.88 | 26.30 | `priority: clock + (hits + 0.3) * 1000000 / (size + 72); renew: -1; start: if(away, past + 1, 0); ghosts: 4` |
| 12 | 39.72 | 71.14 | 87.36 | 2.35 | 24.17 | 31.17 | 15.05 | 50.17 | 49.13 | 26.94 | `priority: min(prev + (1 + 3 * hit) * 1000000 / (size + 36), clock + 60000000 / (size + 36)); renew: -1; start: 0; ghosts: 0` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + min((hits + 1) / (hits + 16) * 1000000 / (size + 64), 100000 / (size + 64) + 4 * (res + gap) * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.20; better on H, D | mean 38.49 | A -0.05, B +0.11, C +0.00, D -0.16, E +0.06, F +0.20, G +0.24, H +0.33, I +0.31 |
| 26 | `priority: clock + min((hits + 1) / (hits + 16) * 1000000 / (size + 52), 100000 / (size + 52) + 25 * gap * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on H, D | mean 38.62 | A -0.04, B +0.14, C +0.02, D -0.65, E +0.84, F +0.60, G +0.18, H +0.19, I +0.95 |
| 27 | `priority: clock + min((hits + 1) / (hits + 40) * 2500000 / (size + 56), 100000 / (size + 56) + 4 * (res + gap) * clock / now); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.25; better on H, D | mean 38.51 | A -0.06, B +0.07, C +0.00, D +0.21, E -0.23, F +0.10, G +0.27, H +0.57, I +0.19 |
| 28 | `priority: clock + (hits + 1) / (hits + 16 + res * clock / now * size / 60000) * 1000000 / (size + 60); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.27; better on D, H | mean 38.52 | A +0.00, B +0.13, C +0.00, D -0.21, E +0.37, F +0.13, G +0.18, H +0.35, I +0.39 |
| 29 | `priority: clock + (hits + 1) / (hits + 10) * 1000000 / (size + 56); renew: -1; start: if(away, 0.75 * past + 1, 0); ghosts: 2` | mean 38.35; better on H, D | mean 38.37 | A -0.00, B +0.20, C +0.01, D -0.78, E +0.66, F +0.19, G +0.29, H -1.33, I +0.73 |
| 30 | `priority: clock + ((hits + 1) / (hits + 6) + hits / 150) * 1000000 / (size + 48); renew: -1; start: if(away, 0.75 * past + 1, 0); ghosts: 1` | mean 38.34; better on I, F, E | mean 38.31 | A +0.00, B -0.04, C -0.00, D +0.12, E -0.29, F -0.18, G -0.08, H +0.10, I -0.67 |
| 31 | `priority: clock + (hits + 1) / (hits + 16) * 1000000 / (size + 56); renew: -1; start: if(away, 1 + past / (1 + away * clock / now * size / 500000), 0); ghosts: 2` | mean 38.33; better on H, D | mean 38.22 | A +0.01, B +0.12, C +0.00, D -0.54, E +0.34, F +0.07, G +0.16, H -1.87, I +0.32 |
| 32 | `priority: clock + (hits + 1) / (16 + res * clock / now * size / 6000) * 1000000 / (size + 52); renew: -1; start: if(away, 0.5 * past + 1, 0); ghosts: 1` | mean 38.45; better on I, D, G | mean 38.97 | A +0.04, B +0.52, C +0.01, D -0.56, E +2.63, F +0.75, G +0.48, H -0.77, I +2.32 |

## Where policy 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.42% | 0% | 0% | age 267,476, res 267,476, hits 0, size 50 | age 81,340, res 86,460, hits 0, size 86 |
| B | 86.88% | 36% | 25% | age 12,278, res 12,278, hits 0, size 140 | age 6,142, res 6,235, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,345, res 12,345, hits 0, size 94 | age 5,771, res 5,800, hits 0, size 94 |
| D | 12.31% | 12% | 0% | age 11,346, res 11,372, hits 1, size 702 | age 8,186, res 14,296, hits 6, size 931 |
| E | 27.94% | 56% | 17% | age 17,246, res 17,284, hits 0, size 185 | age 6,309, res 6,732, hits 1, size 286 |
| F | 11.29% | 59% | 10% | age 15,856, res 16,952, hits 1, size 562 | age 3,748, res 4,286, hits 0, size 825 |
| G | 50.86% | 52% | 27% | age 68,698, res 68,746, hits 0, size 43 | age 25,980, res 26,212, hits 0, size 67 |
| H | 38.20% | 86% | 6% | age 188,366, res 188,374, hits 1, size 44 | age 66,758, res 86,824, hits 1, size 44 |
| I | 21.86% | 90% | 6% | age 1,724, res 1,732, hits 0, size 102 | age 621, res 700, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,066, res 12,066, hits 0, size 137; it was requested again 301,579 requests later. Also in the sample, never requested again: age 65,668, res 117,114, hits 8, size 157.
* evicted: age 11,574, res 11,574, hits 0, size 146; it was requested again 12,229 requests later. Also in the sample, never requested again: age 8,308, res 8,308, hits 0, size 152.
* evicted: age 11,521, res 11,521, hits 0, size 143; it was requested again 122,098 requests later. Also in the sample, never requested again: age 6,675, res 6,675, hits 2, size 169.
* evicted: age 13,035, res 13,035, hits 0, size 123; it was requested again 559,261 requests later. Also in the sample, never requested again: age 8,912, res 8,912, hits 0, size 131.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
