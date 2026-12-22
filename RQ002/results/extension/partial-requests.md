# The Meta CDN logs: requests for parts of files, and sizes that come later

Written by `python scripts/partial_requests.py` after all tests. It decides nothing. The original text logs say which bytes of a file a request asks for. The published
binary files do not, so the test charged the whole file each time and took a later request for another part for a hit. The text rows were compared with the replayed
requests: same objects in the same order, same sizes. (The binary files lack the very first row and all rows of size 0.)

## The logs

Files of unknown size are left out of this table. A piece has 1 MB.

| log | requests | for less than the whole file | their share of the bytes that the replay counts | TB counted for them / TB they ask for | repeated requests that touch a piece nobody had asked for | requests that start behind the end of the file |
|---|---:|---:|---:|---:|---:|---:|
| metacdn-reag | 5,000,000 | 11.9% | 96.4% | 36.66 / 1.21 | 3.0% | 0.7% |
| metacdn-rnha | 5,000,000 | 22.6% | 97.8% | 40.80 / 1.46 | 10.3% | 0.7% |
| metacdn-rprn | 5,000,000 | 16.5% | 92.2% | 23.06 / 0.98 | 5.0% | 1.1% |

Files without a size at their first request:

| log | files | with a size in a later request | requests left out in known-sizes.md that carry a size themselves |
|---|---:|---:|---:|
| metacdn-reag | 5,560 | 56.5% | 40.3% |
| metacdn-rnha | 9,978 | 61.4% | 43.4% |
| metacdn-rprn | 9,457 | 57.4% | 38.6% |

Cache sizes in GB:

| log | whole files, as in known-sizes.md | every part an object of its own | pieces of 1 MB | whole files, sizes from later requests |
|---|---:|---:|---:|---:|
| metacdn-reag | 2.0 / 10.0 / 20.1 | 1.6 / 8.1 / 16.1 | 1.5 / 7.7 / 15.5 | 2.0 / 10.1 / 20.2 |
| metacdn-rnha | 2.7 / 13.5 / 27.0 | 1.9 / 9.6 / 19.1 | 1.9 / 9.3 / 18.6 | 2.7 / 13.6 / 27.3 |
| metacdn-rprn | 2.5 / 12.3 / 24.6 | 1.5 / 7.7 / 15.5 | 1.5 / 7.5 / 15.1 | 2.5 / 12.4 / 24.7 |

## Whole files, as in known-sizes.md

Miss ratios in percent, means of three logs and three cache sizes.

| policy | objects | fewer misses than GDSF, % | bytes | missed bytes, LRU = 1 |
|---|---:|---:|---:|---:|
| **the program** | 53.61 | +0.8 | 31.60 | 2.94 |
| control, best of 40 settings | 53.62 | +0.8 | 29.53 | 2.75 |
| GDSF | 54.06 |  | 36.14 | 3.36 |
| GDSP, first request as in the paper | 54.29 | -0.4 | 16.79 | 1.56 |
| rule of the main study, 64 objects | 54.76 | -1.3 | 13.29 | 1.24 |
| rule of the main study, 32 objects | 55.51 | -2.7 | 12.92 | 1.20 |
| rule of the main study, 8 objects | 57.48 | -6.3 | 12.73 | 1.18 |
| LRU | 60.68 | -12.2 | 10.76 | 1.00 |
| ARC | 61.28 | -13.3 | 10.72 | 1.00 |
| SIEVE | 61.44 | -13.7 | 10.75 | 1.00 |
| S3-FIFO | 61.66 | -14.1 | 10.90 | 1.01 |

## Every part an object of its own

Miss ratios in percent, means of three logs and three cache sizes.

| policy | objects | fewer misses than GDSF, % | bytes | missed bytes, LRU = 1 |
|---|---:|---:|---:|---:|
| **the program** | 63.45 | +0.8 | 73.28 | 1.06 |
| control, best of 40 settings | 63.53 | +0.7 | 72.64 | 1.05 |
| GDSP, first request as in the paper | 63.74 | +0.3 | 71.96 | 1.04 |
| GDSF | 63.95 |  | 75.02 | 1.09 |
| rule of the main study, 64 objects | 64.24 | -0.5 | 70.78 | 1.02 |
| rule of the main study, 32 objects | 64.80 | -1.3 | 70.24 | 1.02 |
| rule of the main study, 8 objects | 66.58 | -4.1 | 70.05 | 1.01 |
| ARC | 69.65 | -8.9 | 68.22 | 0.99 |
| S3-FIFO | 69.70 | -9.0 | 69.17 | 1.00 |
| SIEVE | 69.87 | -9.3 | 69.28 | 1.00 |
| LRU | 70.09 | -9.6 | 69.14 | 1.00 |

## Pieces of 1 MB

Miss ratios in percent, means of three logs and three cache sizes. Every piece counts as one request.

| policy | objects | fewer misses than GDSF, % | bytes | missed bytes, LRU = 1 |
|---|---:|---:|---:|---:|
| **the program** | 60.94 | +1.1 | 62.47 | 1.01 |
| control, best of 40 settings | 61.02 | +0.9 | 62.21 | 1.00 |
| rule of the main study, 64 objects | 61.21 | +0.6 | 62.15 | 1.00 |
| GDSP, first request as in the paper | 61.27 | +0.5 | 62.29 | 1.00 |
| rule of the main study, 32 objects | 61.49 | +0.2 | 61.98 | 1.00 |
| GDSF | 61.59 |  | 63.94 | 1.03 |
| rule of the main study, 8 objects | 62.63 | -1.7 | 62.18 | 1.00 |
| ARC | 64.66 | -5.0 | 61.53 | 0.99 |
| LRU | 65.01 | -5.5 | 62.07 | 1.00 |
| S3-FIFO | 65.28 | -6.0 | 63.01 | 1.02 |
| SIEVE | 65.69 | -6.7 | 63.64 | 1.03 |

## Whole files, sizes from later requests

Miss ratios in percent, means of three logs and three cache sizes.

| policy | objects | fewer misses than GDSF, % | bytes | missed bytes, LRU = 1 |
|---|---:|---:|---:|---:|
| **the program** | 53.35 | +0.8 | 31.61 | 2.93 |
| control, best of 40 settings | 53.36 | +0.8 | 29.54 | 2.74 |
| GDSF | 53.80 |  | 35.79 | 3.32 |
| GDSP, first request as in the paper | 54.03 | -0.4 | 16.82 | 1.56 |
| rule of the main study, 64 objects | 54.49 | -1.3 | 13.27 | 1.23 |
| rule of the main study, 32 objects | 55.24 | -2.7 | 12.91 | 1.20 |
| rule of the main study, 8 objects | 57.20 | -6.3 | 12.75 | 1.18 |
| LRU | 60.39 | -12.2 | 10.78 | 1.00 |
| ARC | 60.99 | -13.4 | 10.76 | 1.00 |
| SIEVE | 61.15 | -13.7 | 10.80 | 1.00 |
| S3-FIFO | 61.37 | -14.1 | 10.94 | 1.01 |

## The conditions of the plan that use these logs

In points. Bytes: average of all four sources; Twitter, CloudPhysics and Tencent photo as in the test. The plan allows 1 point more than GDSF there, and 2 points on a single
source. GDSP was not the opponent; the column shows what the condition on bytes would say if it were.

| Meta CDN read as | program against GDSF, bytes | program against GDSP, bytes | program against GDSF on Meta CDN, objects | rule of the main study against GDSF on Meta CDN, objects: 8 per decision | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|
| whole files, as in known-sizes.md | -2.26 | +4.52 | -0.45 | +3.42 | +1.45 | +0.70 |
| every part an object of its own | -1.56 | +1.15 | -0.50 | +2.63 | +0.86 | +0.29 |
| pieces of 1 MB | -1.49 | +0.86 | -0.65 | +1.04 | -0.10 | -0.38 |
| whole files, sizes from later requests | -2.17 | +4.52 | -0.45 | +3.40 | +1.44 | +0.69 |
