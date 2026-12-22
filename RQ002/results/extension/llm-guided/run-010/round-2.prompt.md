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
| 12 | 38.58 | 70.77 | 87.61 | 2.36 | 16.13 | 31.13 | 15.11 | 51.30 | 45.22 | 27.57 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 14 | 38.83 | 71.30 | 87.02 | 2.35 | 18.70 | 30.94 | 15.75 | 49.93 | 45.94 | 27.57 | `priority: clock + if(prev - clock + away, 1, 0.2) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.97 | 70.79 | 87.71 | 2.39 | 16.20 | 32.17 | 15.68 | 51.50 | 45.28 | 29.05 | `priority: clock + 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 39.03 | 70.80 | 87.83 | 2.41 | 15.55 | 32.37 | 15.88 | 51.80 | 45.24 | 29.42 | `priority: clock + 1000000 / (size + 40); renew: if(gap * hits > 3 * res, -1, hits * 0.5); start: 0; ghosts: 0` |
| 9 | 39.10 | 70.83 | 87.02 | 2.34 | 20.56 | 29.33 | 14.52 | 50.84 | 51.06 | 25.40 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 15 | 39.16 | 70.78 | 87.89 | 2.37 | 16.46 | 32.58 | 15.60 | 51.66 | 45.66 | 29.44 | `priority: clock + (prev - clock) * 0.9 + 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 40.32 | 71.15 | 87.36 | 2.35 | 26.66 | 32.15 | 15.05 | 50.11 | 51.20 | 26.82 | `priority: prev + (hit + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` | mean 38.30; better on F, I, E | mean 39.10 | A +0.02, B -0.41, C -0.02, D +1.76, E -1.17, F -0.10, G -0.16, H +2.60, I -0.43 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 37.90; better on B, G, E | mean 39.12 | A +0.22, B -0.82, C -0.03, D +2.18, E -1.17, F +0.10, G -1.23, H +3.48, I -0.48 |
| 11 | `priority: clock + 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` | mean 38.80; better on D, H | mean 38.97 | A -0.02, B +0.27, C +0.03, D -2.61, E +1.67, F +1.05, G +0.51, H -3.18, I +3.21 |
| 12 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, D | mean 38.58 | A -0.03, B +0.17, C +0.00, D -2.67, E +0.63, F +0.48, G +0.30, H -3.25, I +1.74 |
| 13 | `priority: clock + 1000000 / (size + 40); renew: if(gap * hits > 3 * res, -1, hits * 0.5); start: 0; ghosts: 0` | mean 38.90; better on D, E | mean 39.03 | A +0.00, B +0.39, C +0.05, D -3.26, E +1.87, F +1.25, G +0.80, H -3.22, I +3.59 |
| 14 | `priority: clock + if(prev - clock + away, 1, 0.2) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 1` | mean 38.40; better on B, G | mean 38.83 | A +0.50, B -0.42, C -0.01, D -0.11, E +0.44, F +1.13, G -1.06, H -2.52, I +1.73 |
| 15 | `priority: clock + (prev - clock) * 0.9 + 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.40; better on E, G, I | mean 39.16 | A -0.03, B +0.45, C +0.01, D -2.35, E +2.07, F +0.98, G +0.67, H -2.81, I +3.60 |
| 16 | `priority: prev + (hit + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.20; better on B, G | mean 40.32 | A +0.35, B -0.07, C -0.01, D +7.85, E +1.65, F +0.42, G -0.89, H +2.74, I +0.99 |

## Where policy 12 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.43% | 0% | 0% | age 317,693, res 317,693, hits 0, size 50 | age 111,302, res 111,302, hits 0, size 86 |
| B | 87.26% | 36% | 25% | age 13,958, res 13,958, hits 0, size 140 | age 6,743, res 6,842, hits 0, size 159 |
| C | 2.33% | 10% | 9% | age 14,167, res 14,167, hits 0, size 94 | age 6,748, res 6,809, hits 0, size 94 |
| D | 12.62% | 14% | 0% | age 8,731, res 8,745, hits 0, size 702 | age 9,788, res 16,376, hits 5, size 930 |
| E | 29.10% | 58% | 18% | age 22,890, res 23,296, hits 0, size 197 | age 7,636, res 8,011, hits 0, size 302 |
| F | 11.80% | 61% | 11% | age 17,636, res 18,802, hits 1, size 598 | age 4,686, res 5,256, hits 0, size 841 |
| G | 50.98% | 53% | 27% | age 88,625, res 88,682, hits 0, size 43 | age 30,006, res 30,824, hits 0, size 62 |
| H | 37.91% | 87% | 5% | age 211,560, res 211,582, hits 0, size 44 | age 101,971, res 136,131, hits 1, size 44 |
| I | 22.73% | 90% | 8% | age 2,931, res 2,942, hits 0, size 102 | age 961, res 1,066, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 18,688, res 18,688, hits 0, size 93; it was requested again 298,937 requests later. Also in the sample, never requested again: age 1,595, res 1,595, hits 0, size 136.
* evicted: age 12,959, res 12,959, hits 0, size 151; it was requested again 312,956 requests later. Also in the sample, never requested again: age 55, res 55, hits 0, size 152.
* evicted: age 14,579, res 14,579, hits 0, size 128; it was requested again 698,268 requests later. Also in the sample, never requested again: age 4,290, res 4,290, hits 0, size 129.
* evicted: age 17,832, res 17,832, hits 0, size 98; it was requested again 329,956 requests later. Also in the sample, never requested again: age 1,716, res 1,716, hits 0, size 147.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
