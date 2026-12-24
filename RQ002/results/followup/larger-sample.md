# The main study's rule with a larger sample

Written by `python scripts/larger_sample.py`. Plan and predictions: last section of docs/FOLLOWUP.md, committed before these replays.
Object miss ratios in percent. Average, interval and wins refer to Twitter and CloudPhysics.
Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: other numbers for this source, the same verdicts on both studies.

## New traffic: the 40 systems of the extension's test

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | Twitter (10) | CloudPhysics (30) | Meta CDN (3) | Tencent photo (2) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| the rule, 8 objects | 47.91 | -1.3 [-2.9, +0.0] | 11 of 40 | +27.4 | 35.48 | 60.35 | 56.16 | 84.26 |
| **the rule, 32 objects** | 46.67 | +1.4 [+0.5, +2.2] | 26 of 40 | +6.1 | 34.07 | 59.26 | 53.38 | 83.47 |
| **the rule, 64 objects** | 46.48 | +1.7 [+1.1, +2.4] | 26 of 40 | +3.7 | 33.92 | 59.05 | 51.95 | 83.35 |
| LRU-SP, 8 objects | 48.80 | -3.2 [-5.0, -1.8] | 3 of 40 | +34.0 | 36.41 | 61.20 | 56.79 | 85.36 |
| LRU-SP, 32 objects | 47.65 | -0.7 [-1.7, +0.0] | 9 of 40 | +14.0 | 35.15 | 60.15 | 53.81 | 84.41 |
| LRU-SP, 64 objects | 47.45 | -0.3 [-0.9, +0.3] | 10 of 40 | +7.4 | 35.00 | 59.90 | 52.27 | 84.26 |
| the rule without its hit count, 64 objects | 46.39 | +2.0 [+1.2, +2.7] | 27 of 40 | +3.7 | 33.72 | 59.05 | 51.96 | 83.35 |
| the program of the extension | 45.87 | +3.1 [+2.1, +4.0] | 38 of 40 | +2.3 | 34.33 | 57.40 | 47.77 | 82.86 |
| GDSF | 47.31 |  |  |  | 35.50 | 59.12 | 47.88 | 84.10 |

Byte miss ratio against GDSF, all four sources, in points: the rule, 32 objects -3.37, the rule, 64 objects -3.28.

## Predictions

| prediction | result | held |
|---|---|---:|
| the rule with 64 objects has 0.3 to 3% fewer misses than GDSF, interval above zero | +1.7 [+1.1, +2.4] | yes |
| with 32 objects the point estimate is above zero | +1.4 [+0.5, +2.2] | yes |
| LRU-SP with 64 does not beat GDSF in the point estimate | -0.3 [-0.9, +0.3] | yes |
| the rule with 64 has at least 1% fewer misses than LRU-SP with 64, interval above zero | +2.0 [+1.5, +2.6] | yes |
| on Meta CDN the rule with 64 stays more than 2 points above GDSF | +4.07 points | only because of a fault, see below |
| without its hit count the rule with 64 is within 1% of the full rule | +0.21 [+0.13, +0.31] | yes |
| the program has fewer misses than the rule with 64, interval above zero | +1.3 [+0.3, +2.4] | yes |
| with 32 objects the rule needs more than 1.25 times the CPU time of GDSF | 3.55 | yes |

The prediction on Meta CDN held only because of the objects of unknown size. Without them the gap is +0.70 points, and with 32 objects +1.45. So the
rule with 32 or 64 objects meets the plan's condition on single sources. It still takes too much CPU time.

## The traffic on which this was noticed: the 49 systems of the main study's test

| policy | objects per eviction | average | fewer misses than GDSF, % [95%] | both tests together, 89 systems |
|---|---:|---:|---:|---:|
| the rule | 8 | 49.71 | -1.7 [-2.7, -0.7] | -1.5 [-2.3, -0.7] |
| the rule | 16 | 48.88 | +0.0 [-0.8, +0.8] |  |
| the rule | 32 | 48.46 | +0.9 [+0.2, +1.6] | +1.1 [+0.6, +1.6] |
| the rule | 64 | 48.26 | +1.3 [+0.7, +1.9] | +1.4 [+1.0, +1.9] |
| LRU-SP | 8 | 50.57 | -3.5 [-4.8, -2.2] | -3.3 [-4.2, -2.4] |
| LRU-SP | 16 | 49.83 | -1.9 [-2.9, -1.1] |  |
| LRU-SP | 32 | 49.41 | -1.1 [-1.7, -0.4] | -0.9 [-1.4, -0.4] |
| LRU-SP | 64 | 49.18 | -0.6 [-1.1, -0.1] | -0.5 [-0.8, -0.1] |
