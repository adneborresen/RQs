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
| 28 | 38.12 | 71.05 | 86.06 | 2.33 | 17.31 | 29.39 | 15.15 | 49.93 | 45.57 | 26.27 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away * clock / now < 4000000 / (size + 40)), 0); ghosts: 2` |
| 18 | 38.27 | 71.05 | 86.45 | 2.34 | 18.03 | 29.46 | 14.84 | 50.07 | 46.22 | 25.98 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 25 | 38.27 | 71.05 | 86.19 | 2.34 | 17.37 | 29.47 | 15.20 | 49.96 | 46.42 | 26.45 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 32 | 38.31 | 71.02 | 86.28 | 2.34 | 17.20 | 29.47 | 15.30 | 50.11 | 46.17 | 26.86 | `priority: clock + (10 * hits / (hits + 9) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 38.31 | 71.06 | 86.19 | 2.34 | 17.30 | 29.48 | 15.34 | 49.97 | 46.53 | 26.58 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + min(3, 20000 / away), 0); ghosts: 2` |
| 29 | 38.34 | 71.01 | 86.44 | 2.33 | 17.29 | 29.33 | 15.28 | 49.71 | 47.75 | 25.90 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 1` |
| 26 | 38.43 | 71.34 | 85.92 | 2.33 | 17.98 | 29.40 | 15.50 | 49.50 | 47.28 | 26.64 | `priority: clock + (min(hits, 3 + hits / 4) + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 24 | 38.44 | 71.07 | 86.06 | 2.33 | 18.31 | 29.24 | 14.94 | 49.82 | 48.27 | 25.90 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 22 | 38.47 | 71.06 | 86.48 | 2.34 | 18.24 | 29.99 | 15.15 | 50.12 | 45.91 | 26.90 | `priority: clock + (min(hits, 3) + 0.3) * 1000000 / (size + 40); renew: if(hits > 3, hits / 3, -1); start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 11 | 38.55 | 71.07 | 86.38 | 2.33 | 19.54 | 29.34 | 14.70 | 49.98 | 48.04 | 25.61 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 30 | 38.59 | 71.05 | 86.19 | 2.33 | 17.95 | 29.08 | 15.00 | 49.95 | 49.94 | 25.77 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 16 | 38.63 | 70.88 | 87.00 | 2.35 | 18.18 | 30.27 | 15.29 | 50.24 | 46.34 | 27.12 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 2) + 1, 0); ghosts: 1` |
| 20 | 38.65 | 71.14 | 86.21 | 2.33 | 19.81 | 29.69 | 14.80 | 50.55 | 46.92 | 26.39 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 4` |
| 23 | 38.75 | 71.13 | 86.26 | 2.34 | 19.38 | 30.18 | 15.55 | 50.04 | 46.41 | 27.45 | `priority: if(hit, prev, clock + (hits + if(prev > clock, 0.8, 0.2)) * 1000000 / (size + 40)); renew: min(hits, 3) - 1; start: if(away, min(past, 3) + 1, 0); ghosts: 2` |
| 15 | 38.78 | 71.08 | 86.96 | 2.35 | 18.71 | 30.97 | 15.40 | 49.98 | 46.22 | 27.35 | `priority: clock + 0.9 * (prev - clock) + (0.3 + max(hit, away > 0)) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 1` |
| 21 | 38.79 | 71.06 | 86.59 | 2.33 | 19.77 | 29.93 | 14.76 | 50.26 | 48.47 | 25.92 | `priority: clock + (0.3 + if(hit, min(hits, 2 * res / gap), hits)) * 1000000 / (size + 48); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 31 | 38.90 | 71.06 | 86.48 | 2.34 | 17.31 | 30.94 | 15.85 | 50.31 | 48.36 | 27.42 | `priority: clock + (min(hits, 3 + 1000 * hits / res) + 0.3) * 1000000 / (size + 44); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` |
| 17 | 38.90 | 70.91 | 86.93 | 2.35 | 18.27 | 30.95 | 15.42 | 51.04 | 46.27 | 27.97 | `priority: if(hit, prev, clock + (hits + 0.4) * 1000000 / (size + 40)); renew: min(hits, 8) / 2; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 19 | 38.91 | 71.15 | 86.73 | 2.34 | 19.03 | 31.00 | 15.24 | 50.31 | 47.10 | 27.32 | `priority: clock + 0.97 * (prev - clock) + (0.3 + if(hit, 1, min(hits, 4))) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1, 0); ghosts: 2` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 14 | 39.47 | 71.14 | 87.37 | 2.35 | 22.38 | 31.30 | 15.26 | 50.18 | 47.89 | 27.36 | `priority: clock + 0.9 * (prev - clock) + (0.3 + hit) * 1000000 / (size + 36); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.61 | 70.93 | 87.37 | 2.34 | 22.74 | 30.39 | 14.67 | 50.74 | 51.50 | 25.77 | `priority: clock + (hits + 0.5) * 1000000 / (size + 48); renew: if(gap * hits < 2 * (res - gap), hits / 2, -1); start: 0; ghosts: 0` |
| 10 | 40.04 | 71.08 | 87.21 | 2.33 | 26.02 | 30.09 | 14.61 | 50.13 | 53.37 | 25.56 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 12 | 41.41 | 71.17 | 87.23 | 2.33 | 31.55 | 30.27 | 14.71 | 50.07 | 59.47 | 25.90 | `priority: clock + (hits + 1) * min(hits + 1, 8) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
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
| 25 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.12; better on B, D, E, G | mean 38.27 | A -0.00, B -0.25, C -0.00, D -0.66, E +0.01, F +0.36, G -0.11, H +0.20, I +0.47 |
| 26 | `priority: clock + (min(hits, 3 + hits / 4) + 0.15) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.15; better on B, G, E | mean 38.43 | A +0.29, B -0.53, C -0.00, D -0.05, E -0.06, F +0.65, G -0.57, H +1.06, I +0.66 |
| 27 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + min(3, 20000 / away), 0); ghosts: 2` | mean 38.12; better on D, B, H | mean 38.31 | A +0.01, B -0.26, C -0.00, D -0.73, E +0.02, F +0.49, G -0.10, H +0.32, I +0.60 |
| 28 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away * clock / now < 4000000 / (size + 40)), 0); ghosts: 2` | mean 38.10; better on D, H, B, G | mean 38.12 | A +0.00, B -0.39, C -0.00, D -0.71, E -0.07, F +0.31, G -0.14, H -0.64, I +0.28 |
| 29 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 1` | mean 38.20; better on I, E, G, F | mean 38.34 | A -0.04, B -0.01, C -0.00, D -0.74, E -0.12, F +0.43, G -0.36, H +1.54, I -0.08 |
| 30 | `priority: clock + (min(hits, 3 + hits / 4) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, past + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.15; better on I, F, E | mean 38.59 | A +0.00, B -0.26, C -0.00, D -0.07, E -0.38, F +0.16, G -0.12, H +3.73, I -0.21 |
| 31 | `priority: clock + (min(hits, 3 + 1000 * hits / res) + 0.3) * 1000000 / (size + 44); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.25; better on I, F, E | mean 38.90 | A +0.01, B +0.03, C +0.01, D -0.72, E +1.49, F +1.01, G +0.24, H +2.14, I +1.44 |
| 32 | `priority: clock + (10 * hits / (hits + 9) + 0.3) * 1000000 / (size + 40); renew: -1; start: if(away, min(past, 6) + 1 + 2 * (away < 20000), 0); ghosts: 2` | mean 38.17; better on H, D, B | mean 38.31 | A -0.03, B -0.16, C +0.00, D -0.82, E +0.02, F +0.46, G +0.04, H -0.04, I +0.88 |

## Where policy 28 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.58% | 0% | 0% | age 163,307, res 163,307, hits 0, size 50 | age 88,324, res 88,324, hits 1, size 86 |
| B | 85.56% | 35% | 25% | age 7,465, res 7,465, hits 0, size 140 | age 5,836, res 5,900, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 9,620, res 9,620, hits 0, size 94 | age 5,369, res 5,437, hits 0, size 94 |
| D | 12.88% | 15% | 1% | age 2,084, res 2,086, hits 0, size 702 | age 8,555, res 14,728, hits 7, size 1,035 |
| E | 27.33% | 55% | 14% | age 6,188, res 6,188, hits 0, size 180 | age 12,569, res 14,596, hits 3, size 262 |
| F | 11.44% | 60% | 7% | age 19,626, res 19,788, hits 1, size 564 | age 4,020, res 4,616, hits 1, size 818 |
| G | 49.37% | 51% | 24% | age 37,440, res 37,440, hits 0, size 43 | age 27,632, res 28,758, hits 1, size 105 |
| H | 39.11% | 86% | 5% | age 24,709, res 24,722, hits 0, size 44 | age 42,394, res 87,870, hits 6, size 89 |
| I | 21.88% | 90% | 4% | age 610, res 611, hits 0, size 136 | age 698, res 818, hits 3, size 242 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 7,991, res 7,991, hits 0, size 129; it was requested again 220,817 requests later. Also in the sample, never requested again: age 1,623, res 1,623, hits 0, size 149.
* evicted: age 6,263, res 6,263, hits 0, size 168; it was requested again 189,619 requests later. Also in the sample, never requested again: age 40,472, res 143,445, hits 9, size 172.
* evicted: age 7,813, res 7,813, hits 0, size 129; it was requested again 37,050 requests later. Also in the sample, never requested again: age 3,704, res 3,704, hits 0, size 176.
* evicted: age 7,662, res 7,662, hits 0, size 127; it was requested again 457,540 requests later. Also in the sample, never requested again: age 1,973, res 1,973, hits 0, size 129.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
