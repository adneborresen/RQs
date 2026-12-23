# Fourth test: only the reads of disk logs

Written and committed on 2026-12-22, before any new volume was drawn or downloaded and before any replay. `python -m rq2.fourth choose` draws the volumes, `python -m rq2.fourth prepare`
fetches them, `python -m rq2.fourth` runs the test and writes `results/fourth/`. Nothing is tuned, chosen or changed on this traffic.

**Why.** In the logs of Twitter and Meta key-value we replay reads only. In the disk logs we replayed every request, because the published binary files do not say which are writes. After three
tests we noticed that the same collection holds these logs a second time, as LCS files, with the operation of every request. Their headers count the blocks that were read and written, and the
counts are uncomfortable: of the 30 Alibaba volumes of the third test 28 wrote more than they read, of the 30 Tencent volumes 27, and in the middle volume 5 and 7% of the blocks were reads.
Of the 106 CloudPhysics machines 38 wrote more than they read. So the third test mostly measured how often a *write* finds its object in the cache. That may be useful, but it is not what
most readers take a miss to be. Whether the program also saves reads is open.

The LCS files also say how long each request was. The published files of CloudPhysics and MSR give every request the length of the first one to its address.

## A. The test: reads on new volumes

| source | systems | choice |
|---|---|---|
| Alibaba block storage 2020 | 40 volumes | drawn from those with more than 100,000 objects and at least 5 million blocks of 4 KB read |
| Tencent block storage 2020 | 40 volumes | the same |

Both limits come from the names of the folders and the headers of the files. The 60 volumes of the third test stay out, and so do twelve volumes for which an agent had seen a published average
(Alibaba 0, 1, 11, 12, 100, 103, Tencent 10000, 10001, 10100, 10348, 10512, 10533). Seed of the draw: 20261224, sorted names, Alibaba first. No CloudPhysics machine is left for a test.

Replayed are the first 5 million reads among the first 60 million requests, which is the rule for the Twitter logs. A log with fewer than 500,000 reads, or with 95% first-time reads after the
warm-up, drops out, as always. An object is an address, as in all tests, with the length of its first read. Budgets, charges, warm-up, averages, bootstrap and the sampling seed 201 are those of the
third test.

**Verdict.** On the average of the two sources, each with the same weight: fewer misses than GDSF over the whole 95% interval; the byte miss ratio at most 1 point above that of GDSF; the
miss ratio of neither source more than 2 points above.

**Policies.** Those of the third test: the frozen program, the control, GDSP with the paper's first request, the simpler version 1, the rule of the main study with 8, 32 and 64 objects,
17 established policies, the rule from the PolicySmith paper, and the finalists of the 20 LLM-guided and 20 genetic programming runs of the extension.

**Predictions.**

1. The program has 1 to 5% fewer misses than GDSF, with an interval above zero, fewer on both sources, and wins on at least 75% of the volumes.
2. Its lead is smaller than on the same two sources in the third test (5.3%).
3. Both other conditions of the verdict hold.
4. It has 0 to 3% fewer misses than GDSP, with an interval above zero.
5. It is less than 1.5% away from the control, and ahead of it.
6. The finalists of the LLM-guided runs have 0.5 to 3% fewer misses than those of genetic programming, in at least 18 of 20 pairs.
7. The main study's rule has more misses than GDSF with 8 objects and is within 2% of it with 64.

## B. The disk logs of the earlier tests in three other readings

The same machines and volumes, so this decides nothing. But it shows how far the earlier answers hang on writes and lengths. Program, control, GDSP, GDSF, S3-FIFO, ARC, SIEVE, LRU and the main
study's rule with 8 objects, one sampling seed.

* **Reads:** as in part A. Because logs with few reads drop out, the lead in the test is also given for the logs that remain.
* **Lengths:** CloudPhysics and MSR, the same requests as in the tests, but address and number of blocks together name the object. (For the other sources `scripts/block_sizes.py` has done that.)
* **Blocks:** every request is cut into blocks of 4 KB, as a page cache would do. The first 5 million blocks, reads and writes.

**Predictions.**

8. With reads only the program still has fewer misses than GDSF in each of the three tests, with an interval above zero.
9. The answer of the main study stays the same: its rule has no fewer misses than GDSF.
10. With true lengths the program's lead on CloudPhysics changes by at most half a point.
11. With blocks, where all sizes are equal, the program has fewer misses than GDSF and LRU, but not than the better one of S3-FIFO and ARC. That was the result with equal sizes for whole
    addresses, too.

## C. Reads and writes share the cache, but only read misses count

*Added at 23:39 UTC on 2026-12-22, when all new volumes and some of the old logs had been converted, but nothing had been replayed.*

The replays with reads only keep writes out of the cache. Many caches in front of a disk let them in, and then a missed read costs a disk access that a missed write does not. So the
first 5 million requests of every log, reads and writes, go through the cache as in the first three tests, and only the misses of reads count, as a share of all reads. For the new
volumes and for the disk logs of the earlier tests, if at least 500,000 of these requests are reads. The main simulator cannot tell the two apart; the [second one](REFERENCE_CHECKS.md)
can, so the policies are the five that it has: program, control, GDSP, GDSF, LRU. This decides nothing either.

**Predictions.**

12. On the new volumes the program has fewer read misses than GDSF, with an interval above zero.
13. The same holds on the old logs, average of CloudPhysics, Alibaba and Tencent.
14. On the same logs the lead is smaller for reads than for all requests, in both groups.

## What was known when this was written

The headers of the 180 disk logs of the earlier tests. Eight of these logs had been converted to try the converter (CloudPhysics 9, 35, 55, 75, Alibaba 5 and 672, Tencent 10947, MSR
hm_0): in their first 5 million requests 30, 3, 93, 23, 0.1, 0, 2 and 36% were reads, and on CloudPhysics 1 to 16% of the requests had another number of blocks than the first one to their
address. No policy had been replayed in any of the new readings. Of the new volumes we knew the names and the sizes of the files. *Added after the draw:* one of them, Tencent 1351,
appears in a paper on [3L-Cache](https://www.usenix.org/conference/fast25/presentation/zhou-wenbin) that an agent had opened, with the CPU time and the byte misses of a learned policy;
nothing there concerns GDSF or a policy of ours.

## What came of it

Added after the replays, on 2026-12-23. Nothing above was changed.

**A. Every condition of the verdict is met** ([all numbers](../results/fourth/report.md)). Six of the 80 volumes have fewer than 500,000 reads and dropped out; 38 of Alibaba and 36 of
Tencent remain. The program has 5.4% fewer misses than GDSF [4.5, 6.4] and wins on 72 volumes. Its byte miss ratio is 2.3 points lower, and it is ahead on both sources. Only 20 of the volumes have
5 million reads in their first 60 million requests; the middle one has 2.5 million at Alibaba and 1.6 million at Tencent.

**B. The program stays ahead of GDSF in every reading** ([all numbers](../results/fourth/readings.md)). With reads only it has 3.3, 3.1 and 4.7% fewer misses in its three tests, about as much as
with the writes on the same logs (3.3, 3.2 and 4.1%). True lengths change nothing on CloudPhysics; in the third test, where Alibaba and Tencent count, too, they bring the lead from 4.1 to 3.4%.
The rule of the main study has more misses than GDSF in these two readings. **In blocks of 4 KB two things turn around.** S3-FIFO is the best of the nine policies there, with 0.6% fewer
misses than the program [0.1, 1.1]. And the rule of the main study has fewer misses than GDSF: 1.4% on the 153 disks [1.0, 1.9], 0.6% on the systems of its own test [0.0, 1.3].

**C. The program saves reads, too, when writes share the cache** ([all numbers](../results/fourth/read-misses.md)): 6.5% fewer missed reads than GDSF on the new volumes [4.7, 8.5], 5.3% fewer on
the old logs [3.8, 6.9]. It cannot tell the two apart, though, and sometimes trades one for the other. On Tencent volume 4851 it has 17% fewer misses than GDSF, but 22% more missed reads: 1.7
instead of 1.4% of them.

**Predictions.** Nine of the 14 came true. Four failed because the program did better than we had thought. Its lead is above the 1 to 5% of prediction 1; it is not smaller than on the same
two sources in the third test (5.4 and 5.3%, prediction 2); it is 2.3% ahead of the control, not less than 1.5% (prediction 5); and it is larger for reads than for all requests, not smaller
(prediction 14; on the new volumes the difference is not certain). Only the third of these is a clear miss. Prediction 9 names no reading. It holds with reads only and with true lengths,
but not in blocks. We had first counted it as held, because the script checked it with reads only; a reviewer pointed that out. (The reports split the 14 predictions into 22 statements, of which 17 came true.)

**What else happened**

* **The draw was repeated.** `choose` had written its file with one brace too many. We repaired the program and drew again with the same seed: the same volumes.
* **The converter was replaced before the first replay.** The first version looked only at the next few requests and gave up on six CloudPhysics logs ([check of both
  versions](REFERENCE_CHECKS.md#the-converter-of-the-fourth-test)). Two files of CloudPhysics have a false start, which the program skips
  ([DATA.md](DATA.md#the-disk-logs-with-operations-and-true-lengths)).
* **One replay was not planned.** The rule from the PolicySmith paper had far more misses than GDSF in the third test and fewer on the reads of the new volumes. So we replayed it once more on the
  old logs without their writes. There, too, it has fewer misses than GDSF. We noticed only through a review that on reads it is also about as good as the program ([RESULTS.md](RESULTS.md#policysmith)).

* **What the plan says less than exactly.** "More than 100,000 objects" counts reads and writes in the whole log; of the 74 replayed logs of reads 17 have fewer, Tencent 18072 only 1,481. And the
  files leave out the last block of a request that does not begin at the edge of a block, so our blocks are not quite those of a page cache ([this changes
  nothing](REFERENCE_CHECKS.md#the-fourth-test-attacked-by-two-more-reviewers)).
* **Few cloud volumes carry part B.** With reads only, just 10 Alibaba and 8 Tencent volumes of the third test remain. The main study calls sources with fewer than ten logs descriptive. On the 39
  CloudPhysics machines alone the program has 2.5% fewer misses than GDSF [1.4, 3.9].
* **A reviewer repeated the test** with a converter and a simulator of its own, and then on 53 more volumes: 4.6% fewer misses than GDSF [3.4, 5.9]
  ([more](REFERENCE_CHECKS.md#the-fourth-test-attacked-by-two-more-reviewers)). It also found that the lead vanishes in [large caches](RESULTS.md#larger-caches) and that [some of the volumes belong
  together](RESULTS.md#disks-that-belong-together).

## D. The same reads in two more readings

*Added on 2026-12-23 at 02:45 UTC, after all results above and after a review of this text, but before any of these replays.*

In part A an object is an address with the length of its first read. A reviewer suspected that the lead of 5.4% would shrink if the true lengths counted, and noted that blocks had only been
replayed together with writes. So the reads of the new volumes are replayed twice more:

* **True lengths:** address and number of blocks together name the object.
* **Blocks:** every read is cut into blocks of 4 KB; the first 5 million blocks.

Policies are the nine of part B and the rule from the PolicySmith paper, which in part A was the best of the published ones. Budgets, warm-up, averages and intervals are as in part A.
This decides nothing.

**Predictions.**

15. With true lengths the program still has fewer misses than GDSF, with an interval above zero. Its lead is smaller than 5.4%, but by no more than 1.5 points.
16. In blocks it has fewer misses than GDSF, with an interval above zero, but not fewer than S3-FIFO.
17. In blocks the rule of the main study has fewer misses than GDSF.
18. With true lengths the program has fewer misses than the PolicySmith rule, but the interval includes zero.

**What came of it** (added after the replays; [all numbers](../results/fourth/report.md#the-same-reads-in-two-more-readings)). All four predictions came true (six statements in the report). With the true lengths the lead over
GDSF is 5.3% [4.3, 6.4], practically the same as in part A, so the suspicion was wrong. But in blocks the program has 3.8% more misses than S3-FIFO [3.0, 4.7] and more than GDSP, too: 0.9%
[0.3, 1.5]. We had expected S3-FIFO to be ahead, but not by that much; with reads and writes together it had been 0.6%.
