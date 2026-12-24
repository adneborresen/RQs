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
| 13 | 38.66 | 70.75 | 87.69 | 2.37 | 15.57 | 31.57 | 15.36 | 51.47 | 44.91 | 28.24 | `priority: clock + (hits + 1) * 6000000 / ((hits + 6) * (size + 40)); renew: -1; start: 0; ghosts: 0` |
| 14 | 38.71 | 70.80 | 87.57 | 2.36 | 16.69 | 31.03 | 15.31 | 51.29 | 45.66 | 27.65 | `priority: if(hit, clock, prev) + min(hits + 1, 6) * 1000000 / (size + 48); renew: if(3 * (res - gap) > gap * hits, hits / 2, -1); start: 0; ghosts: 0` |
| 16 | 38.78 | 70.94 | 86.92 | 2.35 | 18.89 | 30.62 | 15.42 | 50.06 | 46.61 | 27.21 | `priority: prev + if(hit, 0, if(away + (prev > clock), 1000000, 200000)) / (size + 48); renew: min(hits, 5) - 1; start: 0; ghosts: 1` |
| 6 | 38.87 | 70.80 | 87.43 | 2.36 | 18.81 | 30.50 | 14.63 | 50.99 | 48.46 | 25.84 | `priority: clock + (hits + 1) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` |

## All other distinct policies tried

| id | mean | A | B | C | D | E | F | G | H | I | rule |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 38.94 | 70.75 | 87.13 | 2.34 | 19.49 | 29.56 | 14.52 | 50.70 | 50.75 | 25.25 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 11 | 39.14 | 70.98 | 86.61 | 2.33 | 20.96 | 29.35 | 14.73 | 49.81 | 52.07 | 25.37 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` |
| 12 | 39.20 | 70.81 | 87.91 | 2.37 | 16.95 | 32.35 | 15.49 | 51.69 | 45.95 | 29.23 | `priority: prev + if(hit, 0, 1000000) / (size + 40); renew: min(hits, 7) - 1; start: 0; ghosts: 0` |
| 15 | 39.81 | 71.26 | 85.89 | 2.33 | 23.94 | 29.61 | 15.35 | 50.23 | 53.18 | 26.45 | `priority: clock + (hits + 0.15) * 1000000 / (size + 72); renew: -1; start: if(away, past + 1, 0); ghosts: 4` |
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
| 9 | `priority: clock + (hits + 1) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 38.30; better on B, G, I | mean 38.94 | A -0.05, B -0.30, C -0.02, D +0.69, E -0.94, F -0.11, G -0.29, H +2.29, I -0.59 |
| 10 | `priority: clock + (hits + 0.3) * 1000000 / (size + 40); renew: -1; start: 0; ghosts: 0` | mean 38.50; better on B, G, E | mean 40.04 | A +0.28, B -0.23, C -0.02, D +7.22, E -0.41, F -0.02, G -0.87, H +4.91, I -0.28 |
| 11 | `priority: clock + (hits + 0.3) * 1000000 / (size + 48); renew: -1; start: if(away, past + 1, 0); ghosts: 1` | mean 37.90; better on B, G, E | mean 39.14 | A +0.18, B -0.82, C -0.03, D +2.16, E -1.15, F +0.11, G -1.19, H +3.61, I -0.47 |
| 12 | `priority: prev + if(hit, 0, 1000000) / (size + 40); renew: min(hits, 7) - 1; start: 0; ghosts: 0` | mean 38.90; better on E, H | mean 39.20 | A +0.01, B +0.48, C +0.01, D -1.85, E +1.85, F +0.86, G +0.70, H -2.51, I +3.40 |
| 13 | `priority: clock + (hits + 1) * 6000000 / ((hits + 6) * (size + 40)); renew: -1; start: 0; ghosts: 0` | mean 38.70; better on E, D, H | mean 38.66 | A -0.05, B +0.26, C +0.01, D -3.24, E +1.07, F +0.73, G +0.47, H -3.55, I +2.40 |
| 14 | `priority: if(hit, clock, prev) + min(hits + 1, 6) * 1000000 / (size + 48); renew: if(3 * (res - gap) > gap * hits, hits / 2, -1); start: 0; ghosts: 0` | mean 38.50; better on E, F, I | mean 38.71 | A -0.00, B +0.14, C +0.01, D -2.12, E +0.52, F +0.69, G +0.30, H -2.80, I +1.82 |
| 15 | `priority: clock + (hits + 0.15) * 1000000 / (size + 72); renew: -1; start: if(away, past + 1, 0); ghosts: 4` | mean 38.30; better on B, G | mean 39.81 | A +0.46, B -1.54, C -0.03, D +5.13, E -0.90, F +0.73, G -0.76, H +4.72, I +0.62 |
| 16 | `priority: prev + if(hit, 0, if(away + (prev > clock), 1000000, 200000)) / (size + 48); renew: min(hits, 5) - 1; start: 0; ghosts: 1` | mean 38.40; better on D, H, E | mean 38.78 | A +0.12, B +0.32, C +0.02, D -11.97, E -1.81, F -1.33, G -2.30, H -14.63, I +0.08 |

## Where policy 13 still fails (middle cache size)

An eviction is an avoidable mistake if the victim was requested again although one of eight
residents drawn at random was at least as large and was never requested again. `age` is the
number of requests since the last access.

| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | typical better choice (medians) |
|---|---|---|---|---|---|
| A | 70.42% | 0% | 0% | age 332,030, res 332,030, hits 0, size 50 | age 115,441, res 115,441, hits 0, size 86 |
| B | 87.35% | 36% | 25% | age 14,222, res 14,222, hits 0, size 140 | age 6,956, res 7,068, hits 0, size 159 |
| C | 2.33% | 11% | 9% | age 14,321, res 14,321, hits 0, size 94 | age 6,890, res 6,952, hits 0, size 94 |
| D | 12.40% | 12% | 0% | age 10,898, res 10,898, hits 0, size 700 | age 9,425, res 15,642, hits 5, size 928 |
| E | 29.57% | 59% | 19% | age 25,421, res 25,993, hits 0, size 202 | age 7,636, res 7,933, hits 0, size 312 |
| F | 12.06% | 62% | 11% | age 17,748, res 19,038, hits 1, size 614 | age 4,484, res 4,866, hits 0, size 860 |
| G | 51.10% | 53% | 27% | age 89,518, res 89,605, hits 0, size 43 | age 30,108, res 30,774, hits 0, size 62 |
| H | 37.30% | 87% | 4% | age 232,303, res 232,314, hits 0, size 44 | age 95,332, res 128,662, hits 1, size 44 |
| I | 23.39% | 90% | 9% | age 3,227, res 3,242, hits 0, size 102 | age 996, res 1,120, hits 0, size 206 |

Examples from B, the traffic with the most avoidable mistakes per request:

* evicted: age 12,770, res 12,770, hits 0, size 156; it was requested again 123,675 requests later. Also in the sample, never requested again: age 575, res 575, hits 0, size 160.
* evicted: age 14,398, res 14,398, hits 0, size 135; it was requested again 260,655 requests later. Also in the sample, never requested again: age 7,467, res 7,467, hits 0, size 159.
* evicted: age 30,887, res 30,905, hits 1, size 99; it was requested again 343,428 requests later. Also in the sample, never requested again: age 1,988, res 1,988, hits 0, size 169.
* evicted: age 11,836, res 11,836, hits 0, size 173; it was requested again 27,375 requests later. Also in the sample, never requested again: age 10,190, res 10,190, hits 0, size 176.

## Your task

Propose exactly 8 new policies. Build on the four best ones above.
For each policy name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
Before you propose, use the analysis field to explain the most important failure of the
current best policies. This is round 2 of 4; you will see the results before
the next round.
