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
