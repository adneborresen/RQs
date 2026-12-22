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
| 18 | 38.38 | 70.79 | 87.15 | 2.35 | 17.54 | 29.92 | 14.57 | 50.72 | 46.80 | 25.57 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` |
| 19 | 38.66 | 71.02 | 86.77 | 2.35 | 18.41 | 30.26 | 15.46 | 50.24 | 46.27 | 27.17 | `priority: clock + 0.9 * (prev - clock) + (0.3 + (away > 0) + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 17 | 38.69 | 70.80 | 87.35 | 2.36 | 17.90 | 30.57 | 14.79 | 51.08 | 47.36 | 26.02 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 23 | 38.72 | 70.82 | 87.28 | 2.36 | 16.24 | 31.15 | 15.49 | 51.52 | 45.39 | 28.27 | `priority: clock + (min(hits, 6) + 1 + 2 * (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 38.75 | 70.91 | 87.15 | 2.35 | 18.51 | 30.76 | 15.11 | 50.66 | 46.09 | 27.22 | `priority: clock + 0.8 * (prev - clock) + (min(hits, 4) / 2 + 0.5 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.78 | 70.81 | 87.15 | 2.35 | 18.05 | 30.43 | 15.02 | 50.97 | 48.23 | 25.99 | `priority: clock + (hits + 0.8 + (away > 0) * 30000 / (away + 10000)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 13 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (hit + 0.3 + (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 22 | 38.82 | 70.84 | 87.48 | 2.36 | 17.92 | 30.74 | 14.88 | 51.34 | 47.51 | 26.30 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: if((gap * hits) < (res - gap), hits / 2, -1); start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 20 | 38.87 | 70.93 | 87.19 | 2.35 | 18.06 | 31.48 | 15.36 | 50.56 | 46.20 | 27.71 | `priority: clock + 0.95 * (prev - clock) + (hit + 0.7 + 1.5 * (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 11 | 39.02 | 71.39 | 86.10 | 2.33 | 21.55 | 29.82 | 14.90 | 50.21 | 48.75 | 26.11 | `priority: clock + (hits + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 14 | 39.09 | 71.06 | 87.41 | 2.35 | 20.25 | 30.54 | 15.32 | 50.53 | 47.06 | 27.32 | `priority: clock + min(hits + 0.3, 4) * 1000000 / (size + 48); renew: if((gap * hits) < (3 * (res - gap)), hits, -1); start: 0; ghosts: 0` |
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
| 17 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.35; better on B, D, H | mean 38.69 | A +0.00, B -0.09, C -0.00, D -0.91, E +0.07, F +0.16, G +0.09, H -1.10, I +0.19 |
| 18 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 1, 0); ghosts: 1` | mean 38.40; better on B, E, G | mean 38.38 | A -0.01, B -0.29, C -0.01, D -1.27, E -0.59, F -0.06, G -0.28, H -1.66, I -0.26 |
| 19 | `priority: clock + 0.9 * (prev - clock) + (0.3 + (away > 0) + hit * gap / (gap + 50)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.55; better on E, I, B | mean 38.66 | A -0.06, B -0.18, C +0.00, D -0.29, E -0.71, F +0.06, G +0.27, H +0.04, I -0.18 |
| 20 | `priority: clock + 0.95 * (prev - clock) + (hit + 0.7 + 1.5 * (away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` | mean 38.45; better on D, I, F | mean 38.87 | A -0.15, B +0.23, C +0.00, D -0.65, E +0.51, F -0.05, G +0.59, H -0.02, I +0.36 |
| 21 | `priority: clock + 0.8 * (prev - clock) + (min(hits, 4) / 2 + 0.5 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.40; better on I, F, E | mean 38.75 | A -0.17, B +0.19, C +0.00, D -0.20, E -0.21, F -0.30, G +0.69, H -0.13, I -0.13 |
| 22 | `priority: clock + (hits + 1 + (away > 0)) * 1000000 / (size + 40); renew: if((gap * hits) < (res - gap), hits / 2, -1); start: 0; ghosts: 1` | mean 38.50; better on H, D, E | mean 38.82 | A +0.04, B +0.05, C +0.00, D -0.89, E +0.23, F +0.25, G +0.35, H -0.95, I +0.47 |
| 23 | `priority: clock + (min(hits, 6) + 1 + 2 * (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 2` | mean 38.35; better on H, B, G | mean 38.72 | A +0.02, B -0.16, C +0.00, D -2.57, E +0.65, F +0.86, G +0.53, H -3.07, I +2.43 |
| 24 | `priority: clock + (hits + 0.8 + (away > 0) * 30000 / (away + 10000)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.35; better on D, H, E | mean 38.78 | A +0.01, B -0.28, C -0.01, D -0.76, E -0.07, F +0.39, G -0.02, H -0.23, I +0.16 |

## Where policy 18 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 282,242, res 282,242, hits 0, size 50 | age 104,142, res 104,142, hits 0, size 86 |
| B | 86.66% | 36% | 25% | age 12,288, res 12,288, hits 0, size 140 | age 6,373, res 6,475, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 12,756, res 12,756, hits 0, size 94 | age 6,308, res 6,325, hits 0, size 94 |
| D | 12.71% | 14% | 1% | age 4,028, res 4,072, hits 0, size 702 | age 8,922, res 16,681, hits 8, size 1,087 |
| E | 28.02% | 56% | 19% | age 12,084, res 12,115, hits 0, size 188 | age 29,676, res 38,097, hits 38, size 264 |
| F | 11.01% | 58% | 9% | age 13,885, res 14,999, hits 1, size 536 | age 3,771, res 4,439, hits 0, size 799 |
| G | 50.61% | 52% | 26% | age 76,320, res 76,330, hits 0, size 43 | age 27,098, res 27,684, hits 0, size 62 |
| H | 41.16% | 87% | 9% | age 67,770, res 67,788, hits 0, size 44 | age 48,322, res 61,818, hits 4, size 71 |
| I | 20.96% | 89% | 5% | age 1,207, res 1,213, hits 0, size 102 | age 496, res 564, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,819, res 9,819, hits 0, size 184; it was requested again 22,613 requests later. Also in the sample, never requested again: age 18,499, res 18,499, hits 1, size 186.
* evicted: age 12,171, res 12,171, hits 0, size 137; it was requested again 121,108 requests later. Also in the sample, never requested again: age 639, res 639, hits 0, size 171.
* evicted: age 12,589, res 12,589, hits 0, size 131; it was requested again 3,867 requests later. Also in the sample, never requested again: age 3,493, res 3,493, hits 0, size 173.
* evicted: age 12,278, res 12,278, hits 0, size 138; it was requested again 226,731 requests later. Also in the sample, never requested again: age 9,671, res 9,671, hits 0, size 153.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
