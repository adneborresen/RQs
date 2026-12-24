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
| 28 | 38.28 | 70.84 | 86.72 | 2.35 | 16.78 | 29.56 | 14.92 | 50.69 | 46.25 | 26.44 | `priority: clock + (hits * 10 / (hits + 10) + 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0) * 2; ghosts: 2` |
| 30 | 38.30 | 70.96 | 87.16 | 2.35 | 16.50 | 29.71 | 14.77 | 50.58 | 46.27 | 26.40 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 15); renew: -1; start: past + (away > 0); ghosts: 1` |
| 19 | 38.31 | 70.80 | 87.16 | 2.35 | 16.49 | 29.76 | 14.80 | 50.69 | 46.34 | 26.38 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 31 | 38.32 | 70.84 | 87.15 | 2.35 | 16.38 | 29.88 | 14.74 | 51.12 | 45.84 | 26.59 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 40); renew: -1; start: past / (1 + away * clock / now / 20000) + (away > 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 29 | 38.35 | 70.78 | 87.24 | 2.35 | 16.56 | 29.67 | 14.64 | 50.86 | 46.88 | 26.14 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 27 | 38.43 | 70.81 | 87.16 | 2.35 | 17.11 | 29.70 | 14.72 | 50.67 | 47.51 | 25.80 | `priority: clock + (hits * 3 / (hits + 3) + hits * 0.15 + 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 20 | 38.48 | 70.92 | 86.67 | 2.35 | 16.75 | 30.37 | 15.31 | 51.18 | 45.05 | 27.69 | `priority: clock + (hits * 5 / (hits + 5) + 0.4) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 3` |
| 17 | 38.57 | 70.78 | 87.57 | 2.36 | 16.35 | 31.01 | 15.07 | 51.23 | 45.32 | 27.43 | `priority: clock + (hits * 10 / (hits + 10) + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 26 | 38.60 | 70.82 | 87.40 | 2.36 | 15.97 | 30.54 | 15.06 | 51.12 | 46.93 | 27.23 | `priority: clock + (hits * 10 / (hits + 10 + res * clock / now * (size + 40) / 300000) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 24 | 38.62 | 71.14 | 87.49 | 2.36 | 17.41 | 30.71 | 15.12 | 51.04 | 45.14 | 27.20 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / size; renew: -1; start: 0; ghosts: 0` |
| 18 | 38.66 | 70.80 | 87.58 | 2.36 | 16.02 | 31.41 | 15.44 | 51.19 | 44.98 | 28.14 | `priority: clock + (hits * 3 / (hits + 3) + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 23 | 38.71 | 70.93 | 87.20 | 2.35 | 17.12 | 31.23 | 15.52 | 50.55 | 45.60 | 27.89 | `priority: clock + (prev - clock) * 0.8 + (hit + (away > 0) + 0.5) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 14 | 38.86 | 71.01 | 87.24 | 2.35 | 20.50 | 29.98 | 14.85 | 50.29 | 47.36 | 26.16 | `priority: clock + (hits * 10 / (hits + 10) + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.88 | 70.94 | 87.56 | 2.36 | 16.86 | 31.29 | 15.70 | 51.08 | 45.88 | 28.25 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: if(gap * hits < 2 * res, hits - 1, -1); start: 0; ghosts: 0` |
| 10 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 22 | 39.00 | 70.91 | 87.49 | 2.36 | 18.16 | 31.59 | 15.44 | 50.75 | 46.25 | 28.08 | `priority: clock + (prev - clock) * 0.8 + (hit + 0.6) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 32 | 39.03 | 70.94 | 87.07 | 2.35 | 16.80 | 31.81 | 15.71 | 51.12 | 47.01 | 28.42 | `priority: clock + (hits / (1 + res * clock / now * (size + 40) / 1000000) + 0.5) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 2` |
| 13 | 39.07 | 70.90 | 86.95 | 2.35 | 19.51 | 31.74 | 15.27 | 50.09 | 47.80 | 27.02 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits * 0.5; start: away > 0; ghosts: 1` |
| 25 | 39.12 | 70.85 | 87.33 | 2.35 | 17.94 | 30.87 | 14.95 | 50.96 | 49.96 | 26.87 | `priority: clock + (hits / (1 + res * clock / now * (size + 40) / 3000000) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 11 | 39.32 | 71.07 | 86.38 | 2.33 | 22.04 | 29.21 | 14.82 | 49.98 | 52.33 | 25.72 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.49 | 70.84 | 87.84 | 2.36 | 18.79 | 32.92 | 15.25 | 51.49 | 47.30 | 28.61 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits * 0.5; start: 0; ghosts: 0` |
| 15 | 39.68 | 70.57 | 87.20 | 2.33 | 22.48 | 30.38 | 14.76 | 50.50 | 53.33 | 25.54 | `priority: clock + (hits + 0.5) * 1000000 / (size + 200); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.74 | 71.63 | 85.39 | 2.33 | 23.82 | 29.75 | 15.58 | 50.15 | 52.47 | 26.52 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 2, 0); ghosts: 4` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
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
| 25 | `priority: clock + (hits / (1 + res * clock / now * (size + 40) / 3000000) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.20; better on D, H, I, F | mean 39.12 | A +0.05, B +0.17, C +0.00, D +1.45, E +1.11, F +0.16, G +0.28, H +3.61, I +0.49 |
| 26 | `priority: clock + (hits * 10 / (hits + 10 + res * clock / now * (size + 40) / 300000) + 0.7) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.20; better on D, H | mean 38.60 | A +0.02, B +0.25, C +0.00, D -0.52, E +0.78, F +0.27, G +0.44, H +0.58, I +0.85 |
| 27 | `priority: clock + (hits * 3 / (hits + 3) + hits * 0.15 + 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.25; better on D, H | mean 38.43 | A +0.01, B +0.00, C -0.00, D +0.63, E -0.06, F -0.07, G -0.02, H +1.17, I -0.58 |
| 28 | `priority: clock + (hits * 10 / (hits + 10) + 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0) * 2; ghosts: 2` | mean 38.30; better on B, G, E | mean 38.28 | A +0.04, B -0.43, C -0.01, D +0.29, E -0.20, F +0.12, G -0.00, H -0.09, I +0.07 |
| 29 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.35; better on I, F, H | mean 38.35 | A -0.02, B +0.09, C +0.00, D +0.07, E -0.09, F -0.15, G +0.18, H +0.53, I -0.23 |
| 30 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 15); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.27; better on H | mean 38.30 | A +0.16, B +0.01, C +0.00, D +0.01, E -0.05, F -0.03, G -0.10, H -0.08, I +0.03 |
| 31 | `priority: clock + (hits * 10 / (hits + 10) + 0.7) * 1000000 / (size + 40); renew: -1; start: past / (1 + away * clock / now / 20000) + (away > 0); ghosts: 2` | mean 38.30; better on H, B, D | mean 38.32 | A +0.04, B -0.00, C +0.00, D -0.11, E +0.12, F -0.05, G +0.43, H -0.51, I +0.21 |
| 32 | `priority: clock + (hits / (1 + res * clock / now * (size + 40) / 1000000) + 0.5) * 1000000 / (size + 40); renew: -1; start: past * 0.5 + (away > 0) * 2; ghosts: 2` | mean 38.40; better on B, G, H | mean 39.03 | A +0.14, B -0.09, C +0.00, D +0.31, E +2.05, F +0.91, G +0.43, H +0.66, I +2.05 |

## Where policy 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.47% | 0% | 0% | age 238,404, res 238,404, hits 0, size 50 | age 86,535, res 86,665, hits 1, size 86 |
| B | 86.22% | 35% | 25% | age 10,606, res 10,606, hits 0, size 140 | age 5,940, res 6,015, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,500, res 11,500, hits 0, size 94 | age 5,941, res 5,993, hits 0, size 94 |
| D | 12.13% | 10% | 1% | age 8,900, res 8,910, hits 1, size 704 | age 7,185, res 13,296, hits 6, size 968 |
| E | 27.42% | 55% | 15% | age 11,469, res 11,506, hits 0, size 179 | age 4,982, res 5,369, hits 1, size 280 |
| F | 11.23% | 59% | 8% | age 21,890, res 24,838, hits 1, size 532 | age 3,372, res 4,058, hits 1, size 800 |
| G | 50.29% | 52% | 25% | age 58,220, res 58,220, hits 0, size 43 | age 24,469, res 24,974, hits 0, size 68 |
| H | 40.94% | 87% | 6% | age 36,020, res 36,066, hits 0, size 44 | age 27,254, res 33,876, hits 4, size 44 |
| I | 21.85% | 89% | 5% | age 1,312, res 1,350, hits 0, size 102 | age 508, res 590, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,849, res 9,849, hits 0, size 147; it was requested again 138,685 requests later. Also in the sample, never requested again: age 1,968, res 1,968, hits 0, size 160.
* evicted: age 28,366, res 28,367, hits 1, size 126; it was requested again 305,461 requests later. Also in the sample, never requested again: age 9,173, res 9,173, hits 0, size 146.
* evicted: age 8,719, res 8,719, hits 0, size 172; it was requested again 154,360 requests later. Also in the sample, never requested again: age 5,374, res 5,374, hits 0, size 177.
* evicted: age 9,137, res 9,137, hits 0, size 162; it was requested again 40,008 requests later. Also in the sample, never requested again: age 1,120, res 1,120, hits 0, size 172.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
