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
| 20 | 38.21 | 70.92 | 86.84 | 2.35 | 17.02 | 29.79 | 15.27 | 50.60 | 44.11 | 26.96 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 2` |
| 24 | 38.28 | 70.92 | 86.82 | 2.34 | 17.82 | 29.20 | 14.95 | 50.61 | 45.99 | 25.90 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(away, min(past, 6) / 2 + 1, 0); ghosts: 2` |
| 18 | 38.43 | 70.83 | 87.11 | 2.35 | 16.94 | 29.99 | 15.08 | 50.75 | 46.05 | 26.75 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 8) / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 4) + (away > 0); ghosts: 1` |
| 17 | 38.49 | 70.82 | 87.15 | 2.36 | 16.80 | 30.10 | 15.20 | 50.81 | 46.24 | 26.92 | `priority: clock + min(hits + 0.7, 4.7) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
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
| 17 | `priority: clock + min(hits + 0.7, 4.7) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` | mean 38.25; better on D, H | mean 38.49 | A -0.12, B +0.25, C +0.01, D -0.98, E +0.52, F +0.10, G +0.44, H -0.99, I +0.50 |
| 18 | `priority: clock + 10000000 * (hits + 0.5) / (hits + 8) / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 4) + (away > 0); ghosts: 1` | mean 38.30; better on B, E, G | mean 38.43 | A -0.04, B -0.25, C -0.00, D -1.06, E -0.38, F +0.18, G +0.02, H -0.17, I +0.09 |
| 19 | `priority: clock + min(hits + 0.6, 3) * 1000000 / (size + 48); renew: if(hits * 2000000 * now > (res + gap) * clock * (size + 48), hits, -1); start: min(past, 3) + (away > 0); ghosts: 1` | mean 38.40; better on F, I, D | mean 38.89 | A -0.06, B +0.28, C +0.01, D +0.36, E +1.45, F -0.01, G +0.44, H +0.27, I +0.61 |
| 20 | `priority: clock + min(hits + 0.5, 5) * 1000000 / (size + 48); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: if(away * clock * (size + 48) < now * 3000000, past + (away > 0), 0); ghosts: 2` | mean 38.40; better on D, H, B | mean 38.21 | A -0.01, B -0.05, C +0.01, D -0.76, E +0.20, F +0.17, G +0.22, H -3.12, I +0.54 |
| 21 | `priority: max(prev, clock + min(min(hits + 0.6, 6) * 1000000 / (size + 48), 4 * gap * clock / now)); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` | mean 38.50; better on H, E, D | mean 43.39 | A -0.50, B +1.11, C +0.01, D +12.58, E +5.98, F +2.83, G +4.19, H +13.96, I +3.64 |
| 22 | `priority: clock + min(hits + 1, 3) * 1000000 / (size + 48); renew: if((res - gap) * 8 > gap * hits, hits, -1); start: 0; ghosts: 0` | mean 38.50; better on I, F, E | mean 38.56 | A -0.04, B -0.18, C -0.00, D +1.64, E -0.93, F -0.47, G -0.29, H +1.24, I -1.21 |
| 23 | `priority: clock + min(hits + 0.6, 5) * 1000000 / (size + 130); renew: if((res - gap) * 4 > gap * hits, hits / 2, -1); start: min(past, 3) + (away > 0); ghosts: 1` | mean 38.60; better on F, I, D | mean 38.60 | A -0.31, B +0.18, C +0.00, D -0.59, E +0.47, F +0.14, G +0.30, H +0.25, I +0.29 |
| 24 | `priority: clock + min(hits + 0.5, 4.5) * 1000000 / (size + 48); renew: if((res - gap) * 6 > gap * hits, hits - 1, -1); start: if(away, min(past, 6) / 2 + 1, 0); ghosts: 2` | mean 38.35; better on D, H | mean 38.28 | A -0.06, B +0.02, C +0.00, D -1.83, E -0.75, F +0.31, G -0.27, H -1.56, I -0.09 |

## Where policy 20 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.51% | 0% | 0% | age 195,364, res 195,364, hits 0, size 50 | age 100,845, res 101,130, hits 1, size 86 |
| B | 86.36% | 36% | 25% | age 9,632, res 9,632, hits 0, size 140 | age 5,752, res 5,846, hits 0, size 160 |
| C | 2.32% | 10% | 9% | age 10,537, res 10,537, hits 0, size 94 | age 5,445, res 5,477, hits 0, size 94 |
| D | 12.55% | 13% | 1% | age 3,694, res 3,698, hits 0, size 702 | age 8,096, res 14,291, hits 5, size 1,022 |
| E | 27.80% | 56% | 15% | age 13,360, res 13,382, hits 0, size 194 | age 6,336, res 6,863, hits 1, size 290 |
| F | 11.53% | 60% | 9% | age 17,892, res 18,949, hits 1, size 568 | age 4,343, res 5,184, hits 1, size 814 |
| G | 50.34% | 52% | 26% | age 54,896, res 54,896, hits 0, size 43 | age 23,571, res 24,028, hits 0, size 68 |
| H | 37.08% | 86% | 3% | age 82,746, res 82,792, hits 0, size 44 | age 79,000, res 153,716, hits 3, size 68 |
| I | 22.27% | 90% | 6% | age 1,285, res 1,286, hits 0, size 102 | age 745, res 856, hits 1, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 8,953, res 8,953, hits 0, size 152; it was requested again 220,486 requests later. Also in the sample, never requested again: age 4,396, res 4,396, hits 0, size 158.
* evicted: age 8,203, res 8,203, hits 0, size 172; it was requested again 378,827 requests later. Also in the sample, never requested again: age 38,712, res 216,539, hits 14, size 185.
* evicted: age 9,445, res 9,445, hits 0, size 140; it was requested again 1,150,858 requests later. Also in the sample, never requested again: age 5,104, res 5,104, hits 0, size 167.
* evicted: age 8,848, res 8,848, hits 0, size 152; it was requested again 597,501 requests later. Also in the sample, never requested again: age 6,101, res 6,101, hits 0, size 170.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 3 of 4; you will see the results before
the next round.
