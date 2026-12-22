# CPU time, latency and memory: extension, reserve

Written by `python -m rq2.native extension --split reserve`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 10 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SIEVE | 21 | 0.46 [0.44, 0.46] | 0.33 to 0.55 | 43 | 134 | 344 | 28 | 114 | 0.00 |
| FIFO | 23 | 0.50 [0.49, 0.52] | 0.36 to 0.62 | 43 | 156 | 309 | 24 | 107 | 0.00 |
| CLOCK | 26 | 0.56 [0.55, 0.56] | 0.45 to 0.66 | 44 | 186 | 392 | 24 | 106 | 0.00 |
| LRU | 26 | 0.57 [0.54, 0.58] | 0.44 to 0.70 | 47 | 143 | 295 | 28 | 105 | 0.00 |
| S3-FIFO | 38 | 0.82 [0.78, 0.82] | 0.64 to 0.95 | 49 | 266 | 677 | 32 | 109 | 1.26 |
| Sampled LRU | 43 | 0.91 [0.90, 0.93] | 0.75 to 1.01 | 50 | 397 | 956 | 24 | 104 | 0.00 |
| GDSF-footprint | 47 | 0.97 [0.95, 1.03] | 0.93 to 1.02 | 61 | 387 | 922 | 40 | 105 | 0.00 |
| GDSF *(comparator)* | 48 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 65 | 400 | 943 | 40 | 108 | 0.00 |
| LRU-SP | 50 | 1.03 [0.99, 1.07] | 0.86 to 1.17 | 53 | 523 | 1310 | 28 | 104 | 0.00 |
| **candidate of the main study** | 51 | 1.07 [1.05, 1.12] | 0.90 to 1.18 | 54 | 554 | 1418 | 32 | 104 | 0.00 |
| **candidate** | 57 | 1.20 [1.16, 1.23] | 1.12 to 1.30 | 72 | 465 | 1123 | 52 | 106 | 0.62 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| candidate | 100.0 | +0.9 [+0.1, +4.6] | -3.5 | -3.6 | 1.21 |
| GDSF | 100.0 | +0.6 [+0.0, +3.0] | +0.0 | +0.0 | 1.00 |
