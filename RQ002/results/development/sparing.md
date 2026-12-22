# Eight finalists without the fixed time during which they spare new objects

Written by `python scripts/sparing.py` after the test had been opened. It explains a result and decides nothing.

Each row takes one finalist of the LLM-guided runs and replaces a single term by the value it has later on. The numbers
are the change in misses, in percent: positive where the term had saved misses, negative where it had cost some.

| run | term | instead | development | validation | test |
|---|---|---|---:|---:|---:|
| 2 | `max(0.4, min(1.5, 1300 / age))` | `0.4` | +0.20 | -0.86 | -1.08 |
| 3 | `if(age < 1500, 0.05, 0.01)` | `0.01` | +0.23 | -1.07 | -1.23 |
| 7 | `if(age < 3000, 0.7, 0.3)` | `0.3` | +0.05 | -0.81 | -1.01 |
| 14 | `if(age < 1300, 0.8, 0.25)` | `0.25` | +0.13 | -0.85 | -1.01 |
| 16 | `(age < 1300) * age / 1000` | `0` | +0.41 | -0.71 | -0.65 |
| 17 | `min(4, 1 + age / 2000)` | `4` | +0.14 | -0.83 | -0.94 |
| 18 | `(age < 1400)` | `0` | +0.30 | -1.48 | -1.48 |
| 20 | `if(age > 1500, 4, 2)` | `4` | +0.15 | -0.39 | -0.47 |
| median |  |  | +0.18 | -0.84 | -1.01 |
| all eight, 95% interval over clusters |  |  | [-0.51, +1.54] | [-1.39, -0.31] | [-1.51, -0.49] |

Cluster by cluster, median of the eight rules:

| traffic | clusters | term saves at least 1% | term costs at least 1% | largest saving |
|---|---:|---:|---:|---|
| development | 9 | 1 | 2 | twitter-26: +7.97 |
| validation | 9 | 0 | 5 | twitter-01: +0.96 |
| test | 19 | 0 | 7 | twitter-02: +0.52 |
