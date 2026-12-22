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
| 38 | 38.25 | 70.87 | 86.84 | 2.35 | 17.08 | 29.83 | 15.12 | 50.13 | 45.60 | 26.39 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: (away > 0) * 2; ghosts: 1` |
| 39 | 38.26 | 70.88 | 86.99 | 2.35 | 17.18 | 29.91 | 14.93 | 50.38 | 45.40 | 26.26 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` |
| 40 | 38.30 | 70.89 | 86.96 | 2.35 | 17.69 | 29.86 | 14.88 | 50.32 | 45.87 | 25.89 | `priority: clock + if(hits, hits * 40 / (hits + 40) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 25 | 38.30 | 70.88 | 87.00 | 2.35 | 17.19 | 30.00 | 15.00 | 50.39 | 45.54 | 26.39 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 37 | 38.31 | 70.82 | 87.18 | 2.35 | 16.56 | 30.24 | 14.96 | 50.77 | 45.28 | 26.64 | `priority: clock + if(hits, hits * 20 / (hits + 20) + 1, 0.8) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 20 | 38.35 | 70.78 | 87.35 | 2.36 | 16.16 | 30.48 | 14.95 | 51.09 | 45.10 | 26.89 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 32 | 38.38 | 70.77 | 87.40 | 2.36 | 16.09 | 30.46 | 14.93 | 51.10 | 45.53 | 26.76 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 0.5` |
| 19 | 38.40 | 70.80 | 87.25 | 2.35 | 17.23 | 30.14 | 14.75 | 50.93 | 45.92 | 26.18 | `priority: clock + (min(hits, 30) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 31 | 38.41 | 70.61 | 87.34 | 2.36 | 16.02 | 30.53 | 14.98 | 51.08 | 45.91 | 26.83 | `priority: clock + (hits * 20 / (hits + 20) + 1) * 1000000 / (size + 100); renew: -1; start: away > 0; ghosts: 1` |
| 30 | 38.42 | 70.78 | 87.42 | 2.36 | 15.68 | 30.86 | 15.18 | 51.21 | 44.82 | 27.51 | `priority: clock + (hits * 10 / (hits + 10) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 10 | 38.54 | 70.80 | 87.38 | 2.36 | 16.52 | 30.79 | 15.16 | 51.15 | 45.18 | 27.49 | `priority: clock + (min(hits, 8) + 1 + (away > 0)) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 1` |
| 23 | 38.57 | 70.80 | 87.24 | 2.35 | 17.76 | 30.31 | 14.70 | 50.92 | 47.12 | 25.91 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past / 4 + (away > 0); ghosts: 1` |
| 21 | 38.57 | 70.91 | 86.91 | 2.34 | 18.80 | 30.07 | 14.79 | 50.26 | 47.31 | 25.74 | `priority: clock + if(hits, hits + 1, 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
| 13 | 38.58 | 70.80 | 87.25 | 2.35 | 17.78 | 30.35 | 14.73 | 50.93 | 47.05 | 25.93 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` |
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
| 41 | `priority: clock + 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on D, H | mean 39.16 | A -0.10, B +1.05, C +0.02, D -0.62, E +2.75, F +0.48, G +1.53, H +0.06, I +3.04 |
| 42 | `priority: clock + (1 + (away > 0)) * 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 1` | mean 38.20; better on D, H | mean 39.05 | A -0.10, B +0.89, C +0.02, D -1.17, E +2.44, F +0.56, G +1.42, H +0.30, I +2.90 |
| 43 | `priority: min(prev + (1 + (away > 0)) * 1000000 / (size + 40), clock + 20 * 1000000 / (size + 40)); renew: -1; start: 0; ghosts: 1` | mean 38.30; better on D, H | mean 39.09 | A -0.08, B +0.85, C +0.01, D -0.33, E +2.29, F +0.33, G +1.30, H +0.81, I +2.43 |
| 44 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now + 1000000 / (size + 40)) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.20; better on D, H, I | mean 39.26 | A +0.04, B +0.45, C +0.02, D -0.31, E +2.69, F +1.02, G +0.77, H +0.58, I +2.89 |
| 45 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now + 1000000 / (size + 40)) + 0.6) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.20; better on B, G | mean 39.12 | A +0.00, B +0.56, C +0.01, D -0.71, E +2.86, F +0.84, G +1.00, H +0.18, I +2.65 |
| 46 | `priority: clock + if(hit, 1, if(away, 2, 0.6)) * 1000000 / (size + 40) + 0.9 * (prev - clock); renew: -1; start: 0; ghosts: 1` | mean 38.10; better on B, G, D | mean 38.80 | A -0.05, B +0.48, C +0.01, D -0.69, E +1.69, F +0.49, G +0.70, H +0.41, I +1.92 |
| 47 | `priority: clock + (hits * 1000000 / (size + 40) / (res * clock / now / 4 + 1000000 / (size + 40)) + 1) * 1000000 / (size + 40); renew: -1; start: away > 0; ghosts: 1` | mean 38.20; better on I, F | mean 38.96 | A +0.03, B +0.24, C +0.00, D +0.22, E +1.95, F +0.59, G +0.42, H +0.24, I +1.74 |
| 48 | `priority: clock + 1000000 / (size + 40) + min(hits * 1000000 / (size + 40), 8 * gap * (clock + 1000000) / now); renew: -1; start: away > 0; ghosts: 1` | mean 38.20; better on D | mean 38.85 | A +0.05, B -0.20, C -2.29, D -7.29, E -4.64, F -3.45, G -2.08, H +0.63, I -5.43 |

## Where policy 38 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.49% | 0% | 0% | age 223,800, res 223,800, hits 0, size 50 | age 88,100, res 88,100, hits 0, size 86 |
| B | 86.31% | 36% | 25% | age 10,614, res 10,614, hits 0, size 140 | age 6,246, res 6,343, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 11,682, res 11,682, hits 0, size 94 | age 6,064, res 6,119, hits 0, size 94 |
| D | 12.55% | 13% | 1% | age 3,664, res 3,696, hits 0, size 702 | age 8,636, res 15,530, hits 6, size 970 |
| E | 27.84% | 56% | 17% | age 12,298, res 12,302, hits 0, size 189 | age 8,978, res 10,054, hits 2, size 277 |
| F | 11.31% | 60% | 9% | age 18,644, res 19,565, hits 1, size 569 | age 4,436, res 5,236, hits 1, size 807 |
| G | 50.19% | 52% | 26% | age 64,881, res 64,881, hits 0, size 43 | age 28,218, res 29,208, hits 0, size 67 |
| H | 38.96% | 87% | 6% | age 68,488, res 68,494, hits 0, size 44 | age 53,415, res 69,278, hits 3, size 71 |
| I | 21.72% | 89% | 6% | age 1,333, res 1,335, hits 0, size 102 | age 748, res 865, hits 1, size 207 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 9,406, res 9,406, hits 0, size 162; it was requested again 155,271 requests later. Also in the sample, never requested again: age 6,228, res 6,228, hits 0, size 175.
* evicted: age 9,544, res 9,544, hits 0, size 158; it was requested again 261,800 requests later. Also in the sample, never requested again: age 1,212, res 1,212, hits 0, size 172.
* evicted: age 13,190, res 13,190, hits 0, size 102; it was requested again 39,150 requests later. Also in the sample, never requested again: age 3,719, res 3,719, hits 0, size 154.
* evicted: age 10,139, res 10,139, hits 0, size 144; it was requested again 173,716 requests later. Also in the sample, never requested again: age 6,886, res 6,886, hits 0, size 157.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 6 of 10; you will see the results before
the next round.
