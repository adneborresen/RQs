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
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past + (away > 0); ghosts: 1` |
| 15 | 38.99 | 71.02 | 86.35 | 2.33 | 21.64 | 29.99 | 14.77 | 49.93 | 49.16 | 25.74 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: if(hits > 3, hits * 0.5, -1); start: past + (away > 0); ghosts: 2` |
| 16 | 39.00 | 70.90 | 87.47 | 2.35 | 19.42 | 30.59 | 14.85 | 50.90 | 48.40 | 26.16 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(gap * hits < res * 2, hits - 1, -1); start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 39.06 | 70.77 | 87.20 | 2.36 | 17.15 | 31.88 | 15.98 | 50.59 | 47.36 | 28.29 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 48)); renew: hits * 0.5; start: if(away, 2, 0); ghosts: 1` |
| 14 | 39.41 | 70.80 | 88.10 | 2.36 | 17.45 | 33.25 | 15.64 | 52.26 | 47.79 | 27.08 | `priority: clock + (hits + 1) * 1000000000 / ((res + 20000) * (size + 44)); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.58 | 70.95 | 87.32 | 2.35 | 22.99 | 30.86 | 14.72 | 50.60 | 50.46 | 25.96 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` |
| 11 | 39.61 | 70.99 | 86.20 | 2.33 | 22.65 | 29.45 | 15.11 | 50.54 | 52.88 | 26.30 | `priority: clock + (hits + 0.3) * 1000000 / (size + 72); renew: -1; start: past + (away > 0); ghosts: 4` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.00; better on H, G, I, E | mean 38.94 | A -0.05, B -0.30, C -0.02, D +0.69, E -0.94, F -0.11, G -0.29, H +2.29, I -0.59 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 72); renew: -1; start: past + (away > 0); ghosts: 4` | mean 37.60; better on B, G, E, H | mean 39.61 | A +0.19, B -1.23, C -0.03, D +3.85, E -1.05, F +0.49, G -0.46, H +4.42, I +0.46 |
| 12 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: hits * 0.5; start: 0; ghosts: 0` | mean 38.70; better on E, F, B | mean 39.58 | A +0.15, B -0.11, C -0.00, D +4.18, E +0.36, F +0.09, G -0.40, H +2.00, I +0.13 |
| 13 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 48)); renew: hits * 0.5; start: if(away, 2, 0); ghosts: 1` | mean 38.40; better on E, G, B | mean 39.06 | A -0.03, B -0.23, C -0.00, D -1.66, E +1.38, F +1.35, G -0.40, H -1.10, I +2.46 |
| 14 | `priority: clock + (hits + 1) * 1000000000 / ((res + 20000) * (size + 44)); renew: -1; start: 0; ghosts: 0` | mean 39.00; better on E, F, I | mean 39.41 | A -0.01, B +0.67, C +0.01, D -1.36, E +2.75, F +1.02, G +1.27, H -0.67, I +1.24 |
| 15 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: if(hits > 3, hits * 0.5, -1); start: past + (away > 0); ghosts: 2` | mean 37.60; better on E, G, B, H | mean 38.99 | A +0.22, B -1.08, C -0.03, D +2.83, E -0.51, F +0.14, G -1.06, H +0.70, I -0.09 |
| 16 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(gap * hits < res * 2, hits - 1, -1); start: 0; ghosts: 0` | mean 38.70; better on E, F, I | mean 39.00 | A +0.10, B +0.04, C -0.00, D +0.61, E +0.09, F +0.22, G -0.10, H -0.06, I +0.32 |

## Where policy 6 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 301,838, res 301,838, hits 0, size 50 | age 143,782, res 144,046, hits 0, size 68 |
| B | 87.06% | 36% | 25% | age 13,282, res 13,282, hits 0, size 140 | age 6,730, res 6,838, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 13,692, res 13,692, hits 0, size 94 | age 6,735, res 6,801, hits 0, size 94 |
| D | 13.62% | 20% | 1% | age 4,320, res 4,354, hits 0, size 701 | age 12,766, res 20,750, hits 8, size 954 |
| E | 28.67% | 57% | 21% | age 13,503, res 13,551, hits 0, size 193 | age 31,308, res 41,540, hits 28, size 272 |
| F | 11.24% | 59% | 10% | age 15,046, res 16,098, hits 0, size 575 | age 4,490, res 5,086, hits 0, size 813 |
| G | 50.77% | 53% | 27% | age 86,942, res 86,979, hits 0, size 43 | age 30,599, res 31,376, hits 0, size 62 |
| H | 42.86% | 88% | 9% | age 137,816, res 137,820, hits 0, size 44 | age 87,192, res 116,953, hits 3, size 68 |
| I | 21.05% | 89% | 6% | age 1,575, res 1,581, hits 0, size 102 | age 664, res 756, hits 0, size 173 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,413, res 13,413, hits 0, size 135; it was requested again 109,710 requests later. Also in the sample, never requested again: age 2,873, res 2,873, hits 0, size 146.
* evicted: age 18,434, res 18,434, hits 0, size 88; it was requested again 292,575 requests later. Also in the sample, never requested again: age 13,530, res 13,530, hits 0, size 116.
* evicted: age 13,958, res 13,958, hits 0, size 128; it was requested again 199,912 requests later. Also in the sample, never requested again: age 20,898, res 21,100, hits 1, size 154.
* evicted: age 16,056, res 16,056, hits 0, size 107; it was requested again 586,823 requests later. Also in the sample, never requested again: age 11,360, res 11,360, hits 0, size 119.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
