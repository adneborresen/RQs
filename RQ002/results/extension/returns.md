# Do objects that came back soon come back soon again?

Written by `python scripts/returns.py`: GDSF (metadata counted as size) on the first 2,000,000 requests of the development clusters,
middle budget. `x` says how far the clock L moved while an object was away, in units of what one hit is worth for its size.
Shares of the entering objects that are requested again before L has moved by 4 more units, in percent.

| cluster | entries that are returns, % | never seen before | x at most 1 | x 1 to 8 | x more than 8 | `away * clock / now` over the true move, median [quartiles] |
|---|---:|---:|---:|---:|---:|---:|
| twitter-12 | 1 | 48 | 34 | 29 | 15 | 0.85 [0.74, 0.92] |
| twitter-19 | 46 | 12 | 44 | 30 | 12 | 0.98 [0.98, 0.99] |
| twitter-25 | 19 | 7 | - | 35 | 9 | 0.99 [0.98, 1.00] |
| twitter-26 | 20 | 97 | 79 | 56 | 25 | 0.95 [0.76, 1.18] |
| twitter-29 | 65 | 28 | 43 | 37 | 26 | 0.84 [0.81, 0.86] |
| twitter-33 | 70 | 28 | 63 | 62 | 52 | 0.94 [0.93, 0.95] |
| twitter-34 | 72 | 16 | 31 | 29 | 17 | 0.96 [0.93, 0.98] |
| twitter-49 | 93 | 45 | 71 | 48 | 45 | 0.96 [0.94, 0.98] |
| twitter-51 | 94 | 40 | 39 | 35 | 26 | 0.85 [0.83, 0.88] |
| **mean of the clusters** |  | 36 | 50 | 40 | 25 |  |

The share is higher after a short absence (x at most 1) than after a long one (x more than 8) in 8 of 8 clusters. The last
column: programs cannot store L with an evicted key, so they estimate its move from the time away and the mean speed of L.
