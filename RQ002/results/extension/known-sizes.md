# The Meta CDN logs without the requests whose size is unknown

Written by `python scripts/unknown_sizes.py` after all tests. The published binary logs give objects of unknown size (-1 in the original text) a size of
4,294,967,295 bytes. The test took that at its word. Here these requests are left out, and the cache sizes are computed anew.

Requests for a part of a file still count as requests for the whole file here, as in the test. So the byte miss ratios mean little even in this report.
`partial-requests.md` shows other readings.

| log | requests of unknown size | objects of unknown size | their share of the bytes of all objects | cache sizes in the test, GB | cache sizes here, GB |
|---|---:|---:|---:|---:|---:|
| metacdn-reag | 0.75% | 0.32% | 95% | 27.3 / 136.3 / 272.7 | 2.0 / 10.0 / 20.1 |
| metacdn-rnha | 0.94% | 0.35% | 96% | 47.7 / 238.6 / 477.1 | 2.7 / 13.5 / 27.0 |
| metacdn-rprn | 0.78% | 0.38% | 96% | 49.9 / 249.6 / 499.2 | 2.5 / 12.3 / 24.6 |

The first million records of every binary log, looked up in the original text log (same second, same object, same size in 32 bits):

| log | records | without a row in the text | 4,294,967,295 bytes | of these -1 in the text |
|---|---:|---:|---:|---:|
| metacdn-reag | 1,000,000 | 0 | 4,308 | 4,308 |
| metacdn-rnha | 1,000,000 | 0 | 6,519 | 6,519 |
| metacdn-rprn | 1,000,000 | 0 | 7,808 | 7,808 |

## The policies on the three logs

Miss ratios in percent, means of three logs and three cache sizes.

| policy | objects, as tested | bytes, as tested | objects, corrected | bytes, corrected | fewer misses than GDSF, corrected, % |
|---|---:|---:|---:|---:|---:|
| best LLM-guided run | 47.70 | 31.81 | 53.54 | 33.62 | +1.0 |
| **the program** | 47.77 | 30.75 | 53.61 | 31.60 | +0.8 |
| control, best of 40 settings | 47.78 | 30.30 | 53.62 | 29.53 | +0.8 |
| GDSF | 47.88 | 32.00 | 54.06 | 36.14 |  |
| best program of genetic programming | 47.93 | 32.18 | 54.16 | 36.30 | -0.2 |
| GDSP, first request as in the paper | 48.05 | 29.23 | 54.29 | 16.79 | -0.4 |
| rule of the main study, 64 objects | 51.95 | 25.01 | 54.76 | 13.29 | -1.3 |
| rule of the main study, 32 objects | 53.38 | 25.04 | 55.51 | 12.92 | -2.7 |
| rule of the main study, 8 objects | 56.16 | 25.14 | 57.48 | 12.73 | -6.3 |
| LRU | 59.84 | 24.19 | 60.68 | 10.76 | -12.2 |
| ARC | 60.00 | 24.24 | 61.28 | 10.72 | -13.3 |
| SIEVE | 60.29 | 24.43 | 61.44 | 10.75 | -13.7 |
| S3-FIFO | 60.07 | 24.85 | 61.66 | 10.90 | -14.1 |

## The conditions of the plan that use these logs

Against GDSF. Twitter, CloudPhysics and Tencent photo as in the test.

| policy | byte miss ratio, average of all four sources, points: as tested | corrected | worst source, object miss ratio, points: as tested | corrected | fewer misses over all four sources, %: as tested | corrected |
|---|---:|---:|---:|---:|---:|---:|
| **the program** | -1.43 | -2.26 | Meta CDN -0.11 | Meta CDN -0.45 | +1.9 [+1.5, +2.3] | +2.0 [+1.6, +2.3] |
| rule of the main study, 8 objects | -3.27 | -7.40 | Meta CDN +8.28 | Meta CDN +3.42 | -4.3 [-5.1, -3.5] | -2.1 [-2.7, -1.5] |
| rule of the main study, 32 objects | -3.37 | -7.43 | Meta CDN +5.51 | Meta CDN +1.45 | -1.6 [-2.1, -1.0] | +0.2 [-0.2, +0.6] |
| rule of the main study, 64 objects | -3.28 | -7.24 | Meta CDN +4.07 | Meta CDN +0.70 | -0.7 [-1.1, -0.3] | +0.7 [+0.4, +1.0] |
