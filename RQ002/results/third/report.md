# Third test: disk logs that nobody here had opened

Written by `python -m rq2.third`. Plan and predictions: docs/THIRD_TEST.md, committed before the logs were downloaded. Object miss ratios in percent.
Average, interval and wins refer to CloudPhysics, Alibaba and Tencent, each with the same weight.

## Verdict

| condition | result | met |
|---|---:|---|
| fewer misses than GDSF, interval above zero | +4.1 [+3.4, +4.9] % | yes |
| byte miss ratio, average of all five sources, at most 1 point above GDSF | -1.57 points | yes |
| miss ratio of no source more than 2 points above GDSF | worst: Meta storage +0.26 points | yes |

| source | systems | program | GDSF | fewer misses, % | systems won | best established policy here | fewer misses of the program than that, % |
|---|---:|---:|---:|---:|---:|---|---:|
| CloudPhysics | 45 | 64.89 | 66.63 | +2.6 [+1.5, +4.1] | 43 of 45 | GDSF | +2.6 |
| Alibaba | 30 | 40.55 | 42.95 | +5.6 [+4.2, +7.2] | 30 of 30 | GDSF | +5.6 |
| Tencent block | 29 | 38.24 | 40.21 | +4.9 [+3.7, +6.3] | 28 of 29 | GDSF-footprint | +4.9 |
| MSR Cambridge | 11 | 65.60 | 66.71 | +1.7 | 11 of 11 | GDSF-footprint | +1.6 |
| Meta storage | 5 | 52.50 | 52.25 | -0.5 | 0 of 5 | Size-adjusted LRU | -0.9 |

On the three deciding sources together the best established policy is GDSF; the program has +4.1 [+3.4, +4.9] % fewer misses than it.

Largest loss of the program on one system: 0.8% more misses, cloudphysics-01.

![By source](by-source.png)

## All policies

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (45) | Alibaba (30) | Tencent block (29) | MSR Cambridge (11) | Meta storage (5) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 47.89 | +4.1 [+3.4, +4.9] | 101 of 104 | +0.8 | 64.89 | 40.55 | 38.24 | 65.60 | 52.50 |
| simpler program 1 | 48.08 | +3.7 [+3.0, +4.5] | 98 of 104 | +1.0 | 65.00 | 40.90 | 38.35 | 65.40 | 52.57 |
| control, best of 40 settings | 48.57 | +2.7 [+2.2, +3.4] | 98 of 104 | +6.3 | 65.55 | 41.09 | 39.05 | 65.92 | 52.49 |
| GDSP, first request as in the paper | 48.90 | +2.1 [+1.6, +2.6] | 94 of 104 | +1.2 | 65.76 | 41.73 | 39.22 | 65.89 | 52.62 |
| rule of the main study, 64 objects | 49.44 | +1.0 [+0.6, +1.4] | 67 of 104 | +11.1 | 66.87 | 42.12 | 39.33 | 66.69 | 51.88 |
| rule of the main study, 32 objects | 49.67 | +0.5 [+0.1, +0.9] | 59 of 104 | +17.8 | 67.06 | 42.38 | 39.57 | 67.03 | 51.90 |
| GDSF | 49.93 |  |  |  | 66.63 | 42.95 | 40.21 | 66.71 | 52.25 |
| GDSF-footprint | 49.93 | -0.0 [-0.0, +0.0] | 35 of 104 | +0.1 | 66.63 | 42.95 | 40.21 | 66.70 | 52.25 |
| rule of the main study, 8 objects | 50.89 | -1.9 [-2.7, -1.2] | 37 of 104 | +60.3 | 68.13 | 43.78 | 40.75 | 68.45 | 52.04 |
| LRU-SP | 51.78 | -3.7 [-4.6, -2.9] | 11 of 104 | +66.4 | 68.83 | 44.95 | 41.57 | 69.00 | 52.14 |
| S3-FIFO | 52.02 | -4.2 [-5.5, -3.0] | 28 of 104 | +47.4 | 68.95 | 44.95 | 42.16 | 69.31 | 54.46 |
| ARC | 52.28 | -4.7 [-6.0, -3.5] | 24 of 104 | +53.1 | 68.95 | 45.38 | 42.51 | 69.90 | 53.44 |
| Frequency per byte | 52.32 | -4.8 [-6.0, -3.7] | 11 of 104 | +69.0 | 68.87 | 45.62 | 42.47 | 68.21 | 52.67 |
| Size-adjusted LRU | 52.53 | -5.2 [-6.4, -4.2] | 5 of 104 | +84.7 | 69.67 | 45.65 | 42.28 | 70.02 | 52.03 |
| Hyperbolic-size | 52.79 | -5.7 [-6.9, -4.7] | 3 of 104 | +89.4 | 69.71 | 46.06 | 42.60 | 69.87 | 52.19 |
| LRU-2, no history | 53.67 | -7.5 [-9.1, -6.0] | 2 of 104 | +119.7 | 70.66 | 47.03 | 43.31 | 71.66 | 54.37 |
| SIEVE | 53.81 | -7.8 [-9.7, -6.1] | 4 of 104 | +118.5 | 71.04 | 46.85 | 43.54 | 71.16 | 53.53 |
| CLOCK | 54.99 | -10.1 [-12.3, -8.3] | 2 of 104 | +166.6 | 71.62 | 48.91 | 44.45 | 72.65 | 52.46 |
| Hyperbolic | 55.27 | -10.7 [-12.9, -8.8] | 3 of 104 | +181.6 | 71.81 | 49.25 | 44.76 | 72.72 | 52.57 |
| LRU | 55.32 | -10.8 [-13.0, -8.8] | 2 of 104 | +175.7 | 71.84 | 49.26 | 44.86 | 72.94 | 52.22 |
| Sampled LRU | 55.34 | -10.8 [-13.1, -8.9] | 3 of 104 | +180.9 | 71.87 | 49.32 | 44.84 | 72.92 | 52.26 |
| PolicySmith's printed rule | 56.66 | -13.5 [-18.6, -9.1] | 23 of 104 | +194.7 | 68.10 | 52.42 | 49.47 | 67.73 | 70.09 |
| Random | 57.04 | -14.2 [-17.0, -11.9] | 2 of 104 | +218.6 | 72.93 | 51.39 | 46.80 | 73.48 | 53.37 |
| FIFO | 57.05 | -14.3 [-17.1, -11.9] | 2 of 104 | +227.6 | 72.86 | 51.42 | 46.86 | 73.90 | 52.41 |
| LFU | 64.47 | -29.1 [-35.8, -23.4] | 3 of 104 | +229.6 | 74.99 | 61.44 | 56.98 | 74.61 | 75.52 |

Byte miss ratio, average of the three: **the program** 69.78, control, best of 40 settings 69.91, GDSP, first request as in the paper 68.43, GDSF 72.26, S3-FIFO 66.07, ARC 66.67, LRU 69.77.

## LLM-guided search against genetic programming, finalists of single runs

The three sources together:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -2.24 | fewer misses | [-2.65, -1.87] | [-2.76, -1.76] | [-2.90, -1.63] | 20-0 | 1.9e-06 | 1.9e-06 | 1.00 | 6.6e-08 |

CloudPhysics:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.36 | fewer misses | [-1.65, -1.10] | [-2.12, -0.80] | [-2.19, -0.75] | 20-0 | 1.9e-06 | 1.9e-06 | 1.00 | 6.6e-08 |

Alibaba:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -3.49 | fewer misses | [-4.05, -2.96] | [-4.54, -2.62] | [-4.72, -2.48] | 20-0 | 1.9e-06 | 1.9e-06 | 1.00 | 6.6e-08 |

Tencent block:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -2.38 | fewer misses | [-2.89, -1.92] | [-3.54, -1.12] | [-3.66, -1.01] | 20-0 | 1.9e-06 | 1.9e-06 | 1.00 | 6.6e-08 |

## Predictions

| prediction | result | held |
|---|---:|---|
| 1 to 6% fewer misses than GDSF, interval above zero | +4.1 [+3.4, +4.9] | yes |
| fewer misses than GDSF on each of the three sources | CloudPhysics +2.6, Alibaba +5.6, Tencent block +4.9 | yes |
| wins on at least 80% of the systems | 101 of 104 | yes |
| byte miss ratio at most 1 point above GDSF | -1.57 points | yes |
| no source more than 2 points above GDSF | worst: Meta storage +0.26 points | yes |
| 0.3 to 3% fewer misses than GDSP, interval above zero | +2.1 [+1.7, +2.5] | yes |
| less than 1.5% from the control, and ahead | +1.4 [+1.1, +1.8] | yes |
| guided finalists 0.5 to 3% fewer misses than genetic programming | +2.24 | yes |
| ... in at least 18 of 20 pairs | 20 of 20 | yes |
| ... interval over runs and systems excludes zero | +1.63 to +2.90 | yes |
| the main study's rule has more misses than GDSF with 8 objects | -1.9 [-2.7, -1.2] | yes |
| ... and is within 2% of it with 64 | +1.0 [+0.6, +1.4] | yes |
| on Alibaba or Tencent an established policy beats GDSF by more than 1% | Alibaba: GDSF +0.0, Tencent block: GDSF-footprint +0.0 | **no** |

## Logs left out

| log | reason |
|---|---|
| cloudphysics-64 | 99.5% of the measured reads are first-time reads |
| tencentblock-25641 | only 436446 reads in 436446 lines |
| msr-proj_1 | 96.0% of the measured reads are first-time reads |
| msr-proj_2 | 99.7% of the measured reads are first-time reads |
| msr-usr_1 | 96.7% of the measured reads are first-time reads |
