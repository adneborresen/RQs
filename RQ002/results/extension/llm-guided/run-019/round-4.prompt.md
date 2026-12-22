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
| 21 | 38.31 | 70.74 | 87.42 | 2.36 | 15.58 | 30.54 | 14.95 | 51.20 | 44.95 | 27.10 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` |
| 25 | 38.31 | 70.92 | 87.44 | 2.36 | 15.67 | 30.52 | 14.95 | 51.18 | 44.62 | 27.17 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 16)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` |
| 26 | 38.32 | 70.73 | 87.38 | 2.36 | 15.61 | 30.32 | 14.89 | 51.17 | 45.63 | 26.75 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past * 20000 / (away + 20000) + 1.9; ghosts: 1` |
| 22 | 38.33 | 70.91 | 87.37 | 2.36 | 15.76 | 30.04 | 14.79 | 51.01 | 46.00 | 26.75 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 16)); renew: -1; start: past + 1; ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 38.35 | 70.73 | 87.36 | 2.36 | 15.72 | 30.11 | 14.82 | 51.06 | 46.24 | 26.73 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past + 1; ghosts: 1` |
| 29 | 38.36 | 70.74 | 87.11 | 2.35 | 15.73 | 30.16 | 15.06 | 51.29 | 46.00 | 26.83 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: if(away, 2 + (past + 2) * 20000 / (away + 20000), 1); ghosts: 2` |
| 18 | 38.37 | 70.74 | 87.06 | 2.35 | 15.83 | 29.95 | 14.98 | 51.13 | 46.52 | 26.79 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: if(away, past + 1 + 60000 / (away + 20000), 1); ghosts: 2` |
| 17 | 38.43 | 70.80 | 87.27 | 2.35 | 17.05 | 29.92 | 14.67 | 50.86 | 46.64 | 26.33 | `priority: clock + 0.5 * (prev - clock) + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past + 1; ghosts: 1` |
| 30 | 38.45 | 70.77 | 87.55 | 2.36 | 15.68 | 30.70 | 15.05 | 51.45 | 45.10 | 27.39 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: if(gap * (hits + 0.5) < 1.5 * res, hits * 0.5, -1); start: past * 0.5 + 1.5; ghosts: 1` |
| 32 | 38.48 | 70.93 | 87.55 | 2.36 | 15.91 | 30.77 | 14.98 | 51.37 | 45.43 | 27.02 | `priority: clock + (gap < 600) * 0.5 * (prev - clock) + 10000000 * hits / ((hits + 8) * (size + 24)); renew: -1; start: past * 20000 / (away + 20000) + 1.9; ghosts: 1` |
| 19 | 38.49 | 70.71 | 87.55 | 2.36 | 14.95 | 30.94 | 15.17 | 51.40 | 45.57 | 27.75 | `priority: clock + 10000000 * hits / ((hits + 4) * (size + 48)); renew: -1; start: past + 1; ghosts: 1` |
| 27 | 38.50 | 70.81 | 87.54 | 2.36 | 16.00 | 30.90 | 14.99 | 51.31 | 45.47 | 27.12 | `priority: clock + (gap < 600) * 0.5 * (prev - clock) + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` |
| 20 | 38.50 | 70.80 | 87.28 | 2.35 | 16.65 | 29.99 | 14.97 | 51.01 | 46.96 | 26.53 | `priority: clock + 10000000 * hits / ((hits + 10 + min(gap, 30000) / 5000) * (size + 52)); renew: -1; start: past + 1; ghosts: 1` |
| 31 | 38.58 | 70.82 | 87.65 | 2.36 | 15.99 | 31.15 | 15.22 | 51.32 | 45.37 | 27.33 | `priority: clock + 10000000 * hits * (1 + 300 / (gap + 300)) / ((hits + 8) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` |
| 28 | 38.66 | 70.82 | 87.70 | 2.36 | 15.64 | 31.59 | 15.24 | 51.52 | 45.29 | 27.75 | `priority: clock + (gap < 600) * 0.7 * (prev - clock) + 10000000 * hits / ((hits + 5) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` |
| 24 | 38.72 | 70.84 | 87.51 | 2.36 | 17.90 | 30.72 | 14.84 | 51.01 | 46.44 | 26.87 | `priority: clock + 0.5 * (prev - clock) + 10000000 * (hits + 1) / ((hits + 11) * (size + 40)); renew: -1; start: 0; ghosts: 0` |
| 23 | 38.84 | 70.83 | 87.36 | 2.36 | 16.71 | 31.37 | 15.42 | 51.35 | 45.75 | 28.38 | `priority: clock + 0.8 * (prev - clock) + 1000000 * (min(hits, 4) + 1) / (size + 48); renew: -1; start: if(away, past + 1 + 60000 / (away + 20000), 1); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 9 | 38.95 | 70.75 | 87.13 | 2.34 | 19.50 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + hits * 1000000 / (size + 48); renew: -1; start: past + 1; ghosts: 1` |
| 14 | 39.08 | 70.99 | 86.03 | 2.33 | 20.31 | 29.10 | 15.07 | 49.82 | 52.21 | 25.83 | `priority: clock + (hits + 0.3) * 1000000 / (size + 56); renew: -1; start: if(away, past + 1 + 60000 / (away + 20000), 0); ghosts: 2` |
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
| 25 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 16)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` | mean 38.27; better on H | mean 38.31 | A +0.18, B +0.02, C +0.00, D +0.09, E -0.02, F +0.00, G -0.02, H -0.32, I +0.07 |
| 26 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past * 20000 / (away + 20000) + 1.9; ghosts: 1` | mean 38.22; better on I, E, F | mean 38.32 | A -0.01, B -0.04, C -0.00, D +0.03, E -0.22, F -0.06, G -0.03, H +0.68, I -0.35 |
| 27 | `priority: clock + (gap < 600) * 0.5 * (prev - clock) + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` | mean 38.20; better on I, E, F | mean 38.50 | A +0.07, B +0.12, C +0.00, D +0.42, E +0.36, F +0.04, G +0.11, H +0.52, I +0.02 |
| 28 | `priority: clock + (gap < 600) * 0.7 * (prev - clock) + 10000000 * hits / ((hits + 5) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` | mean 38.20; better on D, H | mean 38.66 | A +0.09, B +0.28, C +0.00, D +0.06, E +1.05, F +0.30, G +0.32, H +0.34, I +0.65 |
| 29 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: -1; start: if(away, 2 + (past + 2) * 20000 / (away + 20000), 1); ghosts: 2` | mean 38.24; better on B, E | mean 38.36 | A +0.01, B -0.31, C -0.00, D +0.16, E -0.38, F +0.12, G +0.09, H +1.05, I -0.27 |
| 30 | `priority: clock + 10000000 * hits / ((hits + 10) * (size + 48)); renew: if(gap * (hits + 0.5) < 1.5 * res, hits * 0.5, -1); start: past * 0.5 + 1.5; ghosts: 1` | mean 38.40; better on D, F | mean 38.45 | A +0.04, B +0.12, C +0.00, D +0.11, E +0.16, F +0.10, G +0.25, H +0.16, I +0.29 |
| 31 | `priority: clock + 10000000 * hits * (1 + 300 / (gap + 300)) / ((hits + 8) * (size + 48)); renew: -1; start: past * 0.5 + 1.5; ghosts: 1` | mean 38.28; better on I, F, E | mean 38.58 | A +0.08, B +0.23, C -0.00, D +0.41, E +0.62, F +0.27, G +0.12, H +0.42, I +0.23 |
| 32 | `priority: clock + (gap < 600) * 0.5 * (prev - clock) + 10000000 * hits / ((hits + 8) * (size + 24)); renew: -1; start: past * 20000 / (away + 20000) + 1.9; ghosts: 1` | mean 38.10; better on I, E, F | mean 38.48 | A +0.19, B +0.12, C -0.00, D +0.33, E +0.23, F +0.03, G +0.16, H +0.48, I -0.08 |

## Where policy 21 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.42% | 0% | 0% | age 294,875, res 294,875, hits 1, size 50 | age 96,159, res 96,159, hits 1, size 86 |
| B | 87.01% | 36% | 25% | age 13,130, res 13,130, hits 1, size 140 | age 6,643, res 6,768, hits 1, size 160 |
| C | 2.32% | 10% | 9% | age 13,222, res 13,222, hits 1, size 94 | age 6,287, res 6,334, hits 1, size 94 |
| D | 12.24% | 11% | 0% | age 8,218, res 8,252, hits 1, size 702 | age 9,186, res 15,422, hits 7, size 935 |
| E | 28.48% | 57% | 18% | age 20,291, res 20,392, hits 1, size 191 | age 6,907, res 7,325, hits 2, size 297 |
| F | 11.51% | 60% | 10% | age 16,930, res 17,856, hits 2, size 589 | age 3,962, res 4,477, hits 1, size 844 |
| G | 50.91% | 53% | 27% | age 77,436, res 77,445, hits 1, size 43 | age 27,930, res 28,694, hits 1, size 62 |
| H | 38.23% | 86% | 5% | age 116,482, res 116,504, hits 1, size 44 | age 66,466, res 85,310, hits 2, size 44 |
| I | 22.34% | 90% | 7% | age 2,288, res 2,300, hits 1, size 102 | age 814, res 909, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 11,436, res 11,436, hits 1, size 162; it was requested again 31,163 requests later. Also in the sample, never requested again: age 577, res 577, hits 1, size 182.
* evicted: age 13,375, res 13,375, hits 1, size 133; it was requested again 149,517 requests later. Also in the sample, never requested again: age 11,657, res 11,657, hits 1, size 149.
* evicted: age 13,595, res 13,595, hits 1, size 127; it was requested again 323,609 requests later. Also in the sample, never requested again: age 5,655, res 5,655, hits 1, size 130.
* evicted: age 12,661, res 12,661, hits 1, size 142; it was requested again 316,639 requests later. Also in the sample, never requested again: age 8,140, res 8,161, hits 2, size 194.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
