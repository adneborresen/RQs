# The rule printed in the PolicySmith paper on this study's test traffic

Written by `python scripts/policysmith.py` after both tests had been opened. It decides nothing. The rule is rebuilt from the
paper alone, its open points are listed in docs/RELATIVES.md. Percentiles are free of charge. Positive numbers: more misses.
Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: other numbers for this source, the same verdicts on both studies. The rule of this page was not replayed in them.

Of 40 settings the best three on development traffic went to validation. Chosen: last access updated first, age at eviction since the last access, history entry stays on return, 2 entries per resident
(development 52.65, validation 62.32; GDSF 38.89 and 54.91).

## Test traffic of the extension

| policy | average | misses against the evolved program, % | misses against GDSF, % | Twitter (10) | CloudPhysics (30) | Meta CDN (3) | Tencent photo (2) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Heuristic A**, setting chosen by validation | 54.90 | +19.7 [+12.7, +27.9] | +16.0 [+9.4, +23.6] | 49.67 | 60.13 | 50.99 | 83.94 |
| Heuristic A, best of the 40 settings on this very traffic | 54.73 | +19.3 [+12.2, +27.5] | +15.7 [+9.0, +23.2] | 49.56 | 59.91 | 50.85 | 84.11 |
| the evolved program | 45.87 |  | -3.1 [-4.0, -2.1] | 34.33 | 57.40 | 47.77 | 82.86 |
| GDSF | 47.31 | +3.1 [+2.2, +4.2] |  | 35.50 | 59.12 | 47.88 | 84.10 |
| S3-FIFO | 48.92 | +6.7 [+3.9, +10.4] | +3.4 [+0.8, +6.6] | 37.02 | 60.82 | 60.07 | 85.60 |
| LRU | 52.64 | +14.8 [+11.0, +19.6] | +11.3 [+8.1, +15.2] | 41.26 | 64.01 | 59.84 | 90.28 |

Best setting here: last access updated first, age at eviction since insertion, history entry stays on return, 1 entries per resident.

## Test traffic of the main study, confirmatory sources

| policy | average | misses against the evolved rule, % | misses against GDSF, % | Twitter (19) | CloudPhysics (30) |
|---|---:|---:|---:|---:|---:|
| **Heuristic A**, setting chosen by validation | 55.38 | +11.4 [+6.0, +18.0] | +13.3 [+8.2, +19.4] | 50.07 | 60.70 |
| the evolved rule | 49.71 |  | +1.7 [+0.7, +2.7] | 38.23 | 61.18 |
| GDSF | 48.88 | -1.7 [-2.6, -0.7] |  | 38.32 | 59.45 |
| S3-FIFO | 51.08 | +2.8 [+1.7, +3.8] | +4.5 [+2.8, +6.3] | 39.89 | 62.27 |
| LRU | 54.03 | +8.7 [+6.9, +10.6] | +10.5 [+7.9, +13.3] | 42.47 | 65.60 |



## On the trace it was evolved for

CloudPhysics machine 89, cache of 10% of the bytes of all its objects, metadata free, no warm-up, as in the paper; but
only the first 3,625,910 requests. In the paper the rule matches or beats all 14 baselines there. The run archive that the
authors published has 22.05% for the rule and 21.78% for GDSF, says the agent that read it for docs/RELATED_WORK.md.

| policy | object miss ratio, % |
|---|---:|
| Heuristic A, 40 settings: best, median, worst | 22.20, 24.86, 28.99 |
| GDSF | 21.78 |
| GDSF-footprint | 21.78 |
| ARC | 26.58 |
| LFU | 27.72 |
| SIEVE | 27.72 |
| S3-FIFO | 29.01 |
| CLOCK | 31.87 |
| LRU | 33.56 |
| FIFO | 34.40 |
