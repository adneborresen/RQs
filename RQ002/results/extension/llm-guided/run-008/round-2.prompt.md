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
| 16 | 38.27 | 70.75 | 87.34 | 2.36 | 16.03 | 30.21 | 14.78 | 51.07 | 45.32 | 26.57 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 12 | 38.53 | 70.78 | 87.53 | 2.36 | 16.83 | 30.65 | 14.85 | 51.15 | 45.81 | 26.80 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 14 | 38.78 | 70.82 | 87.71 | 2.36 | 16.18 | 31.41 | 15.51 | 51.39 | 45.59 | 28.05 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 48); renew: if(hits * gap < res, hits / 2, 0 - 1); start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | 38.91 | 71.24 | 87.49 | 2.36 | 19.26 | 30.50 | 14.70 | 51.08 | 47.53 | 26.01 | `priority: clock + (hits + 1) * 1000000 / (size + 40) * (1 + 100 / (size + 40)); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.91 | 70.99 | 86.49 | 2.33 | 20.26 | 29.85 | 14.73 | 50.56 | 48.98 | 26.04 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 13 | 39.09 | 70.80 | 87.67 | 2.36 | 18.71 | 31.38 | 14.84 | 51.43 | 47.94 | 26.65 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` |
| 11 | 39.13 | 70.78 | 87.92 | 2.38 | 15.78 | 32.69 | 15.76 | 51.78 | 45.29 | 29.78 | `priority: clock + 0.8 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on G, B, I | mean 38.94 | A -0.05, B -0.30, C -0.02, D +0.69, E -0.94, F -0.11, G -0.29, H +2.29, I -0.59 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` | mean 38.30; better on B, G, E | mean 38.91 | A +0.19, B -0.94, C -0.02, D +1.45, E -0.65, F +0.11, G -0.44, H +0.52, I +0.20 |
| 11 | `priority: clock + 0.8 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on D, H, E | mean 39.13 | A -0.02, B +0.49, C +0.03, D -3.02, E +2.19, F +1.14, G +0.79, H -3.18, I +3.94 |
| 12 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, D, F | mean 38.53 | A -0.02, B +0.10, C +0.00, D -1.98, E +0.14, F +0.22, G +0.16, H -2.65, I +0.97 |
| 13 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, D, F | mean 39.09 | A -0.01, B +0.23, C +0.00, D -0.10, E +0.88, F +0.22, G +0.44, H -0.52, I +0.81 |
| 14 | `priority: clock + (hits + 1) / (hits + 10) * 10000000 / (size + 48); renew: if(hits * gap < res, hits / 2, 0 - 1); start: 0; ghosts: 0` | mean 38.80; better on D, H, I | mean 38.78 | A +0.02, B +0.28, C +0.01, D -2.63, E +0.91, F +0.88, G +0.39, H -2.87, I +2.22 |
| 15 | `priority: clock + (hits + 1) * 1000000 / (size + 40) * (1 + 100 / (size + 40)); renew: -1; start: 0; ghosts: 0` | mean 38.90; better on H, I, G | mean 38.91 | A +0.44, B +0.06, C +0.00, D +0.46, E -0.01, F +0.07, G +0.08, H -0.93, I +0.18 |
| 16 | `priority: clock + (hits + 1) / (hits + 20) * 10000000 / (size + 48); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` | mean 38.20; better on E, G, I | mean 38.27 | A -0.06, B -0.09, C -0.00, D -2.78, E -0.30, F +0.16, G +0.07, H -3.14, I +0.73 |

## Where policy 16 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.43% | 0% | 0% | age 285,542, res 285,542, hits 0, size 50 | age 103,102, res 103,354, hits 0, size 86 |
| B | 86.90% | 36% | 25% | age 12,866, res 12,866, hits 0, size 140 | age 6,566, res 6,658, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 13,078, res 13,078, hits 0, size 94 | age 6,388, res 6,435, hits 0, size 94 |
| D | 12.39% | 12% | 0% | age 6,684, res 6,721, hits 0, size 702 | age 8,289, res 14,748, hits 6, size 936 |
| E | 28.16% | 56% | 18% | age 18,173, res 18,262, hits 0, size 187 | age 7,205, res 7,542, hits 1, size 282 |
| F | 11.31% | 60% | 10% | age 16,241, res 17,294, hits 1, size 568 | age 4,042, res 4,594, hits 0, size 816 |
| G | 50.82% | 53% | 27% | age 76,860, res 76,880, hits 0, size 43 | age 27,278, res 27,876, hits 0, size 62 |
| H | 38.98% | 87% | 7% | age 103,408, res 103,427, hits 0, size 44 | age 60,460, res 77,744, hits 2, size 44 |
| I | 21.80% | 89% | 7% | age 1,984, res 1,992, hits 0, size 102 | age 715, res 804, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 15,159, res 15,159, hits 0, size 108; it was requested again 288,192 requests later. Also in the sample, never requested again: age 3,019, res 3,059, hits 1, size 140.
* evicted: age 11,540, res 11,540, hits 0, size 157; it was requested again 342,079 requests later. Also in the sample, never requested again: age 10,896, res 10,896, hits 0, size 166.
* evicted: age 14,744, res 14,744, hits 0, size 111; it was requested again 532,241 requests later. Also in the sample, never requested again: age 3,782, res 3,782, hits 0, size 152.
* evicted: age 16,868, res 16,868, hits 0, size 93; it was requested again 707,267 requests later. Also in the sample, never requested again: age 5,120, res 5,120, hits 0, size 150.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
