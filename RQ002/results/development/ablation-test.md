# What each part is worth on unseen traffic: development

Written by `python -m rq2.ablate development --test` after the test had been opened. It describes the frozen candidate and decides
nothing. 19 Twitter traces, 30 CloudPhysics traces, sampling seed 201. Object miss ratios in percent. The rules are in ablation.md.
Unmarked variants were committed before the first replay of this traffic.

| variant | Twitter | CloudPhysics | misses the candidate saves, % [95%] | ... Twitter | ... CloudPhysics | traces worse / better | BMR |
|---|---:|---:|---:|---:|---:|---:|---:|
| the candidate | 38.23 | 61.18 |  |  |  |  | 57.10 |
| hits never fade | 38.39 | 61.41 | +0.39 [+0.10, +0.74] | +0.42 | +0.37 | 25 / 16 | 57.39 |
| hits fade ten times later | 38.33 | 61.12 | +0.04 [-0.09, +0.18] | +0.27 | -0.11 | 18 / 19 | 57.16 |
| hits fade at the published point, factor 1 instead of 3 | 38.46 | 61.47 | +0.53 [+0.39, +0.66] | +0.61 | +0.48 | 42 / 4 | 57.35 |
| no count, only the ratio of active to idle time | 38.12 | 61.14 | -0.15 [-0.22, -0.08] | -0.28 | -0.06 | 1 / 19 | 56.78 |
| never hit counts 0.5 instead of 0.1 | 38.73 | 61.82 | +1.13 [+0.88, +1.40] | +1.30 | +1.03 | 44 / 1 | 57.97 |
| never hit counts 1 | 39.11 | 62.18 | +1.86 [+1.46, +2.28] | +2.26 | +1.60 | 46 / 0 | 58.38 |
| 30 bytes of metadata not added | 38.24 | 61.18 | +0.01 [-0.04, +0.05] | +0.01 | +0.00 | 4 / 9 | 57.22 |
| 100 bytes added instead of 30 | 38.29 | 61.18 | +0.05 [+0.01, +0.09] | +0.15 | -0.00 | 12 / 3 | 57.00 |
| without size | 39.89 | 63.86 | +4.18 [+3.08, +5.34] | +4.17 | +4.19 | 46 / 1 | 56.14 |
| without the factor idle time | 38.71 | 60.56 | -0.15 [-0.77, +0.45] | +1.23 | -1.03 | 23 / 23 | 58.47 |
| without hits: idle time x size | 41.16 | 63.21 | +4.75 [+3.76, +5.77] | +7.11 | +3.21 | 48 / 0 | 60.02 |
| LRU-SP (2000) | 39.00 | 62.14 | +1.71 [+1.29, +2.17] | +1.98 | +1.54 | 46 / 2 | 58.46 |
| LRU-SP, constants tuned on 40 settings (row corrected after the test, to the constants frozen before it) | 38.45 | 61.54 | +0.58 [+0.32, +0.90] | +0.58 | +0.58 | 33 / 9 | 57.63 |
| the patent's formula (2011) per byte | 40.36 | 62.77 | +3.61 [+2.91, +4.32] | +5.28 | +2.53 | 45 / 2 | 59.11 |
| GDSF, the comparator | 38.32 | 59.45 | -1.68 [-2.72, -0.71] | +0.24 | -2.92 | 17 / 32 | 59.84 |
| best rule of the runs in which GP continued the model's first batch (added after the test) | 38.17 | 60.90 | -0.35 [-0.94, +0.22] | -0.17 | -0.46 | 20 / 26 | 57.78 |
