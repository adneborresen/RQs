# Does the answer to question 2 depend on the model?

Written on 2026-12-23, after all tests and before the first search call to a second model. It decides nothing: the traffic that tests the runs has been open since the
main study, and all results for the first model were known.

## Why

Everything we say about LLMs rests on one model. And our explanation of its lead was never tested. We say: the lead over genetic programming comes from what the model
brings along. In all 20 runs its first eight proposals contain LRU-SP or a near copy, so scores have little to add. If that is right, a model that brings less along
should start worse, and feedback should help it more.

## What is done

* **The model** is a smaller and cheaper one of the same maker, with the same setting for its effort. Like the first model, it cannot be named in these files.
* **The runs** are those of the main study once more: runs 1 to 20 of `llm-guided` and of `llm-no-feedback`, four calls with eight proposals each, the same eight
  starting rules, the same nine search clusters, run *i* with sampling seed *i*. The code that writes the prompts is the same. So the first prompt of every run is
  the same text that the first model got.
* **The calls** are fresh contexts with one tool, the answer form. An answer counts as it comes. A call is repeated only if it returns nothing or if it used another
  tool.
* **Selection and test** are those of the main study: the three best rules of a run go to the nine validation clusters (sampling seed 101), the best of them is the
  finalist, and it is replayed on the 19 Twitter test clusters and the sources of the transfer test (seed 201). We also look at every run after its first eight attempts.
* **Comparisons** use the test clusters of Twitter, pairs of runs with the same number, and the interval over runs and clusters together. As in the main study a
  difference below 1% is negligible.
* **LRU-SP or a near copy** is a rule that is a multiple of `age * (size + c) / (hits + d)` with constants c >= 0 and d > 0. A program decides this by evaluating the
  rule. By this test it is among the first eight proposals in 20 of 20 runs of the first model, with and without feedback.

Before this plan the smaller model got two calls. They asked what its context says about caches, this repository and its commits. It says nothing about them apart
from the name of the folder.

## Predictions

What the first model does, for comparison: median finalist 38.63% misses on the test clusters with feedback and 38.47% without; after eight attempts 38.52%; textbook
genetic programming 41.91%, the mixed form 41.57%. From attempt 9 on, feedback improves the best rule on the search clusters by 0.26 points (median). No attempt was
invalid or repeated earlier decisions.

1. The first eight proposals contain LRU-SP or a near copy in at least 15 of the 20 guided runs.
2. The guided runs have at least 4% fewer misses than both forms of genetic programming, with intervals above zero.
3. They have more misses than those of the first model, but less than 3% more.
4. At least 80% of their lead over the mixed form is there after the first eight attempts.
5. On the test clusters the runs with and without feedback differ by less than 1%.
6. From attempt 9 on, feedback improves the best rule on the search clusters by more than 0.26 points.
7. More than 2% of the attempts are wasted: invalid, too long, or with the decisions of an earlier rule.

Prediction 6 is the one that our explanation makes. If 2 fails, the answer to question 2 holds for the first model only. If 5 fails because feedback helps, "seeing the
results did not help" holds for the first model only.

## Added later: genetic programming from the same start

Written on 2026-12-23, when the runs above had been scored on the search and validation clusters and on the 19 Twitter test clusters, and before genetic programming
had made any attempt from their first eight proposals.

What was known by then: the smaller model starts with the published formula of LRU-SP and nothing better (39.00% misses on the test clusters after eight attempts,
median). Without feedback it stays there (38.98%). With feedback all 20 runs improve, and their finalists reach 38.57%, as good as those of the first model. So for
this model the scores did add something. Would ordinary evolution have found the same from there?

Run *i* takes the first eight proposals of guided run *i* and spends its other 24 attempts with the mixed form of genetic programming, as in the main study
(`rq2.hybrid`). Selection and test are those of all other runs. After the first model's proposals genetic programming improved only 10 of the 20 runs on the
search clusters, in the median by less than 0.001 points.

8. On the search clusters genetic programming improves the best rule by less than half as much as the model with feedback does: by less than 0.10 instead of 0.20
   points (median).
9. On the test clusters the guided runs have fewer misses than these runs, with an interval above zero.

If 9 holds, the smaller model gets more out of the scores than blind changes do. If it fails, ordinary evolution could take over after the first eight proposals, as
it could with the first model.

## Results

All numbers: [results/smaller/report.md](../results/smaller/report.md), written by `python -m rq2.smaller`. All 160 calls returned an answer, and none used another
tool than the answer form.

![Best rule by number of attempts, both models](../results/smaller/search-progress.png)

*Search clusters. What the first model gains here with feedback (39.58%) does not carry over to new systems.*

**The answer to question 2 does not depend on which of the two models proposes.** With 32 attempts the guided runs of the smaller model have 8.2% [5.7, 10.9] and 7.2%
[5.2, 9.4] fewer misses than the two forms of genetic programming, and win all 20 pairs of runs. They are as good as those of the first model: 38.57 and 38.63% misses
(medians), on average 0.1% fewer [-0.4, 0.6].

**The models differ in what they bring along.** Both write down LRU-SP among the first eight proposals of nearly every run, although no prompt mentions it. The first
model adds constants of its own at once, `age * (size + 28) / (hits + 1)` for example. The smaller one has the published formula and nothing better: such constants are
in the first eight proposals of only one of its 40 runs.

**On new systems the scores help the smaller model, but not the first one.**

* With feedback the smaller model has 0.7% [0.3, 1.2] fewer misses on the test clusters than without. The first model has 0.4% more. The difference between these two
  effects is 1.1 percentage points [0.5, 1.7]; we had not planned to compute it. On the CloudPhysics machines feedback makes no clear difference for either.
* Attempts 9 to 32 save the smaller model another 1.2% [0.6, 1.9] on the test clusters and 0.8% [0.5, 1.2] on CloudPhysics. They save the first model nothing.
* What the scores teach the smaller model are the refinements that the first one wrote down at once: small sizes are evened out, or a first request counts for less.
  17 of its 20 finalists have one of them or both, against 2 after the first eight attempts. None gives new objects a grace period, the idea that the scores of the
  search clusters gave to eight finalists of the first model and that hurts on new systems.
* Genetic programming finds less. From the same first eight proposals it improves 12 of 20 runs, by 0.01 points in the median; the model improves all 20, by 0.20 points.
  9 of its 20 finalists count a first request for less, none evens out small sizes. The guided runs have 0.9% [0.2, 1.8] fewer misses than these on the test clusters
  and 0.6% [0.3, 1.0] on CloudPhysics. One run counts for much there, number 11, whose first eight proposals do not contain LRU-SP. Without it the 0.9% are 0.5% [0.1, 1.0].

**What came of the predictions.** Six of nine held: 1, 2, 4, 5, 8 and 9.

* 3 failed: the smaller model is not worse than the first at all.
* 6 failed, the one that our explanation made. On the search clusters the scores bring the smaller model 0.20 points, less than the 0.26 of the first. On new systems
  it is the other way round, as told above: much of what the first model gained was peculiar to the search clusters.
* 7 failed: only 3 of 1,280 attempts were wasted.
* 5 held by the letter, because 0.7% is less than the 1% that we call negligible. But the interval lies above zero, so for this model the scores did help a little.

**What this means.** Most of the lead over genetic programming is there before the model sees any score of its own: 85% of it for the smaller model, all of it for the
first. Evolution guided by a model adds something where the model starts with less, and then more than blind changes do. But these effects are small, around 1%.

**What it does not show.** Both models end near the 38.45% that LRU-SP reaches with two tuned constants, so this task may be too easy to tell a better model from a worse
one. Both come from the same maker and may have learned from the same texts.
