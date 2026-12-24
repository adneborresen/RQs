# What each part of the program is worth on the systems of the third test

Written by `python scripts/parts_third.py` after the third test. It explains and decides nothing. Misses that the full program saves against the program
without this part, in percent. Third test: average of CloudPhysics, Alibaba and Tencent, 104 systems. The changed programs are in results/extension/ablation.md.

| part | first test, 40 systems | third test, 104 systems | ... CloudPhysics | ... Alibaba | ... Tencent block | ... MSR Cambridge | ... Meta storage | systems worse / better without it, by more than 0.1% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| the clock `L` | +22.67 [+15.62, +29.46] | +14.76 [+11.47, +18.31] | +4.87 | +19.75 | +23.23 | +3.85 | +25.56 | 85 / 17 |
| the size | +6.93 [+4.72, +9.79] | +8.61 [+7.21, +10.10] | +6.52 | +10.99 | +9.48 | +5.98 | +1.09 | 100 / 1 |
| hits and the memory of evicted objects | +7.63 [+5.95, +9.35] | +5.80 [+4.79, +6.93] | +4.11 | +7.20 | +7.11 | +4.09 | -1.37 | 98 / 3 |
| memory of evicted objects alone | +1.76 [+1.16, +2.41] | +3.31 [+2.68, +4.07] | +2.29 | +4.23 | +4.03 | +1.08 | +0.02 | 96 / 2 |
| first request counts half, not in full | +1.09 [+0.73, +1.48] | +0.87 [+0.68, +1.06] | +0.59 | +1.18 | +1.00 | +0.78 | -0.58 | 85 / 10 |
| limited credit | +0.17 [-0.33, +0.74] | +0.26 [+0.06, +0.46] | +0.02 | +0.59 | +0.31 | -0.18 | +0.09 | 47 / 34 |
| smooth limit instead of a hard one at 17 | -0.26 [-0.38, -0.15] | -0.26 [-0.34, -0.19] | -0.15 | -0.30 | -0.41 | -0.19 | +0.09 | 10 / 64 |
| bonus only if the object was evicted just too early, instead of one for everyone | +0.96 [+0.60, +1.46] | +1.38 [+1.00, +1.82] | +0.93 | +1.38 | +2.11 | +0.56 | -0.01 | 88 / 2 |
| the same graded by `x`, instead of yes or no | +0.07 [-0.05, +0.19] | -0.02 [-0.16, +0.12] | +0.05 | +0.11 | -0.27 | -0.24 | +0.02 | 45 / 31 |
