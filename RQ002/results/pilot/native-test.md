# CPU time, latency and memory: pilot, test

Written by `python -m rq2.native pilot --split test`. Intel(R) Xeon(R) Processor @ 2.10GHz, one pinned core,
5 repeats in changing order, 6 traces at their middle memory budget. Payload is neither stored nor copied.
Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it
is not the quotient of the two averages in the first column.

| policy | CPU ns per request | relative to the comparator [range of repeats] | single traces | median latency, ns | 99th percentile | 99.9th | bytes of metadata per object | largest use of the budget, % | largest difference from the simulator's misses, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SIEVE | 16 | 0.33 [0.33, 0.34] | 0.27 to 0.42 | 38 | 84 | 122 | 28 | 100 | 0.00 |
| LRU | 18 | 0.37 [0.36, 0.38] | 0.30 to 0.44 | 40 | 80 | 105 | 28 | 100 | 0.00 |
| CLOCK | 18 | 0.38 [0.37, 0.39] | 0.30 to 0.46 | 38 | 96 | 133 | 24 | 99 | 0.00 |
| FIFO | 18 | 0.38 [0.38, 0.40] | 0.27 to 0.50 | 40 | 85 | 111 | 24 | 99 | 0.00 |
| GDSF | 28 | 0.56 [0.54, 0.60] | 0.48 to 0.72 | 49 | 121 | 154 | 40 | 110 | 73.48 |
| GDSF-footprint | 28 | 0.57 [0.55, 0.60] | 0.50 to 0.70 | 50 | 126 | 160 | 40 | 108 | 73.48 |
| S3-FIFO | 30 | 0.64 [0.62, 0.66] | 0.56 to 0.80 | 40 | 155 | 211 | 32 | 101 | 0.30 |
| **candidate** | 49 | 0.96 [0.92, 1.00] | 0.76 to 1.09 | 39 | 274 | 420 | 28 | 100 | 0.00 |
| LRU-SP *(comparator)* | 49 | 1.00 [1.00, 1.00] | 1.00 to 1.00 | 39 | 249 | 342 | 28 | 101 | 0.00 |
| Sampled LRU | 49 | 1.02 [0.99, 1.05] | 0.79 to 1.97 | 40 | 264 | 370 | 24 | 99 | 0.00 |

The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects
resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number
of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean
miss ratios.

| policy | largest use of the budget, % | misses against the simulator, % [range over traces] | misses against the comparator, % | the same in the simulator, % | CPU time relative to the comparator, one repeat |
|---|---:|---:|---:|---:|---:|
| candidate | 99.6 | +0.2 [+0.0, +1.3] | -3.3 | -3.4 | 0.91 |
| LRU-SP | 99.8 | +0.2 [+0.0, +1.1] | +0.0 | +0.0 | 1.00 |
