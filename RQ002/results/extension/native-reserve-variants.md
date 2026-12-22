# CPU time, latency and memory: extension, reserve, variants

Written by `python -m rq2.native extension --split reserve --variants`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 10 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GDSF *(comparator)* | 51 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 68 | 425 | 1017 | 40 | 108 | 0.00 |
| **candidate** | 61 | 1.21 [1.18, 1.21] | 1.13 to 1.29 | 76 | 493 | 1201 | 52 | 106 | 0.62 |
| control | 62 | 1.23 [1.20, 1.24] | 1.13 to 1.31 | 71 | 469 | 1198 | 48 | 107 | 0.49 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| GDSF | 100.0 | +0.6 [+0.0, +3.0] | +0.0 | +0.0 | 1.00 |
| control | 100.0 | +0.9 [+0.1, +4.7] | -3.6 | -3.8 | 1.23 |
| candidate | 100.0 | +0.9 [+0.1, +4.6] | -3.5 | -3.6 | 1.24 |
