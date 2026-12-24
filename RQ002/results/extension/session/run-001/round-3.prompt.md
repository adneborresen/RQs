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
| 20 | 38.35 | 70.78 | 87.35 | 2.36 | 16.16 | 30.48 | 14.95 | 51.09 | 45.10 | 26.89 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 19 | 38.40 | 70.80 | 87.25 | 2.35 | 17.23 | 30.14 | 14.75 | 50.93 | 45.92 | 26.18 | `priority: clock + (min(hits, 30) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 10 | 38.54 | 70.80 | 87.38 | 2.36 | 16.52 | 30.79 | 15.16 | 51.15 | 45.18 | 27.49 | `priority: clock + (min(hits, 8) + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 23 | 38.57 | 70.80 | 87.24 | 2.35 | 17.76 | 30.31 | 14.70 | 50.92 | 47.12 | 25.91 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 38.57 | 70.91 | 86.91 | 2.34 | 18.80 | 30.07 | 14.79 | 50.26 | 47.31 | 25.74 | `priority: clock + if(hits, hits + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 13 | 38.58 | 70.80 | 87.25 | 2.35 | 17.78 | 30.35 | 14.73 | 50.93 | 47.05 | 25.93 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 12 | 38.70 | 70.91 | 87.01 | 2.34 | 18.86 | 30.27 | 14.85 | 50.45 | 47.76 | 25.81 | `priority: clock + if(hit, hits + 1, if(away, 2, 0.6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.70 | 70.84 | 87.26 | 2.36 | 17.96 | 30.48 | 14.78 | 51.25 | 47.14 | 26.19 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 2` |
| 16 | 38.84 | 70.83 | 87.34 | 2.36 | 17.74 | 30.73 | 14.90 | 51.38 | 47.91 | 26.38 | `priority: clock + (hits + 1 + 40000 / (away + 20000) * (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.93 | 70.79 | 87.61 | 2.39 | 15.73 | 32.05 | 15.80 | 51.57 | 45.32 | 29.13 | `priority: clock + (1 + (away > 0)) * 1000000 / (size + 40); renew: hits / 2; start: 0; ghosts: 1` |
| 18 | 38.97 | 70.64 | 87.57 | 2.39 | 14.91 | 31.79 | 15.73 | 52.06 | 46.64 | 29.04 | `priority: now + min((now - clock) * ((hits + 1) * 300 / (size + 40) - 1), 4 * gap); renew: -1; start: away > 0; ghosts: 1` |
| 17 | 39.06 | 70.84 | 87.25 | 6.38 | 18.06 | 30.40 | 14.73 | 50.91 | 47.05 | 25.91 | `priority: now + (now - clock) * ((hits + 1) * 300 / (size + 40) - 1); renew: -1; start: away > 0; ghosts: 1` |
| 15 | 39.14 | 70.75 | 87.45 | 2.45 | 15.62 | 31.80 | 16.11 | 51.53 | 45.92 | 30.58 | `priority: clock + min(hits + 1, 1 + gap / 500) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 22 | 39.24 | 70.87 | 87.79 | 2.36 | 18.93 | 31.52 | 14.92 | 51.67 | 48.16 | 26.89 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 9 | 40.50 | 70.58 | 89.12 | 2.70 | 22.61 | 32.24 | 15.11 | 53.47 | 49.75 | 28.95 | `priority: now + max(now - clock, 1) * (hits + 1) * 10000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 8 | 42.28 | 70.82 | 86.60 | 2.33 | 30.86 | 32.43 | 16.75 | 52.35 | 61.25 | 27.13 | `priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1` |
| 5 | 42.71 | 70.48 | 87.49 | 2.34 | 30.25 | 33.09 | 16.20 | 53.36 | 64.88 | 26.30 | `priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0` |
| 3 | 43.34 | 70.51 | 87.93 | 2.35 | 29.09 | 36.17 | 18.42 | 54.69 | 60.37 | 30.57 | `priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0` |
| 14 | 43.58 | 73.76 | 87.45 | 2.35 | 39.08 | 31.70 | 15.31 | 50.18 | 65.21 | 27.19 | `priority: clock + (hits + 1) * (hits + 1) * 100000000 / (size + 40) / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 2 | 43.84 | 70.48 | 88.06 | 2.36 | 30.70 | 36.58 | 18.78 | 55.13 | 61.36 | 31.06 | `priority: now; renew: -1; start: 0; ghosts: 0` |
| 1 | 45.13 | 70.63 | 88.57 | 2.51 | 30.77 | 38.97 | 21.77 | 56.70 | 60.87 | 35.40 | `priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0` |
| 7 | 53.08 | 95.08 | 95.12 | 2.39 | 54.26 | 37.39 | 19.39 | 50.97 | 92.86 | 30.24 | `priority: now - gap; renew: -1; start: 0; ghosts: 0` |
| 4 | 55.29 | 95.18 | 95.05 | 2.39 | 68.33 | 38.10 | 19.45 | 50.80 | 95.47 | 32.79 | `priority: hits; renew: -1; start: 0; ghosts: 0` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 17 | `priority: now + (now - clock) * ((hits + 1) * 300 / (size + 40) - 1); renew: -1; start: away > 0; ghosts: 1` | mean 38.50; better on D, H | mean 39.06 | A +0.26, B -1.86, C +3.67, D -4.55, E -1.84, F -0.38, G -2.56, H -2.71, I -3.04 |
| 18 | `priority: now + min((now - clock) * ((hits + 1) * 300 / (size + 40) - 1), 4 * gap); renew: -1; start: away > 0; ghosts: 1` | mean 38.30; better on D, H | mean 38.97 | A +0.05, B -1.55, C -0.31, D -7.70, E -0.45, F +0.63, G -1.41, H -3.11, I +0.09 |
| 19 | `priority: clock + (min(hits, 30) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.40; better on D, H | mean 38.40 | A -0.00, B -0.13, C -0.00, D +0.72, E -0.65, F -0.41, G -0.22, H +0.75, I -1.31 |
| 20 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.40; better on D, H | mean 38.35 | A -0.02, B -0.03, C -0.00, D -0.36, E -0.31, F -0.21, G -0.07, H -0.07, I -0.60 |
| 21 | `priority: clock + if(hits, hits + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.50; better on B, G | mean 38.57 | A -0.00, B -0.09, C -0.00, D -0.06, E -0.20, F -0.06, G -0.19, H -0.44, I -0.07 |
| 22 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.60; better on E, H | mean 39.24 | A +0.07, B +0.54, C +0.01, D +1.15, E +1.17, F +0.19, G +0.74, H +1.11, I +0.96 |
| 23 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` | mean 38.50; better on I, F | mean 38.57 | A +0.00, B -0.01, C -0.00, D -0.02, E -0.05, F -0.03, G -0.01, H +0.06, I -0.03 |
| 24 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 2` | mean 38.60; better on H, D | mean 38.70 | A +0.04, B +0.01, C +0.00, D +0.18, E +0.13, F +0.05, G +0.32, H +0.09, I +0.26 |

## Where policy 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 288,853, res 288,853, hits 0, size 50 | age 86,612, res 86,612, hits 0, size 86 |
| B | 86.92% | 36% | 25% | age 12,774, res 12,774, hits 0, size 140 | age 6,514, res 6,600, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 13,032, res 13,032, hits 0, size 94 | age 6,318, res 6,403, hits 0, size 94 |
| D | 12.54% | 13% | 0% | age 6,638, res 6,730, hits 0, size 702 | age 8,003, res 14,378, hits 6, size 968 |
| E | 28.49% | 57% | 18% | age 18,918, res 19,082, hits 0, size 197 | age 7,536, res 8,130, hits 1, size 294 |
| F | 11.47% | 60% | 10% | age 16,559, res 17,681, hits 1, size 578 | age 4,300, res 4,900, hits 0, size 817 |
| G | 50.87% | 53% | 26% | age 78,236, res 78,274, hits 0, size 43 | age 27,160, res 27,797, hits 0, size 62 |
| H | 37.45% | 86% | 3% | age 130,946, res 130,978, hits 0, size 44 | age 83,516, res 133,426, hits 3, size 44 |
| I | 22.12% | 90% | 7% | age 2,147, res 2,151, hits 0, size 102 | age 777, res 886, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,027, res 12,027, hits 0, size 148; it was requested again 10,314 requests later. Also in the sample, never requested again: age 7,135, res 7,135, hits 0, size 155.
* evicted: age 22,806, res 33,859, hits 1, size 153; it was requested again 6,001 requests later. Also in the sample, never requested again: age 4,567, res 4,567, hits 0, size 172.
* evicted: age 12,397, res 12,397, hits 0, size 139; it was requested again 275,571 requests later. Also in the sample, never requested again: age 4,121, res 4,121, hits 1, size 177.
* evicted: age 16,396, res 16,396, hits 0, size 98; it was requested again 295,694 requests later. Also in the sample, never requested again: age 3,708, res 3,708, hits 0, size 156.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 10; you will see the results before
the next round.
