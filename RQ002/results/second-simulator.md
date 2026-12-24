# A second simulator on the systems of all four tests

Written by `python scripts/second_simulator.py` after the tests. It decides nothing. The simulator, tests/second_simulator.cpp, was written by an AI reviewer
from the documents alone. The control was added last.

## The stored results, replayed anew

Five policies (the program, its control, GDSF, GDSP with the first request as in the paper, LRU), three cache sizes; compared are misses and missed bytes.

| test | logs | results compared | different |
|---|---:|---:|---:|
| first | 45 | 675 | 0 |
| first, Meta CDN logs corrected | 3 | 45 | 0 |
| second | 55 | 825 | 0 |
| third | 120 | 1800 | 0 |
| fourth | 74 | 1110 | 0 |

In the first run 36 results of the first test differed, all on the Meta CDN logs: the second simulator added up bytes in 32 bits, and the published files give
objects of unknown size 4,294,967,295 bytes. That was repaired. What the logs without these objects say: results/extension/known-sizes.md.

## Dearer memory of evicted objects

In the tests every remembered object costs 8 bytes; our native cache keeps the time, the count and a fingerprint of three bytes in them. The whole key and a link would take
20. Fewer misses in percent [95% interval].

| test | program against GDSF, 8 bytes | 20 bytes | control against GDSF, 8 bytes | 20 bytes | GDSP against GDSF, 20 bytes | program against GDSP, both 20 bytes | program against control, both 20 bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| **first** | +3.1 [+2.1, +4.0] | +2.3 [+1.2, +3.4] | +2.5 [+1.8, +3.4] | +2.0 [+1.2, +2.9] | +1.5 [+0.6, +2.4] | +0.8 [+0.2, +1.5] | +0.3 [-0.1, +0.7] |
| ... Twitter | +3.3 [+1.4, +5.6] | +1.3 [-1.2, +3.8] | +3.2 [+1.6, +5.2] | +1.9 [-0.1, +3.9] | +1.3 [-0.8, +3.5] | -0.0 [-1.3, +1.7] | -0.6 [-1.4, +0.5] |
| ... CloudPhysics | +2.9 [+2.0, +3.9] | +2.9 [+2.0, +3.9] | +2.1 [+1.4, +3.0] | +2.1 [+1.4, +3.0] | +1.6 [+1.0, +2.3] | +1.3 [+0.9, +1.8] | +0.8 [+0.5, +1.2] |
| **second** | +3.1 [+2.2, +4.1] | +2.5 [+1.6, +3.6] | +2.1 [+1.5, +2.9] | +1.8 [+1.1, +2.5] | +1.4 [+0.8, +2.0] | +1.2 [+0.6, +1.9] | +0.8 [+0.4, +1.3] |
| ... Twitter | +3.0 [+1.4, +4.8] | +1.7 [+0.0, +3.4] | +2.3 [+1.0, +4.1] | +1.5 [+0.2, +3.1] | +1.2 [-0.0, +2.5] | +0.5 [-0.7, +1.7] | +0.2 [-0.5, +0.9] |
| ... CloudPhysics | +3.2 [+2.1, +4.5] | +3.1 [+2.0, +4.4] | +2.0 [+1.3, +2.8] | +2.0 [+1.3, +2.8] | +1.5 [+0.9, +2.1] | +1.6 [+1.0, +2.4] | +1.2 [+0.7, +1.8] |
| **first and second** | +3.1 [+2.4, +3.8] | +2.4 [+1.8, +3.2] | +2.3 [+1.8, +2.9] | +1.9 [+1.3, +2.4] | +1.4 [+0.9, +1.9] | +1.0 [+0.6, +1.5] | +0.6 [+0.3, +0.9] |
| ... Twitter | +3.1 [+1.9, +4.5] | +1.6 [+0.2, +3.0] | +2.6 [+1.6, +3.9] | +1.6 [+0.5, +2.8] | +1.2 [+0.1, +2.3] | +0.4 [-0.6, +1.3] | -0.0 [-0.7, +0.6] |
| ... CloudPhysics | +3.0 [+2.3, +3.9] | +3.0 [+2.3, +3.8] | +2.1 [+1.6, +2.6] | +2.0 [+1.5, +2.6] | +1.5 [+1.1, +2.0] | +1.5 [+1.1, +2.0] | +1.0 [+0.7, +1.4] |
| **third** | +4.1 [+3.4, +4.9] | +4.0 [+3.3, +4.9] | +2.7 [+2.2, +3.4] | +2.7 [+2.1, +3.3] | +2.0 [+1.6, +2.6] | +2.1 [+1.7, +2.4] | +1.4 [+1.0, +1.8] |
| ... CloudPhysics | +2.6 [+1.5, +4.1] | +2.6 [+1.5, +4.0] | +1.6 [+0.9, +2.6] | +1.6 [+0.9, +2.5] | +1.3 [+0.6, +2.2] | +1.3 [+0.8, +1.9] | +1.0 [+0.5, +1.6] |
| ... Alibaba | +5.6 [+4.2, +7.2] | +5.6 [+4.2, +7.2] | +4.3 [+3.2, +5.7] | +4.3 [+3.2, +5.7] | +2.8 [+2.0, +3.9] | +2.8 [+2.1, +3.7] | +1.3 [+1.0, +1.8] |
| ... Tencent block | +4.9 [+3.7, +6.3] | +4.9 [+3.7, +6.2] | +2.9 [+1.7, +4.2] | +2.9 [+1.6, +4.1] | +2.5 [+1.7, +3.4] | +2.5 [+1.8, +3.2] | +2.1 [+1.3, +3.2] |
| **fourth** | +5.4 [+4.5, +6.4] | +5.4 [+4.4, +6.4] | +3.2 [+2.6, +3.9] | +3.2 [+2.6, +3.9] | +3.1 [+2.4, +3.9] | +2.3 [+1.8, +3.0] | +2.3 [+1.8, +2.8] |
| ... Alibaba | +4.7 [+3.5, +6.0] | +4.6 [+3.5, +6.0] | +2.6 [+1.9, +3.3] | +2.5 [+1.9, +3.3] | +2.3 [+1.4, +3.4] | +2.4 [+1.5, +3.6] | +2.2 [+1.5, +3.1] |
| ... Tencent block | +6.1 [+4.7, +7.7] | +6.1 [+4.7, +7.6] | +3.8 [+2.8, +5.1] | +3.8 [+2.8, +5.0] | +3.8 [+2.7, +5.1] | +2.3 [+1.7, +3.1] | +2.3 [+1.7, +3.1] |

## A request that is longer than the cached copy is a miss

Third test. An object is an address, as in the test, but a longer request replaces the copy, and a shorter one leaves it as it is. On CloudPhysics every address
has one length, so nothing changes there. Object miss ratios in percent.

| policy | average | fewer misses than GDSF, % [95%] | systems won | worst system, % more misses | CloudPhysics (45) | Alibaba (30) | Tencent block (29) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **the program** | 51.18 | +3.4 [+2.7, +4.2] | 101 of 104 | +0.8 | 64.89 | 44.84 | 43.80 |
| control, best of 40 settings | 51.73 | +2.4 [+1.9, +3.0] | 98 of 104 | +3.6 | 65.55 | 45.25 | 44.38 |
| GDSP, first request as in the paper | 52.06 | +1.8 [+1.3, +2.3] | 95 of 104 | +0.8 | 65.76 | 45.89 | 44.54 |
| GDSF | 53.00 |  |  |  | 66.63 | 46.94 | 45.43 |
| LRU | 57.74 | -8.9 [-10.9, -7.3] | 2 of 104 | +175.7 | 71.84 | 51.92 | 49.46 |

## What we had expected

Written in the script before its first complete run.

| expected | result | held |
|---|---|---|
| both simulators agree everywhere | 36 results differed in the first run; now 0 of 4,455 do | only after a repair of the second |
| 20 bytes cost the program at most half a point on Twitter | 2.0 and 1.3 points | **no** |
| ... and next to nothing on disks | at most 0.05 points | yes |
| with a longer request as a miss it keeps more than 3% | +3.4 [+2.7, +4.2] | yes |
