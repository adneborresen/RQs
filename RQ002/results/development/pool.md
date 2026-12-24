# A pool of remembered candidates

Written by `python scripts/pool.py`, after the tests. The frozen rule of the main study with more random objects per eviction, and with a pool: the
best objects that were compared but not evicted are compared again at the next eviction, with new scores. Object miss ratios in percent.

| new random objects per eviction | remembered ones | nine search clusters | fewer misses than GDSF, % | nine validation clusters | fewer misses than GDSF, % |
|---:|---:|---:|---:|---:|---:|
| 8 | 0 | 39.58 | -1.8 | 55.70 | -1.4 |
| 12 | 0 | 39.22 | -0.8 | 55.05 | -0.3 |
| 16 | 0 | 39.03 | -0.4 | 54.71 | +0.4 |
| 32 | 0 | 38.69 | +0.5 | 54.20 | +1.3 |
| 64 | 0 | 38.48 | +1.1 | 53.99 | +1.7 |
| 4 | 4 | 39.96 | -2.8 | 55.83 | -1.7 |
| 4 | 12 | 39.92 | -2.7 | 55.73 | -1.5 |
| 8 | 8 | 39.38 | -1.3 | 54.88 | +0.1 |
| 8 | 16 | 39.38 | -1.3 | 54.85 | +0.1 |
| 8 | 24 | 39.40 | -1.3 | 54.85 | +0.1 |
| 16 | 8 | 38.97 | -0.2 | 54.36 | +1.0 |
| 16 | 16 | 38.98 | -0.2 | 54.35 | +1.0 |

A pool helps little, and its size hardly matters: eight new and eight remembered objects are about as good as 12 to 16 new ones. The reason is
arithmetic. With eight new objects per eviction, the cache has to evict one of every eight objects that it sees, pool or not.
