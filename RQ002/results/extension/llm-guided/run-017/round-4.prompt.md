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
| 26 | 38.32 | 70.98 | 87.13 | 2.35 | 16.37 | 29.88 | 14.93 | 50.53 | 46.02 | 26.69 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48) * (1 + 50 / (size + 48)); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 19 | 38.34 | 70.78 | 87.12 | 2.35 | 16.36 | 29.95 | 14.96 | 50.62 | 46.28 | 26.66 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 20 | 38.36 | 71.25 | 86.86 | 2.35 | 17.87 | 29.35 | 14.85 | 49.95 | 46.50 | 26.24 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48) * (1 + 100 / (size + 48)); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 27 | 38.37 | 70.79 | 87.11 | 2.35 | 16.26 | 30.32 | 15.04 | 51.08 | 45.27 | 27.07 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 56); renew: -1; start: min(away, past / 2 + 1); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 31 | 38.39 | 70.79 | 87.10 | 2.35 | 16.73 | 30.27 | 15.10 | 50.61 | 45.58 | 26.93 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48); renew: min(hits, 12) / 4 - 1; start: min(away, past + 1); ghosts: 1` |
| 15 | 38.40 | 70.85 | 86.85 | 2.34 | 17.72 | 29.42 | 14.88 | 50.17 | 47.21 | 26.14 | `priority: clock + (min(hits, 8) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 32 | 38.40 | 71.01 | 87.01 | 2.35 | 16.96 | 29.96 | 14.89 | 50.88 | 45.78 | 26.78 | `priority: clock + (prev - clock) * 0.3 + (hits + 0.5) / (hits + 5) * 10000000 / (size + 56) * (1 + 50 / (size + 56)); renew: -1; start: min(away, past + 1); ghosts: 2` |
| 21 | 38.42 | 70.79 | 87.26 | 2.36 | 16.22 | 30.43 | 15.05 | 51.23 | 45.12 | 27.30 | `priority: clock + (min(hits, 6) + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past / 2 + 1); ghosts: 2` |
| 18 | 38.44 | 70.88 | 86.88 | 2.35 | 18.00 | 30.03 | 15.09 | 50.17 | 45.79 | 26.73 | `priority: clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48); renew: min(hits, 8) / 2 - 1; start: min(away, past + 1); ghosts: 1` |
| 23 | 38.44 | 70.83 | 86.98 | 2.35 | 17.64 | 29.87 | 15.16 | 50.54 | 45.62 | 26.98 | `priority: clock + (min(min(hits, 1 + res / 500), 6) + 0.5) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 30 | 38.45 | 70.79 | 87.14 | 2.35 | 16.47 | 30.36 | 15.04 | 51.36 | 45.55 | 27.01 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 64); renew: -1; start: min(away, past / (1 + away / 20000) + 1); ghosts: 3` |
| 17 | 38.46 | 70.81 | 87.05 | 2.35 | 16.67 | 30.26 | 15.25 | 50.48 | 46.12 | 27.13 | `priority: clock + (min(hits, 4) + 0.6) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 28 | 38.48 | 70.91 | 86.89 | 2.35 | 17.83 | 29.94 | 15.08 | 50.17 | 46.51 | 26.68 | `priority: clock + (prev - clock) * 0.4 + (min(hits, 4) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 25 | 38.49 | 70.78 | 86.95 | 2.35 | 16.65 | 30.12 | 15.02 | 51.17 | 46.30 | 27.11 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 64); renew: -1; start: min(away, past + 1); ghosts: 3` |
| 29 | 38.53 | 70.78 | 87.28 | 2.35 | 16.39 | 30.27 | 15.09 | 51.10 | 46.64 | 26.83 | `priority: clock + (hits + 0.5) / (hits + 6 + res / 30000) * 10000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 12 | 38.65 | 70.82 | 87.11 | 2.35 | 17.70 | 30.48 | 15.31 | 50.49 | 46.29 | 27.31 | `priority: if(hit, prev, clock + (hits + 0.5) * 1000000 / (size + 48)); renew: min(hits, 3) - 1; start: min(away, 1); ghosts: 1` |
| 22 | 38.69 | 70.89 | 87.21 | 2.35 | 16.79 | 31.26 | 15.57 | 50.60 | 45.51 | 27.98 | `priority: clock + 0.75 * (prev - clock) + (hit + 0.5 + (away > 0)) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.81 | 70.88 | 87.02 | 2.35 | 19.74 | 30.10 | 14.96 | 50.37 | 47.33 | 26.57 | `priority: if(hit, prev, clock + (min(hits, 4) + 0.5) * 1000000 / (size + 48)); renew: min(hits, 5) - 1; start: min(away, past + 1); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.92 | 70.76 | 87.13 | 2.34 | 19.28 | 29.56 | 14.52 | 50.70 | 50.77 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 14 | 39.19 | 70.78 | 87.09 | 2.36 | 20.72 | 29.11 | 14.56 | 50.66 | 51.09 | 26.35 | `priority: clock + (min(hits, res / 1000) + 0.5) * 1000000 / (size + 44); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.20 | 71.00 | 87.42 | 2.35 | 20.01 | 31.51 | 15.27 | 50.54 | 46.97 | 27.68 | `priority: prev - 0.1 * (prev - clock) + (hit + 0.5) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 10 | 39.39 | 70.99 | 86.25 | 2.33 | 21.72 | 29.30 | 14.98 | 50.38 | 52.62 | 25.97 | `priority: clock + (hits + 0.3) * 1000000 / (size + 64); renew: -1; start: min(away, past + 1); ghosts: 3` |
| 16 | 39.51 | 71.26 | 86.97 | 2.33 | 21.05 | 30.07 | 15.11 | 50.13 | 52.94 | 25.71 | `priority: clock + (hits + 0.5) * (1 + 10000 / (gap + 5000)) * 1000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` |
| 11 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 64); renew: -1; start: min(away, past + 1); ghosts: 3` | mean 38.15; better on B, G, E | mean 38.49 | A -0.00, B -0.17, C -0.00, D +0.29, E +0.17, F +0.06, G +0.54, H +0.02, I +0.45 |
| 26 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48) * (1 + 50 / (size + 48)); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.22; better on G, E, H | mean 38.32 | A +0.20, B +0.01, C +0.00, D +0.01, E -0.07, F -0.03, G -0.10, H -0.26, I +0.04 |
| 27 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 56); renew: -1; start: min(away, past / 2 + 1); ghosts: 2` | mean 38.20; better on H, B | mean 38.37 | A +0.00, B -0.01, C +0.00, D -0.10, E +0.36, F +0.07, G +0.46, H -1.00, I +0.41 |
| 28 | `priority: clock + (prev - clock) * 0.4 + (min(hits, 4) + 0.5) * 1000000 / (size + 48); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.30; better on H, D | mean 38.48 | A +0.05, B +0.05, C +0.00, D +0.10, E +0.52, F +0.20, G +0.01, H -0.70, I +0.53 |
| 29 | `priority: clock + (hits + 0.5) / (hits + 6 + res / 30000) * 10000000 / (size + 52); renew: -1; start: min(away, past + 1); ghosts: 1` | mean 38.35; better on H, E | mean 38.53 | A -0.00, B +0.16, C +0.00, D +0.03, E +0.32, F +0.12, G +0.48, H +0.36, I +0.17 |
| 30 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 64); renew: -1; start: min(away, past / (1 + away / 20000) + 1); ghosts: 3` | mean 38.15; better on B, H, G | mean 38.45 | A +0.00, B +0.02, C +0.00, D +0.11, E +0.40, F +0.08, G +0.73, H -0.73, I +0.35 |
| 31 | `priority: clock + (hits + 0.5) / (hits + 6) * 10000000 / (size + 48); renew: min(hits, 12) / 4 - 1; start: min(away, past + 1); ghosts: 1` | mean 38.35; better on I, F, E | mean 38.39 | A +0.01, B -0.02, C +0.00, D +0.37, E +0.32, F +0.13, G -0.01, H -0.70, I +0.27 |
| 32 | `priority: clock + (prev - clock) * 0.3 + (hits + 0.5) / (hits + 5) * 10000000 / (size + 56) * (1 + 50 / (size + 56)); renew: -1; start: min(away, past + 1); ghosts: 2` | mean 38.12; better on E, G, H | mean 38.40 | A +0.23, B -0.11, C +0.00, D +0.60, E +0.00, F -0.08, G +0.26, H -0.49, I +0.13 |

## Where policy 26 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.54% | 0% | 0% | age 262,008, res 262,008, hits 0, size 50 | age 70,676, res 70,676, hits 0, size 86 |
| B | 86.68% | 36% | 25% | age 11,820, res 11,820, hits 0, size 140 | age 6,278, res 6,377, hits 0, size 159 |
| C | 2.32% | 10% | 9% | age 12,386, res 12,386, hits 0, size 94 | age 6,065, res 6,136, hits 0, size 94 |
| D | 12.28% | 11% | 0% | age 5,764, res 5,764, hits 0, size 702 | age 7,875, res 13,647, hits 5, size 948 |
| E | 27.82% | 56% | 16% | age 16,827, res 16,882, hits 0, size 189 | age 6,859, res 7,178, hits 1, size 286 |
| F | 11.33% | 60% | 8% | age 18,071, res 19,336, hits 1, size 554 | age 4,444, res 5,234, hits 1, size 800 |
| G | 50.55% | 52% | 25% | age 77,068, res 77,069, hits 0, size 43 | age 27,490, res 28,149, hits 0, size 59 |
| H | 40.39% | 87% | 6% | age 75,687, res 75,698, hits 0, size 44 | age 47,678, res 59,548, hits 2, size 44 |
| I | 21.94% | 90% | 6% | age 1,801, res 1,806, hits 0, size 102 | age 764, res 882, hits 1, size 205 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,057, res 13,057, hits 0, size 122; it was requested again 142,368 requests later. Also in the sample, never requested again: age 7,061, res 7,061, hits 0, size 144.
* evicted: age 10,645, res 10,645, hits 0, size 153; it was requested again 146,265 requests later. Also in the sample, never requested again: age 2,817, res 2,817, hits 0, size 171.
* evicted: age 13,419, res 13,419, hits 0, size 117; it was requested again 236,698 requests later. Also in the sample, never requested again: age 8,711, res 8,711, hits 0, size 166.
* evicted: age 15,250, res 15,250, hits 0, size 101; it was requested again 298,726 requests later. Also in the sample, never requested again: age 16,562, res 16,584, hits 1, size 136.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
