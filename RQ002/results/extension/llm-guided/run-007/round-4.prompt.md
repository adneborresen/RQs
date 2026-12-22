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
| 31 | 38.30 | 70.65 | 86.78 | 2.34 | 17.52 | 30.12 | 14.72 | 50.22 | 46.41 | 25.97 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: -1; start: min(past, 1) + if(away, 1 + (away < 5000), 0); ghosts: 2` |
| 26 | 38.33 | 70.62 | 86.66 | 2.33 | 17.95 | 30.16 | 14.63 | 50.03 | 46.57 | 25.96 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 3000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 2` |
| 28 | 38.33 | 70.67 | 86.79 | 2.34 | 17.85 | 30.05 | 14.74 | 50.15 | 45.84 | 26.55 | `priority: clock + min((min(hits, 12) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: if(hits > 3, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 2` |
| 29 | 38.40 | 70.63 | 86.95 | 2.34 | 17.53 | 30.07 | 14.59 | 50.06 | 47.76 | 25.67 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: -1; start: min(past, 1 + past / 4) + (away > 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 38.42 | 70.47 | 86.81 | 2.33 | 17.49 | 30.43 | 14.56 | 49.92 | 47.93 | 25.85 | `priority: clock + if(hits, (hits + 1) * 1000000 / (size + 40), min(2000000 / (size + 40), 3000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` |
| 25 | 38.42 | 70.66 | 87.09 | 2.34 | 17.53 | 30.13 | 14.63 | 50.26 | 47.44 | 25.73 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` |
| 20 | 38.45 | 70.79 | 87.17 | 2.35 | 17.53 | 30.15 | 14.65 | 50.79 | 46.81 | 25.78 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` |
| 23 | 38.46 | 70.88 | 86.83 | 2.35 | 18.45 | 29.86 | 14.77 | 50.62 | 45.99 | 26.37 | `priority: clock + (min(hits, 12) + 0.7) * 1000000 / (size + 40); renew: if(hits > 3, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 2` |
| 21 | 38.52 | 70.75 | 86.83 | 2.35 | 18.32 | 30.45 | 14.90 | 50.05 | 45.93 | 27.12 | `priority: clock + min((min(hits, 4) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: if(hits > 1, hits / 2, -1); start: past + (away > 0); ghosts: 2` |
| 32 | 38.53 | 70.63 | 86.94 | 2.33 | 18.19 | 30.13 | 14.58 | 50.04 | 48.36 | 25.60 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: if(hits > 7, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 1` |
| 22 | 38.57 | 70.88 | 87.35 | 2.35 | 17.61 | 30.27 | 14.78 | 51.04 | 46.79 | 26.03 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: if(hits * gap < res, hits / 2, -1); start: min(past, 2) + (away > 0); ghosts: 1` |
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
| 30 | 39.17 | 70.75 | 87.33 | 2.35 | 19.08 | 32.31 | 15.12 | 50.40 | 47.62 | 27.59 | `priority: prev + min((if(hit, 1, hits) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` |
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
| 25 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` | mean 38.36; better on G, B, A | mean 38.42 | A -0.13, B -0.08, C -0.01, D +0.00, E -0.02, F -0.02, G -0.52, H +0.63, I -0.04 |
| 26 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 3000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 2` | mean 38.36; better on G, B, H | mean 38.33 | A -0.17, B -0.51, C -0.02, D +0.42, E +0.01, F -0.02, G -0.76, H -0.24, I +0.19 |
| 27 | `priority: clock + if(hits, (hits + 1) * 1000000 / (size + 40), min(2000000 / (size + 40), 3000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` | mean 38.30; better on D, G, B | mean 38.42 | A -0.32, B -0.36, C -0.02, D -0.04, E +0.28, F -0.09, G -0.87, H +1.12, I +0.07 |
| 28 | `priority: clock + min((min(hits, 12) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: if(hits > 3, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 2` | mean 38.34; better on D, G, A | mean 38.33 | A -0.22, B -0.04, C -0.01, D -0.60, E +0.19, F -0.03, G -0.47, H -0.16, I +0.18 |
| 29 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: -1; start: min(past, 1 + past / 4) + (away > 0); ghosts: 1` | mean 38.29; better on E, I, G | mean 38.40 | A -0.16, B -0.22, C -0.02, D -0.00, E -0.08, F -0.06, G -0.73, H +0.95, I -0.10 |
| 30 | `priority: prev + min((if(hit, 1, hits) + 1) * 1000000 / (size + 40), if(hits, 1000000000, 5000)); renew: -1; start: min(past, 1) + (away > 0); ghosts: 1` | mean 38.50; better on E, D, G | mean 39.17 | A -0.04, B +0.15, C -0.00, D +1.55, E +2.16, F +0.47, G -0.39, H +0.81, I +1.81 |
| 31 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: -1; start: min(past, 1) + if(away, 1 + (away < 5000), 0); ghosts: 2` | mean 38.32; better on D, H, G | mean 38.30 | A -0.15, B -0.39, C -0.02, D -0.01, E -0.02, F +0.08, G -0.56, H -0.40, I +0.19 |
| 32 | `priority: clock + min((hits + 1) * 1000000 / (size + 40), if(hits, 1000000000, 4000)); renew: if(hits > 7, hits / 4, -1); start: min(past, 2) + (away > 0); ghosts: 1` | mean 38.33; better on H, G, B | mean 38.53 | A -0.16, B -0.24, C -0.02, D +0.66, E -0.02, F -0.07, G -0.75, H +1.55, I -0.17 |

## Where policy 31 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.38% | 0% | 0% | age 135,133, res 135,133, hits 0, size 50 | age 113,244, res 113,244, hits 1, size 86 |
| B | 86.27% | 36% | 26% | age 10,183, res 10,183, hits 0, size 141 | age 6,387, res 6,456, hits 0, size 161 |
| C | 2.31% | 10% | 9% | age 10,386, res 10,386, hits 0, size 94 | age 5,684, res 5,733, hits 0, size 94 |
| D | 12.67% | 14% | 1% | age 5,442, res 5,610, hits 0, size 702 | age 9,176, res 16,842, hits 8, size 1,044 |
| E | 28.20% | 56% | 20% | age 8,088, res 8,090, hits 0, size 189 | age 23,052, res 28,606, hits 19, size 271 |
| F | 11.13% | 59% | 9% | age 13,744, res 14,076, hits 1, size 582 | age 2,860, res 3,328, hits 1, size 848 |
| G | 49.87% | 51% | 27% | age 39,212, res 39,212, hits 0, size 43 | age 24,711, res 25,224, hits 0, size 117 |
| H | 39.77% | 87% | 5% | age 26,103, res 26,106, hits 0, size 44 | age 66,226, res 127,249, hits 5, size 97 |
| I | 21.37% | 89% | 4% | age 692, res 694, hits 0, size 102 | age 417, res 468, hits 1, size 225 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 30,165, res 30,168, hits 1, size 129; it was requested again 211,269 requests later. Also in the sample, never requested again: age 8,637, res 8,637, hits 0, size 153.
* evicted: age 10,134, res 10,134, hits 0, size 145; it was requested again 189,307 requests later. Also in the sample, never requested again: age 1,145, res 1,155, hits 1, size 152.
* evicted: age 10,165, res 10,165, hits 0, size 159; it was requested again 137,437 requests later. Also in the sample, never requested again: age 4,834, res 4,834, hits 0, size 182.
* evicted: age 10,072, res 10,072, hits 0, size 144; it was requested again 257,994 requests later. Also in the sample, never requested again: age 3,310, res 3,310, hits 0, size 171.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
