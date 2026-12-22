# Third test: disk logs that nobody here has opened

Written and committed on 2026-12-22, before any of these logs was downloaded. `python -m rq2.prepare third` fetches them, `python -m rq2.third` runs the test and writes
`results/third/`. Nothing is tuned, chosen or changed on this traffic, and no earlier verdict depends on it.

**Why.** The answer to question 1 rests on two sources, and the program was written with scores from one of them. The second test used other systems, but we
already knew how the established policies do there. For these logs we know nothing.

| source | systems | choice |
|---|---|---|
| CloudPhysics 2015 | the 46 virtual machines that were never used | all |
| Alibaba block storage 2020 | 30 volumes | drawn from the 603 with more than 100,000 objects |
| Tencent block storage 2020 | 30 volumes | drawn from the 3,611 with more than 100,000 objects |
| MSR Cambridge 2007 | 14 volumes of 7 servers | all in the collection; for description only |
| Meta storage 2022 | 5 periods of one system | all in the collection; for description only |

All are disk or storage requests; reads and writes are not told apart and both count as requests. Names, seed and file identities are in `data/splits.json` and `data/sources.json`.
Conversion, budgets (1, 5 and 10%), charges, warm-up, the rule for leaving logs out, averages and bootstrap are those of the other tests. Sampled policies run with one random seed, 201.

**Verdict.** The same conditions as in the plan of the extension, with the average of CloudPhysics, Alibaba and Tencent, each with the same weight: fewer misses than GDSF
over the whole 95% interval; the byte miss ratio, average of all five sources, at most 1 point above that of GDSF; the miss ratio of no source more than 2 points above. CPU time
was measured on Twitter and CloudPhysics and is not measured again.

**Policies.** The frozen program, the control, GDSP with the paper's first request, the program's simpler version 1, the frozen rule of the main study with 8, 32 and 64 objects, the
17 established policies, the rule from the PolicySmith paper, and the finalists of the 20 LLM-guided and the 20 genetic programming runs of the extension.

**Predictions.**

1. The program has 1 to 6% fewer misses than GDSF on the average of the three sources, with an interval above zero, fewer on each of the three, and wins on at least 80% of the systems.
2. Both other conditions of the verdict hold.
3. It has 0.3 to 3% fewer misses than GDSP, with an interval above zero.
4. It is less than 1.5% away from the control, and ahead of it.
5. The finalists of the LLM-guided runs have 0.5 to 3% fewer misses than those of genetic programming, in at least 18 of 20 pairs, and the interval over runs and systems excludes zero.
6. The main study's rule has more misses than GDSF with 8 objects and is within 2% of it with 64.
7. On Alibaba or Tencent at least one of the 17 established policies beats GDSF by more than 1%. So beating GDSF may not be enough there: whether the program also beats the best
   established policy of each source is reported, without a prediction.

## What came of it

Added after the replays, which ended at 19:30 UTC ([all numbers](../results/third/report.md)). Five of the 125 logs dropped out under the fixed rule, so 104 systems count. The verdict is the same
as in the first test: the program has 4.1% fewer misses than GDSF [3.4, 4.9], wins on 101 systems, and both other conditions hold.

Predictions 1 to 6 held in all twelve parts. **Prediction 7 did not:** no established policy beats GDSF on Alibaba or Tencent, GDSF is the best of the 17 on both. So the caution in it was
unnecessary; the program is ahead of the best established policy on all three sources.

Three things that no prediction mentioned:

* On the five periods of Meta's storage the program has 0.5% more misses than GDSF, and there LRU beats both.
* The finalist that validation had preferred among the 20 guided runs has 4.3% fewer misses than GDSF [3.5, 5.1], 0.2% fewer than the program [0.0, 0.4]. It comes from an ordinary run with 32
  attempts, without the head start of the program's author.
* The finalists of genetic programming do no more than GDSF here: between 0.01% more and 0.08% fewer misses.

`tests/test_recheck.py` recomputes the main numbers with the second analysis program. After the test we replayed the logs with
[two other readings](../results/third/readings.md) of what an object is.
