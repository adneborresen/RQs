# Reads and writes share the cache, but only the misses of reads count

Written by `python scripts/read_misses.py`. Plan and predictions: docs/FOURTH_TEST.md, part C. It decides nothing. The first 5 million requests of each log; object miss ratios in
percent, averages with the same weight for every source. The second simulator replays; its misses of all requests are the stored ones of the first three tests in all
1,680 cases that can be compared.

## The 80 new volumes: misses of all requests

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (20) | Tencent block (33) |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | 48.67 | +6.0 [+4.8, +7.3] | 51 of 53 | +0.3 | 49.41 | 47.93 |
| control, best of 40 settings | 49.81 | +3.8 [+2.9, +4.7] | 49 of 53 | +1.3 | 50.46 | 49.16 |
| GDSP, first request as in the paper | 50.22 | +3.0 [+1.9, +4.0] | 46 of 53 | +10.2 | 51.04 | 49.40 |
| GDSF | 51.75 |  |  |  | 52.51 | 50.99 |
| LRU | 62.16 | -20.1 [-26.1, -15.5] | 0 of 53 | +127.2 | 63.88 | 60.45 |

## The 80 new volumes: misses of reads

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (20) | Tencent block (33) |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | 61.60 | +6.5 [+4.7, +8.5] | 47 of 53 | +21.8 | 63.96 | 59.23 |
| control, best of 40 settings | 63.31 | +3.9 [+2.7, +5.4] | 44 of 53 | +39.7 | 65.52 | 61.09 |
| GDSP, first request as in the paper | 63.31 | +3.9 [+2.2, +5.9] | 38 of 53 | +9.7 | 65.72 | 60.90 |
| GDSF | 65.86 |  |  |  | 68.92 | 62.80 |
| LRU | 76.07 | -15.5 [-21.5, -10.9] | 0 of 53 | +262.6 | 80.59 | 71.55 |

Reads are 34% of the requests in the middle log. Left out for want of reads: 27 logs. Average, interval and wins: Alibaba, Tencent block.

## The disk logs of the earlier tests: misses of all requests

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (85) | Alibaba (9) | Tencent block (8) | MSR Cambridge (10) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 51.12 | +4.2 [+3.4, +5.1] | 99 of 102 | +0.8 | 65.58 | 48.59 | 39.18 | 70.97 |
| control, best of 40 settings | 52.09 | +2.4 [+1.5, +3.3] | 95 of 102 | +6.3 | 66.26 | 49.29 | 40.71 | 71.23 |
| GDSP, first request as in the paper | 52.35 | +1.9 [+1.4, +2.5] | 91 of 102 | +1.2 | 66.52 | 50.02 | 40.51 | 71.24 |
| GDSF | 53.37 |  |  |  | 67.45 | 51.41 | 41.25 | 72.14 |
| LRU | 61.48 | -15.2 [-18.3, -12.3] | 2 of 102 | +68.8 | 72.61 | 62.62 | 49.20 | 76.70 |

## The disk logs of the earlier tests: misses of reads

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (85) | Alibaba (9) | Tencent block (8) | MSR Cambridge (10) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 69.38 | +5.3 [+3.8, +6.9] | 94 of 102 | +5.4 | 82.52 | 63.58 | 62.03 | 84.71 |
| control, best of 40 settings | 70.92 | +3.2 [+1.9, +4.5] | 94 of 102 | +4.6 | 83.42 | 64.83 | 64.52 | 85.14 |
| GDSP, first request as in the paper | 71.07 | +3.0 [+1.4, +5.1] | 82 of 102 | +4.4 | 83.72 | 66.29 | 63.21 | 85.62 |
| GDSF | 73.26 |  |  |  | 84.81 | 69.12 | 65.86 | 85.91 |
| LRU | 83.79 | -14.4 [-19.8, -9.5] | 6 of 102 | +98.1 | 89.41 | 89.00 | 72.95 | 91.18 |

Reads are 54% of the requests in the middle log. Left out for want of reads: 63 logs. Average, interval and wins: CloudPhysics, Alibaba, Tencent block.

## Predictions

| prediction | result | held |
|---|---:|---|
| 12. on the new volumes the program has fewer read misses than GDSF, interval above zero | +6.5 [+4.7, +8.5] | yes |
| 13. the same on the old logs | +5.3 [+3.8, +6.9] | yes |
| 14. the lead is smaller for reads than for all requests of the same logs, in both groups | +6.5 against +6.0; +5.3 against +4.2 | **no** |
