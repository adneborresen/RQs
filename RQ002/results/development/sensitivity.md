# Sensitivity: development

Written by `python -m rq2.sensitivity development`. Object miss ratio in percent, comparator GDSF, one sampling
seed. Exploratory: these runs decide nothing.

| variant | traces | candidate | comparator | fewer misses, % [95% interval] | same traces, as registered | best baseline here |
|---|---|---:|---:|---:|---:|---|
| as registered | 19 Twitter, 30 CloudPhysics | 49.71 | 48.88 | -1.7 [-2.7, -0.7] |  | GDSF-footprint 48.86 |
| GDSF inserts before it evicts | 19 Twitter, 30 CloudPhysics | 49.71 | 48.90 | -1.6 [-2.7, -0.7] | -1.7 | GDSF-footprint 48.86 |
| 16 samples | 19 Twitter, 30 CloudPhysics | 48.88 | 48.88 | +0.0 [-0.8, +0.8] | -1.7 | GDSF-footprint 48.86 |
| 32 samples | 19 Twitter, 30 CloudPhysics | 48.46 | 48.88 | +0.9 [+0.2, +1.6] | -1.7 | GDSF-footprint 48.86 |
| 64 samples | 19 Twitter, 30 CloudPhysics | 48.26 | 48.88 | +1.3 [+0.7, +1.9] | -1.7 | GDSF-footprint 48.86 |
| memory budget 0.3% | 19 Twitter, 30 CloudPhysics | 63.93 | 63.51 | -0.7 [-1.4, +0.1] |  | GDSF-footprint 63.49 |
| memory budget 30% | 19 Twitter, 30 CloudPhysics | 34.32 | 33.08 | -3.8 [-6.0, -2.1] |  | GDSF-footprint 33.03 |
| metadata free of charge | 19 Twitter, 30 CloudPhysics | 49.16 | 48.01 | -2.4 [-3.5, -1.4] | -1.7 | GDSF 48.01 |
| published binary Twitter files | 19 Twitter | 33.19 | 32.77 | -1.3 [-7.1, +2.3] | +0.2 | GDSF-footprint 32.46 |
| all operations, Twitter | 19 Twitter | 31.70 | 31.90 | +0.6 [-1.0, +2.6] | +0.2 | GDSF-footprint 31.77 |
