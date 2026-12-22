# CPU time, latency and memory: development, test, variants

Written by `python -m rq2.native development --split test --variants`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 19 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GDSF *(comparator)* | 49 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 64 | 337 | 785 | 40 | 118 | 0.04 |
| **candidate** | 57 | 1.10 [1.07, 1.10] | 0.71 to 1.32 | 54 | 461 | 1292 | 32 | 118 | 0.00 |
| **candidate on 32 residents** | 194 | 3.55 [3.49, 3.62] | 2.16 to 5.14 | 74 | 1905 | 6025 | 32 | 117 | 0.00 |
| **candidate on 64 residents** | 552 | 10.10 [9.86, 10.27] | 5.73 to 14.82 | 126 | 5535 | 15252 | 32 | 118 | 0.00 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| candidate | 100.0 | +0.7 [-0.0, +7.0] | -1.6 | -0.7 | 1.11 |
| candidate on 64 residents | 100.0 | +0.8 [+0.0, +7.8] | -4.2 | -3.5 | 10.20 |
| candidate on 32 residents | 100.0 | +0.8 [-0.0, +8.2] | -4.3 | -3.5 | 3.56 |
| GDSF | 100.0 | +1.4 [-0.0, +12.9] | +0.0 | +0.0 | 1.00 |
