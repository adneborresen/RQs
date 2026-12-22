# Results: pilot

Written by `python -m rq2.report pilot` from the raw counts in `test/`. OMR and BMR are object and byte
miss ratios in percent. Budgets of a trace, then traces of a source, then sources weigh the same.
All policies on all traces: `traces.csv`. The finalist of every search run: `runs.csv`.

* candidate: `if(hits, (size + 400) * max(age, min(130, 133120 / size) - age), (size + 400) * age + 427200)` (LLM-guided, run 4, attempt 35)
* comparator: LRU-SP, the best baseline on validation traffic

## Leaderboard

Synthetic traffic: six patterns with ten test seeds each. Intervals cover only the randomness of the generators.

| policy | OMR | fewer misses than the comparator, % [95% interval] | hot | scan | bursts | reversal | loop | mixed | BMR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **LLM candidate** | 29.56 | +3.1 [+3.0, +3.2] | 20.1 | 28.4 | 20.0 | 35.0 | 6.8 | 67.0 | 29.5 |
| best rule of LLM-guided = LLM candidate | 29.56 | +3.1 [+3.0, +3.2] | 20.1 | 28.4 | 20.0 | 35.0 | 6.8 | 67.0 | 29.5 |
| best rule of LLM without feedback | 29.79 | +2.4 [+2.3, +2.5] | 20.1 | 28.4 | 20.0 | 34.9 | 8.2 | 67.0 | 30.9 |
| LRU-SP *(comparator)* | 30.51 |  | 20.1 | 28.3 | 19.4 | 36.6 | 12.3 | 66.4 | 31.3 |
| best rule of GP, textbook | 30.56 | -0.2 [-0.2, -0.1] | 20.1 | 28.3 | 22.3 | 34.6 | 11.6 | 66.6 | 30.8 |
| best rule of GP, mixed mutations | 31.05 | -1.8 [-1.9, -1.7] | 20.1 | 28.3 | 25.3 | 35.6 | 10.4 | 66.6 | 32.7 |
| best rule of Random search | 32.11 | -5.2 [-5.4, -5.0] | 20.1 | 28.3 | 25.3 | 35.6 | 10.4 | 73.0 | 30.1 |
| LRU-2, no history | 32.40 | -6.2 [-6.4, -6.0] | 20.1 | 28.3 | 22.7 | 34.5 | 13.9 | 75.0 | 30.5 |
| Frequency per byte | 33.23 | -8.9 [-9.2, -8.6] | 20.1 | 28.3 | 37.0 | 38.4 | 9.2 | 66.4 | 34.9 |
| S3-FIFO | 33.97 | -11.3 [-11.5, -11.2] | 20.0 | 28.2 | 24.0 | 32.9 | 24.6 | 74.0 | 32.0 |
| Hyperbolic-size | 34.69 | -13.7 [-13.8, -13.6] | 20.6 | 28.9 | 21.4 | 38.7 | 28.0 | 70.5 | 35.8 |
| Hyperbolic | 36.48 | -19.5 [-19.6, -19.4] | 20.6 | 28.9 | 21.4 | 38.7 | 28.0 | 81.2 | 35.0 |
| Size-adjusted LRU | 36.75 | -20.4 [-20.6, -20.3] | 22.8 | 30.9 | 18.9 | 39.8 | 37.0 | 71.1 | 37.6 |
| LRU on 8 samples | 38.56 | -26.4 [-26.5, -26.3] | 22.8 | 30.9 | 18.9 | 39.8 | 37.0 | 82.0 | 37.2 |
| Random | 40.41 | -32.4 [-32.6, -32.3] | 34.2 | 41.1 | 29.1 | 45.4 | 9.4 | 83.2 | 39.2 |
| GDSF | 43.83 | -43.6 [-43.9, -43.4] | 20.0 | 28.2 | 21.9 | 37.6 | 100.0 | 55.3 | 47.0 |
| GDSF, metadata counted as size | 43.88 | -43.8 [-44.0, -43.6] | 20.0 | 28.2 | 22.0 | 37.2 | 100.0 | 55.8 | 46.6 |
| SIEVE | 46.24 | -51.5 [-51.8, -51.2] | 20.0 | 28.2 | 21.7 | 32.6 | 100.0 | 74.9 | 44.4 |
| ARC | 46.64 | -52.8 [-53.0, -52.6] | 20.0 | 28.2 | 18.9 | 35.1 | 100.0 | 77.5 | 44.9 |
| CLOCK | 47.80 | -56.6 [-56.8, -56.5] | 20.6 | 28.9 | 17.6 | 38.4 | 100.0 | 81.3 | 46.3 |
| LRU | 48.59 | -59.2 [-59.4, -59.1] | 21.8 | 30.0 | 18.1 | 39.6 | 100.0 | 82.0 | 47.2 |
| FIFO | 54.82 | -79.7 [-79.9, -79.4] | 34.3 | 41.1 | 25.1 | 45.4 | 100.0 | 83.1 | 53.6 |
| LFU | 58.32 | -91.1 [-92.0, -90.2] | 20.0 | 28.2 | 70.7 | 62.5 | 100.0 | 68.4 | 57.6 |
| (oracle) farthest reuse, 8 samples | 26.40 | +13.5 [+13.4, +13.6] | 19.7 | 28.0 | 16.3 | 25.3 | 5.5 | 63.6 | 24.0 |
| (oracle) reuse distance x size, 8 samples | 24.94 | +18.3 [+18.2, +18.3] | 19.7 | 28.0 | 16.3 | 25.3 | 5.5 | 54.8 | 25.9 |

## Question 1: candidate against comparator

| condition | result | met |
|---|---:|---|
| 1. fewer misses, interval above zero | +3.11% [+3.02%, +3.20%] | yes |
| 2a. BMR rises by at most 1 point | -1.84 points | yes |
| 2b. no source's OMR rises by more than 2 points | worst: bursts +0.58 points | yes |
| 3a. memory budget never exceeded | charged bytes: never, checked by the simulator after every request. Native tables, sized for the largest number of objects: up to 100% of the budget (comparator 101%) | yes, as charged |
| 3b. at most 25% more CPU time per request | -4% (single repeats -8% to -0%, single traces -24% to +9%, 0 of 6 above the limit) | yes |
| **practical win** | all of them | **yes** |

Two further checks of condition 1, which decide nothing: a bootstrap-t interval gives +3.11% [+3.01%, +3.21%], a sign-flip test over traces p = 0.00068.

By source:

| source | traces | candidate OMR | comparator OMR | fewer misses, % | traces won |
|---|---:|---:|---:|---:|---:|
| hot | 10 | 20.10 | 20.10 | +0.0 [-0.0, +0.1] | 5 of 10 |
| scan | 10 | 28.43 | 28.31 | -0.4 [-0.4, -0.4] | 0 of 10 |
| bursts | 10 | 20.00 | 19.41 | -3.0 [-3.2, -2.7] | 0 of 10 |
| reversal | 10 | 35.04 | 36.59 | +4.2 [+4.0, +4.5] | 10 of 10 |
| loop | 10 | 6.84 | 12.26 | +44.2 [+44.2, +44.2] | 10 of 10 |
| mixed | 10 | 66.98 | 66.40 | -0.9 [-1.1, -0.7] | 0 of 10 |
| average of all sources | 60 | 29.56 | 30.51 | +3.1 | 25 of 60 |

**The loop is not held-out traffic.** Objects are numbered by first appearance, so a loop over 65 objects is the same trace for
every seed, in the search as well as in the test, and the prompts of the model named its length. Without the loop the candidate has
+0.16% [+0.06%, +0.26%] fewer misses than LRU-SP, but 4.6% [4.4%, 4.8%] more misses than GDSF. The loop also
decided who the comparator is: without it GDSF would have been ahead of LRU-SP in the validation too. So the pilot shows that the
machinery works, not that the rule is good. `loops.md` shows what happens with loops of other lengths.

![Candidate against comparator by source](figures/candidate-by-source.png)

The traces on which the candidate loses most (at most 8):

| trace | candidate OMR | comparator OMR | points | more misses, % |
|---|---:|---:|---:|---:|
| mixed-303 | 67.05 | 66.00 | +1.05 | +1.6 |
| mixed-308 | 67.52 | 66.73 | +0.79 | +1.2 |
| mixed-301 | 66.96 | 66.28 | +0.68 | +1.0 |
| bursts-309 | 19.81 | 19.14 | +0.67 | +3.5 |
| bursts-303 | 20.35 | 19.68 | +0.67 | +3.4 |
| bursts-301 | 20.11 | 19.47 | +0.64 | +3.3 |
| mixed-305 | 67.26 | 66.62 | +0.63 | +1.0 |
| bursts-310 | 20.06 | 19.44 | +0.62 | +3.2 |

## Question 2: search methods

Finalist of every run. Test traffic: all patterns with equal weight.

| method | runs | attempts per run | development, median | validation, median | test, median | test, mean | best run | worst run | standard deviation | wasted attempts per run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 4 | 32 | 29.85 | 29.70 | 29.81 | 29.85 | 29.57 | 30.23 | 0.28 | 0.2 |
| LLM without feedback | 4 | 32 | 29.90 | 29.77 | 29.84 | 29.91 | 29.78 | 30.19 | 0.19 | 0.0 |
| GP, textbook | 40 | 32 | 33.43 | 33.30 | 33.40 | 33.41 | 30.59 | 34.56 | 1.14 | 11.2 |
| GP, mixed mutations | 40 | 32 | 33.43 | 33.34 | 33.31 | 33.56 | 31.06 | 34.54 | 0.99 | 13.7 |
| Random search | 40 | 32 | 34.18 | 34.13 | 34.02 | 33.86 | 32.08 | 34.54 | 0.79 | 11.0 |

Run 1 of LLM-guided was proposed by the session that conducts this project, runs 2-4 by fresh contexts that saw nothing
but the prompt. In the main study such a run is kept apart as `session`. Tokens and costs below rest on runs 2-4. Without run 1 the
contrast with LLM without feedback is -0.75% [-2.06, -0.02] over three pairs.

Best development OMR after so many attempts, median over runs:

| method | best starting point | 8 attempts | 16 attempts | 24 attempts | 32 attempts |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 34.54 | 30.41 | 30.37 | 30.10 | 29.85 |
| LLM without feedback | 34.54 | 30.24 | 29.94 | 29.94 | 29.90 |
| GP, textbook | 34.54 | 34.54 | 34.49 | 33.66 | 33.43 |
| GP, mixed mutations | 34.54 | 34.54 | 34.50 | 34.21 | 33.43 |
| Random search | 34.54 | 34.54 | 34.54 | 34.54 | 34.18 |

Planned contrasts. Test traffic: all patterns with equal weight. Negative differences favour LLM-guided search. p is the exact signed-rank test over
runs with the traffic fixed. "Equivalent": the interval over runs and traffic together lies within 1%.

| LLM-guided against (runs 1-4) | misses, % | in words | interval over runs | over traffic | over both | wins-losses | p | p, Holm | P(better) | p, unpaired, all runs |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GP, textbook | -12.77 | too few pairs for the test | [-13.96, -11.34] | [-13.28, -12.29] | [-14.15, -11.25] | 4-0 | 0.12 | 0.5 | 1.00 | 0.001 |
| GP, mixed mutations | -10.49 | too few pairs for the test | [-12.46, -8.85] | [-10.84, -10.18] | [-12.59, -8.78] | 4-0 | 0.12 | 0.5 | 1.00 | 0.00083 |
| LLM without feedback | -0.19 | too few pairs for the test | [-1.56, +1.09] | [-0.27, -0.10] | [-1.55, +1.07] | 3-1 | 0.62 | 0.62 | 0.62 | 0.69 |
| Random search | -11.70 | too few pairs for the test | [-13.01, -10.35] | [-11.80, -11.59] | [-13.06, -10.34] | 4-0 | 0.12 | 0.5 | 1.00 | 0.00077 |

Finalists of all runs against published formulas, more misses in % [interval over traffic], and how many runs beat them:

| method | LRU-SP |
|---|---:|
| LLM-guided | -2.0 [-2.2, -1.8], 4 of 4 |
| LLM without feedback | -1.8 [-2.0, -1.7], 4 of 4 |
| GP, textbook | +9.7 [+9.4, +10.0], 0 of 40 |
| GP, mixed mutations | +10.2 [+9.8, +10.5], 0 of 40 |
| Random search | +11.1 [+10.8, +11.5], 0 of 40 |

How the children were made:

| method | crossover in round 1 | crossover in round 2 | crossover in round 3 | crossover in round 4 | children with a parent outside the four best |
|---|---:|---:|---:|---:|---:|
| LLM-guided | 94% | 56% | 56% | 66% | 12% |
| LLM without feedback | 100% | 69% | 72% | 69% | - |
| GP, textbook | 4% | 27% | 31% | 32% | 0% |
| GP, mixed mutations | 6% | 19% | 26% | 32% | 0% |

<details><summary>All paired differences</summary>

OMR on all patterns with equal weight in percent and differences in points; negative differences favour LLM-guided search.

| run | LLM-guided, OMR | against GP, textbook | against GP, mixed mutations | against LLM without feedback | against Random search |
|---|---:|---:|---:|---:|---:|
| 1 | 30.23 | -4.31 | -3.05 | +0.45 | -3.49 |
| 2 | 29.75 | -3.52 | -3.52 | -0.05 | -3.44 |
| 3 | 29.87 | -4.67 | -4.67 | -0.01 | -4.15 |
| 4 | 29.57 | -4.97 | -2.76 | -0.62 | -4.74 |

</details>

![Search progress](figures/search-progress.png)

![Finalists by run](figures/finalists-by-run.png)

## Cost of the searches

| method | runs | replay CPU seconds | model calls | input tokens | output tokens | model seconds | model cost, $ |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM-guided | 4 | 1 | 4 | 19,541 | 21,544 | 197 | 0.51 |
| LLM without feedback | 4 | 1 | 4 | 9,804 | 19,954 | 185 | 0.44 |
| GP, textbook | 40 | 1 | 0 | 0 | 0 | 0 | 0 |
| GP, mixed mutations | 40 | 1 | 0 | 0 | 0 | 0 | 0 |
| Random search | 40 | 1 | 0 | 0 | 0 | 0 | 0 |

Per run. Tokens of our own prompts; the harness added about 60,557 tokens to every call. List price on 2026-12-22: $4 per million input tokens and $20 per million output tokens. 28 calls were started and 28 answered in the required form; 0 were repeated and 0 answers discarded.

## Predictions of the model (LLM-guided runs)

|  | legal children | median error of the guess, points | error of 'same as the parent' | predicted to beat the parent | did beat the parent | named data sets among the best | always naming the usual ones | chance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round 1 | 31 | 0.51 | 3.72 | 100% | 97% | 78% | 46% | 34% |
| round 2 | 32 | 0.85 | 0.29 | 91% | 25% | 73% | 37% | 27% |
| round 3 | 32 | 0.33 | 0.18 | 97% | 44% | 54% | 24% | 29% |
| round 4 | 32 | 0.25 | 0.11 | 88% | 38% | 65% | 30% | 29% |
| all rounds | 127 | 0.41 | 0.28 | 94% | 50% | 67% | 34% | 30% |
