# The fourth test on volumes that a reviewer drew

Written by `python scripts/reviewers_draw.py`. It decides nothing. Volumes and seeds: data/reviewers-draw.json.

The reviewer's own programs and ours agree on 795 of 795 results (volumes x cache sizes x five policies), and on the volumes that drop out.

## Whole reads, as in part A

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (12) | Tencent block (41) |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | 73.67 | +4.6 [+3.4, +5.9] | 50 of 53 | +1.5 | 71.06 | 76.27 |
| PolicySmith's printed rule | 73.74 | +4.5 [+2.6, +6.6] | 43 of 53 | +11.9 | 71.16 | 76.32 |
| control, best of 40 settings | 75.21 | +2.6 [+1.9, +3.4] | 50 of 53 | +1.5 | 72.88 | 77.54 |
| GDSP, first request as in the paper | 75.38 | +2.4 [+1.6, +3.2] | 50 of 53 | +2.6 | 73.21 | 77.55 |
| GDSF | 77.22 |  |  |  | 74.68 | 79.77 |
| rule of the main study, 8 objects | 80.56 | -4.3 [-6.6, -2.4] | 11 of 53 | +23.5 | 80.07 | 81.05 |
| S3-FIFO | 82.06 | -6.3 [-10.0, -3.0] | 20 of 53 | +39.3 | 82.70 | 81.42 |
| ARC | 83.05 | -7.6 [-11.5, -4.2] | 15 of 53 | +40.9 | 83.51 | 82.59 |
| SIEVE | 84.33 | -9.2 [-13.3, -5.6] | 14 of 53 | +41.4 | 84.82 | 83.84 |
| LRU | 87.75 | -13.6 [-19.1, -9.0] | 4 of 53 | +79.9 | 89.57 | 85.94 |

## Address and number of blocks together name the object

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (12) | Tencent block (40) |
|---|---:|---:|---:|---:|---:|---:|
| PolicySmith's printed rule | 73.92 | +4.5 [+2.6, +6.6] | 42 of 52 | +10.7 | 72.07 | 75.78 |
| **the program** | 74.17 | +4.2 [+3.0, +5.6] | 49 of 52 | +0.8 | 72.32 | 76.02 |
| control, best of 40 settings | 75.46 | +2.5 [+1.8, +3.3] | 48 of 52 | +0.4 | 73.57 | 77.34 |
| GDSP, first request as in the paper | 75.57 | +2.4 [+1.7, +3.2] | 49 of 52 | +0.2 | 73.78 | 77.36 |
| GDSF | 77.41 |  |  |  | 75.08 | 79.74 |
| rule of the main study, 8 objects | 80.55 | -4.1 [-6.2, -2.2] | 11 of 52 | +20.7 | 80.08 | 81.02 |
| S3-FIFO | 82.02 | -6.0 [-9.6, -2.9] | 19 of 52 | +39.3 | 82.81 | 81.24 |
| ARC | 82.85 | -7.0 [-10.9, -3.8] | 14 of 52 | +41.2 | 83.49 | 82.22 |
| SIEVE | 84.26 | -8.9 [-13.2, -5.1] | 13 of 52 | +41.9 | 85.01 | 83.52 |
| LRU | 87.38 | -12.9 [-18.1, -8.4] | 4 of 52 | +73.3 | 88.79 | 85.97 |

## Blocks of 4 KB, the first 5 million blocks read

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (9) | Tencent block (41) |
|---|---:|---:|---:|---:|---:|---:|
| S3-FIFO | 82.54 | +4.8 [+3.4, +6.5] | 49 of 50 | +0.9 | 88.03 | 77.05 |
| ARC | 83.75 | +3.5 [+2.3, +4.6] | 46 of 50 | +1.8 | 89.34 | 78.16 |
| PolicySmith's printed rule | 84.79 | +2.3 [-0.5, +4.9] | 32 of 50 | +24.1 | 88.73 | 80.86 |
| GDSP, first request as in the paper | 84.87 | +2.2 [+1.1, +3.5] | 45 of 50 | +0.8 | 90.35 | 79.40 |
| **the program** | 84.92 | +2.1 [+1.3, +3.1] | 45 of 50 | +2.4 | 90.73 | 79.12 |
| SIEVE | 84.98 | +2.0 [+0.9, +3.3] | 35 of 50 | +52.7 | 89.82 | 80.14 |
| control, best of 40 settings | 85.13 | +1.9 [+1.1, +2.8] | 42 of 50 | +0.3 | 90.90 | 79.35 |
| rule of the main study, 8 objects | 85.67 | +1.2 [+0.7, +1.8] | 40 of 50 | +0.9 | 91.54 | 79.79 |
| GDSF | 86.75 |  |  |  | 92.45 | 81.04 |
| LRU | 87.82 | -1.2 [-2.4, -0.4] | 8 of 50 | +23.6 | 93.84 | 81.80 |

## The program against single policies

Fewer misses in percent [95% interval].

| volumes | reading | GDSF | GDSP | control | PolicySmith's printed rule | S3-FIFO |
|---|---|---:|---:|---:|---:|---:|
| reviewer's draw | Whole reads, as in part A (53 volumes) | +4.6 [+3.4, +5.9] | +2.3 [+1.5, +3.2] | +2.1 [+1.3, +2.9] | +0.1 [-1.4, +1.7] | +10.2 [+6.5, +14.2] |
| reviewer's draw | Address and number of blocks together name the object (52 volumes) | +4.2 [+3.0, +5.6] | +1.9 [+1.2, +2.6] | +1.7 [+1.1, +2.4] | -0.3 [-1.7, +1.2] | +9.6 [+5.9, +13.6] |
| reviewer's draw | Blocks of 4 KB, the first 5 million blocks read (50 volumes) | +2.1 [+1.3, +3.1] | -0.1 [-0.6, +0.3] | +0.2 [+0.1, +0.4] | -0.2 [-2.2, +2.1] | -2.9 [-3.8, -2.1] |
| together with the fourth test | Whole reads, as in part A (127 volumes) | +4.9 [+4.2, +5.7] | +2.2 [+1.8, +2.7] | +2.1 [+1.7, +2.5] | +1.6 [+0.2, +3.1] | +9.7 [+7.8, +11.9] |
| together with the fourth test | Address and number of blocks together name the object (126 volumes) | +4.8 [+4.0, +5.6] | +2.0 [+1.6, +2.4] | +1.8 [+1.5, +2.2] | +1.2 [-0.2, +2.7] | +9.1 [+7.2, +11.1] |
| together with the fourth test | Blocks of 4 KB, the first 5 million blocks read (115 volumes) | +3.2 [+2.5, +3.9] | -0.6 [-1.0, -0.2] | +0.3 [+0.1, +0.5] | +0.3 [-1.2, +1.8] | -3.5 [-4.1, -2.8] |

## What we had expected

Written in the script before its first run.

| expected | result | held |
|---|---|---|
| 1. every count of the reviewer comes out again | 0 of 795 differ | yes |
| 2. in blocks S3-FIFO has fewer misses than the program, interval without zero | -2.9 [-3.8, -2.1] | yes |
| 3. in blocks the program has fewer misses than GDSF, interval above zero | +2.1 [+1.3, +3.1] | yes |
| 4. on whole reads the PolicySmith rule and the program are less than 5% apart | +0.1 [-1.4, +1.7] | yes |
