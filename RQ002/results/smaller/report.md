# The LLM runs once more with a smaller model

Written by `python -m rq2.smaller`. Plan and predictions: [docs/SMALLER_MODEL.md](../../docs/SMALLER_MODEL.md). Predictions 1 to 7 were committed before the first
call, 8 and 9 after these runs had been tested and before genetic programming went on from them. This decides nothing: the test traffic had been open since
the main study.

## Finalists of the runs

Median miss ratios in percent, 20 runs each (genetic programming and random search 40). First column: the best rule of a run on the nine search clusters; then its finalist.

| runs | search clusters | validation clusters | **test clusters** (Twitter) | CloudPhysics | best and worst run, test clusters |
|---|---:|---:|---:|---:|---:|
| first model, with feedback | 39.58 | 56.20 | 38.63 | 61.56 | 38.23 - 39.13 |
| first model, without feedback | 39.78 | 55.82 | 38.47 | 61.54 | 38.42 - 38.74 |
| first model, with feedback, first 8 attempts | 39.84 | 55.80 | 38.52 | 61.59 | 38.45 - 38.95 |
| first model, without feedback, first 8 attempts | 39.81 | 55.79 | 38.47 | 61.54 | 38.45 - 38.94 |
| first model, with feedback, first 8 attempts, then 24 by genetic programming | 39.83 | 55.77 | 38.52 | 61.54 | 38.17 - 38.95 |
| smaller model, with feedback | 39.79 | 55.96 | 38.57 | 61.56 | 38.42 - 38.97 |
| smaller model, without feedback | 39.99 | 56.24 | 38.98 | 61.84 | 38.44 - 39.06 |
| smaller model, with feedback, first 8 attempts | 39.99 | 56.30 | 39.00 | 62.14 | 38.98 - 40.29 |
| smaller model, without feedback, first 8 attempts | 39.99 | 56.30 | 39.00 | 62.14 | 38.44 - 40.72 |
| smaller model, with feedback, first 8 attempts, then 24 by genetic programming | 39.98 | 56.22 | 38.93 | 62.07 | 38.42 - 41.18 |
| GP, textbook | 41.22 | 59.95 | 41.91 | 63.21 | 39.60 - 43.35 |
| GP, mixed mutations | 41.21 | 59.52 | 41.57 | 63.17 | 40.04 - 43.34 |
| Random search | 42.46 | 60.42 | 42.47 | 65.19 | 40.04 - 43.72 |

## Comparisons

Fewer misses in percent [95% interval over runs and clusters], and how many of the 20 pairs of runs the first one wins. Positive: the first has fewer misses.

|  | Twitter test clusters | pairs won | CloudPhysics | pairs won |
|---|---:|---:|---:|---:|
| smaller model, with feedback against GP, textbook | +8.2 [+5.7, +10.9] | 20 of 20 | +4.2 [+3.0, +5.6] | 20 of 20 |
| smaller model, with feedback against GP, mixed mutations | +7.2 [+5.2, +9.4] | 20 of 20 | +2.6 [+1.6, +3.8] | 18 of 20 |
| smaller model, with feedback against Random search | +7.8 [+5.3, +10.5] | 20 of 20 | +4.4 [+3.1, +5.9] | 20 of 20 |
| smaller model, without feedback against GP, textbook | +7.5 [+5.0, +10.3] | 20 of 20 | +4.0 [+2.8, +5.5] | 20 of 20 |
| smaller model, without feedback against GP, mixed mutations | +6.5 [+4.6, +8.6] | 20 of 20 | +2.4 [+1.4, +3.7] | 18 of 20 |
| smaller model, with feedback, first 8 attempts against GP, mixed mutations | +6.0 [+4.4, +8.0] | 20 of 20 | +1.8 [+0.9, +2.8] | 15 of 20 |
| smaller model, with feedback against smaller model, without feedback | +0.7 [+0.3, +1.2] | 18 of 20 | +0.2 [-0.3, +0.5] | 12 of 20 |
| smaller model, with feedback against smaller model, with feedback, first 8 attempts | +1.2 [+0.6, +1.9] | 20 of 20 | +0.8 [+0.5, +1.2] | 19 of 20 |
| smaller model, without feedback against smaller model, without feedback, first 8 attempts | +0.6 [-0.1, +1.5] | 10 of 20 | +0.5 [+0.1, +1.0] | 9 of 20 |
| smaller model, with feedback against smaller model, with feedback, first 8 attempts, then 24 by genetic programming | +0.9 [+0.2, +1.8] | 16 of 20 | +0.6 [+0.3, +1.0] | 17 of 20 |
| first model, with feedback against smaller model, with feedback | -0.1 [-0.6, +0.4] | 9 of 20 | +0.0 [-0.3, +0.3] | 10 of 20 |
| first model, without feedback against smaller model, without feedback | +1.0 [+0.6, +1.4] | 18 of 20 | +0.2 [-0.2, +0.5] | 12 of 20 |
| first model, with feedback, first 8 attempts against smaller model, with feedback, first 8 attempts | +1.2 [+0.6, +1.8] | 20 of 20 | +0.7 [+0.3, +1.0] | 19 of 20 |
| first model, with feedback against first model, without feedback | -0.4 [-0.9, +0.2] | 6 of 20 | -0.0 [-0.3, +0.2] | 11 of 20 |
| LRU-SP with two tuned constants against smaller model, with feedback | +0.4 [+0.1, +0.7] | 16 of 20 | +0.1 [-0.1, +0.3] | 10 of 20 |

Of the lead over the mixed form of genetic programming 85% is there after eight attempts on the Twitter test clusters and 70% on CloudPhysics.

Not planned: does feedback help the smaller model more than the first? Its effect on the misses of the finalists, smaller model minus first: -1.1% [-1.7, -0.5] on the Twitter test clusters, -0.2% [-0.6, +0.3] on CloudPhysics. Negative: it helps the smaller model more. Part of this is damage to the first model: the 8 of its guided runs whose finalist spares new objects have 1.1% more misses on the Twitter test clusters than the runs without feedback that have the same numbers, the other 12 have 0.1% fewer.

## What the model brings along, and what the other attempts add

| runs | LRU-SP or a near copy in the first eight proposals | ... with constants of its own | LRU-SP only in a later round | never | best rule on the search clusters after 8 attempts, median | improvement by attempts 9 to 32, median, points | attempts wasted |
|---|---:|---:|---:|---:|---:|---:|---:|
| first model, with feedback | 20 of 20 | 20 | 0 | 0 | 39.84 | 0.26 | 0.0% |
| first model, without feedback | 20 of 20 | 20 | 0 | 0 | 39.81 | 0.05 | 0.0% |
| smaller model, with feedback | 19 of 20 | 1 | 1 | 0 | 39.99 | 0.20 | 0.3% |
| smaller model, without feedback | 18 of 20 | 0 | 2 | 0 | 39.99 | 0.00 | 0.2% |

Genetic programming, when it goes on from the same first eight proposals, improves the best rule on the search clusters in 12 of 20 runs of the smaller model, by 0.01 points in the median, and in 10 of 20 runs of the first model, by 0.00. With feedback the smaller model improves it in 20 runs, without in 3.

## What the finalists share

Counted by behaviour, not by text, as in [mechanisms.md](../development/mechanisms.md): 100 bytes score less than 1.7 times as high as 50; an object without a hit scores more than 2.2 times
as high as one with a hit that was idle as long (2 in LRU-SP); and an object without hits gets a grace period, which hurts on new systems.

| runs | small sizes are evened out | a first request counts for less | one of the two or both | new objects are spared at first |
|---|---:|---:|---:|---:|
| first model, with feedback | 19 of 20 | 20 of 20 | 20 of 20 | 8 of 20 |
| first model, without feedback | 20 of 20 | 20 of 20 | 20 of 20 | 0 of 20 |
| first model, with feedback, first 8 attempts | 10 of 20 | 17 of 20 | 20 of 20 | 0 of 20 |
| first model, without feedback, first 8 attempts | 20 of 20 | 19 of 20 | 20 of 20 | 0 of 20 |
| first model, with feedback, first 8 attempts, then 24 by genetic programming | 11 of 20 | 14 of 20 | 20 of 20 | 0 of 20 |
| smaller model, with feedback | 11 of 20 | 15 of 20 | 18 of 20 | 0 of 20 |
| smaller model, without feedback | 0 of 20 | 8 of 20 | 8 of 20 | 0 of 20 |
| smaller model, with feedback, first 8 attempts | 1 of 20 | 1 of 20 | 2 of 20 | 0 of 20 |
| smaller model, without feedback, first 8 attempts | 0 of 20 | 2 of 20 | 2 of 20 | 0 of 20 |
| smaller model, with feedback, first 8 attempts, then 24 by genetic programming | 0 of 20 | 9 of 20 | 9 of 20 | 0 of 20 |

## How much less a first request counts

Only proposals in which it counts for less than in LRU-SP, on the search clusters. "Always first": objects without a hit score more than 50 times as high as others that were
idle as long, so they practically always leave before them. "Better": fewer misses than LRU-SP on the search clusters.

| runs | first 8 attempts, always first | first 8 attempts, less extreme | attempts 9 to 32, always first | attempts 9 to 32, less extreme |
|---|---:|---:|---:|---:|
| first model, with feedback | 0, 0 better | 37, 18 better | 0, 0 better | 446, 406 better |
| first model, without feedback | 0, 0 better | 45, 28 better | 4, 2 better | 376, 125 better |
| smaller model, with feedback | 9, 0 better | 3, 0 better | 26, 2 better | 156, 110 better |
| smaller model, without feedback | 22, 0 better | 2, 1 better | 203, 0 better | 11, 1 better |
| smaller model, with feedback, first 8 attempts, then 24 by genetic programming | 9, 0 better | 3, 0 better | 13, 0 better | 29, 12 better |

## What we had predicted

| prediction | result | held |
|---|---|---|
| 1. LRU-SP or a near copy among the first eight proposals in at least 15 of 20 guided runs | 19 of 20 | yes |
| 2. at least 4% fewer misses than both forms of genetic programming, intervals above zero | 8.2% [5.7, 10.9] and 7.2% [5.2, 9.4] | yes |
| 3. more misses than the first model, but less than 3% more | -0.1% [-0.6, +0.4] | **no** |
| 4. at least 80% of the lead over the mixed form after eight attempts | 85% | yes |
| 5. with and without feedback less than 1% apart on the test clusters | -0.7% [-1.2, -0.3] | yes |
| 6. attempts 9 to 32 improve the best rule on the search clusters by more than 0.26 points | 0.20 points | **no** |
| 7. more than 2% of the attempts wasted | 0.2% | **no** |
| 8. genetic programming after the first eight proposals improves the best rule on the search clusters by less than 0.10 points | 0.01 points | yes |
| 9. the guided runs have fewer misses than these runs, interval above zero | 0.9% [0.2, 1.8] | yes |

## The calls

| runs | calls | output tokens per call | seconds per call | other tools used |
|---|---:|---:|---:|---:|
| first model, with feedback | 80 | 4,511 | 43 | 0 |
| first model, without feedback | 80 | 3,353 | 30 | 0 |
| smaller model, with feedback | 80 | 12,312 | 56 | 0 |
| smaller model, without feedback | 80 | 11,555 | 53 | 0 |
