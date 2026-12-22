# CPU time, latency and memory: extension, reserve, cloudphysics, variants

Written by `python -m rq2.native extension --split reserve --source cloudphysics --variants`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 30 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GDSF *(comparator)* | 86 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 92 | 801 | 2553 | 40 | 102 | 0.01 |
| **candidate** | 105 | 1.22 [1.19, 1.24] | 1.14 to 1.29 | 111 | 897 | 2949 | 52 | 102 | 3.90 |
| control | 105 | 1.23 [1.21, 1.24] | 1.16 to 1.50 | 104 | 911 | 3009 | 48 | 102 | 3.77 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| GDSF | 100.0 | +0.4 [+0.0, +1.2] | +0.0 | +0.0 | 1.00 |
| control | 100.0 | +0.6 [-0.1, +3.9] | -2.3 | -2.5 | 1.21 |
| candidate | 100.0 | +0.3 [-1.8, +2.6] | -3.3 | -3.2 | 1.19 |
