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
| 26 | 38.20 | 70.78 | 87.18 | 2.35 | 16.03 | 30.14 | 14.96 | 50.80 | 44.90 | 26.67 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 31 | 38.22 | 71.00 | 87.13 | 2.35 | 16.91 | 29.98 | 14.84 | 50.54 | 44.78 | 26.47 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 15); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 17 | 38.23 | 70.83 | 87.12 | 2.35 | 16.83 | 30.00 | 14.84 | 50.64 | 45.07 | 26.38 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 29 | 38.24 | 70.83 | 87.10 | 2.35 | 16.99 | 29.75 | 14.77 | 50.62 | 45.65 | 26.08 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past * 20000 / (away + 20000) + 1, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 | 38.29 | 71.90 | 87.05 | 2.35 | 17.32 | 29.36 | 14.61 | 50.43 | 45.63 | 25.97 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + size * size / 3000 + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 27 | 38.31 | 71.10 | 87.12 | 2.35 | 17.00 | 29.99 | 14.82 | 50.63 | 45.35 | 26.38 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + size * size / 20000 + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 20 | 38.31 | 70.78 | 87.10 | 2.35 | 16.55 | 29.60 | 14.79 | 50.61 | 46.83 | 26.20 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 18 | 38.33 | 70.91 | 86.78 | 2.34 | 17.24 | 29.52 | 14.83 | 50.60 | 46.43 | 26.31 | `priority: clock + (hits + 0.4) / (hits + 8) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 16 | 38.34 | 70.82 | 87.04 | 2.35 | 17.14 | 29.47 | 14.70 | 50.47 | 47.11 | 25.97 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 25 | 38.38 | 70.86 | 87.19 | 2.35 | 17.00 | 30.66 | 14.89 | 50.79 | 45.26 | 26.45 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 30 | 38.39 | 70.79 | 87.06 | 2.37 | 16.94 | 29.98 | 14.89 | 50.98 | 45.33 | 27.19 | `priority: clock + (hits + 0.6) / (hits + 15) * (gap + 50) / (gap + 250) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` |
| 24 | 38.42 | 70.80 | 87.20 | 2.35 | 16.53 | 30.50 | 15.07 | 50.78 | 45.48 | 27.04 | `priority: clock + (hits + 0.6) / (hits + 6) * 1000000 / (size + 40); renew: hits / 4 - 1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.42 | 70.88 | 86.46 | 2.35 | 16.93 | 30.11 | 15.25 | 51.02 | 45.32 | 27.49 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 3) + 3, 0); ghosts: 3` |
| 19 | 38.43 | 70.89 | 86.98 | 2.34 | 18.07 | 29.39 | 14.62 | 50.34 | 47.58 | 25.71 | `priority: clock + 0.4 * (prev - clock) + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 21 | 38.46 | 70.79 | 86.98 | 2.35 | 17.88 | 29.15 | 14.57 | 50.66 | 47.59 | 26.16 | `priority: max(prev, clock + (hits + 0.6) / (hits + 15) * gap / (gap + 200) * 1000000 / (size + 40)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 11 | 38.56 | 70.77 | 87.58 | 2.36 | 16.33 | 30.98 | 15.03 | 51.25 | 45.36 | 27.35 | `priority: clock + (hits + 1) / (hits + 12) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 13 | 38.95 | 70.78 | 87.55 | 2.37 | 15.62 | 31.96 | 15.82 | 51.20 | 46.13 | 29.08 | `priority: clock + 0.9 * (prev - clock) + if(away, 3, 1) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 14 | 38.99 | 70.85 | 87.56 | 2.36 | 18.85 | 30.73 | 14.87 | 51.10 | 48.28 | 26.26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: if(hits * gap < res, hits - 1, -1); start: 0; ghosts: 0` |
| 12 | 39.15 | 70.80 | 87.89 | 2.37 | 16.48 | 32.58 | 15.60 | 51.67 | 45.53 | 29.46 | `priority: clock + 0.9 * (prev - clock) + 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 15 | 39.24 | 70.78 | 87.69 | 2.36 | 15.97 | 32.66 | 15.97 | 51.51 | 46.81 | 29.42 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits / 3; start: if(away, past + 1, 0); ghosts: 1` |
| 10 | 39.27 | 70.98 | 86.52 | 2.33 | 21.69 | 29.21 | 14.72 | 50.18 | 52.16 | 25.62 | `priority: clock + (hits + 0.4) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 8 | 42.28 | 70.82 | 86.60 | 2.33 | 30.86 | 32.43 | 16.75 | 52.35 | 61.25 | 27.13 | `priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1` |
| 5 | 42.71 | 70.48 | 87.49 | 2.34 | 30.25 | 33.09 | 16.20 | 53.36 | 64.88 | 26.30 | `priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0` |
| 32 | 43.17 | 71.07 | 87.23 | 2.35 | 16.34 | 61.64 | 18.16 | 50.90 | 49.51 | 31.33 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + size * size / 20000 + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` |
| 3 | 43.34 | 70.51 | 87.93 | 2.35 | 29.09 | 36.17 | 18.42 | 54.69 | 60.37 | 30.57 | `priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0` |
| 2 | 43.84 | 70.48 | 88.06 | 2.36 | 30.70 | 36.58 | 18.78 | 55.13 | 61.36 | 31.06 | `priority: now; renew: -1; start: 0; ghosts: 0` |
| 28 | 44.09 | 70.80 | 87.17 | 2.35 | 18.13 | 56.57 | 21.34 | 50.77 | 56.91 | 32.79 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 1 | 45.13 | 70.63 | 88.57 | 2.51 | 30.77 | 38.97 | 21.77 | 56.70 | 60.87 | 35.40 | `priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0` |
| 7 | 53.08 | 95.08 | 95.12 | 2.39 | 54.26 | 37.39 | 19.39 | 50.97 | 92.86 | 30.24 | `priority: now - gap; renew: -1; start: 0; ghosts: 0` |
| 4 | 55.29 | 95.18 | 95.05 | 2.39 | 68.33 | 38.10 | 19.45 | 50.80 | 95.47 | 32.79 | `priority: hits; renew: -1; start: 0; ghosts: 0` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.10; better on E, F, I | mean 38.38 | A +0.03, B +0.07, C +0.00, D +0.17, E +0.67, F +0.05, G +0.15, H +0.19, I +0.07 |
| 26 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.18; better on D, H | mean 38.20 | A -0.05, B +0.06, C +0.00, D -0.80, E +0.14, F +0.12, G +0.16, H -0.17, I +0.29 |
| 27 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + size * size / 20000 + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.14; better on H | mean 38.31 | A +0.27, B -0.00, C +0.00, D +0.17, E -0.01, F -0.02, G -0.01, H +0.28, I +0.01 |
| 28 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.16; better on E, F, I | mean 44.09 | A +0.02, B +0.07, C -0.00, D +1.58, E +26.97, F +6.55, G +0.16, H +10.08, I +6.60 |
| 29 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 40); renew: -1; start: if(away, past * 20000 / (away + 20000) + 1, 0); ghosts: 1` | mean 38.20; better on E, I, G | mean 38.24 | A -0.00, B -0.02, C -0.00, D +0.16, E -0.25, F -0.07, G -0.02, H +0.58, I -0.30 |
| 30 | `priority: clock + (hits + 0.6) / (hits + 15) * (gap + 50) / (gap + 250) * 1000000 / (size + 40); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.25; better on E, F | mean 38.39 | A -0.04, B -0.06, C +0.01, D +0.11, E -0.01, F +0.06, G +0.34, H +0.26, I +0.82 |
| 31 | `priority: clock + (hits + 0.6) / (hits + 15) * 1000000 / (size + 15); renew: -1; start: if(away, past / 3 + 1, 0); ghosts: 1` | mean 38.24; better on G, H, B | mean 38.22 | A +0.16, B +0.01, C +0.00, D +0.07, E -0.02, F +0.00, G -0.10, H -0.29, I +0.09 |
| 32 | `priority: clock + (hits + 0.6) / (15 + min(hits, res / 300)) * 1000000 / (size + size * size / 20000 + 40) - 0.4 * (prev - clock); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 1` | mean 38.02; better on H, D, E | mean 43.17 | A +0.24, B +0.11, C +0.00, D -0.49, E +31.64, F +3.32, G +0.25, H +4.44, I +4.95 |

## Where policy 26 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.44% | 0% | 0% | age 279,980, res 279,980, hits 0, size 50 | age 121,150, res 121,150, hits 0, size 86 |
| B | 86.70% | 36% | 25% | age 12,426, res 12,426, hits 0, size 140 | age 6,368, res 6,470, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 12,815, res 12,815, hits 0, size 94 | age 6,329, res 6,378, hits 0, size 94 |
| D | 12.37% | 12% | 0% | age 6,664, res 6,742, hits 0, size 701 | age 9,544, res 16,118, hits 6, size 906 |
| E | 28.12% | 56% | 17% | age 17,752, res 17,804, hits 0, size 192 | age 6,915, res 7,337, hits 1, size 291 |
| F | 11.39% | 60% | 10% | age 17,434, res 18,344, hits 1, size 576 | age 4,154, res 4,722, hits 0, size 811 |
| G | 50.70% | 53% | 26% | age 75,286, res 75,286, hits 0, size 43 | age 27,950, res 28,464, hits 0, size 62 |
| H | 37.65% | 86% | 4% | age 109,118, res 109,138, hits 0, size 44 | age 65,838, res 86,982, hits 2, size 68 |
| I | 21.92% | 90% | 7% | age 1,927, res 1,933, hits 0, size 102 | age 782, res 888, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,530, res 12,530, hits 0, size 137; it was requested again 147,695 requests later. Also in the sample, never requested again: age 7,423, res 7,423, hits 0, size 159.
* evicted: age 17,165, res 17,165, hits 0, size 87; it was requested again 429,943 requests later. Also in the sample, never requested again: age 3,819, res 3,819, hits 0, size 135.
* evicted: age 13,135, res 13,135, hits 0, size 124; it was requested again 347,778 requests later. Also in the sample, never requested again: age 7,978, res 7,978, hits 0, size 125.
* evicted: age 13,132, res 13,132, hits 0, size 128; it was requested again 393,551 requests later. Also in the sample, never requested again: age 5,057, res 5,057, hits 0, size 147.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
