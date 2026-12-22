# What each part is worth on unseen traffic: extension

Written by `python -m rq2.ablate extension --test` after the test had been opened. It describes the frozen candidate and decides
nothing. 10 Twitter traces, 30 CloudPhysics traces, sampling seed 201. Object miss ratios in percent. The rules are in ablation.md.
Unmarked variants were committed before the first replay of this traffic.

| variant | Twitter | CloudPhysics | misses the candidate saves, % [95%] | ... Twitter | ... CloudPhysics | traces worse / better | BMR |
|---|---:|---:|---:|---:|---:|---:|---:|
| the candidate | 34.33 | 57.40 |  |  |  |  | 56.26 |
| an object never hit gets 1 credit instead of 0.5 | 34.72 | 58.02 | +1.09 [+0.73, +1.48] | +1.13 | +1.06 | 36 / 2 | 56.80 |
| credit without limit | 34.62 | 57.27 | +0.17 [-0.33, +0.74] | +0.82 | -0.23 | 10 / 20 | 56.02 |
| credit with a hard limit of 17 | 34.26 | 57.23 | -0.26 [-0.38, -0.15] | -0.19 | -0.30 | 2 / 28 | 56.16 |
| no memory of evicted objects | 34.66 | 58.71 | +1.76 [+1.16, +2.41] | +0.96 | +2.24 | 37 / 1 | 57.25 |
| on return only the bonus, old count forgotten | 34.61 | 57.55 | +0.47 [+0.35, +0.60] | +0.81 | +0.26 | 27 / 1 | 56.85 |
| on return only half the old count, no bonus | 34.97 | 58.65 | +2.01 [+1.52, +2.59] | +1.82 | +2.13 | 37 / 0 | 57.09 |
| on return the full old count, no bonus | 34.80 | 58.57 | +1.75 [+1.18, +2.48] | +1.34 | +1.99 | 35 / 2 | 56.11 |
| constant bonus of 2 | 34.63 | 57.99 | +0.96 [+0.60, +1.46] | +0.86 | +1.02 | 32 / 1 | 56.32 |
| constant bonus of 4 | 34.68 | 57.95 | +0.97 [+0.51, +1.58] | +1.01 | +0.94 | 24 / 3 | 56.17 |
| bonus of 6 only if one more hit would have kept the object | 34.43 | 57.37 | +0.07 [-0.05, +0.19] | +0.28 | -0.06 | 18 / 12 | 56.50 |
| bonus graded by requests, not by the clock | 34.70 | 57.88 | +0.93 [+0.47, +1.54] | +1.08 | +0.83 | 25 / 5 | 56.07 |
| memory of 0.5 evicted keys per resident | 34.22 | 57.92 | +0.44 [+0.17, +0.73] | -0.32 | +0.89 | 29 / 6 | 56.09 |
| memory of 3 evicted keys per resident | 34.70 | 57.03 | +0.00 [-0.37, +0.37] | +1.07 | -0.65 | 12 / 20 | 56.62 |
| only the memory: plain GDSF count | 34.76 | 57.79 | +0.89 [+0.49, +1.43] | +1.25 | +0.68 | 33 / 5 | 56.42 |
| GDSF with 40 bytes of metadata added to the size | 35.33 | 59.13 | +2.88 [+2.03, +3.86] | +2.82 | +2.92 | 38 / 2 | 57.26 |
| GDSF | 35.50 | 59.12 | +3.05 [+2.13, +4.05] | +3.29 | +2.91 | 38 / 2 | 57.80 |
| the grid setting that led on development traffic: count capped at 16, old count halved plus 2, memory 2 | 34.61 | 57.95 | +0.89 [+0.47, +1.42] | +0.80 | +0.95 | 25 / 5 | 56.22 |
| the frozen grid setting, chosen by validation: the same with memory 1 (added after the test) | 34.36 | 57.86 | +0.53 [+0.20, +0.97] | +0.09 | +0.79 | 26 / 8 | 55.95 |
| simplified: credit without limit, bonus of 6 only if one more hit would have kept the object (added after the test) | 34.76 | 57.24 | +0.30 [-0.33, +0.98] | +1.25 | -0.27 | 18 / 17 | 56.22 |
| simplified further: the old count forgotten as well (added after the test) | 34.91 | 57.36 | +0.59 [-0.04, +1.29] | +1.67 | -0.07 | 21 / 13 | 56.52 |
| without the clock L (added after the test) | 58.34 | 60.28 | +22.67 [+15.62, +29.46] | +41.15 | +4.78 | 31 / 8 | 78.92 |
| without the size (added after the test) | 37.05 | 61.51 | +6.93 [+4.72, +9.79] | +7.34 | +6.68 | 39 / 1 | 53.73 |
| without the count of hits and the memory of evicted objects, which feeds it (added after the test) | 38.60 | 60.71 | +7.63 [+5.95, +9.35] | +11.05 | +5.46 | 40 / 0 | 60.38 |
| the 40 bytes of metadata not added to the size (added after the test) | 34.55 | 57.38 | +0.22 [+0.04, +0.45] | +0.64 | -0.03 | 8 / 3 | 56.89 |
