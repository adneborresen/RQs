# What the finalists have in common: extension

Written by `python -m rq2.mechanisms extension`. Every formula was evaluated at a grid of states that can occur. A property
counts if it holds at more than half of the points where it can be judged. The runs did not see each other's results. But all
proposals of the LLM arms come from one model, so twenty runs with the same idea are not twenty independent discoveries.

| property | GDSF | LLM-guided | This session's own run | GP |
|---|---:|---:|---:|---:|
| smaller objects get more credit per hit | yes | 20 of 20 | 1 of 1 | 20 of 20 |
| the credit saturates: hits 20 to 40 add less than half as much per hit as the second | no | 19 of 20 | 1 of 1 | 0 of 20 |
| the first request earns less than 45% of the credit after one hit (GDSF: 50%) | no | 13 of 20 | 1 of 1 | 0 of 20 |
| a hit after a short gap earns less than one after a long gap | no | 1 of 20 | 0 of 1 | 0 of 20 |
| evicted objects are remembered | no | 20 of 20 | 1 of 1 | 0 of 20 |
| a returning object takes over some of its old count | no | 20 of 20 | 1 of 1 | 0 of 20 |
| a returning object gets at least one extra hit | no | 20 of 20 | 1 of 1 | 0 of 20 |
| the head start shrinks with the time away | no | 7 of 20 | 1 of 1 | 0 of 20 |
| ... and that time is measured on the clock | no | 6 of 20 | 1 of 1 | 0 of 20 |
| the priority itself sets time against the clock | no | 1 of 20 | 0 of 1 | 3 of 20 |
| victims can be renewed | no | 1 of 20 | 0 of 1 | 7 of 20 |

LLM-guided finalists with a property against those without, where both groups have at least four runs. Exact Mann-Whitney
test on the Twitter test clusters, not corrected for the number of properties.

| property | runs with / without | validation OMR, median | test OMR, median | p (test) |
|---|---:|---:|---:|---:|
| the first request earns less than 45% of the credit after one hit (GDSF: 50%) | 13 / 7 | 54.88 / 54.87 | 34.89 / 35.03 | 0.24 |
| the head start shrinks with the time away | 7 / 13 | 54.78 / 55.01 | 34.97 / 34.87 | 0.7 |
| ... and that time is measured on the clock | 6 / 14 | 54.78 / 54.95 | 34.99 / 34.89 | 0.66 |
