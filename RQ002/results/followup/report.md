# Follow-up tests

Written by `python -m rq2.followup`. Plan and predictions: docs/FOLLOWUP.md, committed before these replays. Object miss ratios in
percent. Average, interval and wins refer to Twitter and CloudPhysics.
Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: other numbers for this source, the same verdicts on both studies.

## A, B and E. The extension's program on the test traffic of the main study

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Twitter (19) | CloudPhysics (30) | Wikimedia (3) | Meta KV (3) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program of the extension** | 47.37 | +3.1 [+2.2, +4.1] | 45 of 49 | +1.2 | 37.18 | 57.57 | 61.73 | 31.13 |
| best LLM-guided run | 47.51 | +2.8 [+1.9, +3.8] | 46 of 49 | +3.1 | 37.49 | 57.54 | 61.60 | 31.56 |
| simpler program 1 | 47.40 | +3.0 [+2.2, +4.0] | 46 of 49 | +1.6 | 37.44 | 57.37 | 61.39 | 31.20 |
| simpler program 2 | 47.60 | +2.6 [+1.8, +3.5] | 43 of 49 | +2.0 | 37.65 | 57.54 | 61.50 | 31.26 |
| control, best of 40 settings | 47.84 | +2.1 [+1.5, +2.9] | 45 of 49 | +1.7 | 37.43 | 58.26 | 62.07 | 31.19 |
| GDSP (2000), first request as in the paper | 48.06 | +1.7 [+1.1, +2.3] | 43 of 49 | +2.1 | 37.58 | 58.54 | 62.36 | 31.85 |
| GDSP, best of 40 settings | 48.25 | +1.3 [+0.7, +1.9] | 43 of 49 | +3.3 | 37.79 | 58.71 | 62.88 | 31.62 |
| GDSF | 48.88 |  |  |  | 38.32 | 59.45 | 63.82 | 31.65 |
| evolved rule of the main study | 49.71 | -1.7 [-2.7, -0.7] | 17 of 49 | +16.3 | 38.23 | 61.18 | 66.88 | 33.62 |
| S3-FIFO | 51.08 | -4.5 [-6.3, -2.8] | 12 of 49 | +24.2 | 39.89 | 62.27 | 68.01 | 37.32 |
| LRU | 54.03 | -10.5 [-13.3, -7.9] | 3 of 49 | +43.7 | 42.47 | 65.60 | 77.57 | 40.90 |

Without the two clusters that had been seen before (twitter-02, twitter-03): +3.0 [+2.0, +4.0]. Byte miss ratio of the program, all sources: -1.31 points against GDSF.

The program against the shorter versions and the control, fewer misses in %: GDSP (2000), first request as in the paper +1.4 [+0.8, +2.1], GDSP, best of 40 settings +1.8 [+1.1, +2.6], control, best of 40 settings +1.0 [+0.6, +1.4], simpler program 1 +0.1 [-0.5, +0.7], simpler program 2 +0.5 [-0.2, +1.2].

Both tests of the program together:

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Twitter (29) | CloudPhysics (60) | Meta CDN (3) | Tencent photo (2) | Wikimedia (3) | Meta KV (3) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **the program of the extension** | 46.84 | +3.1 [+2.4, +3.8] | 83 of 89 | +2.3 | 36.19 | 57.49 | 47.77 | 82.86 | 61.73 | 31.13 |
| best LLM-guided run | 46.86 | +3.0 [+2.4, +3.7] | 83 of 89 | +4.6 | 36.51 | 57.20 | 47.70 | 82.78 | 61.60 | 31.56 |
| control, best of 40 settings | 47.21 | +2.3 [+1.8, +2.9] | 83 of 89 | +1.7 | 36.37 | 58.06 | 47.78 | 83.02 | 62.07 | 31.19 |
| GDSP (2000), first request as in the paper | 47.46 | +1.8 [+1.3, +2.3] | 79 of 89 | +2.1 | 36.55 | 58.36 | 48.05 | 83.16 | 62.36 | 31.85 |
| GDSP, best of 40 settings | 47.65 | +1.4 [+1.0, +1.8] | 81 of 89 | +3.3 | 36.77 | 58.52 | 47.87 | 83.53 | 62.88 | 31.62 |
| GDSF | 48.32 |  |  |  | 37.35 | 59.28 | 47.88 | 84.10 | 63.82 | 31.65 |

The program against GDSP with the paper's first request, both tests together: +1.3 [+0.9, +1.8], against GDSP from the grid +1.7 [+1.2, +2.2], against the control +0.8 [+0.5, +1.1].

Missed bytes, both tests together, the program against GDSF +2.6 [+1.9, +3.3], S3-FIFO -5.6 [-8.4, -3.4], ARC -4.1 [-6.8, -2.1], GDSP (2000), first request as in the paper -3.3 [-5.7, -1.6] (fewer in %).

## C. Search methods, finalists of single runs on the test traffic of the main study

19 Twitter clusters:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.03 | fewer misses | [-1.30, -0.76] | [-2.63, +0.30] | [-2.69, +0.35] | 19-1 | 5.7e-06 | 5.7e-06 | 0.94 | 1.5e-06 |

30 CloudPhysics machines:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.08 | fewer misses | [-1.46, -0.73] | [-1.46, -0.74] | [-1.65, -0.61] | 19-1 | 3.8e-06 | 3.8e-06 | 0.94 | 1.8e-06 |

Both tests together, 29 Twitter clusters:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.07 | fewer misses | [-1.35, -0.78] | [-2.21, -0.07] | [-2.27, -0.04] | 19-1 | 5.7e-06 | 5.7e-06 | 0.95 | 1.3e-06 |

Both tests together, 60 CloudPhysics machines:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.26 | fewer misses | [-1.67, -0.88] | [-1.58, -0.98] | [-1.80, -0.80] | 19-1 | 3.8e-06 | 3.8e-06 | 0.96 | 7.7e-07 |

What do rounds two to four add? 19 Twitter clusters:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided, first batch only | +0.01 | no clear difference, negligible; equivalent | [-0.37, +0.37] | [-0.76, +0.68] | [-0.87, +0.85] | 8-12 | 0.73 | 0.73 | 0.49 | 0.92 |

Median miss ratio of the finalists on the Twitter clusters: LLM-guided 37.86, LLM-guided, first batch only 37.78, GP 38.26, GDSF 38.32.

## D. The main study's rule without its hit count on the test traffic of the extension

Metadata charged:

| policy | average | fewer misses than full rule, % [95%] | systems won | worst system, % more misses | Twitter (10) | CloudPhysics (30) | Meta CDN (3) | Tencent photo (2) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| full rule | 47.91 |  |  |  | 35.48 | 60.35 | 56.16 | 84.26 |
| **without the count** | 47.80 | +0.23 [+0.14, +0.33] | 36 of 40 | +0.2 | 35.29 | 60.32 | 56.13 | 84.26 |
| GDSF | 47.31 | +1.26 [-0.02, +2.83] | 29 of 40 | +9.1 | 35.50 | 59.12 | 47.88 | 84.10 |

Metadata free:

| policy | average | fewer misses than full rule, % [95%] | systems won | worst system, % more misses | Twitter (10) | CloudPhysics (30) | Meta CDN (3) | Tencent photo (2) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| full rule | 47.20 |  |  |  | 34.08 | 60.33 | 56.17 | 84.25 |
| **without the count** | 47.18 | +0.06 [-0.01, +0.15] | 29 of 40 | +0.3 | 34.05 | 60.30 | 56.13 | 84.25 |
| GDSF | 46.17 | +2.20 [+0.89, +3.89] | 31 of 40 | +5.6 | 33.24 | 59.09 | 47.88 | 84.08 |

## Predictions

| test | prediction | result | held |
|---|---|---|---:|
| A | 1.5 to 4.5% fewer misses than GDSF, interval above zero | +3.1 [+2.2, +4.1] | yes |
| A | wins on at least 44 of the 49 systems | 45 of 49 | yes |
| A | Wikimedia and Meta key-value at most 1 point above GDSF | Wikimedia -2.08, Meta KV -0.51 | yes |
| B | the control beats GDSF, interval above zero | +2.1 [+1.5, +2.9] | yes |
| B | the program has less than 1% fewer misses than the control | +1.0 [+0.6, +1.4] | yes |
| B | simpler program 1 is within 1% of the program | +0.1 [-0.5, +0.7] | yes |
| C | on Twitter 0.5 to 2% fewer misses than genetic programming, p < 0.05 | +1.03%, p = 5.7e-06 | yes |
| C | all 32 attempts and the first eight differ by less than 0.5% | +0.01% | yes |
| C | at least 18 of the 20 guided finalists beat GDSF | 20 of 20, 15 with an interval above zero | yes |
| C | both tests together: interval over runs and Twitter clusters excludes zero | -1.07 [-2.27, -0.04] % more misses | yes |
| D | equivalent: interval within 1% on both sides | +0.23 [+0.14, +0.33] | yes |
| D | without the count not worse in the point estimate | +0.23 [+0.14, +0.33] | yes |
| D | closer to zero with free metadata | +0.06 [-0.01, +0.15] | yes |
| E | 0.5 to 2.5% fewer misses than GDSP, interval above zero | +1.8 [+1.1, +2.6] | yes |
| E | 0.3 to 2% fewer misses than GDSP with the paper's first request, interval above zero | +1.4 [+0.8, +2.1] | yes |
