# Caches of other sizes

Written by `python scripts/cache_sizes.py` after all tests, because a reviewer had seen the lead shrink in larger caches. It decides nothing.

## How large the caches of the tests are

In percent of the bytes of all objects in the whole log, middle log of a source.

| source | logs | smallest cache of the test | middle | largest | largest, range over the logs |
|---|---:|---:|---:|---:|---:|
| Twitter, first and second test | 29 | 0.21 | 1.06 | 2.12 | 0.95 to 4.2 |
| CloudPhysics, first and second test | 60 | 0.20 | 1.02 | 2.05 | 0.45 to 7.4 |
| CloudPhysics, third test | 45 | 0.16 | 0.81 | 1.61 | 0.08 to 6.7 |
| Alibaba, third test | 30 | 0.22 | 1.11 | 2.22 | 0.93 to 6.1 |
| Tencent block, third test | 29 | 0.24 | 1.18 | 2.35 | 1.14 to 5.2 |
| Alibaba, fourth test | 38 | 0.22 | 1.08 | 2.16 | 0.70 to 7.1 |
| Tencent block, fourth test | 36 | 0.29 | 1.46 | 2.92 | 0.45 to 7.7 |

## The program against GDSF

A cache of x% holds x% of the bytes of all objects in the log. Fewer misses in percent [95% interval], systems on which the program has fewer, and the lead on the
middle system.

| cache size | first and second test | won | middle system | third test | won | middle system | fourth test | won | middle system |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | +3.6 [+2.6, +4.7] | 84 of 89 | +2.4 | +3.4 [+2.7, +4.1] | 98 of 104 | +3.4 | +4.7 [+3.6, +6.1] | 68 of 74 | +5.3 |
| 3% | +4.0 [+3.0, +5.1] | 81 of 89 | +4.0 | +5.6 [+4.3, +7.1] | 101 of 104 | +4.5 | +7.3 [+5.5, +9.5] | 71 of 74 | +7.1 |
| 10% | +2.2 [+1.0, +3.4] | 70 of 89 | +1.6 | +4.9 [+3.3, +6.6] | 84 of 104 | +2.4 | +6.3 [+4.0, +8.8] | 65 of 74 | +4.4 |
| 20% | +0.9 [-0.2, +1.9] | 62 of 89 | +0.6 | +2.6 [+1.5, +3.9] | 74 of 104 | +0.8 | +3.6 [+1.2, +6.9] | 46 of 74 | +0.7 |
| 30% | +1.6 [+0.5, +3.1] | 59 of 89 | +0.2 | +1.7 [+0.7, +2.9] | 64 of 104 | +0.3 | +2.2 [-0.6, +6.2] | 31 of 74 | -0.1 |
| 50% | -0.3 [-1.0, +0.2] | 45 of 89 | +0.0 | +0.3 [-0.6, +1.6] | 53 of 104 | +0.0 | +0.4 [-0.9, +2.2] | 31 of 74 | -0.1 |

| cache size | Twitter, first and second test (29) | CloudPhysics, first and second test (60) | CloudPhysics, third test (45) | Alibaba, third test (30) | Tencent block, third test (29) | Alibaba, fourth test (38) | Tencent block, fourth test (36) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1% | +3.8 [+2.2, +5.7] | +3.4 [+2.3, +4.8] | +2.1 [+1.4, +2.9] | +4.9 [+3.4, +6.7] | +3.9 [+2.6, +5.4] | +4.3 [+3.1, +5.7] | +5.2 [+3.4, +7.5] |
| 3% | +3.2 [+2.0, +4.6] | +4.4 [+3.0, +6.0] | +4.0 [+1.8, +6.9] | +7.0 [+5.0, +9.3] | +6.9 [+5.1, +9.2] | +6.8 [+3.9, +10.5] | +7.8 [+5.4, +10.4] |
| 10% | +3.2 [+1.7, +5.2] | +1.7 [+0.1, +3.2] | +3.3 [+0.7, +6.3] | +5.2 [+2.9, +8.2] | +7.7 [+5.1, +10.1] | +4.2 [+2.2, +6.9] | +8.4 [+4.5, +12.9] |
| 20% | +1.8 [+0.9, +3.2] | +0.5 [-1.2, +1.9] | +0.8 [-0.6, +2.3] | +3.2 [+1.8, +5.3] | +6.1 [+3.0, +9.0] | +1.7 [+0.6, +2.9] | +6.0 [+0.9, +13.2] |
| 30% | +1.0 [+0.3, +1.9] | +2.0 [+0.3, +4.0] | +1.3 [-0.4, +3.3] | +1.8 [+0.8, +3.1] | +2.9 [+1.2, +4.6] | +0.3 [-1.5, +2.2] | +4.9 [-0.7, +13.9] |
| 50% | +0.3 [+0.0, +0.7] | -0.6 [-1.6, +0.1] | +0.4 [-1.2, +2.8] | +0.5 [-0.1, +1.4] | -0.4 [-1.5, +0.7] | -0.5 [-1.9, +0.8] | +1.8 [-0.3, +6.1] |

![Lead over GDSF by cache size](by-size.png)

## All policies

Fewer misses than GDSF in percent, the best of each column in bold. A first request to an object after the warm-up misses in every cache; the larger the cache, the less there is left to win.

### First and second test

| policy | 1% | 3% | 10% | 20% | 30% | 50% |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | **+3.6** | **+4.0** | **+2.2** | **+0.9** | **+1.6** | -0.3 |
| control, best of 40 settings | +2.7 | +2.8 | +1.2 | +0.1 | +0.5 | -0.2 |
| GDSP, first request as in the paper | +2.2 | +1.9 | +0.0 | -0.5 | -0.4 | -0.4 |
| GDSF |  |  |  |  |  | **+0.0** |
| rule of the main study, 8 objects | -1.2 | -2.8 | -5.5 | -6.3 | -5.0 | -3.0 |
| S3-FIFO | -3.0 | -6.1 | -9.9 | -12.7 | -10.3 | -7.4 |
| ARC | -4.6 | -7.6 | -13.5 | -16.1 | -15.0 | -13.5 |
| SIEVE | -6.1 | -9.5 | -14.1 | -17.0 | -15.8 | -14.7 |
| LRU | -10.2 | -14.6 | -20.5 | -23.3 | -22.4 | -18.8 |
| *misses of GDSF, % of the requests* | 47.7 | 39.6 | 30.6 | 25.9 | 23.7 | 21.0 |
| *first requests, which miss in every cache, %* | 18.9 | 18.9 | 18.9 | 18.9 | 18.9 | 18.9 |

The program against S3-FIFO, fewer misses in percent: 1% +6.3 [+4.8, +8.0], 3% +9.5 [+7.5, +11.9], 10% +11.1 [+8.7, +13.7], 20% +12.1 [+8.7, +15.9], 30% +10.8 [+7.5, +14.6], 50% +6.6 [+4.0, +9.7].

### Third test

| policy | 1% | 3% | 10% | 20% | 30% | 50% |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | **+3.4** | **+5.6** | **+4.9** | **+2.6** | **+1.7** | **+0.3** |
| control, best of 40 settings | +2.2 | +3.4 | +2.8 | +0.8 | +0.6 | -0.1 |
| GDSP, first request as in the paper | +1.8 | +1.8 | +1.2 | -0.9 | -1.0 | -0.5 |
| GDSF |  |  |  |  |  |  |
| rule of the main study, 8 objects | -1.8 | -2.3 | -5.0 | -5.5 | -3.4 | -2.2 |
| S3-FIFO | -4.3 | -5.6 | -12.1 | -14.9 | -12.4 | -8.4 |
| ARC | -4.9 | -6.9 | -14.3 | -17.8 | -17.2 | -13.8 |
| SIEVE | -7.5 | -11.6 | -22.3 | -22.4 | -21.2 | -15.3 |
| LRU | -10.8 | -13.3 | -22.2 | -24.4 | -22.1 | -17.3 |
| *misses of GDSF, % of the requests* | 49.1 | 43.3 | 34.0 | 28.5 | 25.7 | 22.5 |
| *first requests, which miss in every cache, %* | 19.8 | 19.8 | 19.8 | 19.8 | 19.8 | 19.8 |

The program against S3-FIFO, fewer misses in percent: 1% +7.4 [+5.8, +9.1], 3% +10.6 [+8.4, +13.0], 10% +15.2 [+11.9, +18.7], 20% +15.2 [+11.9, +18.9], 30% +12.6 [+9.2, +16.3], 50% +8.0 [+5.0, +11.8].

### Fourth test

| policy | 1% | 3% | 10% | 20% | 30% | 50% |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | **+4.7** | **+7.3** | **+6.3** | **+3.6** | **+2.2** | **+0.4** |
| control, best of 40 settings | +2.8 | +4.9 | +2.5 | +0.3 | -0.8 | -1.4 |
| GDSP, first request as in the paper | +2.1 | +4.1 | +1.0 | -0.9 | -1.3 | -1.9 |
| GDSF |  |  |  |  |  |  |
| rule of the main study, 8 objects | -4.6 | -6.0 | -7.2 | -6.2 | -5.1 | -2.6 |
| S3-FIFO | -6.0 | -9.1 | -14.4 | -13.9 | -11.0 | -9.4 |
| ARC | -7.8 | -12.0 | -21.3 | -19.8 | -18.8 | -15.8 |
| SIEVE | -11.5 | -17.7 | -32.3 | -27.0 | -23.9 | -14.9 |
| LRU | -18.3 | -22.4 | -35.1 | -30.1 | -27.2 | -19.2 |
| *misses of GDSF, % of the requests* | 62.4 | 52.1 | 37.5 | 29.5 | 25.9 | 22.3 |
| *first requests, which miss in every cache, %* | 18.1 | 18.1 | 18.1 | 18.1 | 18.1 | 18.1 |

The program against S3-FIFO, fewer misses in percent: 1% +10.2 [+7.4, +13.4], 3% +15.1 [+11.8, +18.7], 10% +18.1 [+13.3, +23.5], 20% +15.3 [+10.3, +21.4], 30% +11.9 [+6.7, +18.0], 50% +9.0 [+1.9, +17.4].

## What we had expected

Written in the script before its first run.

| expected | result | held |
|---|---|---|
| 1. the fourth test gives the reviewer's numbers | 4.7, 7.3, 6.3, 3.6, 2.2, 0.4 | **no** |
| 2. in the other tests the program is ahead of GDSF with 1, 3 and 10%, intervals above zero | lowest end of the six intervals +1.0 | yes |
| 3. with 50% the lead is below 1.5% in every test | -0.3, +0.3, +0.4 | yes |
| 4. S3-FIFO stays behind the program everywhere | smallest lead +6.3 (first and second test, 1%) | yes |
| ... with 50% by less than 3% | +6.6, +8.0, +9.0 | **no** |
| 5. the rule of the main study has fewer misses than GDSF nowhere | best -1.2 (first and second test, 1%) | yes |

The reviewer's counts for the fourth test are in raw/reviewer.json: 1036 of 1036 come out again. With 3% both give 7.35% fewer misses than GDSF; it had reported 7.4, rounded twice.
