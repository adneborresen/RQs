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

Added after the replays, which ended at 19:30 UTC ([all numbers](../results/third/report.md)). Five of the 125 logs dropped out under the fixed rule. Of the other 120, 104 belong to the three sources that decide. The verdict is the same
as in the first test: the program has 4.1% fewer misses than GDSF [3.4, 4.9], wins on 101 systems, and both other conditions hold.

Predictions 1 to 6 held in all twelve parts. **Prediction 7 did not:** none of the 17 beats GDSF by more than 1% on Alibaba or Tencent. GDSF is the best of
them on CloudPhysics and Alibaba; on Tencent its variant that counts bookkeeping as part of the size is ahead by less than 0.01%. The caution was right all the same: GDSP, which is
not one of the 17, has 2.8 and 2.5% fewer misses than GDSF there. The program is ahead of GDSP, too: by 1.3% on CloudPhysics [0.8, 1.9], 2.8% on Alibaba [2.1, 3.7] and 2.5% on
Tencent [1.8, 3.3].

Three things that no prediction mentioned:

* On the five periods of Meta's storage the program has 0.5% more misses than GDSF, and LRU is level with GDSF. But there the number in the log names a block of 40 MB of which each request
  reads a part, and the replay counts a later read of another part as a hit. So these logs say little about any policy.
* The finalist that validation had preferred among the 20 guided runs has 4.3% fewer misses than GDSF [3.5, 5.1], 0.2% fewer than the program [0.0, 0.4]. It comes from an ordinary run with 32
  attempts, without the head start of the program's author.
* The finalists of genetic programming do no more than GDSF here: between 0.01% more and 0.08% fewer misses.

### A correction to the plan

"For these logs we know nothing" was wrong for two of the five sources. On 21 December, before the first search on real traffic, one of our agents had opened the published run archive of
PolicySmith. It holds miss ratios of 14 established policies at one cache size for nearly all of the 106 CloudPhysics machines and for the 14 volumes of MSR Cambridge. The author of the
program had read the averages: GDSF was the best of them on CloudPhysics. What remains true: nobody here had opened any of the logs, and none of our policies had run on them. A reviewer found this
after the test.

For Alibaba and Tencent our notes held no such figures. But one of the agents that searched the literature had opened [a paper](https://arxiv.org/pdf/2605.01055) on 21 December
whose table 4 has a row for twelve volumes of these two sources, at four cache sizes: 44.4% misses for GDSF, 48.0% for S3-FIFO. The agent did not report that row, and the author of
this plan did not know it. None of the twelve volumes is among our 60. Another reviewer found this later. On these two sources alone the program has 5.3% fewer misses than GDSF
[4.3, 6.3] and wins on 58 of 59 volumes.

### What it measured: mostly writes

The plan says that reads and writes are not told apart. How much hangs on that we saw only after the test, when we found the same logs in a second format that
[gives the operation](DATA.md#the-disk-logs-with-operations-and-true-lengths). In the middle volume of Alibaba 1.7% of the requests that we replayed are reads, at Tencent 3.2%, on the
CloudPhysics machines about half. So the numbers above tell how often a request of any kind finds its address in the cache, and for most of the cloud volumes that means a write.
The [fourth test](FOURTH_TEST.md) replays only reads, on other volumes and on these. The program's lead is no smaller there.

### Checks

`tests/test_recheck.py` recomputes the main numbers with the second analysis program, and a [second simulator](../results/second-simulator.md) reproduces the counts of the
program, GDSF, GDSP and LRU exactly. After the test we replayed the logs with
[two other readings](../results/third/readings.md) of what an object is.
