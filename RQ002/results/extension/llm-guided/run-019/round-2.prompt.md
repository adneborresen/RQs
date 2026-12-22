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
| 13 | 38.35 | 70.73 | 87.36 | 2.36 | 15.72 | 30.11 | 14.82 | 51.06 | 46.24 | 26.73 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past + 1; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.95 | 70.75 | 87.13 | 2.34 | 19.50 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + hits * 1000000 / (size + 48); renew: -1; start: past + 1; ghosts: 1` |
| 14 | 39.08 | 70.99 | 86.03 | 2.33 | 20.31 | 29.10 | 15.07 | 49.82 | 52.21 | 25.83 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: -1; start: if(away, past + 1 + 60000 / (away + 20000), 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | 39.15 | 70.80 | 87.89 | 2.37 | 16.48 | 32.58 | 15.60 | 51.67 | 45.53 | 29.46 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.27 | 70.53 | 87.00 | 2.34 | 21.15 | 29.60 | 14.68 | 50.82 | 51.77 | 25.53 | `priority: clock + hits * 1000000 / (size + 180); renew: -1; start: past + 1; ghosts: 2` |
| 10 | 39.49 | 70.99 | 86.25 | 2.33 | 22.47 | 29.30 | 14.99 | 50.38 | 52.67 | 26.03 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: if(away, past + 1, 0); ghosts: 3` |
| 15 | 40.07 | 70.96 | 87.24 | 2.34 | 25.78 | 30.58 | 14.57 | 50.44 | 53.23 | 25.46 | `priority: clock + (hits + 0.5) * 1000000 / (size + 40); renew: hits * 0.5 - 1; start: 0; ghosts: 0` |
| 11 | 40.32 | 71.15 | 87.22 | 2.33 | 27.19 | 30.09 | 14.64 | 50.02 | 54.63 | 25.58 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 9 | `priority: clock + hits * 1000000 / (size + 48); renew: -1; start: past + 1; ghosts: 1` | mean 37.70; better on H, I, F, E | mean 38.95 | A -0.05, B -0.30, C -0.02, D +0.69, E -0.94, F -0.11, G -0.29, H +2.29, I -0.59 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: if(away, past + 1, 0); ghosts: 3` | mean 37.40; better on B, G, E, I | mean 39.49 | A +0.19, B -1.19, C -0.03, D +3.66, E -1.20, F +0.36, G -0.61, H +4.21, I +0.20 |
| 11 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on G, E, B | mean 40.32 | A +0.35, B -0.21, C -0.03, D +8.38, E -0.41, F +0.01, G -0.98, H +6.16, I -0.26 |
| 12 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.90; better on E, D, G | mean 39.15 | A -0.01, B +0.46, C +0.01, D -2.32, E +2.07, F +0.98, G +0.68, H -2.94, I +3.62 |
| 13 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past + 1; ghosts: 1` | mean 37.60; better on H, E, I, F | mean 38.35 | A -0.07, B -0.07, C -0.00, D -3.09, E -0.39, F +0.19, G +0.07, H -2.23, I +0.89 |
| 14 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: -1; start: if(away, past + 1 + 60000 / (away + 20000), 0); ghosts: 2` | mean 37.30; better on I, F, H, E | mean 39.08 | A +0.19, B -1.41, C -0.03, D +1.51, E -1.40, F +0.44, G -1.17, H +3.75, I -0.01 |
| 15 | `priority: clock + (hits + 0.5) * 1000000 / (size + 40); renew: hits * 0.5 - 1; start: 0; ghosts: 0` | mean 38.70; better on F, I, H | mean 40.07 | A +0.16, B -0.20, C -0.02, D +6.98, E +0.07, F -0.06, G -0.55, H +4.77, I -0.38 |
| 16 | `priority: clock + hits * 1000000 / (size + 180); renew: -1; start: past + 1; ghosts: 2` | mean 37.90; better on H, I, F | mean 39.27 | A -0.27, B -0.43, C -0.02, D +2.34, E -0.90, F +0.06, G -0.17, H +3.30, I -0.31 |

## Where policy 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.42% | 0% | 0% | age 294,468, res 294,468, hits 1, size 50 | age 90,288, res 90,288, hits 1, size 86 |
| B | 86.93% | 36% | 25% | age 13,072, res 13,072, hits 1, size 140 | age 6,448, res 6,556, hits 1, size 160 |
| C | 2.32% | 10% | 9% | age 13,184, res 13,184, hits 1, size 94 | age 6,379, res 6,444, hits 1, size 94 |
| D | 11.99% | 9% | 0% | age 8,043, res 8,086, hits 1, size 702 | age 8,059, res 14,476, hits 7, size 945 |
| E | 28.06% | 56% | 18% | age 18,101, res 18,258, hits 1, size 188 | age 6,081, res 6,433, hits 2, size 296 |
| F | 11.35% | 60% | 10% | age 16,050, res 17,141, hits 2, size 568 | age 3,745, res 4,260, hits 1, size 824 |
| G | 50.82% | 53% | 27% | age 77,108, res 77,129, hits 1, size 43 | age 27,832, res 28,667, hits 1, size 67 |
| H | 41.52% | 86% | 9% | age 66,692, res 66,718, hits 1, size 44 | age 36,589, res 44,028, hits 2, size 44 |
| I | 21.97% | 90% | 7% | age 2,031, res 2,040, hits 1, size 102 | age 746, res 832, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,099, res 13,099, hits 1, size 135; it was requested again 55,425 requests later. Also in the sample, never requested again: age 5,221, res 5,221, hits 1, size 174.
* evicted: age 11,873, res 11,873, hits 1, size 154; it was requested again 274,318 requests later. Also in the sample, never requested again: age 5,352, res 5,352, hits 1, size 163.
* evicted: age 13,284, res 13,284, hits 1, size 130; it was requested again 293,215 requests later. Also in the sample, never requested again: age 7,990, res 7,990, hits 1, size 147.
* evicted: age 24,489, res 33,715, hits 2, size 131; it was requested again 234,594 requests later. Also in the sample, never requested again: age 7,596, res 7,596, hits 1, size 137.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
