# What each part is worth: development

Written by `python -m rq2.ablate development` on the full windows of the 9 development and
9 validation clusters. Object miss ratios in percent. Test traffic was not used. The candidate was chosen on
this traffic, so small differences in its favour prove little.

| variant | rule | development | validation | misses the candidate saves, % [95%] | clusters worse / better | BMR |
|---|---|---:|---:|---:|---:|---:|
| the candidate | `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)` | 39.30 | 55.69 |  |  | 48.96 |
| hits never fade | `age * (size + 30) / (hits + 0.1)` | 39.56 | 55.71 | +0.29 [-0.07, +0.75] | 10 / 5 | 49.20 |
| hits fade ten times later | `age * (size + 30) / (min(hits, 30 * (res - age) / age) + 0.1)` | 39.42 | 55.76 | +0.19 [-0.05, +0.56] | 8 / 6 | 49.11 |
| hits fade at the published point, factor 1 instead of 3 | `age * (size + 30) / (min(hits, (res - age) / age) + 0.1)` | 39.36 | 55.93 | +0.30 [-0.08, +0.59] | 14 / 2 | 49.14 |
| no count, only the ratio of active to idle time | `age * (size + 30) / (3 * (res - age) / age + 0.1)` | 39.29 | 55.55 | -0.17 [-0.32, -0.04] | 1 / 9 | 48.66 |
| never hit counts 0.5 instead of 0.1 | `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.5)` | 39.45 | 56.18 | +0.66 [+0.04, +1.16] | 13 / 2 | 49.58 |
| never hit counts 1 | `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 1)` | 39.60 | 56.57 | +1.22 [+0.32, +1.98] | 14 / 2 | 49.92 |
| 30 bytes of metadata not added | `age * size / (min(hits, 3 * (res - age) / age) + 0.1)` | 39.32 | 55.65 | -0.02 [-0.12, +0.07] | 3 / 6 | 49.11 |
| 100 bytes added instead of 30 | `age * (size + 100) / (min(hits, 3 * (res - age) / age) + 0.1)` | 39.32 | 55.79 | +0.12 [-0.01, +0.28] | 9 / 3 | 48.75 |
| without size | `age / (min(hits, 3 * (res - age) / age) + 0.1)` | 41.93 | 58.03 | +4.96 [+2.46, +8.15] | 13 / 1 | 47.34 |
| without the factor idle time | `(size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)` | 39.78 | 55.98 | +0.80 [-0.27, +2.08] | 12 / 6 | 50.69 |
| without hits: idle time x size | `age * (size + 30)` | 40.72 | 58.65 | +4.40 [+2.35, +6.82] | 15 / 1 | 51.92 |
| LRU-SP (2000) | `LRU-SP` | 39.71 | 56.30 | +1.06 [+0.39, +1.70] | 14 / 2 | 50.06 |
| LRU-SP, constants tuned on 40 settings (row corrected after the test, to the constants frozen before it) | `age * (size + 32) / (hits + 0.2)` | 39.52 | 55.79 | +0.33 [+0.09, +0.65] | 11 / 4 | 49.32 |
| the patent's formula (2011) per byte | `age * size / min(hits + 1, (res - age) / age)` | 40.31 | 57.66 | +3.03 [+1.72, +4.40] | 15 / 1 | 50.64 |
| GDSF, the comparator | `GDSF` | 38.69 | 54.91 | -1.50 [-3.43, +0.05] | 9 / 9 | 53.70 |
| best rule of the runs in which GP continued the model's first batch (added after the test) | `age * (size + 3290) / (res + 1.7)` | 39.37 | 55.49 | -0.15 [-1.05, +0.73] | 10 / 7 | 49.25 |
