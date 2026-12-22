# GDSP with the paper's value for a first request

Written by `python scripts/gdsp_first_request.py` after both tests had been opened. It decides nothing.

The paper counts the first request for an object as 1/3. By mistake the grid of `rq2/tuned.py` has only 1/2 and 1. These are the 20
settings that were missed, next to the same settings with the other two values. Miss ratios on the search clusters in percent.

| half-life, requests | evicted objects remembered per resident | dropped first | first request 1/3 | 1/2 | 1 |
|---:|---:|---|---:|---:|---:|
| 100,000 | 0.5 | least | 40.45 | 40.12 | 39.48 |
| 100,000 | 1 | least | 40.49 | 40.16 | 39.61 |
| 100,000 | 1 | oldest | 39.17 | 39.13 | 39.11 |
| 100,000 | 2 | oldest | 39.32 | 39.27 | 39.23 |
| 300,000 | 0.5 | least | 40.96 | 40.64 | 40.08 |
| 300,000 | 1 | least | 40.88 | 40.61 | 40.06 |
| 300,000 | 1 | oldest | 39.17 | 39.10 | 39.05 |
| 300,000 | 2 | oldest | 39.39 | 39.35 | 39.25 |
| 1,000,000 | 0.5 | least | 41.34 | 41.05 | 40.43 |
| 1,000,000 | 1 | least | 41.20 | 40.92 | 40.41 |
| 1,000,000 | 1 | oldest | 39.20 | 39.12 | 39.07 |
| 1,000,000 | 2 | oldest | 39.45 | 39.40 | 39.29 |
| 3,000,000 | 0.5 | least | 41.50 | 41.19 | 40.60 |
| 3,000,000 | 1 | least | 41.35 | 41.07 | 40.55 |
| 3,000,000 | 1 | oldest | 39.22 | 39.13 | 39.08 |
| 3,000,000 | 2 | oldest | 39.48 | 39.42 | 39.28 |
| endless | 0.5 | least | 41.49 | 41.17 | 40.58 |
| endless | 1 | least | 41.32 | 41.02 | 40.52 |
| endless | 1 | oldest | 39.16 | 39.07 | 39.02 |
| endless | 2 | oldest | 39.41 | 39.35 | 39.23 |

With 1/3 the miss ratio is higher than with 1/2 in 20 of 20 cases and higher than with 1 in 20 of 20.

**Selection.** For every grid the best three settings on the search clusters went to validation. The third best of the old grid has 39.07%, the best
missed one 39.16%, so none of the missed settings would have got there and the choice would have been the same.
Taken there all the same, the best of three missed settings has 54.66% on the validation clusters (half-life 300000, first request 1/3, 1 ghosts, oldest dropped), the frozen one 54.96%.

**Test traffic of the extension.** Average, interval and wins refer to Twitter and CloudPhysics. Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: other numbers for this source, the same verdicts on both studies.

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Twitter (10) | CloudPhysics (30) | Meta CDN (3) | Tencent photo (2) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program of the extension** | 45.87 | +3.1 [+2.1, +4.0] | 38 of 40 | +2.3 | 34.33 | 57.40 | 47.77 | 82.86 |
| control, best of 40 settings | 46.11 | +2.5 [+1.8, +3.4] | 38 of 40 | +0.8 | 34.36 | 57.86 | 47.78 | 83.02 |
| GDSP, first request 1/3 as in the paper | 46.39 | +1.9 [+1.1, +2.8] | 36 of 40 | +0.8 | 34.61 | 58.17 | 48.05 | 83.16 |
| GDSP as frozen, first request 1 | 46.58 | +1.5 [+0.9, +2.2] | 38 of 40 | +2.1 | 34.84 | 58.33 | 47.87 | 83.53 |
| GDSF | 47.31 |  |  |  | 35.50 | 59.12 | 47.88 | 84.10 |

The program against GDSP with the first request of the paper: +1.1 [+0.5, +1.8] % fewer misses, against GDSP as frozen +1.5 [+0.9, +2.3].

**Does it pay to count the first request less?** The same policies with the first request counted as 1, 1/2 and 1/3, on the same test traffic.

| policy | average miss ratio, first request 1 | with 1/2, fewer misses, % | with 1/3, fewer misses, % |
|---|---:|---:|---:|
| GDSF, 40 bytes added to the size | 47.23 | +0.4 [+0.0, +0.8]; Twitter +0.1, CloudPhysics +0.6 | +0.4 [-0.2, +1.1]; Twitter -0.2, CloudPhysics +0.8 |
| GDSP, endless memory of the count | 46.58 | +0.5 [+0.2, +0.8]; Twitter +0.2, CloudPhysics +0.7 | +0.7 [+0.2, +1.2]; Twitter +0.1, CloudPhysics +1.0 |
| GDSP, half-life of 300,000 requests | 46.87 | +0.7 [+0.5, +1.1]; Twitter +0.5, CloudPhysics +0.9 | +1.0 [+0.6, +1.5]; Twitter +0.6, CloudPhysics +1.3 |
