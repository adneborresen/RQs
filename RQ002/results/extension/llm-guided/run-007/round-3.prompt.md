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
| 20 | 38.45 | 70.79 | 87.17 | 2.35 | 17.53 | 30.15 | 14.65 | 50.79 | 46.81 | 25.78 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` |
| 23 | 38.46 | 70.88 | 86.83 | 2.35 | 18.45 | 29.86 | 14.77 | 50.62 | 45.99 | 26.37 | `priority: clock + (min(hits, 12) + 0.7) * 1000000 / (size + 40); renew: if(hits > 3, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 2` |
| 21 | 38.52 | 70.75 | 86.83 | 2.35 | 18.32 | 30.45 | 14.90 | 50.05 | 45.93 | 27.12 | `priority: clock + min((min(hits, 4) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 22 | 38.57 | 70.88 | 87.35 | 2.35 | 17.61 | 30.27 | 14.78 | 51.04 | 46.79 | 26.03 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: if(hits * gap < res, hits / 2, -1); start: min(past, 2) + (away > 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 38.58 | 71.17 | 86.32 | 2.34 | 19.66 | 29.96 | 15.02 | 49.77 | 46.29 | 26.68 | `priority: clock + (min(hits, 4) + 0.3) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 17 | 38.62 | 70.89 | 86.92 | 2.35 | 18.31 | 30.49 | 14.96 | 50.66 | 45.86 | 27.18 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 18 | 38.69 | 70.82 | 87.32 | 2.36 | 17.11 | 31.00 | 15.01 | 51.18 | 45.75 | 27.68 | `priority: clock + (min(hits, 6) + 2.5) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 19 | 38.72 | 71.23 | 86.94 | 2.35 | 18.41 | 30.55 | 15.08 | 50.70 | 45.83 | 27.38 | `priority: clock + (min(hits, 4) + 1) * 1000000 / size; renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 24 | 38.87 | 71.05 | 86.59 | 2.35 | 19.21 | 30.76 | 15.15 | 50.93 | 45.91 | 27.93 | `priority: clock + (min(hits, 4) + 0.6) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 4` |
| 10 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 16 | 38.97 | 70.61 | 87.19 | 2.34 | 18.90 | 30.48 | 14.62 | 50.12 | 50.76 | 25.71 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 3000)); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.07 | 70.94 | 87.35 | 2.35 | 20.05 | 31.01 | 15.06 | 50.66 | 47.02 | 27.20 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: hits / 2; start: 0; ghosts: 0` |
| 15 | 39.09 | 71.20 | 86.80 | 2.33 | 19.96 | 29.51 | 14.93 | 49.91 | 51.50 | 25.64 | `priority: clock + (hits + 0.3 + 3000 / (gap + 3000)) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 11 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 14 | 40.45 | 71.26 | 87.51 | 2.35 | 26.87 | 32.25 | 15.15 | 50.34 | 51.02 | 27.26 | `priority: if(hit, prev, clock + (hits + (res > 0) + 0.3) * 1000000 / (size + 40)); renew: hits / 2; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (min(hits, 4) + 1) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` | mean 38.45; better on D, H | mean 38.62 | A -0.28, B +0.60, C +0.01, D -1.35, E +0.53, F -0.05, G +0.89, H -0.42, I +0.50 |
| 18 | `priority: clock + (min(hits, 6) + 2.5) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` | mean 38.60; better on H, D | mean 38.69 | A -0.35, B +1.00, C +0.02, D -2.54, E +1.04, F -0.01, G +1.40, H -0.54, I +1.01 |
| 19 | `priority: clock + (min(hits, 4) + 1) * 1000000 / size; renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` | mean 38.50; better on H, D, I | mean 38.72 | A +0.05, B +0.63, C +0.02, D -1.25, E +0.59, F +0.06, G +0.93, H -0.46, I +0.70 |
| 20 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` | mean 38.60; better on H, D | mean 38.45 | A +0.00, B +0.04, C +0.02, D -1.97, E +0.61, F +0.15, G +0.10, H -3.91, I +0.51 |
| 21 | `priority: clock + min((min(hits, 4) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` | mean 38.50; better on D, A | mean 38.52 | A -0.42, B +0.51, C +0.01, D -1.34, E +0.49, F -0.11, G +0.28, H -0.36, I +0.44 |
| 22 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: if(hits * gap < res, hits / 2, -1); start: min(past, 2) + (away > 0); ghosts: 1` | mean 38.50; better on I, F, D | mean 38.57 | A -0.29, B +1.03, C +0.02, D -2.05, E +0.31, F -0.23, G +1.27, H +0.50, I -0.65 |
| 23 | `priority: clock + (min(hits, 12) + 0.7) * 1000000 / (size + 40); renew: if(hits > 3, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 2` | mean 38.45; better on I, F, D | mean 38.46 | A -0.29, B +0.51, C +0.01, D -1.20, E -0.11, F -0.25, G +0.84, H -0.30, I -0.30 |
| 24 | `priority: clock + (min(hits, 4) + 0.6) * 1000000 / (size + 40); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 4` | mean 38.50; better on B, G, D | mean 38.87 | A -0.12, B +0.28, C +0.01, D -0.45, E +0.79, F +0.13, G +1.15, H -0.38, I +1.26 |

## Where policy 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 282,294, res 282,294, hits 0, size 50 | age 114,467, res 114,467, hits 0, size 86 |
| B | 86.70% | 36% | 25% | age 12,398, res 12,398, hits 0, size 139 | age 6,456, res 6,578, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 12,770, res 12,770, hits 0, size 94 | age 6,539, res 6,595, hits 0, size 94 |
| D | 12.86% | 15% | 1% | age 4,020, res 4,100, hits 0, size 702 | age 10,255, res 18,250, hits 8, size 1,069 |
| E | 28.28% | 57% | 20% | age 12,821, res 12,882, hits 0, size 188 | age 24,916, res 32,509, hits 34, size 269 |
| F | 11.11% | 59% | 9% | age 14,529, res 15,358, hits 1, size 564 | age 3,624, res 4,184, hits 0, size 817 |
| G | 50.66% | 53% | 26% | age 76,756, res 76,763, hits 0, size 43 | age 27,068, res 27,901, hits 0, size 62 |
| H | 40.31% | 87% | 7% | age 86,628, res 86,641, hits 0, size 44 | age 62,060, res 81,316, hits 3, size 68 |
| I | 21.13% | 89% | 5% | age 1,315, res 1,322, hits 0, size 102 | age 531, res 602, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,547, res 12,547, hits 0, size 134; it was requested again 164,019 requests later. Also in the sample, never requested again: age 2,000, res 2,000, hits 0, size 171.
* evicted: age 14,477, res 14,477, hits 0, size 110; it was requested again 177,502 requests later. Also in the sample, never requested again: age 8,907, res 8,907, hits 0, size 176.
* evicted: age 11,542, res 11,542, hits 0, size 147; it was requested again 769,282 requests later. Also in the sample, never requested again: age 5,032, res 5,032, hits 0, size 168.
* evicted: age 16,005, res 16,005, hits 0, size 97; it was requested again 103,786 requests later. Also in the sample, never requested again: age 7,502, res 7,502, hits 0, size 175.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
