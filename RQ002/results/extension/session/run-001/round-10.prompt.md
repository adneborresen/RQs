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
| 73 | 37.91 | 70.88 | 86.71 | 2.35 | 16.90 | 29.37 | 14.94 | 49.89 | 44.09 | 26.03 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 5 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 75 | 37.93 | 70.91 | 86.80 | 2.35 | 16.96 | 29.54 | 14.80 | 50.19 | 43.76 | 26.05 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` |
| 78 | 37.93 | 70.94 | 86.67 | 2.35 | 17.21 | 29.34 | 14.93 | 49.80 | 44.22 | 25.94 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 4 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 74 | 37.95 | 70.88 | 86.81 | 2.35 | 16.87 | 29.48 | 14.87 | 50.06 | 44.21 | 26.03 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 2000000); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 67 | 37.96 | 70.89 | 86.86 | 2.35 | 16.90 | 29.56 | 14.83 | 50.15 | 44.12 | 26.01 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 80 | 37.99 | 70.90 | 86.82 | 2.35 | 17.29 | 29.45 | 14.76 | 50.09 | 44.61 | 25.67 | `priority: clock + if(hits, hits * 35 / (hits + 35) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 70 | 38.00 | 70.90 | 86.82 | 2.35 | 17.16 | 29.59 | 14.86 | 50.05 | 44.26 | 26.02 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + 2 * (away * clock / now * (away > 0) < 1000000 / (size + 40)) * (away > 0); ghosts: 1` |
| 77 | 38.01 | 70.89 | 86.85 | 2.35 | 16.88 | 29.59 | 14.91 | 50.13 | 44.43 | 26.05 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * (past + 3) / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 66 | 38.05 | 70.88 | 86.71 | 2.35 | 17.14 | 29.47 | 14.95 | 49.88 | 44.96 | 26.07 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + 2 * (away * clock / now < 1000000 / (size + 40))); ghosts: 1` |
| 65 | 38.06 | 70.87 | 86.81 | 2.35 | 16.90 | 29.52 | 14.93 | 50.08 | 45.01 | 26.06 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + (away * clock / now < 2000000 / (size + 40))); ghosts: 1` |
| 71 | 38.07 | 70.90 | 86.75 | 2.35 | 17.14 | 29.59 | 14.85 | 50.03 | 44.88 | 26.18 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + (away * clock / now < 1000000 / (size + 40))); ghosts: 1.5` |
| 76 | 38.08 | 70.89 | 86.87 | 2.35 | 16.93 | 29.74 | 14.98 | 50.17 | 44.59 | 26.18 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * (past / 2 + 3) / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` |
| 62 | 38.10 | 70.88 | 86.81 | 2.35 | 17.08 | 29.57 | 14.90 | 50.07 | 45.12 | 26.07 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + (away * clock / now < 1000000 / (size + 40))); ghosts: 1` |
| 69 | 38.12 | 70.87 | 86.86 | 2.35 | 16.81 | 29.70 | 14.98 | 50.15 | 45.00 | 26.33 | `priority: clock + if(hits, hits * 14 / (hits + 14) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + (away * clock / now < 1000000 / (size + 40))); ghosts: 1` |
| 68 | 38.15 | 71.01 | 86.62 | 2.34 | 17.60 | 29.37 | 15.02 | 49.68 | 45.76 | 25.93 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.4) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * (1 + (away * clock / now < 1000000 / (size + 40))); ghosts: 1` |
| 59 | 38.17 | 70.87 | 86.81 | 2.35 | 17.03 | 29.55 | 14.96 | 50.08 | 45.83 | 26.09 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + 2 * (away > 0); ghosts: 1` |
| 51 | 38.20 | 70.88 | 86.97 | 2.35 | 17.19 | 29.73 | 14.85 | 50.34 | 45.41 | 26.08 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0); ghosts: 1` |
| 58 | 38.21 | 71.00 | 86.62 | 2.34 | 17.39 | 29.36 | 15.09 | 49.68 | 46.45 | 25.97 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.4) * 1000000 / (size + 40); renew: -1; start: past / 2 + 2 * (away > 0); ghosts: 1` |
| 63 | 38.21 | 70.88 | 87.01 | 2.35 | 16.90 | 29.85 | 14.92 | 50.40 | 45.28 | 26.35 | `priority: clock + if(hits, hits * 14 / (hits + 14) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0); ghosts: 1` |
| 61 | 38.24 | 70.79 | 86.97 | 2.35 | 17.17 | 29.75 | 14.88 | 50.40 | 45.75 | 26.06 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 60); renew: -1; start: past / 2 + (away > 0); ghosts: 1` |
| 79 | 38.24 | 70.92 | 86.79 | 2.35 | 17.77 | 29.70 | 15.04 | 50.05 | 45.30 | 26.25 | `priority: clock + (if(hits, min(hits, 15) + 1, 0.6) + hit * (prev - clock < 300000 / (size + 40))) * 1000000 / (size + 40); renew: -1; start: min(away, 3 / (1 + away * clock / now * (size + 40) / 1000000)); ghosts: 1` |
| 38 | 38.25 | 70.87 | 86.84 | 2.35 | 17.08 | 29.83 | 15.12 | 50.13 | 45.60 | 26.39 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 57 | 38.25 | 71.01 | 86.77 | 2.34 | 17.77 | 29.52 | 14.95 | 49.92 | 46.01 | 25.92 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.4) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0); ghosts: 1` |
| 39 | 38.26 | 70.88 | 86.99 | 2.35 | 17.18 | 29.91 | 14.93 | 50.38 | 45.40 | 26.26 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` |
| 54 | 38.27 | 71.00 | 86.64 | 2.34 | 17.57 | 29.63 | 15.22 | 49.70 | 46.11 | 26.24 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.4) * 1000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 40 | 38.30 | 70.89 | 86.96 | 2.35 | 17.69 | 29.86 | 14.88 | 50.32 | 45.87 | 25.89 | `priority: clock + if(hits, hits * 40 / (hits + 40) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 25 | 38.30 | 70.88 | 87.00 | 2.35 | 17.19 | 30.00 | 15.00 | 50.39 | 45.54 | 26.39 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 60 | 38.31 | 70.86 | 87.09 | 2.35 | 17.12 | 29.82 | 14.92 | 50.48 | 46.03 | 26.06 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0); ghosts: 0.5` |
| 37 | 38.31 | 70.82 | 87.18 | 2.35 | 16.56 | 30.24 | 14.96 | 50.77 | 45.28 | 26.64 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.8) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 49 | 38.31 | 70.86 | 87.00 | 2.35 | 16.80 | 29.68 | 14.92 | 50.37 | 46.51 | 26.34 | `priority: clock + if(hits, hits * 10 / (hits + 10) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 55 | 38.33 | 70.90 | 86.85 | 2.35 | 16.95 | 29.64 | 14.86 | 50.74 | 46.23 | 26.40 | `priority: clock + if(hits, hits * 10 / (hits + 10) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 56 | 38.34 | 70.86 | 87.00 | 2.35 | 16.81 | 30.03 | 15.05 | 50.38 | 45.94 | 26.59 | `priority: clock + if(hits, hits * 10 / (hits + 10) + 1, 0.6) * 1000000 / (size + 40); renew: hits / 8 - 1; start: past + (away > 0); ghosts: 1` |
| 50 | 38.34 | 70.88 | 86.92 | 2.35 | 17.33 | 29.36 | 14.75 | 50.24 | 47.39 | 25.82 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 53 | 38.34 | 70.85 | 87.08 | 2.35 | 16.30 | 30.03 | 15.09 | 50.52 | 46.06 | 26.80 | `priority: clock + if(hits, hits * 6 / (hits + 6) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 20 | 38.35 | 70.78 | 87.35 | 2.36 | 16.16 | 30.48 | 14.95 | 51.09 | 45.10 | 26.89 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 32 | 38.38 | 70.77 | 87.40 | 2.36 | 16.09 | 30.46 | 14.93 | 51.10 | 45.53 | 26.76 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 0.5` |
| 52 | 38.38 | 70.90 | 86.87 | 2.35 | 17.40 | 29.57 | 14.97 | 50.18 | 46.82 | 26.34 | `priority: clock + if(hits, min(hits, 8) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 19 | 38.40 | 70.80 | 87.25 | 2.35 | 17.23 | 30.14 | 14.75 | 50.93 | 45.92 | 26.18 | `priority: clock + (min(hits, 30) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 31 | 38.41 | 70.61 | 87.34 | 2.36 | 16.02 | 30.53 | 14.98 | 51.08 | 45.91 | 26.83 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 100); renew: -1; start: away > 0; ghosts: 1` |
| 30 | 38.42 | 70.78 | 87.42 | 2.36 | 15.68 | 30.86 | 15.18 | 51.21 | 44.82 | 27.51 | `priority: clock + (hits * 10 / (hits + 10) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 10 | 38.54 | 70.80 | 87.38 | 2.36 | 16.52 | 30.79 | 15.16 | 51.15 | 45.18 | 27.49 | `priority: clock + (min(hits, 8) + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 23 | 38.57 | 70.80 | 87.24 | 2.35 | 17.76 | 30.31 | 14.70 | 50.92 | 47.12 | 25.91 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` |
| 21 | 38.57 | 70.91 | 86.91 | 2.34 | 18.80 | 30.07 | 14.79 | 50.26 | 47.31 | 25.74 | `priority: clock + if(hits, hits + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 13 | 38.58 | 70.80 | 87.25 | 2.35 | 17.78 | 30.35 | 14.73 | 50.93 | 47.05 | 25.93 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 64 | 38.63 | 73.21 | 86.83 | 2.35 | 18.34 | 29.47 | 15.26 | 50.11 | 46.19 | 25.94 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 200 / (size + 300)) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0); ghosts: 1` |
| 12 | 38.70 | 70.91 | 87.01 | 2.34 | 18.86 | 30.27 | 14.85 | 50.45 | 47.76 | 25.81 | `priority: clock + if(hit, hits + 1, if(away, 2, 0.6)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 24 | 38.70 | 70.84 | 87.26 | 2.36 | 17.96 | 30.48 | 14.78 | 51.25 | 47.14 | 26.19 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 2` |
| 46 | 38.80 | 70.82 | 87.32 | 2.36 | 16.39 | 31.52 | 15.61 | 50.83 | 46.01 | 28.32 | `priority: clock + if(hit, 1, if(away, 2, 0.6)) * 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 1` |
| 16 | 38.84 | 70.83 | 87.34 | 2.36 | 17.74 | 30.73 | 14.90 | 51.38 | 47.91 | 26.38 | `priority: clock + (hits + 1 + 40000 / (away + 20000) * (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 2` |
| 48 | 38.85 | 70.71 | 87.27 | 2.40 | 16.21 | 31.20 | 15.58 | 51.46 | 46.25 | 28.61 | `priority: clock + 1000000 / (size + 40) + min(hits * 1000000 / (size + 40), 8 * gap * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 11 | 38.93 | 70.79 | 87.61 | 2.39 | 15.73 | 32.05 | 15.80 | 51.57 | 45.32 | 29.13 | `priority: clock + (1 + (away > 0)) * 1000000 / (size + 40); renew: hits / 2; start: 0; ghosts: 1` |
| 47 | 38.96 | 70.82 | 87.59 | 2.36 | 16.38 | 32.43 | 15.54 | 51.51 | 45.35 | 28.64 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now / 4 + 1000000 / (size + 40)) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 18 | 38.97 | 70.64 | 87.57 | 2.39 | 14.91 | 31.79 | 15.73 | 52.06 | 46.64 | 29.04 | `priority: now + min((now - clock) * ((hits + 1) * 300 / (size + 40) - 1), 4 * gap); renew: -1; start: away > 0; ghosts: 1` |
| 34 | 39.04 | 70.68 | 87.40 | 3.20 | 20.38 | 30.51 | 15.24 | 51.52 | 45.38 | 27.08 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 8 * (gap + res / hits) * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` |
| 42 | 39.05 | 70.78 | 87.73 | 2.37 | 15.91 | 32.27 | 15.68 | 51.55 | 45.90 | 29.30 | `priority: clock + (1 + (away > 0)) * 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 1` |
| 17 | 39.06 | 70.84 | 87.25 | 6.38 | 18.06 | 30.40 | 14.73 | 50.91 | 47.05 | 25.91 | `priority: now + (now - clock) * ((hits + 1) * 300 / (size + 40) - 1); renew: -1; start: away > 0; ghosts: 1` |
| 43 | 39.09 | 70.80 | 87.69 | 2.36 | 16.75 | 32.12 | 15.45 | 51.44 | 46.40 | 28.83 | `priority: min(prev + (1 + (away > 0)) * 1000000 / (size + 40), clock + 20 * 1000000 / (size + 40)); renew: -1; start: 0; ghosts: 1` |
| 45 | 39.12 | 70.89 | 87.55 | 2.36 | 16.48 | 32.86 | 15.83 | 51.39 | 45.72 | 29.05 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now + 1000000 / (size + 40)) + 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 15 | 39.14 | 70.75 | 87.45 | 2.45 | 15.62 | 31.80 | 16.11 | 51.53 | 45.92 | 30.58 | `priority: clock + min(hits + 1, 1 + gap / 500) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 41 | 39.16 | 70.78 | 87.89 | 2.37 | 16.46 | 32.58 | 15.60 | 51.66 | 45.66 | 29.44 | `priority: clock + 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 0` |
| 22 | 39.24 | 70.87 | 87.79 | 2.36 | 18.93 | 31.52 | 14.92 | 51.67 | 48.16 | 26.89 | `priority: clock + (min(hits, res / gap) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 44 | 39.26 | 70.83 | 87.80 | 2.38 | 15.84 | 33.17 | 15.97 | 51.86 | 45.69 | 29.78 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now + 1000000 / (size + 40)) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 35 | 40.49 | 70.68 | 87.38 | 3.38 | 22.56 | 34.10 | 17.25 | 52.85 | 45.31 | 30.89 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 20 * gap * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` |
| 9 | 40.50 | 70.58 | 89.12 | 2.70 | 22.61 | 32.24 | 15.11 | 53.47 | 49.75 | 28.95 | `priority: now + max(now - clock, 1) * (hits + 1) * 10000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 33 | 41.60 | 70.66 | 87.48 | 4.69 | 23.50 | 35.85 | 19.03 | 53.54 | 45.62 | 34.04 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 8 * gap * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` |
| 8 | 42.28 | 70.82 | 86.60 | 2.33 | 30.86 | 32.43 | 16.75 | 52.35 | 61.25 | 27.13 | `priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1` |
| 5 | 42.71 | 70.48 | 87.49 | 2.34 | 30.25 | 33.09 | 16.20 | 53.36 | 64.88 | 26.30 | `priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0` |
| 3 | 43.34 | 70.51 | 87.93 | 2.35 | 29.09 | 36.17 | 18.42 | 54.69 | 60.37 | 30.57 | `priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0` |
| 14 | 43.58 | 73.76 | 87.45 | 2.35 | 39.08 | 31.70 | 15.31 | 50.18 | 65.21 | 27.19 | `priority: clock + (hits + 1) * (hits + 1) * 100000000 / (size + 40) / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 2 | 43.84 | 70.48 | 88.06 | 2.36 | 30.70 | 36.58 | 18.78 | 55.13 | 61.36 | 31.06 | `priority: now; renew: -1; start: 0; ghosts: 0` |
| 1 | 45.13 | 70.63 | 88.57 | 2.51 | 30.77 | 38.97 | 21.77 | 56.70 | 60.87 | 35.40 | `priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0` |
| 27 | 45.28 | 70.63 | 88.76 | 2.53 | 30.87 | 39.12 | 21.92 | 56.83 | 60.89 | 36.00 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 8 * gap * clock / now); renew: -1; start: away > 0; ghosts: 1` |
| 26 | 45.32 | 70.63 | 88.80 | 2.53 | 30.91 | 39.16 | 21.96 | 56.86 | 60.90 | 36.16 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 8 * max(gap, res / hits) * clock / now); renew: -1; start: away > 0; ghosts: 1` |
| 7 | 53.08 | 95.08 | 95.12 | 2.39 | 54.26 | 37.39 | 19.39 | 50.97 | 92.86 | 30.24 | `priority: now - gap; renew: -1; start: 0; ghosts: 0` |
| 36 | 53.29 | 95.10 | 95.61 | 2.44 | 57.74 | 34.13 | 18.68 | 50.97 | 92.63 | 32.33 | `priority: clock + min((hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40), 8 * res / hits * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` |
| 4 | 55.29 | 95.18 | 95.05 | 2.39 | 68.33 | 38.10 | 19.45 | 50.80 | 95.47 | 32.79 | `priority: hits; renew: -1; start: 0; ghosts: 0` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 73 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 5 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` | mean 37.90; better on H, D | mean 37.91 | A -0.01, B -0.16, C -0.00, D +0.00, E -0.19, F +0.10, G -0.26, H -0.03, I +0.03 |
| 74 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 2000000); ghosts: 1` | mean 37.95; better on H | mean 37.95 | A -0.01, B -0.06, C -0.00, D -0.03, E -0.07, F +0.04, G -0.09, H +0.09, I +0.02 |
| 75 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` | mean 37.95; better on H, B | mean 37.93 | A +0.02, B -0.06, C +0.00, D +0.06, E -0.02, F -0.03, G +0.04, H -0.36, I +0.04 |
| 76 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * (past / 2 + 3) / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` | mean 37.90; better on H, D | mean 38.08 | A +0.00, B +0.01, C +0.00, D +0.03, E +0.18, F +0.14, G +0.02, H +0.47, I +0.17 |
| 77 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * (past + 3) / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` | mean 37.90; better on I, F | mean 38.01 | A +0.00, B -0.01, C +0.00, D -0.01, E +0.03, F +0.07, G -0.02, H +0.31, I +0.04 |
| 78 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 4 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` | mean 37.90; better on B, G | mean 37.93 | A +0.05, B -0.20, C -0.00, D +0.31, E -0.22, F +0.09, G -0.35, H +0.10, I -0.07 |
| 79 | `priority: clock + (if(hits, min(hits, 15) + 1, 0.6) + hit * (prev - clock < 300000 / (size + 40))) * 1000000 / (size + 40); renew: -1; start: min(away, 3 / (1 + away * clock / now * (size + 40) / 1000000)); ghosts: 1` | mean 38.10; better on D, H | mean 38.24 | A +0.03, B -0.08, C +0.00, D +0.87, E +0.14, F +0.21, G -0.10, H +1.18, I +0.24 |
| 80 | `priority: clock + if(hits, hits * 35 / (hits + 35) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 3 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1` | mean 37.95; better on I, F | mean 37.99 | A +0.01, B -0.04, C -0.00, D +0.39, E -0.10, F -0.08, G -0.07, H +0.49, I -0.33 |

## Where policy 73 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.48% | 0% | 0% | age 223,193, res 223,193, hits 0, size 50 | age 116,446, res 116,446, hits 1, size 86 |
| B | 86.16% | 35% | 25% | age 10,348, res 10,348, hits 0, size 140 | age 6,492, res 6,583, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,592, res 11,592, hits 0, size 94 | age 5,881, res 5,933, hits 0, size 94 |
| D | 12.49% | 13% | 1% | age 3,547, res 3,556, hits 0, size 702 | age 8,073, res 14,370, hits 7, size 991 |
| E | 27.31% | 55% | 16% | age 11,746, res 11,752, hits 0, size 192 | age 8,830, res 9,873, hits 2, size 285 |
| F | 11.12% | 59% | 8% | age 18,014, res 19,012, hits 1, size 553 | age 4,680, res 5,616, hits 1, size 796 |
| G | 49.93% | 52% | 25% | age 61,364, res 61,364, hits 0, size 43 | age 26,860, res 27,257, hits 0, size 68 |
| H | 37.55% | 86% | 6% | age 75,358, res 75,364, hits 0, size 44 | age 61,754, res 88,116, hits 4, size 71 |
| I | 21.32% | 89% | 6% | age 1,247, res 1,249, hits 0, size 102 | age 701, res 810, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,552, res 8,552, hits 0, size 173; it was requested again 164,284 requests later. Also in the sample, never requested again: age 1,853, res 1,853, hits 0, size 173.
* evicted: age 11,315, res 11,315, hits 0, size 122; it was requested again 245,275 requests later. Also in the sample, never requested again: age 6,938, res 6,938, hits 0, size 172.
* evicted: age 13,597, res 13,597, hits 0, size 93; it was requested again 664,847 requests later. Also in the sample, never requested again: age 3,297, res 3,318, hits 1, size 144.
* evicted: age 10,104, res 10,104, hits 0, size 140; it was requested again 162,140 requests later. Also in the sample, never requested again: age 430, res 438, hits 3, size 153.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 10 of 10; you will see the results before
the next round.
