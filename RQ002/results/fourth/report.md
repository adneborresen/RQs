# Fourth test: only the reads of disk logs

Written by `python -m rq2.fourth`. Plan and predictions: docs/FOURTH_TEST.md, committed before the volumes were drawn. Object miss ratios in percent, one sampling seed.
Averages give Alibaba and Tencent the same weight. Nobody here had opened any of these volumes.

## Verdict

| condition | result | met |
|---|---:|---|
| fewer misses than GDSF, interval above zero | +5.4 [+4.5, +6.4] % | yes |
| byte miss ratio at most 1 point above GDSF | -2.31 points | yes |
| miss ratio of neither source more than 2 points above GDSF | worst: Alibaba -2.91 points | yes |

| source | volumes | program | GDSF | fewer misses, % | volumes won | best established policy here | fewer misses of the program than that, % |
|---|---:|---:|---:|---:|---:|---|---:|
| Alibaba | 38 | 59.23 | 62.14 | +4.7 [+3.5, +6.0] | 38 of 38 | GDSF | +4.7 [+3.5, +6.0] |
| Tencent block | 36 | 61.79 | 65.80 | +6.1 [+4.7, +7.7] | 34 of 36 | GDSF-footprint | +6.0 [+4.6, +7.6] |

On both sources together the best established policy is GDSF-footprint; the program has +5.4 [+4.5, +6.4] % fewer misses than it.

Largest loss of the program on one volume: 0.5% more misses, tencentblock-16739.

![By source](by-source.png)

## All policies

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Alibaba (38) | Tencent block (36) |
|---|---:|---:|---:|---:|---:|---:|
| simpler program 1 | 60.48 | +5.5 [+4.5, +6.5] | 73 of 74 | +0.4 | 59.23 | 61.74 |
| **the program** | 60.51 | +5.4 [+4.5, +6.4] | 72 of 74 | +0.5 | 59.23 | 61.79 |
| PolicySmith's printed rule | 61.90 | +3.2 [+0.9, +5.5] | 47 of 74 | +39.5 | 61.92 | 61.88 |
| control, best of 40 settings | 61.91 | +3.2 [+2.6, +3.9] | 67 of 74 | +4.1 | 60.55 | 63.28 |
| GDSP, first request as in the paper | 61.98 | +3.1 [+2.4, +3.9] | 67 of 74 | +12.2 | 60.68 | 63.28 |
| rule of the main study, 64 objects | 63.70 | +0.4 [-0.2, +1.0] | 39 of 74 | +13.5 | 62.63 | 64.78 |
| GDSF-footprint | 63.95 | +0.0 [-0.0, +0.1] | 20 of 74 | +1.6 | 62.15 | 65.75 |
| GDSF | 63.97 |  |  |  | 62.14 | 65.80 |
| rule of the main study, 32 objects | 64.25 | -0.4 [-1.2, +0.3] | 29 of 74 | +23.0 | 63.31 | 65.18 |
| Frequency per byte | 66.19 | -3.5 [-5.4, -1.8] | 26 of 74 | +54.3 | 65.36 | 67.02 |
| rule of the main study, 8 objects | 66.86 | -4.5 [-6.4, -3.0] | 9 of 74 | +58.1 | 66.35 | 67.38 |
| S3-FIFO | 67.33 | -5.2 [-8.0, -3.0] | 21 of 74 | +87.8 | 67.04 | 67.61 |
| LRU-SP | 68.05 | -6.4 [-8.4, -4.7] | 5 of 74 | +60.9 | 67.38 | 68.73 |
| ARC | 68.66 | -7.3 [-10.3, -5.0] | 16 of 74 | +89.3 | 67.92 | 69.41 |
| Hyperbolic-size | 69.89 | -9.3 [-11.9, -7.1] | 2 of 74 | +69.0 | 69.45 | 70.33 |
| Size-adjusted LRU | 70.18 | -9.7 [-12.4, -7.5] | 2 of 74 | +71.1 | 69.73 | 70.63 |
| LRU-2, no history | 70.77 | -10.6 [-14.3, -7.7] | 11 of 74 | +114.0 | 70.79 | 70.76 |
| SIEVE | 70.89 | -10.8 [-14.4, -7.7] | 13 of 74 | +116.9 | 71.16 | 70.62 |
| LFU | 72.38 | -13.2 [-17.5, -9.5] | 12 of 74 | +116.8 | 72.89 | 71.87 |
| CLOCK | 74.55 | -16.5 [-21.3, -12.6] | 3 of 74 | +134.7 | 75.49 | 73.61 |
| Hyperbolic | 74.78 | -16.9 [-21.8, -12.9] | 3 of 74 | +134.9 | 75.99 | 73.57 |
| Sampled LRU | 75.13 | -17.4 [-22.5, -13.3] | 3 of 74 | +136.3 | 76.32 | 73.94 |
| LRU | 75.17 | -17.5 [-22.6, -13.4] | 3 of 74 | +137.0 | 76.29 | 74.05 |
| Random | 75.91 | -18.7 [-24.1, -14.2] | 3 of 74 | +158.0 | 77.91 | 73.91 |
| FIFO | 76.35 | -19.4 [-25.0, -14.8] | 1 of 74 | +153.8 | 78.10 | 74.59 |

Byte miss ratio, average of the two: **the program** 72.04, control, best of 40 settings 72.50, GDSP, first request as in the paper 70.60, GDSF 74.36, S3-FIFO 68.80, ARC 69.97, LRU 75.91.

## LLM-guided search against genetic programming, finalists of single runs

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.95 | fewer misses | [-2.63, -1.34] | [-2.42, -1.53] | [-2.77, -1.23] | 20-0 | 1.9e-06 | 1.9e-06 | 0.97 | 2.9e-07 |

## Predictions

| prediction | result | held |
|---|---:|---|
| 1. 1 to 5% fewer misses than GDSF, interval above zero | +5.4 [+4.5, +6.4] | **no** |
| ... fewer on both sources | Alibaba +4.7 [+3.5, +6.0], Tencent block +6.1 [+4.7, +7.7] | yes |
| ... and wins on at least 75% of the volumes | 72 of 74 | yes |
| 2. a smaller lead than on the same two sources in the third test | +5.4 here, +5.3 there | **no** |
| 3. byte miss ratio at most 1 point above GDSF | -2.31 points | yes |
| ... neither source more than 2 points above GDSF | worst: Alibaba -2.91 points | yes |
| 4. 0 to 3% fewer misses than GDSP, interval above zero | +2.4 [+1.8, +3.0] | yes |
| 5. less than 1.5% from the control, and ahead | +2.3 [+1.8, +2.8] | **no** |
| 6. guided finalists 0.5 to 3% fewer misses than genetic programming | +1.95 | yes |
| ... in at least 18 of 20 pairs | 20 of 20 | yes |
| 7. the main study's rule has more misses than GDSF with 8 objects | -4.5 [-6.4, -3.0] | yes |
| ... and is within 2% of it with 64 | +0.4 [-0.2, +1.0] | yes |

## Volumes left out

| log | reason |
|---|---|
| alibaba-225 | only 348,240 reads in 60,000,000 requests |
| alibaba-740 | only 5 reads in 60,000,000 requests |
| tencentblock-6434 | only 464,087 reads in 2,967,983 requests |
| tencentblock-7255 | only 119,602 reads in 21,537,936 requests |
| tencentblock-12825 | only 442,424 reads in 1,536,181 requests |
| tencentblock-19873 | only 246,458 reads in 3,868,831 requests |
