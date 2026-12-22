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
| 24 | 38.44 | 70.75 | 87.32 | 2.36 | 15.33 | 30.68 | 15.26 | 51.03 | 45.68 | 27.52 | `priority: clock + (hits + 0.5) * 3000000 / ((hits + 3) * (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 19 | 38.44 | 70.72 | 87.50 | 2.36 | 15.09 | 30.71 | 15.07 | 51.30 | 45.76 | 27.47 | `priority: clock + (hits + 1) * 6000000 / ((hits + 6) * (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 20 | 38.61 | 70.70 | 87.59 | 2.36 | 15.47 | 31.18 | 15.39 | 51.49 | 45.57 | 27.73 | `priority: if(hit, clock, prev) + if(hits, 1000000, 700000) / (size + 48); renew: if(4 * (res - gap) > gap * hits, min(hits, 8) - 1, -1); start: 0; ghosts: 0` |
| 13 | 38.66 | 70.75 | 87.69 | 2.37 | 15.57 | 31.57 | 15.36 | 51.47 | 44.91 | 28.24 | `priority: clock + (hits + 1) * 6000000 / ((hits + 6) * (size + 40)); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 | 38.69 | 70.91 | 87.19 | 2.35 | 17.64 | 30.91 | 15.39 | 50.68 | 45.48 | 27.61 | `priority: if(hit, clock, prev) + if(hits + away, 1000000, 400000) / (size + 48); renew: min(hits, 4) - 1; start: 0; ghosts: 1` |
| 14 | 38.71 | 70.80 | 87.57 | 2.36 | 16.69 | 31.03 | 15.31 | 51.29 | 45.66 | 27.65 | `priority: if(hit, clock, prev) + min(hits + 1, 6) * 1000000 / (size + 48); renew: if(3 * (res - gap) > gap * hits, hits / 2, -1); start: 0; ghosts: 0` |
| 16 | 38.78 | 70.94 | 86.92 | 2.35 | 18.89 | 30.62 | 15.42 | 50.06 | 46.61 | 27.21 | `priority: prev + if(hit, 0, if(away + (prev > clock), 1000000, 200000)) / (size + 48); renew: min(hits, 5) - 1; start: 0; ghosts: 1` |
| 18 | 38.81 | 70.87 | 87.48 | 2.36 | 16.40 | 31.71 | 15.55 | 51.12 | 45.26 | 28.53 | `priority: clock + 0.8 * (prev - clock) + if(hit + away, 1000000, 500000) / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 23 | 38.89 | 70.79 | 87.71 | 2.36 | 16.79 | 31.56 | 15.37 | 51.53 | 45.57 | 28.32 | `priority: clock + (1 + min(min(hits, 5), res / gap)) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 17 | 39.13 | 70.78 | 87.92 | 2.38 | 15.78 | 32.69 | 15.76 | 51.78 | 45.29 | 29.78 | `priority: clock + 0.8 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 11 | 39.14 | 70.98 | 86.61 | 2.33 | 20.96 | 29.35 | 14.73 | 49.81 | 52.07 | 25.37 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 12 | 39.20 | 70.81 | 87.91 | 2.37 | 16.95 | 32.35 | 15.49 | 51.69 | 45.95 | 29.23 | `priority: prev + if(hit, 0, 1000000) / (size + 40); renew: min(hits, 7) - 1; start: 0; ghosts: 0` |
| 15 | 39.81 | 71.26 | 85.89 | 2.33 | 23.94 | 29.61 | 15.35 | 50.23 | 53.18 | 26.45 | `priority: clock + (hits + 0.15) * 1000000 / (size + 72); renew: -1; start: if(away, past + 1, 0); ghosts: 4` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 22 | 40.44 | 73.31 | 87.76 | 2.53 | 19.00 | 32.72 | 16.25 | 51.63 | 51.46 | 29.30 | `priority: clock + (hits + 1) * 600000000 / ((hits + 6) * (size + 40) * (size + 200)); renew: -1; start: 0; ghosts: 0` |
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
| 17 | `priority: clock + 0.8 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on E, F, I | mean 39.13 | A +0.02, B +0.23, C +0.02, D +0.22, E +1.11, F +0.41, G +0.31, H +0.37, I +1.54 |
| 18 | `priority: clock + 0.8 * (prev - clock) + if(hit + away, 1000000, 500000) / (size + 36); renew: -1; start: 0; ghosts: 1` | mean 38.30; better on B, E, G, I | mean 38.81 | A +0.12, B -0.21, C -0.01, D +0.83, E +0.13, F +0.19, G -0.34, H +0.35, I +0.29 |
| 19 | `priority: clock + (hits + 1) * 6000000 / ((hits + 6) * (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.45; better on B, E, G, I | mean 38.44 | A -0.04, B -0.19, C -0.01, D -0.48, E -0.86, F -0.29, G -0.17, H +0.85, I -0.77 |
| 20 | `priority: if(hit, clock, prev) + if(hits, 1000000, 700000) / (size + 48); renew: if(4 * (res - gap) > gap * hits, min(hits, 8) - 1, -1); start: 0; ghosts: 0` | mean 38.50; better on D, E, H | mean 38.61 | A -0.09, B +0.02, C +0.00, D -1.22, E +0.15, F +0.08, G +0.20, H -0.09, I +0.08 |
| 21 | `priority: if(hit, clock, prev) + if(hits + away, 1000000, 400000) / (size + 48); renew: min(hits, 4) - 1; start: 0; ghosts: 1` | mean 38.40; better on D, H | mean 38.69 | A -0.04, B +0.28, C +0.01, D -1.25, E +0.29, F -0.03, G +0.62, H -1.13, I +0.40 |
| 22 | `priority: clock + (hits + 1) * 600000000 / ((hits + 6) * (size + 40) * (size + 200)); renew: -1; start: 0; ghosts: 0` | mean 38.80; better on B, G, I | mean 40.44 | A +2.56, B +0.07, C +0.16, D +3.43, E +1.14, F +0.89, G +0.16, H +6.55, I +1.06 |
| 23 | `priority: clock + (1 + min(min(hits, 5), res / gap)) * 1000000 / (size + 48); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, F, H | mean 38.89 | A +0.04, B +0.02, C -0.00, D +1.23, E -0.02, F +0.01, G +0.06, H +0.66, I +0.08 |
| 24 | `priority: clock + (hits + 0.5) * 3000000 / ((hits + 3) * (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.40; better on B, E, G | mean 38.44 | A -0.00, B -0.37, C -0.01, D -0.24, E -0.89, F -0.10, G -0.44, H +0.77, I -0.72 |

## Where policy 24 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.43% | 0% | 0% | age 275,176, res 275,176, hits 0, size 50 | age 149,517, res 149,517, hits 0, size 86 |
| B | 86.89% | 36% | 25% | age 12,546, res 12,546, hits 0, size 140 | age 6,377, res 6,463, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 12,872, res 12,872, hits 0, size 94 | age 6,287, res 6,362, hits 0, size 94 |
| D | 11.99% | 9% | 0% | age 8,429, res 8,602, hits 0, size 702 | age 8,364, res 14,348, hits 5, size 931 |
| E | 28.68% | 57% | 18% | age 19,760, res 19,854, hits 0, size 187 | age 6,452, res 6,734, hits 1, size 297 |
| F | 11.76% | 61% | 11% | age 19,866, res 21,400, hits 1, size 588 | age 4,142, res 4,788, hits 0, size 830 |
| G | 50.80% | 53% | 27% | age 74,890, res 74,894, hits 0, size 43 | age 28,191, res 28,944, hits 0, size 68 |
| H | 40.00% | 87% | 6% | age 81,568, res 81,577, hits 0, size 44 | age 45,086, res 55,454, hits 1, size 44 |
| I | 22.77% | 90% | 8% | age 2,120, res 2,128, hits 0, size 102 | age 832, res 931, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,086, res 12,086, hits 0, size 142; it was requested again 259 requests later. Also in the sample, never requested again: age 8,175, res 8,175, hits 0, size 151.
* evicted: age 27,692, res 27,695, hits 1, size 140; it was requested again 323,329 requests later. Also in the sample, never requested again: age 1,293, res 1,293, hits 0, size 148.
* evicted: age 14,603, res 14,603, hits 0, size 108; it was requested again 138,277 requests later. Also in the sample, never requested again: age 11,170, res 11,170, hits 0, size 143.
* evicted: age 25,081, res 25,081, hits 0, size 44; it was requested again 327,122 requests later. Also in the sample, never requested again: age 580, res 580, hits 0, size 151.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
