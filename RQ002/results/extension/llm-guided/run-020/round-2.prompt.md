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
| 14 | 38.86 | 71.01 | 87.24 | 2.35 | 20.50 | 29.98 | 14.85 | 50.29 | 47.36 | 26.16 | `priority: clock + (hits * 10 / (hits + 10) + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 10 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 13 | 39.07 | 70.90 | 86.95 | 2.35 | 19.51 | 31.74 | 15.27 | 50.09 | 47.80 | 27.02 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits * 0.5; start: away > 0; ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 11 | 39.32 | 71.07 | 86.38 | 2.33 | 22.04 | 29.21 | 14.82 | 49.98 | 52.33 | 25.72 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 12 | 39.49 | 70.84 | 87.84 | 2.36 | 18.79 | 32.92 | 15.25 | 51.49 | 47.30 | 28.61 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits * 0.5; start: 0; ghosts: 0` |
| 15 | 39.68 | 70.57 | 87.20 | 2.33 | 22.48 | 30.38 | 14.76 | 50.50 | 53.33 | 25.54 | `priority: clock + (hits + 0.5) * 1000000 / (size + 200); renew: -1; start: 0; ghosts: 0` |
| 16 | 39.74 | 71.63 | 85.39 | 2.33 | 23.82 | 29.75 | 15.58 | 50.15 | 52.47 | 26.52 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 2, 0); ghosts: 4` |
| 9 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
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
| 9 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` | mean 38.40; better on B, E, G | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 10 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` | mean 38.30; better on H, F, G | mean 38.94 | A -0.01, B -0.30, C -0.02, D +0.69, E -0.96, F -0.12, G -0.30, H +2.26, I -0.57 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` | mean 37.90; better on B, G, H | mean 39.32 | A +0.27, B -1.06, C -0.03, D +3.23, E -1.29, F +0.20, G -1.02, H +3.87, I -0.12 |
| 12 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: hits * 0.5; start: 0; ghosts: 0` | mean 38.60; better on E, D | mean 39.49 | A +0.04, B +0.41, C +0.00, D -0.01, E +2.42, F +0.62, G +0.50, H -1.16, I +2.77 |
| 13 | `priority: if(hit, prev, clock + (hits + 0.3) * 1000000 / (size + 40)); renew: hits * 0.5; start: away > 0; ghosts: 1` | mean 38.10; better on B, E, G | mean 39.07 | A +0.09, B -0.48, C -0.01, D +0.70, E +1.24, F +0.65, G -0.91, H -0.66, I +1.18 |
| 14 | `priority: clock + (hits * 10 / (hits + 10) + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.60; better on E, B | mean 38.86 | A +0.21, B -0.19, C -0.01, D +1.70, E -0.52, F +0.23, G -0.71, H -1.10, I +0.32 |
| 15 | `priority: clock + (hits + 0.5) * 1000000 / (size + 200); renew: -1; start: 0; ghosts: 0` | mean 39.20; better on I, E | mean 39.68 | A -0.23, B -0.23, C -0.02, D +3.67, E -0.13, F +0.14, G -0.50, H +4.87, I -0.29 |
| 16 | `priority: clock + (hits + 0.1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 2, 0); ghosts: 4` | mean 38.30; better on B, G, H | mean 39.74 | A +0.83, B -2.04, C -0.03, D +5.02, E -0.75, F +0.95, G -0.85, H +4.01, I +0.69 |

## Where policy 14 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.54% | 0% | 0% | age 203,750, res 203,750, hits 0, size 50 | age 112,691, res 113,263, hits 1, size 86 |
| B | 86.91% | 36% | 25% | age 10,929, res 10,929, hits 0, size 140 | age 6,736, res 6,836, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,916, res 11,916, hits 0, size 94 | age 6,393, res 6,440, hits 0, size 94 |
| D | 14.20% | 23% | 1% | age 2,942, res 2,943, hits 0, size 696 | age 9,910, res 16,944, hits 6, size 928 |
| E | 27.91% | 56% | 17% | age 11,684, res 11,698, hits 0, size 190 | age 14,018, res 15,388, hits 2, size 274 |
| F | 11.35% | 60% | 10% | age 20,490, res 21,516, hits 0, size 560 | age 6,181, res 7,118, hits 1, size 802 |
| G | 50.16% | 52% | 27% | age 76,537, res 76,537, hits 0, size 43 | age 30,836, res 31,673, hits 0, size 68 |
| H | 41.60% | 87% | 9% | age 110,643, res 110,644, hits 0, size 44 | age 91,371, res 120,243, hits 3, size 71 |
| I | 21.37% | 89% | 7% | age 1,460, res 1,461, hits 0, size 102 | age 1,044, res 1,198, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 13,394, res 13,394, hits 0, size 106; it was requested again 294,394 requests later. Also in the sample, never requested again: age 7,162, res 7,162, hits 0, size 137.
* evicted: age 13,474, res 13,474, hits 0, size 102; it was requested again 134,187 requests later. Also in the sample, never requested again: age 3,463, res 3,463, hits 0, size 135.
* evicted: age 20,927, res 20,927, hits 0, size 53; it was requested again 63,485 requests later. Also in the sample, never requested again: age 6,608, res 6,608, hits 0, size 173.
* evicted: age 10,028, res 10,028, hits 0, size 152; it was requested again 347,753 requests later. Also in the sample, never requested again: age 5,637, res 5,637, hits 0, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
