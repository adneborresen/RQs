# Results: development

Written by `python -m rq2.report development` from the raw counts in `test/`. OMR and BMR are object and byte
miss ratios in percent. Budgets of a trace, then traces of a source, then sources weigh the same.
All policies on all traces: `traces.csv`. The finalist of every search run: `runs.csv`.

* candidate: `age * (size + 30) / (min(hits, 3 * (res - age) / age) + 0.1)` (LLM-guided, run 12, attempt 25)
* comparator: GDSF, the best baseline on validation traffic

## Leaderboard

OMR and interval: Twitter and CloudPhysics, equal weight. BMR: all sources.

| policy | OMR | fewer misses than the comparator, % [95% interval] | Twitter | CloudPhysics | Wikimedia | Meta KV | BMR |
|---|---:|---:|---:|---:|---:|---:|---:|
| GDSF, metadata counted as size | 48.86 | +0.1 [-0.0, +0.1] | 38.3 | 59.4 | 63.8 | 31.7 | 64.0 |
| GDSF *(comparator)* | 48.88 |  | 38.3 | 59.4 | 63.8 | 31.6 | 64.2 |
| best rule of GP after the LLM's first batch | 49.53 | -1.3 [-2.2, -0.5] | 38.2 | 60.9 | 68.3 | 33.3 | 62.9 |
| **LLM candidate** | 49.71 | -1.7 [-2.7, -0.7] | 38.2 | 61.2 | 66.9 | 33.6 | 61.8 |
| best rule of LLM-guided = LLM candidate | 49.71 | -1.7 [-2.7, -0.7] | 38.2 | 61.2 | 66.9 | 33.6 | 61.8 |
| best rule of LLM, subject disguised | 49.76 | -1.8 [-2.7, -0.9] | 38.3 | 61.2 | 67.2 | 33.9 | 61.8 |
| best rule of this session's own run | 49.94 | -2.2 [-3.2, -1.2] | 38.5 | 61.4 | 67.2 | 33.7 | 62.1 |
| best rule of LLM without feedback | 49.96 | -2.2 [-3.2, -1.3] | 38.5 | 61.4 | 67.2 | 33.7 | 62.5 |
| LRU-SP, best of 40 settings | 50.00 | -2.3 [-3.4, -1.3] | 38.5 | 61.5 | 67.0 | 33.8 | 62.1 |
| best rule of GP, 320 attempts | 50.04 | -2.4 [-3.3, -1.5] | 38.8 | 61.3 | 67.8 | 33.9 | 62.8 |
| LRU-SP | 50.57 | -3.5 [-4.8, -2.3] | 39.0 | 62.1 | 68.5 | 34.2 | 63.0 |
| best rule of GP, 1,600 attempts (runs of 1,600) | 50.78 | -3.9 [-5.2, -2.6] | 39.2 | 62.4 | 68.9 | 34.5 | 63.1 |
| S3-FIFO, best of 40 settings | 50.96 | -4.2 [-6.1, -2.4] | 39.6 | 62.3 | 68.2 | 37.2 | 59.2 |
| best rule of GP, textbook | 51.03 | -4.4 [-5.8, -3.0] | 39.6 | 62.5 | 69.5 | 35.1 | 63.5 |
| S3-FIFO | 51.08 | -4.5 [-6.3, -2.8] | 39.9 | 62.3 | 68.0 | 37.3 | 59.1 |
| Frequency per byte | 51.20 | -4.7 [-6.2, -3.5] | 40.7 | 61.7 | 68.3 | 34.3 | 64.4 |
| best rule of GP, mixed mutations | 51.23 | -4.8 [-6.1, -3.6] | 40.8 | 61.7 | 69.2 | 34.7 | 64.3 |
| ARC | 51.50 | -5.4 [-7.4, -3.5] | 40.6 | 62.4 | 68.7 | 38.7 | 59.9 |
| best rule of Random search | 51.67 | -5.7 [-7.7, -3.9] | 40.1 | 63.3 | 70.7 | 37.4 | 59.9 |
| Hyperbolic-size | 52.09 | -6.6 [-8.5, -4.8] | 41.1 | 63.1 | 70.0 | 35.2 | 64.4 |
| Size-adjusted LRU | 52.20 | -6.8 [-8.7, -5.0] | 41.2 | 63.2 | 70.6 | 36.0 | 64.5 |
| SIEVE | 52.35 | -7.1 [-9.8, -4.6] | 41.0 | 63.7 | 69.7 | 38.3 | 60.5 |
| GreedyDual without a clock, best of 40 settings | 52.43 | -7.3 [-9.3, -5.5] | 39.9 | 65.0 | 75.8 | 35.5 | 63.3 |
| LRU-2, no history | 52.71 | -7.8 [-10.0, -5.8] | 41.4 | 64.0 | 71.7 | 39.2 | 61.1 |
| CLOCK | 53.60 | -9.7 [-12.4, -7.1] | 41.9 | 65.3 | 76.9 | 40.3 | 62.9 |
| Hyperbolic | 53.79 | -10.0 [-12.8, -7.6] | 42.2 | 65.4 | 76.7 | 39.9 | 62.9 |
| LRU on 8 samples | 54.02 | -10.5 [-13.3, -7.9] | 42.5 | 65.6 | 77.7 | 40.9 | 63.3 |
| LRU | 54.03 | -10.5 [-13.3, -7.9] | 42.5 | 65.6 | 77.6 | 40.9 | 63.3 |
| FIFO | 55.52 | -13.6 [-16.9, -10.6] | 44.5 | 66.5 | 79.6 | 41.5 | 64.6 |
| Random | 55.67 | -13.9 [-17.1, -11.0] | 44.8 | 66.6 | 79.9 | 41.7 | 64.7 |
| LFU | 59.58 | -21.9 [-28.1, -16.9] | 52.0 | 67.2 | 71.4 | 38.8 | 64.9 |
| (oracle) farthest reuse, 8 samples | 45.94 | +6.0 [+3.8, +8.4] | 33.9 | 57.9 | 62.5 | 32.4 | 53.5 |
| (oracle) reuse distance x size, 8 samples | 44.25 | +9.5 [+7.7, +11.4] | 33.1 | 55.4 | 60.0 | 29.5 | 57.4 |

![Miss ratio by memory budget](figures/miss-ratio-curves.png)

## Question 1: candidate against comparator

| condition | result | met |
|---|---:|---|
| 1. fewer misses, interval above zero | -1.68% [-2.72%, -0.71%] | no |
| 2a. BMR rises by at most 1 point | -2.33 points | yes |
| 2b. no source's OMR rises by more than 2 points | worst: Wikimedia +3.06 points | no |
| 3a. memory budget never exceeded | charged bytes: never, checked by the simulator after every request. Native tables, sized for the largest number of objects: up to 118% of the budget (comparator 118%) | yes, as charged |
| 3b. at most 25% more CPU time per request | +8% (single repeats +7% to +10%, single traces -27% to +32%, 4 of 19 above the limit) | yes |
| **practical win** | all of them | **no** |

Two further checks of condition 1, which decide nothing: a bootstrap-t interval gives -1.68% [-2.77%, -0.69%], a sign-flip test over traces p = 0.0039.

By source:

| source | traces | candidate OMR | comparator OMR | fewer misses, % | traces won |
|---|---:|---:|---:|---:|---:|
| Twitter | 19 | 38.23 | 38.32 | +0.2 [-1.4, +2.3] | 11 of 19 |
| CloudPhysics | 30 | 61.18 | 59.45 | -2.9 [-4.4, -1.7] | 6 of 30 |
| Wikimedia | 3 | 66.88 | 63.82 | -4.8 | 1 of 3 |
| Meta KV | 3 | 33.62 | 31.65 | -6.2 | 0 of 3 |
| **average of Twitter and CloudPhysics** | 49 | 49.71 | 48.88 | -1.7 [-2.7, -0.7] | 17 of 49 |
| average of all sources, descriptive | 55 | 49.98 | 48.31 | -3.5 | 18 of 55 |

![Candidate against comparator by source](figures/candidate-by-source.png)

The traces on which the candidate loses most (at most 8):

| trace | candidate OMR | comparator OMR | points | more misses, % |
|---|---:|---:|---:|---:|
| cloudphysics-19 | 82.45 | 75.32 | +7.13 | +9.5 |
| cloudphysics-66 | 45.26 | 39.30 | +5.96 | +15.2 |
| cloudphysics-93 | 80.95 | 75.12 | +5.83 | +7.8 |
| wikimedia-2016u | 50.39 | 44.96 | +5.43 | +12.1 |
| wikimedia-2019u | 71.58 | 66.49 | +5.10 | +7.7 |
| cloudphysics-75 | 28.36 | 24.38 | +3.98 | +16.3 |
| cloudphysics-76 | 34.63 | 31.10 | +3.54 | +11.4 |
| cloudphysics-58 | 32.50 | 29.55 | +2.95 | +10.0 |

At a single memory budget the largest loss is 44.7% more misses, on cloudphysics-66 at budget 3 of 3 (40.04 against 27.66).

### Missed bytes

Apart from condition 2a this decides nothing. BMR and interval: Twitter and CloudPhysics, equal weight. The candidate has 57.11 there and 61.84 over all sources.

| against | its BMR | the candidate misses more bytes, % [95% interval] | on traces | its BMR, all sources |
|---|---:|---:|---:|---:|
| GDSF | 59.84 | -4.6 [-6.6, -2.8] | 6 of 49 | 64.17 |
| S3-FIFO | 55.10 | +3.6 [+2.1, +5.5] | 36 of 49 | 59.14 |
| ARC | 55.66 | +2.6 [+1.2, +4.4] | 38 of 49 | 59.89 |
| SIEVE | 57.03 | +0.1 [-1.8, +2.0] | 25 of 49 | 60.55 |
| LRU | 58.85 | -3.0 [-3.9, -2.1] | 6 of 49 | 63.34 |
| LRU-SP | 58.47 | -2.3 [-3.2, -1.6] | 1 of 49 | 63.04 |

## Question 2: search methods

Finalist of every run. Test traffic: Twitter.

| method | runs | attempts per run | development, median | validation, median | test, median | test, mean | best run | worst run | standard deviation | test on all sources, median | wasted attempts per run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 20 | 32 | 39.58 | 56.20 | 38.63 | 38.64 | 38.23 | 39.13 | 0.26 | 50.31 | 0.0 |
| LLM without feedback | 20 | 32 | 39.78 | 55.82 | 38.47 | 38.50 | 38.42 | 38.74 | 0.08 | 50.23 | 0.0 |
| GP, textbook | 40 | 32 | 41.22 | 59.95 | 41.91 | 41.77 | 39.60 | 43.35 | 0.77 | 54.25 | 8.2 |
| GP, mixed mutations | 40 | 32 | 41.21 | 59.52 | 41.57 | 41.62 | 40.04 | 43.34 | 0.70 | 53.79 | 8.5 |
| Random search | 40 | 32 | 42.46 | 60.42 | 42.47 | 42.02 | 40.04 | 43.72 | 0.78 | 55.95 | 5.4 |
| This session's own run | 1 | 32 | 39.71 | 55.94 | 38.48 | 38.48 | 38.48 | 38.48 | - | 50.21 | 0.0 |
| LLM-guided, first batch only | 20 | 8 | 39.84 | 55.80 | 38.52 | 38.61 | 38.45 | 38.95 | 0.19 | 50.28 | 0.0 |
| LLM without feedback, first batch only | 20 | 8 | 39.81 | 55.79 | 38.47 | 38.50 | 38.45 | 38.94 | 0.11 | 50.22 | 0.0 |
| LLM, subject disguised | 10 | 32 | 39.68 | 56.09 | 38.65 | 38.63 | 38.30 | 38.97 | 0.21 | 50.42 | 0.0 |
| GP after the LLM's first batch | 20 | 32 | 39.83 | 55.77 | 38.52 | 38.60 | 38.17 | 38.95 | 0.22 | 50.28 | 2.5 |

Best development OMR after so many attempts, median over runs:

| method | best starting point | 8 attempts | 16 attempts | 24 attempts | 32 attempts |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 43.61 | 39.84 | 39.74 | 39.65 | 39.58 |
| LLM without feedback | 43.61 | 39.81 | 39.79 | 39.78 | 39.78 |
| GP, textbook | 43.61 | 43.61 | 42.63 | 41.58 | 41.22 |
| GP, mixed mutations | 43.61 | 43.61 | 42.56 | 41.66 | 41.21 |
| Random search | 43.61 | 43.61 | 43.10 | 42.67 | 42.46 |
| LLM, subject disguised | 43.61 | 39.84 | 39.82 | 39.73 | 39.68 |
| GP after the LLM's first batch | 43.61 | 39.84 | 39.84 | 39.83 | 39.83 |

Planned contrasts. Test traffic: Twitter. Negative differences favour LLM-guided search. p is the exact signed-rank test over
runs with the traffic fixed. "Equivalent": the interval over runs and traffic together lies within 1%.

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP, textbook | -8.10 | fewer misses | [-8.67, -7.50] | [-10.59, -5.76] | [-10.74, -5.68] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 3.5e-10 |
| GP, mixed mutations | -7.06 | fewer misses | [-7.63, -6.50] | [-9.05, -5.23] | [-9.24, -5.17] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 3.5e-10 |
| LLM without feedback | +0.37 | more misses, negligible; equivalent | [+0.06, +0.68] | [-0.08, +0.73] | [-0.18, +0.89] | 6-14 | 0.048 | 0.048 | 0.32 | 0.05 |
| Random search | -7.72 | fewer misses | [-8.56, -6.81] | [-10.06, -5.45] | [-10.34, -5.30] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 1.7e-10 |

The sentences of the plan. Each needs a significant advantage over every method named there; below 1% a difference is negligible.

* "LLM-guided evolution finds better policies than genetic programming": **supported**.
* "Feedback helps": **not supported**, and the difference to LLM without feedback is negligible.

Did the searches learn the task or the development clusters? The same finalists on three sets of clusters:

| misses compared with LRU-SP, median run, % | development | validation | test |
|---|---:|---:|---:|
| LLM-guided, first 8 attempts | -0.35 | -0.88 | -1.25 |
| LLM-guided, all 32 | -1.02 | -0.18 | -0.96 |
| no feedback, first 8 | -0.44 | -0.90 | -1.37 |
| no feedback, all 32 | -0.47 | -0.84 | -1.36 |
| first 8 by the LLM, 24 by GP | -0.35 | -0.93 | -1.25 |

![Generalisation](figures/generalisation.png)

Finalists of all runs against published formulas, more misses in % [interval over traffic], and how many runs beat them:

| method | LRU-SP | LRU-SP, best of 40 settings | GDSF |
|---|---:|---:|---:|
| LLM-guided | -0.9 [-1.5, -0.4], 18 of 20 | +0.5 [+0.0, +0.9], 4 of 20 | +0.8 [-1.3, +2.7], 2 of 20 |
| LLM without feedback | -1.3 [-2.0, -0.6], 20 of 20 | +0.1 [+0.0, +0.2], 7 of 20 | +0.5 [-1.4, +2.1], 0 of 20 |
| GP, textbook | +7.1 [+5.0, +9.5], 0 of 40 | +8.6 [+6.0, +11.6], 0 of 40 | +9.0 [+5.2, +13.3], 0 of 40 |
| GP, mixed mutations | +6.7 [+4.9, +8.9], 0 of 40 | +8.2 [+5.8, +10.9], 0 of 40 | +8.6 [+5.1, +12.5], 0 of 40 |
| Random search | +7.7 [+5.3, +10.4], 0 of 40 | +9.3 [+6.3, +12.5], 0 of 40 | +9.6 [+5.5, +14.2], 0 of 40 |
| LLM-guided, first batch only | -1.0 [-1.5, -0.5], 20 of 20 | +0.4 [+0.2, +0.7], 1 of 20 | +0.8 [-1.2, +2.6], 0 of 20 |
| LLM without feedback, first batch only | -1.3 [-2.0, -0.6], 20 of 20 | +0.1 [+0.0, +0.2], 8 of 20 | +0.5 [-1.4, +2.1], 0 of 20 |
| LLM, subject disguised | -1.0 [-1.6, -0.4], 10 of 10 | +0.5 [+0.1, +0.7], 3 of 10 | +0.8 [-1.2, +2.6], 1 of 10 |
| GP after the LLM's first batch | -1.0 [-1.6, -0.5], 20 of 20 | +0.4 [+0.1, +0.6], 4 of 20 | +0.7 [-1.2, +2.4], 1 of 20 |

How the children were made:

| method | crossover in round 1 | crossover in round 2 | crossover in round 3 | crossover in round 4 | children with a parent outside the four best |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 98% | 54% | 66% | 67% | 24% |
| LLM without feedback | 99% | 56% | 63% | 69% | - |
| GP, textbook | 0% | 23% | 31% | 32% | 0% |
| GP, mixed mutations | 0% | 18% | 28% | 28% | 0% |
| LLM, subject disguised | 91% | 55% | 50% | 62% | - |
| GP after the LLM's first batch | 98% | 48% | 49% | 49% | - |

### Exploratory contrasts

Not planned from the start, outside the correction, used for no decision.

How good is the model before it sees any result of its own? Its first eight proposals against the full 32 attempts of blind search.

| LLM-guided, first batch only against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP, textbook | -8.17 | fewer misses | [-8.76, -7.57] | [-10.72, -5.75] | [-10.89, -5.69] | 20-0 | 1.9e-06 | 5.7e-06 | 1.00 | 3.4e-10 |
| GP, mixed mutations | -7.13 | fewer misses | [-7.67, -6.61] | [-9.15, -5.28] | [-9.30, -5.20] | 20-0 | 1.9e-06 | 5.7e-06 | 1.00 | 3.5e-10 |
| Random search | -7.80 | fewer misses | [-8.68, -6.86] | [-10.17, -5.48] | [-10.49, -5.31] | 20-0 | 1.9e-06 | 5.7e-06 | 1.00 | 1.7e-10 |

What do rounds two to four add when the model sees results?

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided, first batch only | +0.08 | no clear difference, negligible; equivalent | [-0.35, +0.50] | [-0.29, +0.34] | [-0.48, +0.62] | 9-11 | 0.78 | 0.78 | 0.46 | 0.65 |

What do 24 more proposals add when it sees none?

| LLM without feedback against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM without feedback, first batch only | +0.00 | no clear difference, negligible; equivalent | [-0.17, +0.13] | [-0.04, +0.04] | [-0.19, +0.15] | 5-5-10 | 0.62 | 0.62 | 0.49 | 0.93 |

The same first eight proposals. Who makes more of them, the model with knowledge and feedback or GP's blind operators?

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP after the LLM's first batch | +0.13 | no clear difference, negligible; equivalent | [-0.27, +0.52] | [-0.23, +0.42] | [-0.39, +0.66] | 11-9 | 0.67 | 0.67 | 0.43 | 0.49 |

The same loop with a prompt that calls the task a selection of items and the features u, v, w, x and y. The disguise failed: 4 of 10 runs named caching in their first answer and 6 of 10 at some point.

| LLM-guided against (runs 1-10) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM, subject disguised | -0.05 | no clear difference, negligible; equivalent | [-0.49, +0.43] | [-0.23, +0.08] | [-0.56, +0.49] | 5-5 | 0.85 | 0.85 | 0.50 | 1 |

Secondary outcome, the planned contrasts on CloudPhysics:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP, textbook | -4.21 | fewer misses | [-4.99, -3.41] | [-5.26, -3.26] | [-5.62, -3.04] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 4.3e-10 |
| GP, mixed mutations | -2.58 | fewer misses | [-3.53, -1.71] | [-3.13, -2.10] | [-3.75, -1.62] | 19-1 | 9.5e-06 | 1.9e-05 | 0.97 | 2.5e-09 |
| LLM without feedback | +0.03 | no clear difference, negligible; equivalent | [-0.15, +0.20] | [-0.10, +0.15] | [-0.19, +0.27] | 11-9 | 0.99 | 0.99 | 0.52 | 0.86 |
| Random search | -4.41 | fewer misses | [-5.16, -3.61] | [-5.50, -3.40] | [-5.83, -3.21] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 1.7e-10 |

Secondary outcome, the planned contrasts on CloudPhysics and Wikimedia and Meta KV:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| GP, textbook | -8.46 | fewer misses | [-9.82, -7.03] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 3.5e-10 |
| GP, mixed mutations | -5.95 | fewer misses | [-7.57, -4.40] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 3.5e-10 |
| LLM without feedback | +0.06 | no clear difference, negligible | [-0.16, +0.29] | 9-11 | 0.65 | 0.65 | 0.42 | 0.39 |
| Random search | -9.14 | fewer misses | [-10.22, -8.00] | 20-0 | 1.9e-06 | 7.6e-06 | 1.00 | 1.7e-10 |

<details><summary>All paired differences</summary>

OMR on Twitter in percent and differences in points; negative differences favour LLM-guided search.

| run | LLM-guided, OMR | against GP, textbook | against GP, mixed mutations | against LLM without feedback | against Random search |
|---|---:|---:|---:|---:|---:|
| 1 | 38.36 | -4.11 | -3.49 | -0.09 | -3.12 |
| 2 | 38.98 | -3.48 | -2.58 | +0.46 | -3.48 |
| 3 | 38.88 | -2.69 | -3.51 | +0.41 | -3.59 |
| 4 | 38.51 | -3.43 | -3.14 | -0.23 | -3.96 |
| 5 | 38.60 | -3.04 | -2.97 | +0.07 | -3.87 |
| 6 | 38.35 | -4.11 | -4.11 | -0.09 | -2.22 |
| 7 | 39.13 | -4.02 | -2.02 | +0.68 | -2.56 |
| 8 | 38.50 | -2.68 | -2.31 | +0.01 | -3.44 |
| 9 | 38.48 | -3.99 | -3.46 | +0.01 | -3.99 |
| 10 | 38.27 | -4.19 | -2.91 | -0.34 | -2.52 |
| 11 | 38.66 | -3.77 | -3.80 | +0.18 | -1.38 |
| 12 | 38.23 | -2.96 | -2.92 | -0.19 | -3.71 |
| 13 | 38.46 | -4.00 | -2.73 | -0.11 | -4.00 |
| 14 | 38.88 | -3.58 | -2.69 | +0.42 | -1.16 |
| 15 | 38.50 | -2.82 | -2.69 | +0.06 | -3.96 |
| 16 | 38.71 | -3.81 | -2.44 | +0.24 | -2.86 |
| 17 | 38.96 | -2.22 | -2.22 | +0.37 | -3.50 |
| 18 | 39.03 | -2.91 | -2.61 | +0.52 | -3.43 |
| 19 | 38.66 | -2.53 | -2.37 | +0.21 | -5.07 |
| 20 | 38.70 | -3.76 | -3.76 | +0.25 | -2.86 |

</details>

### More attempts for genetic programming

The variant with the better validation median (GP, mixed mutations) with larger budgets, looked at after several numbers of attempts.
These runs continue the first ten main runs of this variant, so the row with 32 attempts is no new evidence.
Test on Twitter.

| method | runs | attempts per run | development, median | validation, median | test, median | test, mean | best run | worst run | standard deviation | test on all sources, median | wasted attempts per run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GP, 32 attempts | 10 | 32 | 41.21 | 59.55 | 41.61 | 41.66 | 40.81 | 42.47 | 0.53 | 53.79 | 7.8 |
| GP, 80 attempts | 10 | 80 | 40.83 | 58.71 | 41.18 | 40.96 | 39.20 | 41.64 | 0.80 | 53.09 | 21.4 |
| GP, 160 attempts | 10 | 160 | 40.57 | 58.68 | 41.07 | 40.45 | 39.01 | 41.57 | 1.13 | 53.07 | 43.2 |
| GP, 320 attempts | 10 | 320 | 40.14 | 56.84 | 39.34 | 39.92 | 38.75 | 41.33 | 1.08 | 51.21 | 83.2 |
| GP, 320 attempts (runs of 1,600) | 3 | 320 | 40.24 | 57.66 | 39.75 | 39.72 | 39.09 | 40.33 | 0.62 | 52.11 | 74.7 |
| GP, 640 attempts (runs of 1,600) | 3 | 640 | 40.04 | 57.08 | 39.30 | 39.31 | 39.17 | 39.47 | 0.15 | 51.37 | 121.0 |
| GP, 1,600 attempts (runs of 1,600) | 3 | 1600 | 39.94 | 57.01 | 39.42 | 39.42 | 39.21 | 39.63 | 0.21 | 51.32 | 278.0 |
| LLM-guided | 20 | 32 | 39.58 | 56.20 | 38.63 | 38.64 | 38.23 | 39.13 | 0.26 | 50.31 | 0.0 |

![GP by number of attempts](figures/gp-attempts.png)

![Search progress](figures/search-progress.png)

![Finalists by run](figures/finalists-by-run.png)

## Cost of the searches

| method | runs | replay CPU seconds | model calls | input tokens | output tokens | model seconds | model cost, $ |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 20 | 149 | 4 | 24,965 | 18,043 | 172 | 0.46 |
| LLM without feedback | 20 | 146 | 4 | 12,203 | 13,412 | 122 | 0.32 |
| GP, textbook | 40 | 137 | 0 | 0 | 0 | 0 | 0 |
| GP, mixed mutations | 40 | 135 | 0 | 0 | 0 | 0 | 0 |
| Random search | 40 | 143 | 0 | 0 | 0 | 0 | 0 |
| This session's own run | 1 | 152 | - | - | - | - | - |
| LLM, subject disguised | 10 | 142 | 4 | 20,755 | 15,148 | 146 | 0.39 |
| GP after the LLM's first batch | 20 | 140 | 1 | 4,376 | 2,411 | 22 | 0.07 |

Per run. Tokens of our own prompts; the harness added about 60,492 tokens to every call. List price on 2026-12-22: $4 per million input tokens and $20 per million output tokens. 200 calls were started and 200 answered in the required form; 0 were repeated and 0 answers discarded.

## Predictions of the model (LLM-guided runs)

|  | legal children | median error of the guess, points | error of 'same as the parent' | predicted to beat the parent | did beat the parent | named data sets among the best | always naming the usual ones | chance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round 1 | 160 | 0.36 | 3.44 | 100% | 100% | 66% | 79% | 44% |
| round 2 | 160 | 0.16 | 0.07 | 88% | 49% | 67% | 52% | 35% |
| round 3 | 160 | 0.07 | 0.06 | 88% | 51% | 66% | 50% | 30% |
| round 4 | 160 | 0.03 | 0.03 | 84% | 56% | 69% | 52% | 28% |
| all rounds | 640 | 0.11 | 0.08 | 90% | 64% | 67% | 58% | 34% |
