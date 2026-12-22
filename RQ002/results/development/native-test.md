# CPU time, latency and memory: development, test

Written by `python -m rq2.native development --split test`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 19 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SIEVE | 20 | 0.44 [0.43, 0.44] | 0.28 to 0.58 | 42 | 113 | 210 | 28 | 117 | 0.00 |
| FIFO | 22 | 0.47 [0.47, 0.48] | 0.29 to 0.62 | 42 | 137 | 253 | 24 | 116 | 0.00 |
| CLOCK | 24 | 0.53 [0.52, 0.53] | 0.34 to 0.71 | 43 | 148 | 297 | 24 | 116 | 0.00 |
| LRU | 24 | 0.53 [0.53, 0.54] | 0.39 to 0.71 | 44 | 126 | 242 | 28 | 117 | 0.00 |
| S3-FIFO | 36 | 0.79 [0.78, 0.81] | 0.52 to 0.97 | 48 | 206 | 434 | 32 | 123 | 8.00 |
| Sampled LRU | 42 | 0.89 [0.88, 0.88] | 0.53 to 1.08 | 48 | 311 | 762 | 24 | 115 | 0.00 |
| GDSF-footprint | 46 | 0.99 [0.98, 1.01] | 0.94 to 1.02 | 61 | 321 | 681 | 40 | 118 | 0.04 |
| GDSF *(comparator)* | 46 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 62 | 323 | 710 | 40 | 118 | 0.04 |
| LRU-SP | 51 | 1.04 [1.03, 1.08] | 0.67 to 1.27 | 50 | 415 | 1032 | 28 | 118 | 0.00 |
| **candidate** | 53 | 1.08 [1.07, 1.10] | 0.73 to 1.32 | 52 | 451 | 1223 | 32 | 118 | 0.00 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| candidate | 100.0 | +0.7 [-0.0, +7.0] | -1.6 | -0.7 | 1.06 |
| GDSF | 100.0 | +1.4 [-0.0, +12.9] | +0.0 | +0.0 | 1.00 |
