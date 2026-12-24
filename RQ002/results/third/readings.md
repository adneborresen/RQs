# The third test with two other readings of the disk logs

Written by `python scripts/block_sizes.py` after the third test. It decides nothing. Object miss ratios in percent; average, interval and wins refer to
CloudPhysics, Alibaba and Tencent, each with the same weight. One sampling seed; the policies are those of the test.

## Address and length together name the object

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (45) | Alibaba (30) | Tencent block (29) | MSR Cambridge (11) | Meta storage (5) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 50.70 | +3.5 [+2.8, +4.3] | 102 of 104 | +0.8 | 64.89 | 44.05 | 43.17 | 65.60 | 87.50 |
| control, best of 40 settings | 51.29 | +2.4 [+1.8, +3.1] | 99 of 104 | +5.3 | 65.55 | 44.53 | 43.79 | 65.92 | 87.47 |
| GDSP, first request as in the paper | 51.56 | +1.9 [+1.4, +2.5] | 95 of 104 | +0.7 | 65.76 | 44.97 | 43.94 | 65.89 | 87.50 |
| GDSF | 52.55 |  |  |  | 66.63 | 46.16 | 44.88 | 66.71 | 87.38 |
| S3-FIFO | 54.46 | -3.6 [-4.8, -2.6] | 34 of 104 | +47.4 | 68.95 | 48.30 | 46.13 | 69.31 | 88.89 |
| ARC | 54.60 | -3.9 [-5.1, -2.8] | 28 of 104 | +53.1 | 68.95 | 48.45 | 46.40 | 69.90 | 88.06 |
| SIEVE | 56.26 | -7.0 [-8.8, -5.5] | 6 of 104 | +118.5 | 71.04 | 49.97 | 47.75 | 71.16 | 88.36 |
| LRU | 57.74 | -9.9 [-12.0, -8.0] | 2 of 104 | +175.7 | 71.84 | 52.18 | 49.20 | 72.94 | 87.50 |

## Every object has 4,096 bytes

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (45) | Alibaba (30) | Tencent block (29) | MSR Cambridge (11) | Meta storage (5) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S3-FIFO | 52.52 | +3.2 [+2.5, +3.9] | 92 of 104 | +6.4 | 70.39 | 46.75 | 40.43 | 73.33 | 54.54 |
| **the program** | 52.72 | +2.9 [+2.3, +3.5] | 100 of 104 | +1.7 | 70.72 | 47.32 | 40.10 | 72.75 | 53.31 |
| ARC | 52.85 | +2.6 [+2.0, +3.3] | 86 of 104 | +4.7 | 70.58 | 47.37 | 40.61 | 73.82 | 52.52 |
| control, best of 40 settings | 52.91 | +2.5 [+2.0, +3.1] | 100 of 104 | +0.9 | 70.87 | 47.56 | 40.29 | 73.14 | 53.27 |
| GDSP, first request as in the paper | 53.19 | +2.0 [+1.5, +2.5] | 99 of 104 | +1.1 | 70.95 | 48.00 | 40.61 | 72.61 | 53.52 |
| GDSF | 54.26 |  |  |  | 72.02 | 49.27 | 41.49 | 74.73 | 52.77 |
| LRU | 54.92 | -1.2 [-1.7, -0.8] | 18 of 104 | +14.0 | 72.82 | 49.82 | 42.11 | 75.78 | 52.27 |
| SIEVE | 56.30 | -3.8 [-6.0, -2.0] | 35 of 104 | +96.8 | 73.22 | 53.11 | 42.57 | 74.96 | 53.50 |
