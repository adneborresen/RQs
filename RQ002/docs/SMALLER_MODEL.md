# Does the answer to question 2 depend on the model?

Written on 2026-12-23, after all tests and before the first search call to a second model. It decides nothing: the traffic that tests the runs has been open
since the main study, and all results for the first model were known.

## Why

Everything we say about LLMs rests on one model. And our explanation of its lead was never tested. We say: the lead over genetic programming comes from what the
model brings along. In all 20 runs its first eight proposals contain LRU-SP or a near copy, so scores have little to add. If that is right, a model that brings
less along should start worse, and feedback should help it more.

## What is done

* **The model** is a smaller and cheaper one of the same maker, with the same setting for its effort. Like the first model, it cannot be named in these files.
* **The runs** are those of the main study once more: runs 1 to 20 of `llm-guided` and of `llm-no-feedback`, four calls with eight proposals each, the same eight
  starting rules, the same nine search clusters, run *i* with sampling seed *i*. The code that writes the prompts is the same. So the first prompt of every run is
  the same text that the first model got.
* **The calls** are fresh contexts with one tool, the answer form. An answer counts as it comes. A call is repeated only if it returns nothing or if it used another
  tool.
* **Selection and test** are those of the main study: the three best rules of a run go to the nine validation clusters (sampling seed 101), the best of them is
  the finalist, and it is replayed on the 19 Twitter test clusters and the sources of the transfer test (seed 201). We also look at every run after its first
  eight attempts.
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

Prediction 6 is the one that our explanation makes. If 2 fails, the answer to question 2 holds for the first model only. If 5 fails because feedback helps,
"seeing the results did not help" holds for the first model only.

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

All numbers: [results/smaller/report.md](../results/smaller/report.md), written by `python -m rq2.smaller`. All 160 calls returned an answer, and none used
another tool than the answer form. In three calls the form refused the first answer (seven proposals twice, one unreadable), and the model filled it in again. A
reviewer, an AI like the author, then recomputed the results from the raw counts with its own code. They held. But one table about the finalists was wrong, and
several conclusions of our first version went too far; both are corrected here ([what it found](REFERENCE_CHECKS.md#the-runs-with-the-smaller-model)).

![Best rule by number of attempts, both models](../results/smaller/search-progress.png)

*Search clusters; the axis covers only half a point. What the first model gains here with feedback does not carry over to new systems.*

Miss ratios below are medians over the runs, differences compare means. "New Twitter clusters" are the 19 test clusters.

**The answer to question 2 does not depend on which of the two models proposes.** With 32 attempts the guided runs of the smaller model have 8.2% [5.7, 10.9]
and 7.2% [5.2, 9.4] fewer misses than the two forms of genetic programming, and win all 20 pairs of runs. Without any feedback it is 7.5 and 6.5%. With feedback
the smaller model is level with the first one: 38.57 and 38.63% misses, on average 0.1% fewer [-0.4, 0.6].

**The models start differently.** Both write down LRU-SP among the first eight proposals of nearly every run, although no prompt mentions it. The first model adds
constants of its own at once, `age * (size + 28) / (hits + 1)` for example. The smaller one has the published formula, and in only 2 of its 40 runs something better
among the first eight. At that point the first model has 1.2% [0.6, 1.8] fewer misses.

**On new Twitter clusters feedback helps the smaller model a little, but not the first one.**

* With feedback the smaller model has 0.7% [0.3, 1.2] fewer misses there than without. Without any single run or cluster it is still 0.6 to 0.8%. But that is
  less than the 1% that we call negligible, and on CloudPhysics it is 0.2% [-0.3, 0.5]. The five best of its finalists there come from runs without feedback.
* Attempts 9 to 32 save 1.2% [0.6, 1.9] with feedback and 0.6% [-0.1, 1.5] without; on CloudPhysics 0.8% [0.5, 1.2] and 0.5% [0.1, 1.0].
* The first model has 0.4% [-0.2, 0.9] more misses with feedback than without. The two effects differ by 1.1 percentage points [0.5, 1.7]; we had not planned to
  compute that. A third of it is damage to the first model: 8 of its runs learned from the search clusters to spare new objects, and that hurts elsewhere. The
  other 12 have 0.1% fewer misses with feedback.

**What feedback teaches the smaller model is a measure.** It pays to evict objects without a hit earlier than LRU-SP does, which gives them twice the score of
an object with one hit. The smaller model has this idea without any feedback, but takes it to the extreme: in 225 of 238 such proposals objects without a hit
always leave first, and none of the 225 beats LRU-SP on the search clusters. With feedback 159 of 194 are less extreme, and 110 of these beat it, among them
`age * size * (1 + 8 * (hits < 1)) / (hits + 1)`. The first model needs no feedback for that: only 4 of its 425 such proposals go to the extreme. On disks the
extreme is no mistake: 4 of the 5 best finalists on CloudPhysics are of this kind. The other refinement, bytes added to the size, is worth next to nothing on
new systems: the three guided finalists of the smaller model with nothing else have 38.95 to 38.97% misses, LRU-SP has 39.00%.

**Genetic programming finds less from the same start.** On the search clusters it improves the best rule in 12 of 20 runs, by 0.01 points in the median; the
model with feedback improves all 20, by 0.20 points. On the new Twitter clusters the guided runs have 0.9% [0.2, 1.8] fewer misses than these runs, on
CloudPhysics 0.6% [0.3, 1.0]. On Twitter one run counts for much, number 11, whose first eight proposals do not contain LRU-SP; without it the 0.9% are 0.5%
[0.1, 1.0]. This is only one form of genetic programming: 89 of its 480 attempts decide like earlier ones, and only 60 change nothing but a constant.

**A plain search over two constants does better than both.** LRU-SP with the best of 40 pairs of constants has 38.45% misses on the new Twitter clusters, on
average 0.4% [0.1, 0.7] fewer than the guided runs of the smaller model, and beats 16 of the 20. But who sets up such a search has to know the formula already.

**What came of the predictions.** Six of nine held: 1, 2, 4, 5, 8 and 9. The last two were written when the test results of the model's own runs were known.

* 3 failed: with feedback the smaller model is level with the first. Without feedback it is behind, by 1.0% [0.6, 1.4].
* 6 failed, the one that our explanation made: on the search clusters attempts 9 to 32 bring the smaller model 0.20 points with feedback, less than the 0.26 of
  the first.
* 7 failed: only 3 of 1,280 attempts were wasted.
* 5 held, but the interval lies above zero. So feedback did help, by less than we call negligible.

Two sentences in the last part of the plan are too strong. In two of the 40 runs the first eight proposals do contain something better than the published
formula. And without feedback only the median stays there: 11 of the 20 finalists have fewer misses than LRU-SP, against 2 after eight attempts.

**What this means.** Most of the lead over genetic programming is there before the model sees any result of its own: on the new Twitter clusters all of the
first model's lead and 85% of the smaller one's over the mixed form (CloudPhysics: 70%). After that feedback improves the rules of the smaller model a little
and those of the first not at all. Whether that is because the smaller one starts with less, two models cannot tell, and the prediction made for this idea
failed.

**What it does not show.** With feedback both models end near what LRU-SP reaches with two tuned constants, so the end results may hide how different the models
are. Both come from the same maker and may have learned from the same texts. At the same effort setting the smaller model writes about three times as many
tokens per answer as the first one; perhaps that is why it keeps up.
