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
| 29 | 37.99 | 70.96 | 86.77 | 2.34 | 17.34 | 29.12 | 15.01 | 49.69 | 44.84 | 25.86 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 1500000, min(past, 3) + 1, 0); ghosts: 2` |
| 30 | 38.03 | 70.86 | 86.70 | 2.34 | 17.45 | 29.06 | 15.08 | 50.29 | 44.59 | 25.92 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 80); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` |
| 27 | 38.05 | 70.93 | 86.83 | 2.34 | 17.27 | 29.21 | 14.99 | 50.47 | 44.42 | 26.00 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 8) / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` |
| 25 | 38.07 | 70.92 | 86.71 | 2.34 | 17.46 | 29.06 | 15.07 | 50.37 | 44.80 | 25.95 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 2` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 26 | 38.17 | 70.96 | 86.92 | 2.35 | 17.08 | 29.81 | 15.12 | 50.41 | 44.01 | 26.86 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: (past + 1.5) / (1 + gap * clock / now * (size + 48) / 3000000); ghosts: 2` |
| 20 | 38.21 | 70.92 | 86.84 | 2.35 | 17.02 | 29.79 | 15.27 | 50.60 | 44.11 | 26.96 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 2` |
| 31 | 38.23 | 70.90 | 86.81 | 2.36 | 18.05 | 29.29 | 15.01 | 50.30 | 45.22 | 26.11 | `priority: clock + min(hits + 0.7, 3.7) * 1000000 / (size + 48); renew: if((res - gap) * 8 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` |
| 32 | 38.26 | 71.00 | 86.85 | 2.35 | 16.99 | 30.06 | 15.47 | 50.38 | 43.78 | 27.43 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 16 > gap * hits * hits, hits / 2, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` |
| 24 | 38.28 | 70.92 | 86.82 | 2.34 | 17.82 | 29.20 | 14.95 | 50.61 | 45.99 | 25.90 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(away, min(past, 6) / 2 + 1, 0); ghosts: 2` |
| 28 | 38.29 | 71.09 | 86.48 | 2.35 | 17.67 | 29.63 | 15.38 | 50.51 | 44.50 | 27.04 | `priority: clock + min(hits + 0.3, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 3` |
| 18 | 38.43 | 70.83 | 87.11 | 2.35 | 16.94 | 29.99 | 15.08 | 50.75 | 46.05 | 26.75 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 8) / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 4) + (away > 0); ghosts: 1` |
| 17 | 38.49 | 70.82 | 87.15 | 2.36 | 16.80 | 30.10 | 15.20 | 50.81 | 46.24 | 26.92 | `priority: clock + min(hits + 0.7, 4.7) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` |
| 14 | 38.52 | 70.94 | 86.89 | 2.35 | 17.78 | 29.59 | 15.10 | 50.37 | 47.23 | 26.42 | `priority: clock + min(hits + 0.4, 6) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: past + (away > 0); ghosts: 1` |
| 22 | 38.56 | 70.78 | 87.32 | 2.36 | 17.82 | 29.93 | 14.85 | 50.92 | 46.77 | 26.27 | `priority: clock + min(hits + 1, 3) * 1000000 / (size + 48); renew: if((res - gap) * 8 > gap * hits, hits, -1); start: 0; ghosts: 0` |
| 12 | 38.58 | 70.82 | 87.50 | 2.36 | 16.18 | 30.86 | 15.32 | 51.21 | 45.53 | 27.48 | `priority: clock + min(hits + 1, 4) * 1000000 / (size + 40); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: 0; ghosts: 0` |
| 23 | 38.60 | 70.62 | 87.07 | 2.35 | 17.19 | 30.05 | 15.24 | 50.67 | 47.48 | 26.71 | `priority: clock + min(hits + 0.6, 5) * 1000000 / (size + 130); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` |
| 16 | 38.61 | 70.87 | 87.36 | 2.36 | 18.00 | 30.37 | 14.89 | 50.73 | 46.22 | 26.66 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 10) / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 15 | 38.75 | 70.97 | 86.80 | 2.34 | 19.65 | 29.95 | 14.63 | 50.88 | 47.55 | 25.99 | `priority: clock + (hits + 0.5) * 1000000 / (size + 40); renew: -1; start: if(away, past / 2 + 1, 0); ghosts: 3` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |
| 19 | 38.89 | 70.87 | 87.18 | 2.35 | 18.14 | 31.03 | 15.09 | 50.81 | 47.50 | 27.03 | `priority: clock + min(hits + 0.6, 3) * 1000000 / (size + 48); renew: if(hits * 2000000 * now > (res + gap) * clock * (size + 48), hits, -1); start: min(past, 3) + (away > 0); ghosts: 1` |
| 9 | 38.94 | 70.79 | 87.13 | 2.34 | 19.50 | 29.54 | 14.50 | 50.69 | 50.72 | 25.26 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 1` |
| 11 | 39.12 | 70.79 | 87.85 | 2.36 | 16.95 | 32.25 | 15.42 | 51.54 | 45.89 | 29.03 | `priority: min(prev + 1000000 / (size + 40), clock + 8000000 / (size + 40)); renew: -1; start: 0; ghosts: 0` |
| 13 | 39.13 | 70.83 | 87.85 | 2.37 | 17.32 | 32.09 | 15.37 | 51.52 | 45.97 | 28.86 | `priority: if(hit, prev, clock + (hits + 1) * 1000000 / (size + 40)); renew: min(hits, 5) / 2; start: 0; ghosts: 0` |
| 10 | 39.32 | 71.07 | 86.38 | 2.33 | 22.04 | 29.21 | 14.82 | 49.98 | 52.33 | 25.72 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: past + (away > 0); ghosts: 2` |
| 8 | 42.28 | 70.82 | 86.60 | 2.33 | 30.86 | 32.43 | 16.75 | 52.35 | 61.25 | 27.13 | `priority: if(hit, prev, now - if(hits + away, 0, 0.9 * (now - clock))); renew: min(hits, 3) - 1; start: 0; ghosts: 1` |
| 5 | 42.71 | 70.48 | 87.49 | 2.34 | 30.25 | 33.09 | 16.20 | 53.36 | 64.88 | 26.30 | `priority: clock + hits + 1; renew: -1; start: 0; ghosts: 0` |
| 3 | 43.34 | 70.51 | 87.93 | 2.35 | 29.09 | 36.17 | 18.42 | 54.69 | 60.37 | 30.57 | `priority: if(hit, prev, now); renew: 0; start: 0; ghosts: 0` |
| 21 | 43.39 | 70.43 | 88.00 | 2.36 | 30.36 | 35.57 | 17.93 | 54.57 | 61.19 | 30.06 | `priority: max(prev, clock + min(min(hits + 0.6, 6) * 1000000 / (size + 48), 4 * gap * clock / now)); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` |
| 2 | 43.84 | 70.48 | 88.06 | 2.36 | 30.70 | 36.58 | 18.78 | 55.13 | 61.36 | 31.06 | `priority: now; renew: -1; start: 0; ghosts: 0` |
| 1 | 45.13 | 70.63 | 88.57 | 2.51 | 30.77 | 38.97 | 21.77 | 56.70 | 60.87 | 35.40 | `priority: if(hit, prev, now); renew: -1; start: 0; ghosts: 0` |
| 7 | 53.08 | 95.08 | 95.12 | 2.39 | 54.26 | 37.39 | 19.39 | 50.97 | 92.86 | 30.24 | `priority: now - gap; renew: -1; start: 0; ghosts: 0` |
| 4 | 55.29 | 95.18 | 95.05 | 2.39 | 68.33 | 38.10 | 19.45 | 50.80 | 95.47 | 32.79 | `priority: hits; renew: -1; start: 0; ghosts: 0` |

## Your last proposals and what happened

| id | rule | you expected | result | change against its first parent, in points |
|---|---|---|---|---|
| 25 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 2` | mean 38.05; better on E, F, I | mean 38.07 | A -0.00, B -0.14, C -0.01, D +0.44, E -0.73, F -0.20, G -0.23, H +0.69, I -1.01 |
| 26 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: (past + 1.5) / (1 + gap * clock / now * (size + 48) / 3000000); ghosts: 2` | mean 38.15; better on H, I, E | mean 38.17 | A +0.04, B +0.07, C +0.00, D +0.06, E +0.03, F -0.15, G -0.18, H -0.10, I -0.10 |
| 27 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 8) / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` | mean 38.05; better on E, F, I | mean 38.05 | A +0.01, B -0.01, C -0.01, D +0.25, E -0.57, F -0.28, G -0.12, H +0.31, I -0.97 |
| 28 | `priority: clock + min(hits + 0.3, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 3` | mean 38.20; better on B, G, E | mean 38.29 | A +0.17, B -0.37, C -0.01, D +0.65, E -0.16, F +0.11, G -0.09, H +0.39, I +0.08 |
| 29 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 1500000, min(past, 3) + 1, 0); ghosts: 2` | mean 38.10; better on H, D | mean 37.99 | A +0.04, B -0.05, C +0.00, D -0.49, E -0.08, F +0.06, G -0.92, H -1.15, I -0.04 |
| 30 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 80); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` | mean 38.15; better on H, A, B | mean 38.03 | A -0.06, B -0.11, C -0.00, D -0.37, E -0.14, F +0.13, G -0.32, H -1.40, I +0.02 |
| 31 | `priority: clock + min(hits + 0.7, 3.7) * 1000000 / (size + 48); renew: if((res - gap) * 8 > gap * hits, hits - 1, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` | mean 38.10; better on F, I, E | mean 38.23 | A -0.02, B -0.03, C +0.00, D +1.03, E -0.49, F -0.26, G -0.30, H +1.12, I -0.85 |
| 32 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 16 > gap * hits * hits, hits / 2, -1); start: if(gap * clock * (size + 48) < now * 3000000, past + 1, 0); ghosts: 2` | mean 38.20; better on E, I, F | mean 38.26 | A +0.08, B +0.01, C +0.00, D -0.02, E +0.28, F +0.20, G -0.22, H -0.33, I +0.47 |

## Where policy 29 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.52% | 0% | 0% | age 165,103, res 165,103, hits 0, size 50 | age 76,251, res 76,251, hits 1, size 86 |
| B | 86.26% | 35% | 25% | age 9,298, res 9,298, hits 0, size 141 | age 5,706, res 5,836, hits 0, size 160 |
| C | 2.31% | 10% | 9% | age 10,500, res 10,500, hits 0, size 94 | age 5,240, res 5,321, hits 0, size 94 |
| D | 12.52% | 13% | 1% | age 3,759, res 3,759, hits 0, size 702 | age 8,420, res 14,740, hits 5, size 980 |
| E | 27.13% | 55% | 15% | age 11,493, res 11,493, hits 0, size 187 | age 5,842, res 6,475, hits 1, size 290 |
| F | 11.31% | 60% | 8% | age 15,690, res 16,501, hits 0, size 564 | age 4,116, res 4,879, hits 1, size 813 |
| G | 50.27% | 52% | 25% | age 54,782, res 54,782, hits 0, size 43 | age 23,718, res 24,060, hits 0, size 67 |
| H | 37.79% | 87% | 3% | age 80,167, res 80,260, hits 0, size 44 | age 81,084, res 194,518, hits 4, size 44 |
| I | 21.31% | 89% | 4% | age 883, res 883, hits 0, size 102 | age 520, res 599, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,639, res 8,639, hits 0, size 152; it was requested again 148,182 requests later. Also in the sample, never requested again: age 17,835, res 17,835, hits 1, size 176.
* evicted: age 8,446, res 8,446, hits 0, size 156; it was requested again 121,175 requests later. Also in the sample, never requested again: age 329, res 342, hits 1, size 177.
* evicted: age 9,982, res 9,982, hits 0, size 126; it was requested again 314,668 requests later. Also in the sample, never requested again: age 12,328, res 12,399, hits 2, size 138.
* evicted: age 9,386, res 9,386, hits 0, size 133; it was requested again 195,258 requests later. Also in the sample, never requested again: age 305, res 305, hits 0, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 4 of 4; you will see the results before
the next round.
