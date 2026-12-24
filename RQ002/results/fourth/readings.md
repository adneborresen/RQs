# The disk logs of the earlier tests in three other readings

Written by `python -m rq2.fourth` after the tests. It decides nothing. Plan and predictions: docs/FOURTH_TEST.md, part B. Object miss ratios in percent, one sampling seed.

## What is in the logs

The first 5 million requests of each log; the median, and in brackets the range.

| logs | number | reads, % of the requests | logs with more writes than reads | requests with another number of blocks than the first one to the address, % | blocks of 4 KB per request | other commands to the disk, % of the requests, most in one log |
|---|---:|---:|---:|---:|---:|---:|
| CloudPhysics, earlier tests | 105 | 49 (0 to 100) | 53 | 10 (0 to 35) | 4.9 (1.0 to 160.4) | 0.47 |
| Alibaba, earlier tests | 30 | 2 (0 to 78) | 29 | 23 (13 to 33) | 3.1 (1.6 to 84.0) | 0.00 |
| Tencent block, earlier tests | 29 | 3 (0 to 55) | 28 | 23 (4 to 44) | 2.8 (1.6 to 38.6) | 0.00 |
| MSR Cambridge, earlier tests | 11 | 71 (3 to 99) | 4 | 4 (0 to 20) | 6.5 (1.4 to 13.4) | 0.00 |
| Alibaba, new volumes | 40 | 11 (0 to 85) | 34 | 23 (10 to 53) | 3.8 (1.7 to 84.5) | 0.00 |
| Tencent block, new volumes | 40 | 27 (1 to 90) | 26 | 20 (0 to 53) | 6.2 (2.3 to 89.5) | 0.00 |

## The tests again

Fewer misses than GDSF in percent [95% interval], of the policy that was tested. Twitter counts as tested. With reads only many logs drop out;
the third column shows the test on the logs that remain, and "systems won" belongs to the fourth.

| test | as tested | as tested, on the logs that remain | reads only | systems won | true lengths | blocks of 4 KB |
|---|---:|---:|---:|---:|---:|---:|
| main study, its rule | -1.7 [-2.7, -0.7] | -1.7 [-2.8, -0.7] | -1.1 [-2.2, -0.2] | 17 of 45 | -1.6 [-2.6, -0.7] | +0.6 [+0.0, +1.3] |
| first test of the program | +3.1 [+2.1, +4.0] | +3.3 [+2.3, +4.3] | +3.3 [+2.2, +4.6] | 30 of 31 | +3.0 [+2.1, +4.0] | +1.9 [+1.2, +2.7] |
| second test | +3.1 [+2.2, +4.1] | +3.2 [+2.2, +4.2] | +3.1 [+2.1, +4.3] | 41 of 45 | +3.2 [+2.2, +4.3] | +1.9 [+1.3, +2.6] |
| third test | +4.1 [+3.4, +4.9] | +4.1 [+3.2, +5.2] | +4.7 [+3.4, +6.3] | 52 of 57 | +3.4 [+2.7, +4.2] | +2.7 [+1.9, +3.5] |

## Reads only

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (86) | Alibaba (10) | Tencent block (8) | MSR Cambridge (10) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 69.14 | +4.9 [+3.6, +6.4] | 99 of 104 | +1.6 | 80.95 | 63.63 | 62.85 | 84.65 |
| control, best of 40 settings | 70.76 | +2.6 [+1.9, +3.3] | 97 of 104 | +1.0 | 81.82 | 65.30 | 65.16 | 84.97 |
| GDSP, first request as in the paper | 71.11 | +2.2 [+1.2, +3.0] | 94 of 104 | +7.7 | 81.95 | 65.82 | 65.56 | 84.96 |
| GDSF | 72.68 |  |  |  | 83.37 | 67.22 | 67.44 | 85.75 |
| rule of the main study, 8 objects | 76.24 | -4.9 [-7.7, -2.5] | 22 of 104 | +52.4 | 84.81 | 74.94 | 68.99 | 87.00 |
| S3-FIFO | 77.68 | -6.9 [-12.0, -2.8] | 33 of 104 | +55.2 | 84.76 | 78.02 | 70.25 | 87.76 |
| ARC | 78.95 | -8.6 [-13.9, -4.6] | 22 of 104 | +61.0 | 85.62 | 78.65 | 72.57 | 88.74 |
| SIEVE | 80.19 | -10.3 [-16.0, -6.1] | 16 of 104 | +71.9 | 86.77 | 78.67 | 75.12 | 89.36 |
| LRU | 84.47 | -16.2 [-23.3, -10.4] | 3 of 104 | +133.2 | 88.42 | 87.55 | 77.44 | 90.40 |

Average, interval and wins: CloudPhysics, Alibaba, Tencent block, each with the same weight. Left out: 61 logs, 59 with too few reads and 2 with 95% first-time requests.

## Address and number of blocks together name the object

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (105) | MSR Cambridge (11) |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | 62.42 | +2.8 [+2.1, +3.5] | 102 of 105 | +3.3 | 62.42 | 65.99 |
| control, best of 40 settings | 62.97 | +1.9 [+1.5, +2.4] | 102 of 105 | +1.7 | 62.97 | 66.20 |
| GDSP, first request as in the paper | 63.23 | +1.5 [+1.1, +2.0] | 101 of 105 | +2.8 | 63.23 | 66.28 |
| GDSF | 64.20 |  |  |  | 64.20 | 67.14 |
| rule of the main study, 8 objects | 65.69 | -2.3 [-2.9, -1.8] | 19 of 105 | +43.6 | 65.69 | 68.61 |
| S3-FIFO | 65.88 | -2.6 [-3.4, -1.9] | 25 of 105 | +34.1 | 65.88 | 68.73 |
| ARC | 65.95 | -2.7 [-3.6, -1.9] | 22 of 105 | +34.7 | 65.95 | 69.27 |
| SIEVE | 67.70 | -5.5 [-6.7, -4.3] | 6 of 105 | +99.6 | 67.70 | 71.60 |
| LRU | 69.54 | -8.3 [-10.1, -6.8] | 1 of 105 | +142.6 | 69.54 | 72.71 |

Average, interval and wins: CloudPhysics. No log dropped out.

## Blocks of 4 KB, reads and writes

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (97) | Alibaba (28) | Tencent block (28) | MSR Cambridge (9) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S3-FIFO | 69.07 | +3.2 [+2.7, +3.8] | 125 of 153 | +9.6 | 78.23 | 68.47 | 60.50 | 68.32 |
| **the program** | 69.49 | +2.6 [+2.0, +3.5] | 136 of 153 | +3.5 | 78.40 | 69.28 | 60.79 | 68.18 |
| control, best of 40 settings | 69.86 | +2.1 [+1.6, +2.7] | 137 of 153 | +2.1 | 78.62 | 69.88 | 61.07 | 68.43 |
| ARC | 69.90 | +2.1 [+1.6, +2.5] | 138 of 153 | +14.0 | 78.16 | 69.70 | 61.84 | 68.39 |
| GDSP, first request as in the paper | 70.00 | +1.9 [+1.4, +2.5] | 132 of 153 | +2.6 | 78.65 | 69.99 | 61.34 | 68.21 |
| rule of the main study, 8 objects | 70.38 | +1.4 [+1.0, +1.9] | 137 of 153 | +2.0 | 78.95 | 70.42 | 61.76 | 68.16 |
| GDSF | 71.37 |  |  |  | 79.51 | 71.60 | 62.99 | 68.80 |
| LRU | 72.37 | -1.4 [-1.8, -1.0] | 9 of 153 | +17.3 | 80.23 | 72.59 | 64.28 | 69.64 |
| SIEVE | 72.71 | -1.9 [-3.0, -0.9] | 58 of 153 | +36.7 | 80.66 | 73.49 | 63.99 | 70.99 |

Average, interval and wins: CloudPhysics, Alibaba, Tencent block, each with the same weight. Left out: 13 logs with 95% first-time requests.

## The rule from the PolicySmith paper

*Not in the plan.* On the logs of the third test this rule had far more misses than GDSF, on the reads of the new volumes fewer. So we replayed it on the same logs without the writes. Fewer misses than GDSF in percent [95% interval]:

| logs | number | average | systems won | worst system, % more misses | CloudPhysics | Alibaba | Tencent block |
|---|---:|---:|---:|---:|---:|---:|---:|
| logs of the third test, reads and writes | 57 | -7.2 [-11.2, -3.4] | 17 of 57 | +64 | -2.2 [-5.5, +0.9] | -5.4 [-15.5, +1.9] | -17.3 [-24.8, -9.2] |
| the same logs, only reads | 57 | +3.6 [+1.3, +5.9] | 46 of 57 | +73 | +3.1 [+1.0, +5.3] | +2.9 [-2.1, +8.1] | +4.9 [+0.0, +9.7] |
| logs of the first three tests, only reads | 104 | +4.0 [+1.8, +6.1] | 85 of 104 | +73 | +4.2 [+2.8, +5.5] | +2.9 [-2.1, +8.1] | +4.9 [+0.0, +9.7] |
| the CloudPhysics machines among them, reads and writes | 86 |  | 37 of 86 | +64 | -1.7 [-3.6, +0.2] |  |  |
| new volumes, only reads (part A) | 74 | +3.2 [+0.9, +5.5] | 47 of 74 | +40 |  | +0.4 [-3.0, +3.3] | +6.0 [+2.5, +9.2] |

The program against this rule, fewer misses in percent:

| logs | number | average | systems won | worst system, % more misses | CloudPhysics | Alibaba | Tencent block |
|---|---:|---:|---:|---:|---:|---:|---:|
| logs of the third test, reads and writes | 57 | +10.5 [+7.0, +14.0] | 43 of 57 | +10 | +4.7 [+2.2, +7.6] | +10.3 [+2.1, +19.8] | +19.0 [+13.0, +23.5] |
| the same logs, only reads | 57 | +1.1 [-1.4, +4.2] | 24 of 57 | +11 | -0.7 [-2.2, +0.9] | +2.5 [-2.9, +8.1] | +2.0 [-3.3, +10.4] |
| logs of the first three tests, only reads | 104 | +0.9 [-1.6, +3.9] | 38 of 104 | +11 | -1.3 [-2.3, -0.3] | +2.5 [-2.9, +8.1] | +2.0 [-3.3, +10.4] |
| the CloudPhysics machines among them, reads and writes | 86 |  | 64 of 86 | +11 | +4.5 [+2.9, +6.3] |  |  |
| new volumes, only reads (part A) | 74 | +2.2 [-0.1, +4.7] | 41 of 74 | +21 |  | +4.3 [+1.4, +7.7] | +0.1 [-3.3, +3.9] |

## Predictions

| prediction | result | held |
|---|---:|---|
| 8. with reads only the program has fewer misses than GDSF in each of its three tests, intervals above zero | +3.3 [+2.2, +4.6]; +3.1 [+2.1, +4.3]; +4.7 [+3.4, +6.3] | yes |
| 9. the rule of the main study has no fewer misses than GDSF: with reads only | -1.1 [-2.2, -0.2] | yes |
| ... with true lengths | -1.6 [-2.6, -0.7] | yes |
| ... in blocks | +0.6 [+0.0, +1.3] | **no** |
| 10. true lengths change the program's lead on CloudPhysics by at most half a point | +2.8 [+2.2, +3.6] as tested, +2.8 [+2.1, +3.5] so | yes |
| 11. with blocks the program has fewer misses than GDSF and LRU | 69.49; GDSF 71.37, LRU 72.37 | yes |
| ... but not than the better one of S3-FIFO and ARC | S3-FIFO 69.07, ARC 69.90 | yes |
