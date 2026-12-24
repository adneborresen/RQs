# Does the 95% interval keep its promise?

Written by `python scripts/interval_check.py`.

The traces of a test stand for all traffic. The candidate's miss ratios are scaled within every source until it has exactly
as many misses as GDSF, so there is no true advantage any more, while the differences between traces stay as they were. Then
tests of the same size are drawn from these traces with replacement, and `rq2.stats` computes the interval of each, as in
the study but from fewer bootstrap samples. An honest 95% interval lies wholly above zero in 2.5% of them and wholly below in 2.5%.

| test | interval | claims fewer misses, % | claims more misses, % |
|---|---|---:|---:|
| main study, 19 Twitter clusters and 30 CloudPhysics machines | the study's interval (bootstrap over traces) | 3.0 | 3.0 |
| main study, 19 Twitter clusters and 30 CloudPhysics machines | bootstrap-t interval | 2.5 | 2.9 |
| extension, 10 and 30 | the study's interval (bootstrap over traces) | 3.5 | 3.2 |
| extension, 10 and 30 | bootstrap-t interval | 2.3 | 1.6 |

4,000 simulated tests per row, 2,000 bootstrap samples each. The standard error of a share is about 0.3 points.
