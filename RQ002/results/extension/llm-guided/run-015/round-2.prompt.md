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
| 13 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3 + (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 39.02 | 71.39 | 86.10 | 2.33 | 21.55 | 29.82 | 14.90 | 50.21 | 48.75 | 26.11 | `priority: clock + (hits + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 14 | 39.09 | 71.06 | 87.41 | 2.35 | 20.25 | 30.54 | 15.32 | 50.53 | 47.06 | 27.32 | `priority: clock + min(hits + 0.3, 4) * 1000000 / (size + 48); renew: if((gap * hits) < (3 * (res - gap)), hits, -1); start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 39.12 | 71.02 | 86.61 | 2.33 | 20.98 | 29.33 | 14.72 | 49.77 | 51.94 | 25.36 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 16 | 39.18 | 71.07 | 87.15 | 2.35 | 21.22 | 30.48 | 15.24 | 50.40 | 47.64 | 27.10 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.47 | 71.14 | 87.37 | 2.35 | 22.38 | 31.30 | 15.26 | 50.18 | 47.89 | 27.36 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 15 | 39.60 | 70.63 | 87.21 | 2.33 | 22.42 | 30.33 | 14.70 | 50.49 | 52.77 | 25.49 | `priority: clock + (hits + 0.5) * 1000000 / (size + 150); renew: -1; start: 0; ghosts: 0` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on B, E, G | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.10; better on B, G, E | mean 39.12 | A +0.22, B -0.82, C -0.03, D +2.18, E -1.17, F +0.10, G -1.23, H +3.48, I -0.48 |
| 11 | `priority: clock + (hits + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` | mean 38.40; better on B, G | mean 39.02 | A +0.59, B -1.33, C -0.03, D +2.74, E -0.68, F +0.27, G -0.79, H +0.29, I +0.28 |
| 12 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.40; better on E, I, F | mean 39.47 | A +0.34, B -0.06, C -0.01, D +3.57, E +0.80, F +0.64, G -0.82, H -0.57, I +1.52 |
| 13 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3 + (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` | mean 38.10; better on B, E, F | mean 38.78 | A +0.28, B -0.48, C -0.01, D -0.10, E +0.47, F +0.78, G -1.02, H -2.24, I +1.51 |
| 14 | `priority: clock + min(hits + 0.3, 4) * 1000000 / (size + 48); renew: if((gap * hits) < (3 * (res - gap)), hits, -1); start: 0; ghosts: 0` | mean 38.70; better on E, D, I | mean 39.09 | A +0.26, B -0.02, C -0.01, D +1.44, E +0.04, F +0.69, G -0.47, H -1.40, I +1.49 |
| 15 | `priority: clock + (hits + 0.5) * 1000000 / (size + 150); renew: -1; start: 0; ghosts: 0` | mean 38.90; better on G, I, F | mean 39.60 | A -0.17, B -0.22, C -0.02, D +3.61, E -0.17, F +0.08, G -0.50, H +4.31, I -0.34 |
| 16 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, I, B | mean 39.18 | A +0.27, B -0.29, C -0.00, D +2.41, E -0.02, F +0.62, G -0.60, H -0.82, I +1.26 |

## Where policy 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.59% | 1% | 0% | age 163,077, res 163,077, hits 0, size 50 | age 92,720, res 92,720, hits 1, size 86 |
| B | 86.51% | 36% | 25% | age 9,479, res 9,479, hits 0, size 139 | age 6,515, res 6,590, hits 0, size 159 |
| C | 2.31% | 10% | 9% | age 10,710, res 10,710, hits 0, size 94 | age 5,994, res 6,080, hits 0, size 94 |
| D | 13.97% | 22% | 1% | age 2,472, res 2,477, hits 0, size 689 | age 9,959, res 16,253, hits 6, size 872 |
| E | 29.02% | 58% | 18% | age 10,972, res 10,976, hits 0, size 192 | age 17,660, res 19,472, hits 2, size 271 |
| F | 11.67% | 61% | 10% | age 21,989, res 23,412, hits 0, size 578 | age 6,171, res 7,022, hits 1, size 811 |
| G | 50.00% | 52% | 27% | age 64,240, res 64,240, hits 0, size 43 | age 29,400, res 30,084, hits 0, size 105 |
| H | 39.50% | 87% | 6% | age 68,404, res 68,408, hits 0, size 44 | age 71,307, res 140,681, hits 3, size 89 |
| I | 22.67% | 90% | 8% | age 1,338, res 1,338, hits 0, size 102 | age 1,260, res 1,510, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,074, res 9,074, hits 0, size 147; it was requested again 222,708 requests later. Also in the sample, never requested again: age 8,036, res 8,036, hits 0, size 154.
* evicted: age 8,922, res 8,922, hits 0, size 147; it was requested again 24,380 requests later. Also in the sample, never requested again: age 6,682, res 6,682, hits 0, size 148.
* evicted: age 7,716, res 7,716, hits 0, size 173; it was requested again 19,215 requests later. Also in the sample, never requested again: age 13,384, res 13,415, hits 1, size 181.
* evicted: age 9,976, res 9,976, hits 0, size 127; it was requested again 10,436 requests later. Also in the sample, never requested again: age 4,775, res 4,775, hits 0, size 140.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
