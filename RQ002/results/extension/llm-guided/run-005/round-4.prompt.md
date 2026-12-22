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
| 28 | 38.29 | 70.53 | 87.00 | 2.35 | 15.79 | 30.42 | 14.92 | 50.77 | 45.31 | 27.48 | `priority: clock + (min(hits, 8) + min(1.5, 0.5 + clock / now * size / 300)) * 1000000 / (size + 52); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 2` |
| 22 | 38.33 | 70.74 | 87.12 | 2.35 | 16.07 | 30.40 | 15.25 | 50.71 | 45.10 | 27.26 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 27 | 38.36 | 70.76 | 87.02 | 2.36 | 16.20 | 30.39 | 15.20 | 51.15 | 44.73 | 27.42 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 52); renew: -1; start: min(past, 12) / 4 + 2 * (away > 0); ghosts: 2` |
| 24 | 38.36 | 70.55 | 86.87 | 2.34 | 16.78 | 30.30 | 14.97 | 50.73 | 45.61 | 27.12 | `priority: clock + (min(hits, 8) + min(1, size / 400 + 0.2)) * 1000000 / (size + 64); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 3` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 38.39 | 70.57 | 86.94 | 2.35 | 16.28 | 30.59 | 15.16 | 50.23 | 45.80 | 27.57 | `priority: clock + (prev - clock) / 2 + (min(hits, 5) + min(1.5, 0.6 + clock / now * size / 300)) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 18 | 38.40 | 70.82 | 86.96 | 2.35 | 17.29 | 30.05 | 15.01 | 50.85 | 45.36 | 26.91 | `priority: clock + (min(hits, 6) + 0.6) * 1000000 / (size + 56); renew: -1; start: min(past, 6) / 2 + (away > 0); ghosts: 2` |
| 13 | 38.42 | 70.99 | 86.49 | 2.33 | 19.12 | 29.35 | 14.79 | 50.56 | 45.97 | 26.17 | `priority: clock + (min(hits, 12) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 19 | 38.42 | 70.84 | 86.90 | 2.35 | 17.25 | 30.08 | 14.96 | 51.05 | 45.44 | 26.94 | `priority: clock + (hits + 0.4) / (hits + 8) * 10000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 29 | 38.42 | 70.80 | 86.99 | 2.35 | 16.81 | 30.38 | 15.17 | 51.03 | 44.92 | 27.38 | `priority: clock + (prev - clock) * 0.3 + min(hits + 1, 7) * 1000000 / (size + 52); renew: -1; start: min(past, 8) / 4 + 2 * (away > 0); ghosts: 2` |
| 17 | 38.45 | 70.91 | 86.74 | 2.35 | 17.85 | 30.13 | 15.06 | 50.87 | 45.21 | 26.92 | `priority: clock + (min(hits, 4) + hits / 12 + 0.4) * 1000000 / (size + 64); renew: -1; start: min(past, 24) / 3 + (away > 0); ghosts: 3` |
| 25 | 38.48 | 70.81 | 87.11 | 2.35 | 16.78 | 30.61 | 15.30 | 50.61 | 45.36 | 27.41 | `priority: clock + (prev - clock) / 2 + min(hits + 1, 5) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 31 | 38.51 | 70.62 | 87.15 | 2.35 | 16.81 | 30.68 | 15.07 | 51.10 | 45.51 | 27.32 | `priority: clock + (min(hits, if(gap < 600, 14, 6)) + min(1, size / 400 + 0.4)) * 1000000 / (size + 64); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 3` |
| 23 | 38.56 | 71.00 | 86.54 | 2.34 | 19.04 | 29.56 | 14.96 | 50.67 | 46.16 | 26.73 | `priority: clock + (min(min(hits, 10), res / 300 + 2) + 0.3) * 1000000 / (size + 64); renew: -1; start: past / 2 + (away > 0); ghosts: 3` |
| 26 | 38.60 | 70.75 | 87.23 | 2.36 | 16.88 | 31.27 | 15.32 | 50.96 | 45.37 | 27.26 | `priority: clock + min(hits + 1, 6 + 1500 / gap) * 1000000 / (size + 52); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 11 | 38.65 | 70.80 | 87.48 | 2.36 | 17.11 | 30.86 | 15.07 | 51.08 | 45.64 | 27.45 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 21 | 38.66 | 70.90 | 86.74 | 2.35 | 18.34 | 30.23 | 15.18 | 50.84 | 46.04 | 27.37 | `priority: clock + (min(hits, 5) + 0.4) * 1000000 / (size + 64); renew: min(hits, 12) / 4 - 1; start: min(past, 4) / 2 + (away > 0); ghosts: 3` |
| 30 | 38.68 | 70.80 | 87.38 | 2.36 | 16.28 | 31.31 | 15.42 | 51.07 | 45.36 | 28.11 | `priority: clock + (prev - clock) * 0.7 + min(hits + 1.5, 4) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` |
| 15 | 38.71 | 70.94 | 86.69 | 2.34 | 19.84 | 29.72 | 15.08 | 49.80 | 47.61 | 26.37 | `priority: if(hit, prev, clock + (hits + 0.25) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 38.89 | 70.78 | 87.39 | 2.36 | 18.80 | 29.81 | 14.68 | 51.15 | 48.93 | 26.13 | `priority: clock + (min(hits, res / 300) + 1) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` |
| 20 | 38.92 | 71.30 | 86.36 | 2.34 | 20.13 | 30.25 | 15.48 | 50.15 | 46.87 | 27.38 | `priority: if(hit, prev, clock + (hits + 0.25 + (res > 0)) * 1000000 / (size + 48)); renew: min(hits, 4) - 1; start: away > 0; ghosts: 2` |
| 9 | 39.14 | 70.76 | 87.02 | 2.34 | 20.62 | 29.36 | 14.55 | 50.83 | 51.34 | 25.41 | `priority: clock + (hits + 1) * 1000000 / (size + 56); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.15 | 70.87 | 87.77 | 2.36 | 18.70 | 31.35 | 14.96 | 51.32 | 47.23 | 27.79 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 4) - 1; start: 0; ghosts: 0` |
| 14 | 39.24 | 70.80 | 87.88 | 2.36 | 18.09 | 32.43 | 15.27 | 51.94 | 47.97 | 26.44 | `priority: clock + (hits + 1) * 1000000 / ((size + 44) * (res / 50000 + 1)); renew: -1; start: 0; ghosts: 0` |
| 10 | 40.32 | 71.15 | 87.22 | 2.33 | 27.19 | 30.09 | 14.64 | 50.02 | 54.63 | 25.58 | `priority: clock + (hits + 0.25) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (prev - clock) / 2 + min(hits + 1, 5) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` | mean 38.15; better on I, F, E | mean 38.48 | A +0.06, B -0.01, C -0.00, D +0.71, E +0.21, F +0.05, G -0.10, H +0.27, I +0.16 |
| 26 | `priority: clock + min(hits + 1, 6 + 1500 / gap) * 1000000 / (size + 52); renew: -1; start: 2 * (away > 0); ghosts: 1` | mean 38.15; better on I, F, E | mean 38.60 | A +0.00, B +0.11, C +0.00, D +0.82, E +0.87, F +0.07, G +0.25, H +0.27, I +0.01 |
| 27 | `priority: clock + min(hits + 1, 8) * 1000000 / (size + 52); renew: -1; start: min(past, 12) / 4 + 2 * (away > 0); ghosts: 2` | mean 38.27; better on B, E, I | mean 38.36 | A +0.02, B -0.09, C +0.00, D +0.13, E -0.01, F -0.05, G +0.43, H -0.37, I +0.17 |
| 28 | `priority: clock + (min(hits, 8) + min(1.5, 0.5 + clock / now * size / 300)) * 1000000 / (size + 52); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 2` | mean 38.20; better on D, E, B | mean 38.29 | A -0.02, B +0.13, C +0.01, D -0.99, E +0.11, F -0.05, G +0.04, H -0.30, I +0.36 |
| 29 | `priority: clock + (prev - clock) * 0.3 + min(hits + 1, 7) * 1000000 / (size + 52); renew: -1; start: min(past, 8) / 4 + 2 * (away > 0); ghosts: 2` | mean 38.13; better on I, E, B | mean 38.42 | A +0.05, B -0.13, C -0.00, D +0.74, E -0.01, F -0.08, G +0.31, H -0.18, I +0.12 |
| 30 | `priority: clock + (prev - clock) * 0.7 + min(hits + 1.5, 4) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` | mean 38.25; better on D, H, I | mean 38.68 | A +0.05, B +0.26, C +0.00, D +0.21, E +0.91, F +0.17, G +0.36, H +0.26, I +0.86 |
| 31 | `priority: clock + (min(hits, if(gap < 600, 14, 6)) + min(1, size / 400 + 0.4)) * 1000000 / (size + 64); renew: -1; start: min(past, 8) / 2 + (away > 0); ghosts: 3` | mean 38.20; better on I, F, E | mean 38.51 | A +0.08, B +0.28, C +0.01, D +0.03, E +0.38, F +0.10, G +0.37, H -0.10, I +0.20 |
| 32 | `priority: clock + (prev - clock) / 2 + (min(hits, 5) + min(1.5, 0.6 + clock / now * size / 300)) * 1000000 / (size + 48); renew: -1; start: 2 * (away > 0); ghosts: 1` | mean 38.10; better on I, E, F | mean 38.39 | A -0.18, B -0.17, C -0.00, D +0.22, E +0.20, F -0.09, G -0.48, H +0.70, I +0.32 |

## Where policy 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.35% | 0% | 0% | age 186,840, res 186,840, hits 0, size 50 | age 125,667, res 125,667, hits 1, size 86 |
| B | 86.45% | 36% | 25% | age 10,800, res 10,800, hits 0, size 140 | age 6,260, res 6,362, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,420, res 11,420, hits 0, size 94 | age 5,758, res 5,811, hits 0, size 94 |
| D | 12.25% | 11% | 1% | age 9,440, res 9,642, hits 1, size 700 | age 9,223, res 15,966, hits 6, size 922 |
| E | 28.24% | 56% | 18% | age 11,168, res 11,182, hits 0, size 199 | age 4,852, res 5,139, hits 1, size 323 |
| F | 11.55% | 60% | 12% | age 13,856, res 14,819, hits 1, size 602 | age 3,238, res 3,630, hits 0, size 901 |
| G | 50.37% | 52% | 26% | age 58,017, res 58,017, hits 0, size 43 | age 24,606, res 25,086, hits 0, size 103 |
| H | 39.79% | 86% | 9% | age 117,514, res 117,593, hits 1, size 44 | age 40,130, res 62,958, hits 3, size 68 |
| I | 22.77% | 90% | 7% | age 2,124, res 2,138, hits 0, size 102 | age 698, res 788, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,482, res 11,482, hits 0, size 121; it was requested again 137,966 requests later. Also in the sample, never requested again: age 18,633, res 18,667, hits 1, size 131.
* evicted: age 9,903, res 9,903, hits 0, size 160; it was requested again 131,053 requests later. Also in the sample, never requested again: age 4,986, res 4,987, hits 1, size 179.
* evicted: age 11,141, res 11,141, hits 0, size 126; it was requested again 77,816 requests later. Also in the sample, never requested again: age 9,299, res 9,299, hits 0, size 147.
* evicted: age 9,803, res 9,803, hits 0, size 163; it was requested again 410,789 requests later. Also in the sample, never requested again: age 1,438, res 2,454, hits 1, size 173.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
