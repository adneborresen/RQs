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
| 11 | 38.55 | 71.07 | 86.38 | 2.33 | 19.54 | 29.34 | 14.70 | 49.98 | 48.04 | 25.61 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 16 | 38.63 | 70.88 | 87.00 | 2.35 | 18.18 | 30.27 | 15.29 | 50.24 | 46.34 | 27.12 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 2) + 1, 0); ghosts: 1` |
| 15 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (0.3 + max(hit, away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 39.47 | 71.14 | 87.37 | 2.35 | 22.38 | 31.30 | 15.26 | 50.18 | 47.89 | 27.36 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.61 | 70.93 | 87.37 | 2.34 | 22.74 | 30.39 | 14.67 | 50.74 | 51.50 | 25.77 | `priority: clock + (hits + 0.5) * 1000000 / (size + 48); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: 0; ghosts: 0` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 12 | 41.41 | 71.17 | 87.23 | 2.33 | 31.55 | 30.27 | 14.71 | 50.07 | 59.47 | 25.90 | `priority: clock + (hits + 1) * min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.40; better on G, B, I | mean 38.94 | A -0.01, B -0.30, C -0.02, D +0.69, E -0.96, F -0.12, G -0.30, H +2.26, I -0.57 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.30; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` | mean 37.90; better on B, G, E | mean 38.55 | A +0.27, B -1.06, C -0.03, D +0.73, E -1.16, F +0.07, G -1.01, H -0.42, I -0.22 |
| 12 | `priority: clock + (hits + 1) * min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on G, I, F | mean 41.41 | A +0.37, B -0.20, C -0.03, D +12.74, E -0.23, F +0.08, G -0.92, H +11.01, I +0.07 |
| 13 | `priority: clock + (hits + 0.5) * 1000000 / (size + 48); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: 0; ghosts: 0` | mean 38.70; better on I, F, E | mean 39.61 | A +0.13, B -0.06, C -0.02, D +3.93, E -0.11, F +0.04, G -0.25, H +3.03, I -0.07 |
| 14 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.20; better on E, G, B | mean 39.47 | A +0.34, B -0.06, C -0.01, D +3.57, E +0.80, F +0.64, G -0.82, H -0.57, I +1.52 |
| 15 | `priority: clock + 0.9 * (prev - clock) + (0.3 + max(hit, away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` | mean 37.90; better on B, G, E | mean 38.78 | A +0.28, B -0.48, C -0.01, D -0.10, E +0.47, F +0.78, G -1.02, H -2.24, I +1.51 |
| 16 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 2) + 1, 0); ghosts: 1` | mean 38.40; better on D, H, E | mean 38.63 | A +0.06, B +0.40, C +0.02, D -12.68, E -2.16, F -1.46, G -2.11, H -14.90, I -0.01 |

## Where policy 11 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.58% | 0% | 0% | age 163,674, res 163,674, hits 0, size 50 | age 98,421, res 98,563, hits 1, size 86 |
| B | 85.85% | 35% | 25% | age 7,976, res 7,976, hits 0, size 139 | age 5,790, res 5,897, hits 0, size 161 |
| C | 2.31% | 10% | 9% | age 9,757, res 9,757, hits 0, size 94 | age 5,462, res 5,506, hits 0, size 94 |
| D | 14.04% | 22% | 3% | age 1,015, res 1,020, hits 0, size 713 | age 10,740, res 18,502, hits 8, size 1,018 |
| E | 27.24% | 55% | 18% | age 4,030, res 4,030, hits 0, size 176 | age 100,866, res 122,798, hits 53, size 260 |
| F | 11.28% | 59% | 6% | age 13,476, res 14,378, hits 1, size 523 | age 3,200, res 3,710, hits 1, size 798 |
| G | 49.69% | 51% | 25% | age 50,693, res 50,693, hits 0, size 43 | age 24,133, res 25,254, hits 0, size 68 |
| H | 43.13% | 87% | 10% | age 17,593, res 17,596, hits 0, size 44 | age 44,360, res 87,478, hits 8, size 110 |
| I | 21.13% | 89% | 3% | age 430, res 431, hits 0, size 102 | age 426, res 518, hits 2, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 7,216, res 7,216, hits 0, size 149; it was requested again 243,986 requests later. Also in the sample, never requested again: age 5,367, res 5,367, hits 0, size 151.
* evicted: age 7,661, res 7,661, hits 0, size 141; it was requested again 298,426 requests later. Also in the sample, never requested again: age 10,011, res 10,056, hits 1, size 153.
* evicted: age 9,922, res 9,922, hits 0, size 103; it was requested again 644,874 requests later. Also in the sample, never requested again: age 9,946, res 9,974, hits 1, size 143.
* evicted: age 30,922, res 30,942, hits 1, size 153; it was requested again 209,516 requests later. Also in the sample, never requested again: age 475, res 475, hits 0, size 173.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
