# Sensitivity: extension

Written by `python -m rq2.sensitivity extension`. Object miss ratio in percent, comparator GDSF, one sampling
seed. Exploratory: these runs decide nothing.

| variant | traces | candidate | comparator | fewer misses, % [95% interval] | same traces, as registered | best baseline here |
|---|---|---:|---:|---:|---:|---|
| as registered | 10 Twitter, 30 CloudPhysics | 45.87 | 47.31 | +3.1 [+2.1, +4.0] |  | GDSF-footprint 47.23 |
| GDSF inserts before it evicts | 10 Twitter, 30 CloudPhysics | 45.87 | 47.32 | +3.1 [+2.2, +4.1] | +3.1 | GDSF-footprint 47.23 |
| memory budget 0.3% | 10 Twitter, 30 CloudPhysics | 62.61 | 63.74 | +1.8 [+0.7, +3.1] |  | GDSF-footprint 63.66 |
| memory budget 30% | 10 Twitter, 30 CloudPhysics | 31.51 | 32.52 | +3.1 [+1.9, +4.5] |  | GDSF-footprint 32.44 |
| metadata free of charge | 10 Twitter, 30 CloudPhysics | 44.62 | 46.17 | +3.3 [+2.5, +4.3] | +3.1 | GDSF 46.17 |
| published binary Twitter files | 19 Twitter | 32.12 | 32.77 | +2.0 [+0.8, +3.7] | +3.0 | GDSF-footprint 32.46 |
| all operations, Twitter | 19 Twitter | 31.31 | 31.90 | +1.9 [+0.4, +3.7] | +3.0 | GDSF-footprint 31.77 |
