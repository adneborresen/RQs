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
| 30 | 38.21 | 71.47 | 86.71 | 2.35 | 18.26 | 29.15 | 14.75 | 49.66 | 45.75 | 25.78 | `priority: clock + (0.3 + 16 * hits / (hits + 15)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past * 0.7 + 1.5, 0); ghosts: 1` |
| 27 | 38.23 | 71.00 | 86.73 | 2.34 | 17.57 | 29.30 | 14.78 | 49.73 | 46.55 | 26.02 | `priority: clock + (hits / (hits + 9) * (size + 300) / (size + 100) + 0.055) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 26 | 38.24 | 71.01 | 86.70 | 2.34 | 17.90 | 29.10 | 14.66 | 49.70 | 47.04 | 25.70 | `priority: clock + (hits / (hits + 15) * (size + 300) / (size + 100) + 0.035) * 16000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 32 | 38.31 | 70.62 | 86.81 | 2.35 | 16.55 | 29.63 | 14.80 | 50.00 | 47.69 | 26.35 | `priority: clock + (min(0.3 + clock * size / now / 667, 0.7) + 10 * hits / (hits + 9)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 31 | 38.31 | 71.43 | 86.69 | 2.35 | 17.70 | 29.31 | 14.78 | 50.44 | 45.91 | 26.23 | `priority: clock + (0.4 + 10 * hits / (hits + 9)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 25 | 38.32 | 71.31 | 87.05 | 2.36 | 16.68 | 29.78 | 14.98 | 50.29 | 45.68 | 26.72 | `priority: clock + (0.5 + 6 * hits / (hits + 5)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 23 | 38.33 | 71.47 | 86.70 | 2.34 | 18.24 | 28.98 | 14.73 | 49.64 | 47.15 | 25.67 | `priority: clock + (0.3 + 16 * hits / (hits + 15)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 28 | 38.33 | 71.83 | 86.82 | 2.35 | 18.23 | 29.09 | 14.67 | 49.86 | 46.32 | 25.80 | `priority: clock + (0.4 + 16 * hits / (hits + 15)) * 1000000 / (size + 48) * (size + 1000) / (size + 200); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 17 | 38.34 | 70.82 | 87.02 | 2.35 | 16.62 | 29.89 | 15.03 | 50.44 | 46.29 | 26.61 | `priority: clock + (0.5 + 6 * hits / (hits + 5)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 29 | 38.38 | 70.86 | 86.80 | 2.34 | 17.08 | 29.43 | 15.04 | 50.13 | 47.62 | 26.13 | `priority: clock + (0.4 + 10 * hits / (hits + 9)) * 1000000 / (size + 48) + min(away * clock / now, 1000000 / (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 20 | 38.38 | 70.55 | 86.84 | 2.34 | 17.28 | 29.54 | 14.78 | 50.22 | 48.03 | 25.85 | `priority: clock + (0.3 + 0.7 * size / (size + 500) + 16 * hits / (hits + 15)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 22 | 38.43 | 71.02 | 86.45 | 2.34 | 17.64 | 29.59 | 14.98 | 50.67 | 46.54 | 26.64 | `priority: clock + (0.3 + 8 * hits / (hits + 7)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 3` |
| 15 | 38.46 | 70.96 | 86.68 | 2.33 | 17.97 | 29.09 | 14.81 | 49.89 | 48.79 | 25.59 | `priority: clock + (0.3 + 16 * hits / (hits + 15)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 18 | 38.53 | 71.04 | 86.69 | 2.33 | 18.50 | 29.33 | 14.86 | 49.84 | 48.34 | 25.80 | `priority: clock + (prev - clock) / 2 + (0.3 + 8 * hits / (hits + 7)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 21 | 38.62 | 70.95 | 86.72 | 2.34 | 18.95 | 30.09 | 14.93 | 49.95 | 47.33 | 26.32 | `priority: clock + (0.3 + 5 * hits / (hits + 6)) * 1000000 / (size + 48); renew: if(hits > 1, hits / 2, -1); start: if(away, past + 1, 0); ghosts: 1` |
| 24 | 38.81 | 71.01 | 87.06 | 2.34 | 18.18 | 29.60 | 14.89 | 51.00 | 49.35 | 25.88 | `priority: clock + (0.3 + 16 * hits / (hits + 15 + gap / 1000)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 2` |
| 19 | 38.86 | 70.97 | 87.19 | 2.34 | 17.81 | 30.23 | 15.17 | 50.91 | 49.11 | 25.98 | `priority: clock + (0.3 + 16 * hits / (hits + 15 + res / 2000)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 16 | 38.90 | 71.07 | 86.92 | 2.35 | 19.76 | 30.91 | 15.24 | 49.95 | 46.86 | 27.00 | `priority: clock + min(prev - clock + (min(hit + away, 1) + 0.3) * 1000000 / (size + 44), 20000000 / (size + 44)); renew: -1; start: 0; ghosts: 1` |
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 39.01 | 70.99 | 86.52 | 2.33 | 20.37 | 30.03 | 14.77 | 50.71 | 49.08 | 26.27 | `priority: clock + (hits + 0.3) * 1000000 / (size + 72); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 4` |
| 11 | 39.14 | 70.98 | 86.61 | 2.33 | 20.96 | 29.35 | 14.73 | 49.81 | 52.07 | 25.37 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 13 | 39.57 | 71.09 | 87.37 | 2.35 | 23.11 | 31.22 | 15.06 | 50.30 | 48.59 | 27.08 | `priority: clock + min(prev - clock + (hit + 0.4) * 1000000 / (size + 36), 20000000 / (size + 36)); renew: -1; start: 0; ghosts: 0` |
| 12 | 39.61 | 71.04 | 87.39 | 2.34 | 22.90 | 30.49 | 14.78 | 50.54 | 51.14 | 25.90 | `priority: clock + (hits + 0.5) * 1000000 / (size + 48); renew: if(gap * hits > 2 * res, -1, hits / 2); start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (0.5 + 6 * hits / (hits + 5)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.25; better on D, H | mean 38.32 | A -0.16, B +0.35, C +0.01, D -1.56, E +0.80, F +0.25, G +0.65, H -1.47, I +1.05 |
| 26 | `priority: clock + (hits / (hits + 15) * (size + 300) / (size + 100) + 0.035) * 16000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.20; better on A, D | mean 38.24 | A -0.46, B +0.00, C -0.00, D -0.34, E +0.11, F -0.07, G +0.06, H -0.10, I +0.03 |
| 27 | `priority: clock + (hits / (hits + 9) * (size + 300) / (size + 100) + 0.055) * 10000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.18; better on D, H, A | mean 38.23 | A -0.46, B +0.04, C +0.00, D -0.67, E +0.31, F +0.04, G +0.09, H -0.60, I +0.35 |
| 28 | `priority: clock + (0.4 + 16 * hits / (hits + 15)) * 1000000 / (size + 48) * (size + 1000) / (size + 200); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.35; better on B, G, H | mean 38.33 | A +0.36, B +0.12, C +0.01, D -0.02, E +0.11, F -0.07, G +0.22, H -0.83, I +0.13 |
| 29 | `priority: clock + (0.4 + 10 * hits / (hits + 9)) * 1000000 / (size + 48) + min(away * clock / now, 1000000 / (size + 48)); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on H, I, E | mean 38.38 | A +0.05, B -0.23, C -0.01, D +0.46, E -0.45, F +0.02, G -0.31, H +1.32, I -0.49 |
| 30 | `priority: clock + (0.3 + 16 * hits / (hits + 15)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past * 0.7 + 1.5, 0); ghosts: 1` | mean 38.30; better on H, D | mean 38.21 | A +0.00, B +0.01, C +0.00, D +0.02, E +0.17, F +0.01, G +0.02, H -1.40, I +0.11 |
| 31 | `priority: clock + (0.4 + 10 * hits / (hits + 9)) * 1000000 / (size + 48) * (size + 300) / (size + 100); renew: -1; start: if(away, past + 1, 0); ghosts: 2` | mean 38.25; better on B, H, D | mean 38.31 | A -0.03, B -0.01, C +0.00, D -0.54, E +0.32, F +0.04, G +0.79, H -1.24, I +0.56 |
| 32 | `priority: clock + (min(0.3 + clock * size / now / 667, 0.7) + 10 * hits / (hits + 9)) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.25; better on D, G, H | mean 38.31 | A +0.08, B -0.04, C +0.01, D -0.72, E +0.08, F +0.01, G -0.22, H -0.34, I +0.50 |

## Where policy 30 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.83% | 1% | 0% | age 203,560, res 203,560, hits 0, size 50 | age 113,601, res 113,601, hits 1, size 86 |
| B | 86.21% | 35% | 24% | age 9,190, res 9,190, hits 0, size 141 | age 5,899, res 5,994, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 10,809, res 10,809, hits 0, size 94 | age 5,737, res 5,778, hits 0, size 94 |
| D | 13.56% | 20% | 1% | age 1,981, res 1,984, hits 0, size 701 | age 7,752, res 14,268, hits 6, size 968 |
| E | 27.09% | 55% | 14% | age 10,270, res 10,272, hits 0, size 178 | age 13,468, res 14,984, hits 2, size 258 |
| F | 11.09% | 59% | 7% | age 17,004, res 18,265, hits 1, size 524 | age 4,874, res 5,675, hits 1, size 775 |
| G | 49.84% | 52% | 25% | age 65,638, res 65,638, hits 0, size 43 | age 27,518, res 28,702, hits 0, size 62 |
| H | 39.51% | 87% | 6% | age 62,888, res 62,900, hits 0, size 44 | age 61,518, res 112,938, hits 4, size 68 |
| I | 21.20% | 89% | 5% | age 1,025, res 1,025, hits 0, size 102 | age 759, res 884, hits 1, size 172 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,316, res 9,316, hits 0, size 137; it was requested again 175,353 requests later. Also in the sample, never requested again: age 6,259, res 6,259, hits 0, size 184.
* evicted: age 8,065, res 8,065, hits 0, size 155; it was requested again 444,544 requests later. Also in the sample, never requested again: age 40,109, res 50,367, hits 3, size 180.
* evicted: age 37,159, res 37,179, hits 1, size 148; it was requested again 219,186 requests later. Also in the sample, never requested again: age 1,703, res 1,703, hits 0, size 166.
* evicted: age 13,222, res 13,222, hits 0, size 94; it was requested again 328,842 requests later. Also in the sample, never requested again: age 2,426, res 2,426, hits 0, size 136.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
