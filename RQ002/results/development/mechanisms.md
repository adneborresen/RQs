# What the finalists have in common: development

Written by `python -m rq2.mechanisms development`. Every formula was evaluated at a grid of plausible values. A property
counts if it holds at more than half of the points where it can be judged. The runs did not see each other's results. But all
proposals of the LLM arms come from one model, so twenty runs with the same idea are not twenty independent discoveries.

| property | LRU-SP | LLM-guided | LLM without feedback | LLM, subject disguised | GP, textbook | GP, mixed mutations | GP, 320 attempts | Random search |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| larger objects leave earlier | yes | 20 of 20 | 20 of 20 | 10 of 10 | 10 of 40 | 16 of 40 | 6 of 10 | 5 of 40 |
| among small ones size matters little: 100 bytes score less than 1.7 times as high as 50 | no | 19 of 20 | 20 of 20 | 10 of 10 | 5 of 40 | 9 of 40 | 4 of 10 | 5 of 40 |
| hits protect | yes | 20 of 20 | 20 of 20 | 10 of 10 | 4 of 40 | 7 of 40 | 6 of 10 | 3 of 40 |
| the protection flattens: hits 20 to 40 add less than half as much per hit as the second | no | 7 of 20 | 1 of 20 | 5 of 10 | 5 of 40 | 3 of 40 | 4 of 10 | 1 of 40 |
| the protection fades when an object has been idle for long, compared with its time in the cache | no | 13 of 20 | 1 of 20 | 1 of 10 | 0 of 40 | 0 of 40 | 0 of 10 | 0 of 40 |
| idle time saturates: from 100,000 to 1,000,000 requests the score rises less than threefold | no | 4 of 20 | 0 of 20 | 2 of 10 | 3 of 40 | 8 of 40 | 0 of 10 | 2 of 40 |
| an object without hits is spared at first: from 1,000 to 4,000 idle requests the score rises more than fivefold | no | 8 of 20 | 0 of 20 | 1 of 10 | 3 of 40 | 0 of 40 | 2 of 10 | 1 of 40 |

LLM-guided finalists with a property against those without, where both groups have at least four runs. Exact Mann-Whitney
test on the Twitter test clusters, not corrected for the number of properties.

| property | runs with / without | validation OMR, median | test OMR, median | p (test) |
|---|---:|---:|---:|---:|
| the protection flattens: hits 20 to 40 add less than half as much per hit as the second | 7 / 13 | 56.28 / 56.17 | 38.66 / 38.60 | 0.82 |
| the protection fades when an object has been idle for long, compared with its time in the cache | 13 / 7 | 55.97 / 56.50 | 38.51 / 38.96 | 0.037 |
| idle time saturates: from 100,000 to 1,000,000 requests the score rises less than threefold | 4 / 16 | 56.25 / 56.09 | 38.63 / 38.58 | 0.68 |
| an object without hits is spared at first: from 1,000 to 4,000 idle requests the score rises more than fivefold | 8 / 12 | 56.51 / 55.97 | 38.92 / 38.49 | 1.6e-05 |
