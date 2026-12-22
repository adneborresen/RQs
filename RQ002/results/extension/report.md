# Results: extension

Written by `python -m rq2.report extension` from the raw counts in `test/`. OMR and BMR are object and byte
miss ratios in percent. Budgets of a trace, then traces of a source, then sources weigh the same.
All policies on all traces: `traces.csv`. The finalist of every search run: `runs.csv`.

Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: other numbers for this source, the same verdicts on both studies.
The figures of this report, `traces.csv` and the column `test_omr_all_sources` in `runs.csv` show these logs as tested, too.

* candidate: `priority: clock + if(hits, hits * 25 / (hits + 25) + 1, 0.5) * 1000000 / (size + 40); renew: -1; start: past / 2 + (away > 0) * 6 / (1 + away * clock / now * (size + 40) / 1000000); ghosts: 1.5` (This session's own run, run 1, attempt 84)
* comparator: GDSF, the best baseline on validation traffic

## Leaderboard

OMR and interval: Twitter and CloudPhysics, equal weight. BMR: all sources.

| policy | OMR | fewer misses than the comparator, % [95% interval] | Twitter | CloudPhysics | Meta CDN | Tencent photo | BMR |
|---|---:|---:|---:|---:|---:|---:|---:|
| best rule of LLM-guided | 45.76 | +3.3 [+2.2, +4.4] | 34.6 | 56.9 | 47.7 | 82.8 | 58.1 |
| **LLM candidate** | 45.87 | +3.1 [+2.1, +4.0] | 34.3 | 57.4 | 47.8 | 82.9 | 57.7 |
| best rule of this session's own run = LLM candidate | 45.87 | +3.1 [+2.1, +4.0] | 34.3 | 57.4 | 47.8 | 82.9 | 57.7 |
| GDSF with a capped count and ghosts, best of 40 settings | 46.11 | +2.5 [+1.8, +3.4] | 34.4 | 57.9 | 47.8 | 83.0 | 57.4 |
| GDSP, best of 40 settings | 46.58 | +1.5 [+0.9, +2.2] | 34.8 | 58.3 | 47.9 | 83.5 | 56.7 |
| GDSF with ghosts, best of 40 settings | 46.81 | +1.1 [+0.7, +1.5] | 35.0 | 58.6 | 47.8 | 83.8 | 58.2 |
| best rule of GP | 47.11 | +0.4 [+0.1, +0.8] | 35.3 | 58.9 | 47.9 | 83.7 | 58.9 |
| GDSF with a capped count, best of 40 settings | 47.16 | +0.3 [-0.2, +1.0] | 35.2 | 59.1 | 47.8 | 84.2 | 59.1 |
| GreedyDual*, best of 40 settings | 47.23 | +0.2 [-0.0, +0.4] | 35.3 | 59.1 | 47.9 | 84.1 | 58.9 |
| GDSF, metadata counted as size | 47.23 | +0.2 [-0.0, +0.4] | 35.3 | 59.1 | 47.9 | 84.1 | 58.9 |
| GDSF *(comparator)* | 47.31 |  | 35.5 | 59.1 | 47.9 | 84.1 | 59.2 |
| GDSF with exponents, best of 40 settings | 47.38 | -0.1 [-0.6, +0.4] | 35.4 | 59.4 | 47.8 | 84.6 | 59.2 |
| candidate of the main study (rule on 8 samples) | 47.91 | -1.3 [-2.9, +0.0] | 35.5 | 60.3 | 56.2 | 84.3 | 55.9 |
| LRU-SP, best of 40 settings | 48.26 | -2.0 [-3.8, -0.7] | 35.9 | 60.6 | 56.2 | 84.2 | 56.2 |
| LNC-R-W3, best of 40 settings | 48.34 | -2.2 [-4.0, -0.3] | 37.5 | 59.2 | 56.3 | 83.9 | 57.3 |
| LRU-SP | 48.80 | -3.2 [-5.0, -1.8] | 36.4 | 61.2 | 56.8 | 85.4 | 56.9 |
| S3-FIFO, best of 40 settings | 48.87 | -3.3 [-6.5, -0.8] | 37.0 | 60.8 | 59.7 | 85.5 | 53.7 |
| S3-FIFO | 48.92 | -3.4 [-6.6, -0.8] | 37.0 | 60.8 | 60.1 | 85.6 | 53.9 |
| Frequency per byte | 49.53 | -4.7 [-6.4, -3.3] | 38.5 | 60.5 | 58.1 | 85.1 | 58.2 |
| ARC | 49.82 | -5.3 [-8.8, -2.5] | 38.7 | 60.9 | 60.0 | 85.9 | 54.4 |
| SIEVE | 50.04 | -5.8 [-9.6, -2.6] | 37.8 | 62.2 | 60.3 | 86.6 | 54.7 |
| GreedyDual without a clock, best of 40 settings | 50.29 | -6.3 [-8.7, -4.4] | 37.1 | 63.5 | 59.7 | 90.0 | 57.0 |
| Hyperbolic-size | 50.56 | -6.9 [-9.0, -5.1] | 39.1 | 62.0 | 57.4 | 86.8 | 58.3 |
| Size-adjusted LRU | 50.71 | -7.2 [-9.4, -5.3] | 39.3 | 62.2 | 57.5 | 87.3 | 58.4 |
| LRU-2, no history | 51.25 | -8.3 [-12.4, -5.2] | 40.0 | 62.5 | 62.0 | 87.2 | 55.8 |
| CLOCK | 52.15 | -10.2 [-14.3, -7.1] | 40.5 | 63.8 | 60.2 | 89.7 | 56.7 |
| Hyperbolic | 52.39 | -10.7 [-14.8, -7.6] | 40.9 | 63.8 | 60.9 | 89.6 | 56.8 |
| LRU | 52.64 | -11.3 [-15.2, -8.1] | 41.3 | 64.0 | 59.8 | 90.3 | 57.1 |
| LRU on 8 samples | 52.67 | -11.3 [-15.4, -8.2] | 41.3 | 64.0 | 59.9 | 90.3 | 57.1 |
| FIFO | 54.72 | -15.7 [-20.6, -11.7] | 44.4 | 65.0 | 60.4 | 91.2 | 58.5 |
| Random | 55.08 | -16.4 [-21.3, -12.6] | 44.8 | 65.3 | 60.9 | 91.1 | 58.8 |
| LFU | 59.32 | -25.4 [-34.3, -17.4] | 51.3 | 67.3 | 67.0 | 87.6 | 62.8 |
| (oracle) farthest reuse, 8 samples | 44.30 | +6.4 [+3.4, +9.0] | 31.2 | 57.4 | 54.4 | 77.8 | 48.6 |
| (oracle) reuse distance x size, 8 samples | 42.74 | +9.7 [+7.2, +11.8] | 30.1 | 55.3 | 53.0 | 75.7 | 51.5 |

![Miss ratio by memory budget](figures/miss-ratio-curves.png)

## Question 1: candidate against comparator

| condition | result | met |
|---|---:|---|
| 1. fewer misses, interval above zero | +3.05% [+2.13%, +4.05%] | yes |
| 2a. BMR rises by at most 1 point | -1.43 points | yes |
| 2b. no source's OMR rises by more than 2 points | worst: Meta CDN -0.11 points | yes |
| 3a. memory budget never exceeded | charged bytes: never, checked by the simulator after every request. Native tables, sized for the largest number of objects: up to 106% of the budget (comparator 108%) | yes, as charged |
| 3b. at most 25% more CPU time per request | +20% (single repeats +16% to +23%, single traces +12% to +30%, 2 of 10 above the limit) | yes |
| **practical win** | all of them | **yes** |

Two further checks of condition 1, which decide nothing: a bootstrap-t interval gives +3.05% [+2.04%, +4.13%], a sign-flip test over traces p = 1e-05.

By source:

| source | traces | candidate OMR | comparator OMR | fewer misses, % | traces won |
|---|---:|---:|---:|---:|---:|
| Twitter | 10 | 34.33 | 35.50 | +3.3 [+1.4, +5.6] | 9 of 10 |
| CloudPhysics | 30 | 57.40 | 59.12 | +2.9 [+2.0, +3.9] | 29 of 30 |
| Meta CDN | 3 | 47.77 | 47.88 | +0.2 | 3 of 3 |
| Tencent photo | 2 | 82.86 | 84.10 | +1.5 | 2 of 2 |
| **average of Twitter and CloudPhysics** | 40 | 45.87 | 47.31 | +3.1 [+2.1, +4.0] | 38 of 40 |
| average of all sources, descriptive | 45 | 55.59 | 56.65 | +1.9 | 43 of 45 |

![Candidate against comparator by source](figures/candidate-by-source.png)

The traces on which the candidate loses most (at most 8):

| trace | candidate OMR | comparator OMR | points | more misses, % |
|---|---:|---:|---:|---:|
| twitter-09 | 30.38 | 29.70 | +0.68 | +2.3 |
| cloudphysics-32 | 66.07 | 65.97 | +0.10 | +0.1 |

At a single memory budget the largest loss is 5.9% more misses, on twitter-09 at budget 3 of 3 (14.52 against 13.71).

### Missed bytes

Apart from condition 2a this decides nothing. BMR and interval: Twitter and CloudPhysics, equal weight. The candidate has 56.26 there and 57.72 over all sources.

| against | its BMR | the candidate misses more bytes, % [95% interval] | on traces | its BMR, all sources |
|---|---:|---:|---:|---:|
| GDSF | 57.80 | -2.7 [-3.7, -1.7] | 1 of 40 | 59.15 |
| S3-FIFO | 53.30 | +5.6 [+3.3, +8.5] | 37 of 40 | 53.86 |
| ARC | 54.48 | +3.3 [+1.1, +5.8] | 31 of 40 | 54.41 |
| SIEVE | 54.80 | +2.7 [+0.7, +5.0] | 21 of 40 | 54.72 |
| LRU | 57.32 | -1.8 [-4.1, +0.6] | 12 of 40 | 57.06 |
| LRU-SP | 56.81 | -1.0 [-2.5, +0.5] | 13 of 40 | 56.90 |
| GDSP, best of 40 settings | 55.06 | +2.2 [+0.8, +3.9] | 20 of 40 | 56.75 |

## Question 2: search methods

Finalist of every run. Test traffic: Twitter.

| method | runs | attempts per run | development, median | validation, median | test, median | test, mean | best run | worst run | standard deviation | test on all sources, median | wasted attempts per run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 20 | 32 | 38.11 | 54.87 | 34.93 | 34.95 | 34.43 | 35.43 | 0.25 | 56.18 | 0.0 |
| GP | 20 | 32 | 38.87 | 54.90 | 35.33 | 35.35 | 35.30 | 35.50 | 0.06 | 56.61 | 5.0 |
| This session's own run | 1 | 80 | 37.82 | 54.03 | 34.33 | 34.33 | 34.33 | 34.33 | - | 55.59 | 3.0 |
| LLM-guided, first batch only | 20 | 8 | 38.53 | 54.81 | 34.84 | 34.95 | 34.31 | 35.54 | 0.32 | 55.94 | 0.0 |

Best development OMR after so many attempts, median over runs:

| method | best starting point | 8 attempts | 16 attempts | 24 attempts | 32 attempts |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 38.87 | 38.53 | 38.32 | 38.20 | 38.11 |
| GP | 38.87 | 38.87 | 38.87 | 38.87 | 38.87 |

Planned contrasts. Test traffic: Twitter. Negative differences favour LLM-guided search. p is the exact signed-rank test over
runs with the traffic fixed. "Equivalent": the interval over runs and traffic together lies within 1%.

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.14 | fewer misses | [-1.48, -0.82] | [-2.60, +0.06] | [-2.70, +0.10] | 19-1 | 3.8e-06 | 3.8e-06 | 0.92 | 5e-06 |

The sentences of the plan. Each needs a significant advantage over every method named there; below 1% a difference is negligible.

* "LLM-guided evolution finds better policies than genetic programming": **supported**.

Finalists of all runs against published formulas, more misses in % [interval over traffic], and how many runs beat them:

| method | LRU-SP | LRU-SP, best of 40 settings | GDSF |
|---|---:|---:|---:|
| LLM-guided | -4.0 [-8.5, -1.1], 20 of 20 | -2.6 [-7.0, +0.1], 20 of 20 | -1.5 [-3.2, -0.1], 20 of 20 |
| GP | -2.9 [-7.2, +0.0], 20 of 20 | -1.5 [-5.7, +1.2], 20 of 20 | -0.4 [-1.0, +0.2], 19 of 20 |
| LLM-guided, first batch only | -4.0 [-8.3, -0.9], 20 of 20 | -2.6 [-6.6, +0.1], 20 of 20 | -1.5 [-3.0, -0.0], 19 of 20 |

How the children were made:

| method | crossover in round 1 | crossover in round 2 | crossover in round 3 | crossover in round 4 | children with a parent outside the four best |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 64% | 58% | 64% | 59% | 15% |
| GP | 35% | 29% | 32% | 34% | 0% |

### Exploratory contrasts

Not planned from the start, outside the correction, used for no decision.

How good is the model before it sees any result of its own? Its first eight proposals against the full 32 attempts of blind search.

| LLM-guided, first batch only against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.13 | fewer misses | [-1.56, -0.71] | [-2.30, +0.04] | [-2.45, +0.12] | 17-3 | 0.00017 | 0.00017 | 0.86 | 8.8e-05 |

What do rounds two to four add when the model sees results? These rounds bring 24 more attempts, and the calls of round two also carried the request that started this project (see the
changes in docs/EXTENSION.md). So the difference is not the effect of feedback alone.

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided, first batch only | -0.01 | no clear difference, negligible | [-0.44, +0.40] | [-0.86, +0.84] | [-1.06, +1.00] | 8-12 | 0.99 | 0.99 | 0.47 | 0.71 |

Secondary outcome, the planned contrasts on CloudPhysics:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP | -1.45 | fewer misses | [-1.89, -1.03] | [-1.95, -1.02] | [-2.18, -0.87] | 20-0 | 1.9e-06 | 1.9e-06 | 0.98 | 2.1e-07 |

Secondary outcome, the planned contrasts on CloudPhysics and Meta CDN and Tencent photo:

| LLM-guided against (runs 1-20) | misses, % | in words | interval over runs | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| GP | -0.75 | fewer misses, negligible | [-1.02, -0.47] | 18-2 | 0.0001 | 0.0001 | 0.90 | 1.4e-05 |

<details><summary>All paired differences</summary>

OMR on Twitter in percent and differences in points; negative differences favour LLM-guided search.

| run | LLM-guided, OMR | against GP |
|---|---:|---:|
| 1 | 35.34 | -0.06 |
| 2 | 35.18 | -0.13 |
| 3 | 34.43 | -0.96 |
| 4 | 34.87 | -0.52 |
| 5 | 35.19 | -0.13 |
| 6 | 34.87 | -0.45 |
| 7 | 34.90 | -0.60 |
| 8 | 34.73 | -0.60 |
| 9 | 35.28 | -0.04 |
| 10 | 34.86 | -0.46 |
| 11 | 34.89 | -0.42 |
| 12 | 35.01 | -0.29 |
| 13 | 35.03 | -0.30 |
| 14 | 34.97 | -0.34 |
| 15 | 34.80 | -0.53 |
| 16 | 34.65 | -0.68 |
| 17 | 35.02 | -0.30 |
| 18 | 34.57 | -0.91 |
| 19 | 35.43 | +0.04 |
| 20 | 35.01 | -0.38 |

</details>

![Search progress](figures/search-progress.png)

![Finalists by run](figures/finalists-by-run.png)

## Cost of the searches

| method | runs | replay CPU seconds | model calls | input tokens | output tokens | model seconds | model cost, $ |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 20 | 485 | 4 | 27,902 | 31,392 | 298 | 0.74 |
| GP | 20 | 413 | 0 | 0 | 0 | 0 | 0 |
| This session's own run | 1 | 1267 | - | - | - | - | - |

Per run. Tokens of our own prompts; the harness added about 61,015 tokens to every call. List price on 2026-12-22: $4 per million input tokens and $20 per million output tokens. 80 calls were started and 80 answered in the required form; 0 were repeated and 0 answers discarded.

## Predictions of the model (LLM-guided runs)

|  | legal children | median error of the guess, points | error of 'same as the parent' | predicted to beat the parent | did beat the parent | named data sets among the best | always naming the usual ones | chance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round 1 | 160 | 0.83 | 0.32 | 92% | 24% | 50% | 47% | 33% |
| round 2 | 160 | 0.18 | 0.15 | 88% | 52% | 59% | 52% | 31% |
| round 3 | 160 | 0.12 | 0.09 | 86% | 39% | 58% | 40% | 31% |
| round 4 | 160 | 0.06 | 0.06 | 86% | 52% | 59% | 44% | 30% |
| all rounds | 640 | 0.16 | 0.12 | 88% | 42% | 56% | 46% | 31% |
