# Results in detail

The [README](../README.md) has the answers and the main tables. Here is what stands behind them. Intervals in brackets are 95% intervals; they redraw whole
clusters, machines and volumes. The complete tables, with every policy, are in the reports of the [main study](../results/development/report.md) and the
[extension](../results/extension/report.md).

## Question 1: one frozen policy on unseen systems

### Main study

With all four sources weighted equally, the frozen rule has 3.5% more misses than GDSF. It loses more the larger the cache is: 1.0, 1.6 and 2.8% on Twitter and
CloudPhysics. Against LRU it has 8.0% fewer misses, against S3-FIFO 2.7% fewer. On the extension's traffic it has 1.3% more misses than GDSF, 27% more on
Twitter cluster 53, and on Meta CDN a miss ratio 3.4 points higher ([8.3 as tested](#two-faults-in-the-meta-cdn-logs)).

Eight random objects are a limit: even a rule that knows the future saves only 6 to 10% against GDSF if it sees no more. With 32 or 64
objects the same frozen rule has fewer misses than GDSF ([below](#the-main-studys-rule-with-a-larger-sample)).

![Rule of the main study against GDSF, by source](../results/development/figures/candidate-by-source.png)

*One pale dot per cluster or machine. Right of the dashed line the LLM's rule has fewer misses than GDSF. One Twitter cluster lies outside the
frame, at 28% fewer.*

### Extension

* **Where the program wins.** It has 3.3% fewer misses than GDSF on Twitter [1.4, 5.6] and 2.9% on CloudPhysics [2.0, 3.9], but only 1.5% on Tencent photo and
  0.8% on Meta CDN (0.2% [as tested](#two-faults-in-the-meta-cdn-logs)). With all four sources weighted equally that makes 2.0%. From the smallest to the largest
  cache it saves 1.9, 3.4 and 4.3% and wins on 33, 39 and 39 of the 40 systems.
* **The separate LLM runs.** The run that validation preferred has 3.3% fewer misses than GDSF [2.2, 4.4], the median run 1.4%. The control beats 18 of the 20.
* **What the author knew.** The AI wrote the frozen program after trying about 25 programs by hand and reading our notes on related work, among them three
  rules of PolicySmith that favour returning objects. The separate runs saw none of this. But one of their eight starting programs, close to S3-FIFO,
  favours returning objects as well.
* **Against GDSP** the program has 1.1% fewer misses [0.5, 1.8] but 2.6% more missed bytes [1.3, 4.2]. The paper of GDSP counts a first request as 1/3.
  Our grid of 40 settings had missed that value, and we tried it only after the test. The setting that the grid had chosen saves 1.5% against GDSF
  ([details](../results/extension/gdsp-first-request.md)).
* **Against the control** the program's lead of 0.5% [0.2, 1.0] comes from CloudPhysics. In the second test it leads on Twitter, too, by 0.7%.
* **Bytes.** Here the program misses 5.6% more bytes than S3-FIFO [3.3, 8.5]. On the Meta CDN logs it misses 1 to 6% more bytes than LRU, if requests for
  [parts of files](#two-faults-in-the-meta-cdn-logs) count as such. In the first two tests together it misses
  2.6% fewer bytes than GDSF, 5.6% more than S3-FIFO and 4.1% more than ARC; in the third 3.4% fewer than GDSF, 5.6% more than S3-FIFO and 4.7% more than ARC.

## Do the results hold up?

### A second test on other systems

The program of the extension had run on only two of the main study's 49 test systems, in a trial (see below). The simplified rule of the main study (below) had
run on none of the extension's. So we swapped them. The [plan](FOLLOWUP.md) with its predictions was committed before the replays, and no rule was changed
afterwards. All predictions came true ([all numbers](../results/followup/report.md)).

| question | predicted | result |
|---|---|---|
| program against GDSF, 19 Twitter clusters and 30 CloudPhysics machines | 1.5 to 4.5% fewer misses, at least 44 wins | **3.1% fewer** [2.2, 4.1], 45 wins |
| ... its miss ratio on Wikimedia and Meta key-value | at most 1 point above GDSF | 2.1 and 0.5 points below |
| program against GDSP, first request as in the paper | 0.3 to 2% fewer | 1.4% fewer [0.8, 2.1] |
| program against GDSP as our grid had tuned it | 0.5 to 2.5% fewer | 1.8% fewer [1.1, 2.6] |
| program against the control | less than 1% fewer | 0.98% fewer [0.59, 1.44] |
| program against its simpler version (below) | within 1% | 0.06% fewer [-0.49, 0.70] |
| finalists of the guided runs against genetic programming, 19 Twitter clusters | 0.5 to 2% fewer, p < 0.05 | 1.0% fewer, 19 of 20 pairs, p = 0.000006 with the clusters fixed |
| ... with the ten clusters of the first test, runs and clusters redrawn | interval excludes zero | 1.1% fewer [0.04, 2.3] |
| ... against their own first eight attempts | less than 0.5% apart | 0.01% |
| rule of the main study without its hit count against the full rule, 40 systems of the extension | within 1%, not worse | 0.23% fewer [0.14, 0.33] |
| ... with free bookkeeping | closer to zero | 0.06% fewer [-0.01, 0.15] |

Over both tests the program has 3.1% fewer misses than GDSF [2.4, 3.8] and wins on 83 of 89 systems. Its worst result is 2.3% more misses. The
best of the 20 separate LLM-guided runs comes out the same: 3.0% [2.4, 3.7].

Two reservations. We knew how the established policies do on these systems before we froze the program, though the choice used validation traffic
only. And a trial ten minutes before the plan was written had shown the program on two of the 19 Twitter clusters; without them the program's lead is 3.0%.

### A third test on disk logs that nobody here had opened

The second test has a weakness: we knew how the established policies do on its systems. And so far two sources carried the whole answer. So after both studies
we downloaded 125 more logs of disk requests from the same collection: the 46 CloudPhysics machines that were left, 30 volumes each drawn from the block stores
of Alibaba and Tencent, and, for description only, 14 volumes of MSR Cambridge and 5 periods of Meta's storage. A rule fixed in advance removed five of them
([DATA.md](DATA.md)). The [plan](THIRD_TEST.md) with its predictions was committed before the download ([all numbers](../results/third/report.md)). For
CloudPhysics part of the weakness remains: we had read published averages of established policies on these machines
([correction](THIRD_TEST.md#a-correction-to-the-plan)). For Alibaba and Tencent the notes had none, though one of our agents had seen a table with averages of
GDSF and S3-FIFO over twelve other volumes. On these two sources alone the program has 5.3% fewer misses than GDSF [4.3, 6.3] and wins on 58 of 59 volumes.

| source | systems | program | GDSP (2000) | GDSF | program against GDSF | systems won |
|---|---:|---:|---:|---:|---|---:|
| CloudPhysics | 45 | 64.9 | 65.8 | 66.6 | 2.6% fewer [1.5, 4.1] | 43 |
| Alibaba | 30 | 40.5 | 41.7 | 42.9 | 5.6% fewer [4.2, 7.2] | 30 |
| Tencent | 29 | 38.2 | 39.2 | 40.2 | 4.9% fewer [3.7, 6.3] | 28 |
| **average of these three** | 104 | 47.9 | 48.9 | 49.9 | **4.1% fewer** [3.4, 4.9] | 101 |
| MSR Cambridge | 11 | 65.6 | 65.9 | 66.7 | 1.7% fewer | 11 |
| Meta storage | 5 | 52.5 | 52.6 | 52.2 | 0.5% more | 0 |

Object miss ratios in percent. The program meets every condition of the first test again, except that CPU time was not measured: its byte miss ratio, average of
all five sources, is 1.6 points below that of GDSF, and on no source is its miss ratio more than 0.3 points above. As in the first test the condition on bytes
is easy: 15 of the other 16 established policies miss fewer bytes than GDSF on the three sources, and 8 fewer than the program. The program misses 2.0% more
bytes than GDSP [1.4, 2.7].

* **The prediction that failed.** We had expected one of the 17 established policies to beat GDSF by more than 1% on Alibaba or Tencent. Only GDSP does, which
  is not one of them. GDSF is the best of the 17 on CloudPhysics and Alibaba; on Tencent its variant that counts bookkeeping as part of the size is ahead by
  less than 0.01%.
* **The control** has 2.7% fewer misses than GDSF [2.2, 3.4], the simpler program (below) 3.7% [3.0, 4.5]. So here the full program is slightly better than its
  simpler version, by 0.4% [0.1, 0.7].
* **The rule of the main study** has 1.9% more misses than GDSF with eight objects [1.2, 2.7], 0.5% fewer with 32 [0.1, 0.9] and 1.0% fewer with 64 [0.6, 1.4].
* **LLM-guided runs against genetic programming:** 2.2% fewer misses [1.6, 2.9], in 20 of 20 pairs. The finalists of genetic programming do no more than GDSF
  here. The median guided run has 2.0% fewer misses than GDSF. The one that validation preferred has 4.3% fewer [3.5, 5.1] and so 0.2% fewer than the program,
  although it had only 32 attempts and no head start. On the two sources that are only described the guided runs have 0.6% fewer misses than genetic programming
  (MSR, 18 of 20 pairs) and 0.3% more (Meta storage, 10 of 20).
* **Meta's storage logs say little.** There an object is a block of 40 MB of which each request reads a part, and the replay counts a later read of another part
  as a hit ([DATA.md](DATA.md)). We noticed this after the test.
* **What counts as an object.** In the logs of the three sources that decide an object is an address, and it keeps the length of the first request to it. At
  Alibaba and Tencent about a quarter of the requests have another length. If address and length together name the object, the program has 3.5% fewer misses
  than GDSF [2.8, 4.3], and 3.4% with the true lengths of the CloudPhysics requests, which we found later (table
  [below](#a-fourth-test-that-counts-only-reads)). If a request that is longer than the cached copy counts as a miss, it has 3.4% fewer [2.7, 4.2].
* **Without sizes it is no better than S3-FIFO.** If we make all objects equally large, the program has 2.9% fewer misses than GDSF [2.3, 3.5]. But then it has
  0.4% more than S3-FIFO [0.0, 0.7] and only 0.3% fewer than ARC [0.0, 0.6]; both intervals just include zero. The larger the cache, the better S3-FIFO: against
  it the program has 0.4% fewer misses in the smallest cache, 0.4% more in the middle one and 1.3% more in the largest [0.7, 1.9]. So its large lead over these
  two comes from the sizes. For a cache of equal blocks S3-FIFO is in fact better ([below](#a-fourth-test-that-counts-only-reads)). (This and the last point
  were [tried after the test](../results/third/readings.md).)

### A fourth test that counts only reads

The published files of the disk logs do not say which requests write. So the first three tests replayed every request to a disk. After the third we found the
same logs in a second format that has the operation, and saw what we had measured there: in the middle volume of Alibaba only 1.7% of the requests are reads, at
Tencent 3.2%, on the middle CloudPhysics machine half ([DATA.md](DATA.md#the-disk-logs-with-operations-and-true-lengths)). For most uses a missed read matters
more than a missed write. So we wrote another [plan](FOURTH_TEST.md) with predictions, drew 40 more volumes each of Alibaba and Tencent, and replayed only their
reads ([all numbers](../results/fourth/report.md)). Most volumes read too little for that. So the draw was limited to those with at least 5 million blocks read, a
quarter of all: there 32 and 45% of the blocks are read in the middle volume, in the third test it was 5 and 6%. Six of the 80 still had too few reads.

| source | volumes | program | GDSP (2000) | GDSF | program against GDSF | volumes won |
|---|---:|---:|---:|---:|---|---:|
| Alibaba | 38 | 59.2 | 60.7 | 62.1 | 4.7% fewer [3.5, 6.0] | 38 |
| Tencent | 36 | 61.8 | 63.3 | 65.8 | 6.1% fewer [4.7, 7.7] | 34 |
| **average** | 74 | 60.5 | 62.0 | 64.0 | **5.4% fewer** [4.5, 6.4] | 72 |

The program meets every condition once more, again without a measurement of CPU time. Its byte miss ratio is 2.3 points below that of GDSF, but it misses 2.0%
more bytes than GDSP [1.3, 2.9]. Its worst volume has 0.5% more misses. From the smallest to the largest cache it has 3.5, 5.3 and 8.1% fewer misses than GDSF and
0.9, 3.1 and 3.5% fewer than GDSP.

* **Three predictions failed, one of them clearly.** We had expected at most 1.5% over the control. It is 2.3% [1.8, 2.8]; the control has 3.2% fewer misses than
  GDSF [2.6, 3.9]. We had also expected a lead of at most 5% over GDSF, and a smaller one than on the same two sources in the third test (5.3%). Both misses are
  within chance. The simpler program (below) is as good as the full one: 5.5% fewer than GDSF [4.5, 6.5].
* **The rule of the main study** has 4.5% more misses than GDSF with eight objects [3.0, 6.4]. A larger sample only draws level here: 0.4% more with 32 [-0.3, 1.2],
  0.4% fewer with 64 [-0.2, 1.0].
* **LLM-guided runs against genetic programming:** 2.0% fewer misses [1.2, 2.8], in 20 of 20 pairs. The median guided run has 1.9% fewer misses than GDSF, the
  median run of genetic programming 0.03% fewer. The guided run that validation preferred has 5.8% fewer [4.9, 6.8], 0.4% fewer than the program [0.0, 0.9].

**A second draw.** One of the reviewers wanted to know whether these 80 volumes had been a lucky draw. It drew 60 more with seeds of its own, by the rules of
the plan, and we replayed them, too ([all numbers](../results/fourth/reviewers-draw.md); [how it
went](REFERENCE_CHECKS.md#the-fourth-test-attacked-by-two-more-reviewers)). On the 53 with enough reads the program has 4.6% fewer misses than GDSF [3.4, 5.9]
and wins on 50. It has 2.3% fewer than GDSP [1.5, 3.2] and 2.1% fewer than the control [1.3, 2.9]. On all 127 volumes together it is 4.9, 2.2 and 2.1%.

**The disk logs of the earlier tests, read in other ways.** This decides nothing. The program's lead over GDSF stays, but in blocks the answer of the main study
turns around ([all numbers](../results/fourth/readings.md)).

| reading of the disk logs | first test: program against GDSF | second test | third test | main study: rule against GDSF |
|---|---|---|---|---|
| as tested | 3.1% fewer [2.1, 4.0] | 3.1% fewer [2.2, 4.1] | 4.1% fewer [3.4, 4.9] | 1.7% more [0.7, 2.7] |
| the same, on the logs of the next row | 3.3% fewer [2.3, 4.3] | 3.2% fewer [2.2, 4.2] | 4.1% fewer [3.2, 5.2] | 1.7% more [0.7, 2.8] |
| only reads; 61 of 175 logs drop out | 3.3% fewer [2.2, 4.6] | 3.1% fewer [2.1, 4.3] | 4.7% fewer [3.4, 6.3] | 1.1% more [0.2, 2.2] |
| address and true length together name the object | 3.0% fewer [2.1, 4.0] | 3.2% fewer [2.2, 4.3] | 3.4% fewer [2.7, 4.2] | 1.6% more [0.7, 2.6] |
| blocks of 4 KB | 1.9% fewer [1.2, 2.7] | 1.9% fewer [1.3, 2.6] | 2.7% fewer [1.9, 3.5] | 0.6% fewer [0.0, 1.3] |

With only reads 31, 45, 57 and 45 systems remain, in the third test only 8 of them from Tencent and 10 from Alibaba. Twitter counts as tested in every row.

* **In blocks of 4 KB S3-FIFO is better.** If every request is cut into blocks, much as the page cache of an operating system does it, all
  objects are equally large. On the 153 disks of CloudPhysics, Alibaba and Tencent the program then has 2.6% fewer misses than GDSF [2.0, 3.5], but 0.6% more than
  S3-FIFO [0.1, 1.1]. In the smallest cache it still has 0.9% fewer than S3-FIFO [0.3, 1.7], in the largest 2.8% more [2.0, 3.6]. The rule of the main study has
  1.4% fewer misses than GDSF on these disks [1.0, 1.9], but 1.9% more than S3-FIFO [1.5, 2.3].
* **If writes share the cache and only missed reads count,** the program has 6.5% fewer of them than GDSF on the new volumes [4.7, 8.5] and 5.3% fewer on the
  earlier logs [3.8, 6.9], as far as they have enough reads (53 of 80 and 102 of 164 systems; [all numbers](../results/fourth/read-misses.md)). We had expected
  less than over all requests, and it is more (certain only on the earlier logs). But the program cannot tell reads from writes and sometimes trades one for the
  other: it misses more reads than GDSF on 6 of the 53 and 8 of the 102. On Tencent volume 4851 it has 17% fewer misses than GDSF, but 22% more missed reads:
  1.7 instead of 1.4% of them. On volume 1746 it has 16% more, 5.3 instead of 4.6%. The control is worse there, with 40 and 17% more.

**The reads of the new volumes in two more readings.** A reviewer of this text suspected that the lead of 5.4% would shrink with the true lengths, and noted
that blocks had only been tried together with writes. So we added both to the [plan](FOURTH_TEST.md#d-the-same-reads-in-two-more-readings), again with
predictions, which all came true ([all numbers](../results/fourth/report.md#the-same-reads-in-two-more-readings)). It decides nothing, but it sets a limit.

| the program against | GDSF | GDSP (2000) | the PolicySmith rule | S3-FIFO | ARC |
|---|---|---|---|---|---|
| as tested, 74 volumes | 5.4% fewer [4.5, 6.4] | 2.4% fewer [1.8, 3.0] | 2.2% fewer [-0.1, 4.7] | 10.1% fewer [7.7, 12.9] | 11.9% fewer [9.4, 14.7] |
| address and true length together name the object, 74 | 5.3% fewer [4.3, 6.4] | 2.1% fewer [1.6, 2.7] | 1.9% fewer [-0.3, 4.3] | 9.3% fewer [7.2, 11.8] | 11.1% fewer [8.8, 13.7] |
| blocks of 4 KB, 65 | 3.8% fewer [2.9, 4.8] | 0.9% more [0.3, 1.5] | 0.8% fewer [-1.5, 3.2] | **3.8% more** [3.0, 4.7] | 0.4% more [-0.4, 1.1] |

The true lengths change nothing. In blocks S3-FIFO is clearly the best policy: it beats the program on 60 of 65 volumes and at every cache size, by about 4%. On
the 50 usable volumes of the second draw it is 2.9% [2.1, 3.8]. So whoever caches the blocks of disks should not use our program. The rule of the main study has
2.5% fewer misses than GDSF there [1.8, 3.2], but that only shows that GDSF is a weak opponent when all objects are equally large.

### Larger caches

The assignment sets the cache sizes: 1, 5 and 10% of the data in the first tenth of a log. Of all data in the log that is little, 0.2, 1 and 2% on the middle
system of the four tests and never more than 7.7%. A reviewer replayed the fourth test with larger caches and saw the lead over GDSF vanish. So we replayed all four
tests with 1 to 50% of all data ([all numbers](../results/cache-sizes/report.md), with what we had expected). This decides nothing, but it sets a limit.

| cache size, share of all data in the log | first and second test, 89 systems | third test, 104 systems | fourth test, 74 systems, only reads | systems won, of 267 |
|---:|---|---|---|---:|
| 1% | 3.6% fewer [2.6, 4.7] | 3.4% fewer [2.7, 4.1] | 4.7% fewer [3.6, 6.1] | 250 |
| 3% | 4.0% fewer [3.0, 5.1] | 5.6% fewer [4.3, 7.1] | 7.3% fewer [5.5, 9.5] | 253 |
| 10% | 2.2% fewer [1.0, 3.4] | 4.9% fewer [3.3, 6.6] | 6.3% fewer [4.0, 8.8] | 219 |
| 20% | 0.9% fewer [-0.2, 1.9] | 2.6% fewer [1.5, 3.9] | 3.6% fewer [1.2, 6.9] | 182 |
| 30% | 1.6% fewer [0.5, 3.1] | 1.7% fewer [0.7, 2.9] | 2.2% fewer [-0.6, 6.2] | 154 |
| 50% | 0.3% more [-0.2, 1.0] | 0.3% fewer [-0.6, 1.6] | 0.4% fewer [-0.9, 2.2] | 129 |

![Lead of the program over GDSF by cache size](../results/cache-sizes/by-size.png)

* **The lead is largest at about 3% of all data, and with half of the data it is gone.** On the middle system both are level from 30% on.
* **There is less left to win.** With half of the data 21 to 22% of the requests still miss in GDSF, and 18 to 20% are first requests, which miss in every cache.
* **Remembering evicted objects stops paying.** With 20% of the data or more GDSP has more misses than GDSF.
* **The other policies do not catch up**, as long as the objects differ in size. The program has at least 6% fewer misses than S3-FIFO at every size, and the rule
  of the main study always has more than GDSF.

Four of our six expectations came true. S3-FIFO is further behind than we thought: with half of the data the program still has 6.6 to 9.0% fewer misses than it; we
had expected less than 3%. The other one failed by rounding: with 3% of the data the reviewer had reported 7.4% for the fourth test, but its own counts give 7.3%,
like ours.

### Disks that belong together

The intervals treat every disk as a system of its own. But one customer can run the same application on many. A reviewer noticed that eleven new volumes of
Alibaba read largely the same places. So we took the first 300,000 reads and the first 300,000 requests of all 238 disks and counted which places, that is
address and length, two disks have in common ([all numbers](../results/related-disks.md)). It decides nothing. Of the 18,385 pairs from different sources, which
cannot belong together, 2 share at least a tenth of the places that they read and 4 a tenth of all places. So we call disks of one source that share that much,
directly or through others, a family. Then the 238 disks are only 166 families. The largest have 18 and 12 volumes of Alibaba and 19 of Tencent, spread over the
third and the fourth test.

| test of the program | every disk by itself, as reported | families drawn as a whole | every family counts like one disk | families and single systems won |
|---|---|---|---|---:|
| first | 3.1% fewer [2.1, 4.0] | 3.1% fewer [2.1, 4.1] | 3.1% fewer [2.2, 4.2] | 35 of 36 |
| second | 3.1% fewer [2.2, 4.1] | 3.1% fewer [2.2, 4.1] | 3.1% fewer [2.2, 4.1] | 45 of 49 |
| third | 4.1% fewer [3.4, 4.9] | 4.1% fewer [3.0, 4.9] | 3.6% fewer [2.8, 4.5] | 75 of 78 |
| fourth | 5.4% fewer [4.5, 6.4] | 5.4% fewer [4.2, 6.5] | 4.8% fewer [3.8, 5.9] | 44 of 46 |

The lead over GDSF stays certain in every test. But the third and the fourth say less than their numbers of volumes suggest, and they are not independent of each
other: 35 of the 74 volumes of the fourth share a tenth of their places with a volume of the third. On the other 39 the program has 4.9% fewer misses than GDSF
[3.7, 6.2].

The second draw is not independent either: 26 of its 53 volumes share a tenth of their places with a disk of the four tests, among them 11 of the 12 from Alibaba.
On the 26 volumes of Tencent that do not, the program has 4.4% fewer misses than GDSF [3.0, 6.1], as many as on the 15 that do.

### Other assumptions

One random seed, same systems as in the first tests, except for the two rows on 19 Twitter clusters. These replays decide nothing.

| assumption | extension: program against GDSF | main study: rule against GDSF |
|---|---|---|
| as in the test | 3.1% fewer [2.1, 4.0] | 1.7% more [0.7, 2.7] |
| GDSF may refuse a new object, as in today's libCacheSim | 3.1% fewer [2.2, 4.1] | 1.6% more [0.7, 2.7] |
| caches of 0.3% instead of 1 to 10% of the data in the first tenth | 1.8% fewer [0.7, 3.1] | 0.7% more [-0.1, 1.4] |
| caches of 30%, likewise; that is about 6% of all data | 3.1% fewer [1.9, 4.5] | 3.8% more [2.1, 6.0] |
| bookkeeping is free | 3.3% fewer [2.5, 4.3] | 2.4% more [1.4, 3.5] |
| the published Twitter files instead of the raw logs, 19 clusters | 2.0% fewer [0.8, 3.7] | 1.3% more [-2.3, 7.1] |
| all operations instead of reads only, 19 Twitter clusters | 1.9% fewer [0.4, 3.7] | 0.6% fewer [-1.0, 2.6] |

The program stays ahead of GDSF under every assumption, by 1.8 to 3.3%. The rule of the main study never gets clearly ahead here; in blocks of 4 KB it does
([above](#a-fourth-test-that-counts-only-reads)). The two rows on 19 Twitter clusters compare with the usual setting on the same clusters: 3.0% fewer misses for
the program, 0.2% fewer for the rule.

**What the program's memory costs** matters on Twitter. Every evicted object that it remembers is charged 8 bytes: time, count and three bytes of the key, as in
our native cache. The whole key and a link would take 20. At that price the program's lead over GDSF on Twitter shrinks from 3.3 to 1.3% in the first test
[-1.2, 3.8] and from 3.0 to 1.7% in the second [0.04, 3.4]; over the 29 clusters of both tests it is 1.6% [0.2, 3.0]. Together with CloudPhysics 2.3 and 2.5%
remain. GDSP, at the same price, is then as good on Twitter (0.0 and 0.5% apart, neither certain). So is the control: it falls from 2.6 to 1.6% there [0.5,
2.8], and the program has 0.04% more misses than it [-0.58, 0.66]. On disks nothing changes. We had expected a loss of half a point at most ([all
numbers](../results/second-simulator.md)).

### Two faults in the Meta CDN logs

We found both last, after all tests.

* **Unknown sizes.** A [second simulator](../results/second-simulator.md) agreed with ours everywhere except on the three Meta CDN logs. The cause was an overflow
  in the second one, but what had overflowed was an object of 4,294,967,295 bytes. In the original text logs these objects have the size -1, unknown; in the
  published binary files that became the largest number of 32 bits. They are only 0.3 to 0.4% of the objects, but 95% of all bytes, so the caches of these logs were
  14 to 20 times larger than the plan meant. No other log has an object larger than 236 MB.
* **Parts of files.** A reviewer then found in the text logs what the binary files leave out: 12 to 23% of the requests ask only for a part of a file. The replay
  charged the whole file each time, and it took a later request for another part for a hit. 92 to 98% of the bytes that it counted come from such requests:
  101 TB, where 3.6 TB were asked for.

So we replayed the logs without the objects of unknown size, first with whole files as in the test ([all numbers](../results/extension/known-sizes.md)), then
with every part as an object of its own and with all files cut into pieces of 1 MB ([all numbers](../results/extension/partial-requests.md)). The cache sizes
were computed anew each time. Which reading is right depends on what a cache stores.

| Meta CDN | as tested | whole files | every part an object | pieces of 1 MB |
|---|---:|---:|---:|---:|
| cache sizes of the three logs, GB | 27 to 499 | 2.0 to 27 | 1.5 to 19 | 1.5 to 19 |
| program against GDSF | 0.2% fewer misses | 0.8% fewer | 0.8% fewer | 1.1% fewer |
| S3-FIFO against GDSF | 25% more misses | 14% more | 9% more | 6% more |
| rule of the main study against GDSF, 8 objects per decision | 8.3 points higher | 3.4 higher | 2.6 higher | 1.0 higher |
| ... 32 objects | 5.5 points higher | 1.4 higher | 0.9 higher | 0.1 lower |
| ... 64 objects | 4.1 points higher | 0.7 higher | 0.3 higher | 0.4 lower |
| missed bytes, program against LRU | 1.3 times as many | 2.9 times | 1.06 times | 1.01 times |
| byte miss ratio of the program, average of all four sources, against GDSF | 1.4 points lower | 2.3 lower | 1.6 lower | 1.5 lower |

The program meets both conditions of the plan that use these logs in every reading, and with eight objects the rule of the main study always loses there, but by less
than in the test. The averages that decide do not contain this source. The raw results and the report of the test stay as they were. More than half of the objects
without a size get one in a later request; using it changes no miss ratio by more than 0.4 points.

### The main study's rule with a larger sample

The rules of the main study compare eight random objects, because the assignment says so. The check of other assumptions included 16, 32 and 64 objects, and there
the frozen rule beat GDSF. That was seen after the test, on its own traffic. So we wrote down predictions and tested the rule on the traffic of the
extension, which no policy with more than eight objects had seen ([plan](FOLLOWUP.md), last section; [all numbers](../results/followup/larger-sample.md)).

| objects per decision | rule against GDSF, first seen here: 49 systems of the main study | **rule against GDSF, new: 40 systems of the extension** | LRU-SP against GDSF, the same 40 systems | CPU time of the rule, GDSF = 1 |
|---:|---:|---:|---:|---:|
| 8 | 1.7% more [0.7, 2.7] | 1.3% more [0.0, 2.9] | 3.2% more [1.8, 5.0] | 1.10 |
| 16 | 0.0% fewer [-0.8, 0.8] | | | |
| 32 | 0.9% fewer [0.2, 1.6] | **1.4% fewer** [0.5, 2.2] | 0.7% more [0.0, 1.7] | 3.6 |
| 64 | 1.3% fewer [0.7, 1.9] | **1.7% fewer** [1.1, 2.4] | 0.3% more [-0.3, 0.9] | 10 |

All predictions came true, one of them for a wrong reason: even with 64 objects the rule should stay more than 2 points above GDSF on Meta CDN. It was 4.1
points in the test, but only 0.7 once the objects of unknown size are left out ([above](#two-faults-in-the-meta-cdn-logs)). The other prediction against the
rule stands: it takes far too much CPU time. So it has fewer misses, but by the plan it is no win. (The CPU times are from one measurement of all three on the
19 Twitter clusters of the main study. The earlier one, in the README, gave 1.08 for eight objects.)

* **The two refinements of LRU-SP are worth something.** The published formula does not beat GDSF with any of these samples. With 64 objects each, the evolved
  rule has 2.0% fewer misses than LRU-SP [1.5, 2.6]. The rule comes from an ordinary guided run with 32 attempts, without the head start of the extension's
  program.
* **It needs no hit count here either** (see below). Without it the rule with 64 objects has 2.0% fewer misses than GDSF [1.2, 2.7].
* **A pool is no cheap way out.** Redis keeps good candidates from earlier draws and compares them again. With eight new and eight remembered objects the rule is
  only about as good as with 12 to 16 new ones ([table](../results/development/pool.md), search and validation clusters).

## Question 2: LLM-guided search against ordinary evolution

* **Where the lead comes from.** From the first eight proposals. In all 20 runs they contain LRU-SP or a near copy with a constant added to the
  size, although no run names it. The published formula of LRU-SP already accounts for 87 to 90% of the lead. With a constant added to the size and one to the
  count, both chosen in 40 plain attempts, it accounts for all of it: it has 38.45% misses on the test clusters and beats 16 of the 20 guided runs.
* **Memory or insight?** Whether the model remembers the formula or works it out remains open. Ten runs with a prompt that hid the subject did as well, but
  six of them named caching anyway.
* **A smaller model.** We repeated the runs with and without feedback with a smaller model of the same maker ([plan and results](SMALLER_MODEL.md), [all
  numbers](../results/smaller/report.md)). Its guided runs have 8.2 and 7.2% fewer misses than the two forms of genetic programming, like those of the first
  model. Without feedback it is 7.5 and 6.5%. It starts with the plain formula of LRU-SP (median 39.00% after eight attempts, the first model 38.52%). With
  feedback its median finalist then reaches 38.57%, without feedback 38.98%, and if genetic programming goes on from the same first proposals 38.93%. What
  feedback teaches it is how much less a first request should count: without feedback nearly all its proposals of this kind go to the extreme. On CloudPhysics
  feedback makes no clear difference. What feedback adds is below the 1% that we call negligible, and LRU-SP with two tuned constants is ahead of 16 of these
  20 runs as well.
* **What feedback taught the first model.** One useful thing and one harmful one. In 15 of the 20 guided runs the finalist lets old hits lose their value,
  against one of 20 without feedback; in the frozen rule that saves 0.4%. Eight guided finalists spare a new object for a fixed time, seven of them for 1,300 to
  3,000 requests. That saves 8% of the misses on one search cluster and less than 1% on each of the 28 validation and test clusters. As predicted before the
  test, these are the eight worst of the 20, and removing this one term improves each of them, by 0.5 to 1.5% ([table](../results/development/sparing.md)).
* **More attempts for genetic programming.** Its median miss ratio falls from 41.6% after 32 attempts to 39.3% after 320 (10 runs) and 39.4% after 1,600
  (3 runs). By medians that closes 76% and 73% of the gap, by means 57% and 74%.
* **On CloudPhysics**, where no search took place, the guided runs lead by 4.2% [3.0, 5.6] over the textbook form and 2.6% [1.6, 3.7] over the
  mixed one. Feedback makes no difference there.

![The same finalists on three sets of clusters](../results/development/figures/generalisation.png)

*One dot per run, compared with LRU-SP; left is better. Feedback helps on the search clusters ("Development") only.*

**Extension.** All runs start from known policies, GDSF among them. On the ten test clusters the finalists of the guided runs have 1.1% fewer misses
than those of genetic programming. If the clusters are redrawn too, the interval runs from 2.7% fewer to 0.1% more. On the validation clusters
there is no difference at all, on the 30 CloudPhysics machines 1.4% [0.9, 2.2]. Again the first eight proposals account for all of the lead. Genetic
programming found something better than the starting programs on the search clusters in only 8 of 20 runs, and none of its finalists remembers
evicted objects. All 20 guided ones do.

## What each part of the winners is worth

The tables of this section were made on the test traffic after the test, although the plan had named only search and validation traffic for this. They
explain and decide nothing. All variants: [main study](../results/development/ablation-test.md), [extension](../results/extension/ablation-test.md).

### Main study: LRU-SP from 2000 with two known refinements

```
score(object) = idle time * (size + 30) / (credit + 0.1)          of eight randomly drawn objects the highest score leaves
credit        = min(hits, 3 * active time / idle time)            active time: from admission to the last hit
```

Throw out what has been idle for long, is large and was rarely hit. An object's hits lose their value once it has been idle for more than three
times its usual gap. Without two refinements this is LRU-SP:

* The first request counts only 0.1. In LRU-SP it counts as much as a hit, in GDSP (2000) a third.
* Hits fade. Chen et al. published this factor in 2003, in a different score for streaming proxies. A patent filed in 2011 has the whole formula except
  the size.

So this is a **rediscovery with other constants**. It has 1.7% fewer misses than LRU-SP as published, and 0.6% fewer [0.3, 0.9] than LRU-SP with two
added and tuned constants.

| change to the rule | misses the full rule saves on 49 unseen systems, % [95% interval] |
|---|---:|
| no hits: `idle time * size` | 4.7 [3.8, 5.8] |
| no size | 4.2 [3.1, 5.3] |
| the first request counts 1 instead of 0.1 | 1.9 [1.5, 2.3] |
| hits never fade | 0.4 [0.1, 0.7] |
| the 30 bytes not added | 0.01 [-0.04, 0.05] |
| no idle time in front of the formula | -0.15 [-0.77, 0.45]; Twitter 1.2, CloudPhysics -1.0 |
| **no hit count: `credit = 3 * active time / idle time`** | **-0.15 [-0.22, -0.08]** |

The last row is the best simplification: **the rule needs no hit count, only the times of admission and of the last hit.** We noticed this after
the test, in a table of 16 variants, and the second test confirmed it on 40 other systems. We found no published cache that ranks objects this way, but
close relatives ([RELATED_WORK.md](RELATED_WORK.md), section 7).

### Extension: GDSF with a head start for objects that were evicted too early

The README shows the program. Its language also allows a second chance for the next victim at the price of a lower count. One of the 20 guided
finalists and 7 of 20 from genetic programming use that, the frozen program does not.

| change to the program | misses the full program saves on 40 unseen systems, % [95% interval] |
|---|---:|
| without the clock `L` | 22.7 [15.6, 29.5]; Twitter 41, CloudPhysics 4.8 |
| without the size | 6.9 [4.7, 9.8] |
| without the hit count, and so without the memory of evicted objects | 7.6 [6.0, 9.4] |
| the 40 bytes not added to the size | 0.22 [0.04, 0.45] |
| no memory of evicted objects | 1.8 [1.2, 2.4] |
| memory, but no bonus: only half the old count returns | 2.0 [1.5, 2.6] |
| the same bonus of 2 for everyone who returns | 1.0 [0.6, 1.5] |
| bonus by requests spent away, one untuned constant | 0.9 [0.5, 1.5] |
| a fixed bonus of 6 if one more credit would have been enough, otherwise none | 0.07 [-0.05, 0.19] |
| old count forgotten, only the bonus | 0.5 [0.4, 0.6] |
| an object never hit gets 1 credit instead of 0.5 | 1.1 [0.7, 1.5] |
| credit without a limit | 0.2 [-0.3, 0.7]; Twitter 0.8, CloudPhysics -0.2 |
| a hard limit of 17 instead of the smooth one | -0.26 [-0.38, -0.15] |

* **Every part that clearly saved misses here does so on the disk logs of the third test, too**, as we had written down before those replays
  ([table](../results/third/parts.md)). The amounts differ: the clock is worth less there, 14.8% [11.5, 18.3], and the memory of evicted objects more, 3.3%
  [2.7, 4.1]. The fine shading of the bonus is again worth nothing. The hard limit is again 0.3% better than the smooth one: with it the program would have had
  4.3% fewer misses than GDSF.
* **GDSF's own parts carry most of the weight:** the clock, the size and the hit count, in the first three rows.
* **The bonus is the core of what the program adds.** Giving back only the old hits is worth nothing: an object that was never hit then returns like a
  new one. What helps is that the return itself counts. GDSP counts it as one more request; the program counts it the more, the closer the object
  came to staying. That beats a fixed bonus for everyone by 1%. The AI had met such a bonus in the PolicySmith rules. The 20 separate runs had only seen a starting
  program that keeps returning objects longer, but all of their finalists give a bonus, too.
* **Its fine shading is not needed.** With `credit = count + 1` after the first hit (0.5 before it) and a yes or no for the bonus (6 if one more credit would
  have kept the object, otherwise none) the program is shorter and almost as good: 3.0% fewer misses than GDSF in the second test [2.2, 4.0], against 3.1% in
  full, and 3.7 against 4.1% in the third.
* **In both frozen policies the first request counts less than a hit.** For plain GDSF and its relatives the search clusters advise against that: there it
  is worse in 79 of 80 pairs of settings. On the extension's unseen systems it gives them 0.4 to 1.0% fewer misses, most of it on CloudPhysics; for GDSF
  alone the interval touches zero ([table](../results/extension/gdsp-first-request.md)).

## PolicySmith

[PolicySmith](https://arxiv.org/abs/2510.08803) (2025) is the closest earlier project. There, too, a language model writes the function that ranks
objects, but a new one for every log and cache size. We rebuilt the one rule that the paper prints and gave it the best of 40 readings of what the
text leaves open ([details](../results/extension/policysmith.md)). On CloudPhysics, where it comes from, it does well: 60.1% misses on the extension's 30
machines, between GDSF (59.1%) and S3-FIFO (60.8%); our program has 57.4%. On Twitter it has 49.7%, more than LRU (41.3%). So a rule made for
one disk log need not carry over to Twitter. That is no verdict on PolicySmith, which would write a new rule there.

**On disks it depends on the writes.** In the third test the rule has 13.5% more misses than GDSF [9.1, 18.6]. 57 of those logs have enough reads to be
replayed without their writes. On these the rule has 7.2% more misses than GDSF with the writes [3.4, 11.2] and 3.6% fewer without them [1.3, 5.9]. On the reads
of the fourth test it has 3.2% fewer [0.9, 5.5], but up to 40% more on single volumes
([table](../results/fourth/readings.md#the-rule-from-the-policysmith-paper)). Leaving the writes out also changes the cache sizes and makes five million requests
cover a longer time. But it shows how much a ranking of policies on disk logs can depend on what is replayed.

**On reads it is also a match for our program.** On the new volumes the program has 2.2% fewer misses than the rule [-0.1, 4.7] and wins on 41 of 74. On the earlier
logs it has 0.9% fewer [-1.6, 3.9] but wins on only 38 of 104, and on the 86 CloudPhysics machines among them it has 1.3% more [0.3, 2.3]. With the writes it was
4.5% ahead on the same machines [2.9, 6.3]. On the 53 volumes of the second draw the two are level: 0.1% fewer
[-1.4, 1.7]. We had planned none of these comparisons. The rule gets its percentiles free of charge here, and one of the 86 machines, number
89, is the one it was made for; that changes little.

## Cost of a search run

| run | model calls | tokens in / out, our prompts and the answers | time for the model | list price of these | with all tokens | CPU time for the replays |
|---|---:|---:|---:|---:|---:|---:|
| LLM-guided, main study | 4 | 24,965 / 18,043 | 172 s | $0.46 | $1.43 | 149 s |
| LLM without feedback | 4 | 12,203 / 13,412 | 122 s | $0.32 | $1.28 | 146 s |
| LLM-guided, extension | 4 | 27,902 / 31,392 | 298 s | $0.74 | $1.72 | 485 s |
| genetic programming, main study / extension | 0 | | | 0 | 0 | 135 s / 413 s |

The software around the model added about 60,000 tokens of general instructions and tool descriptions to every call; "with all tokens" includes them. The
AI's own run in the extension, which wrote the frozen program, took 1,267 s of CPU time for its 80 attempts. Its tokens were not recorded, nor was
the effort for the 25 trials by hand. If an hour on a processor core costs 4 cents, $0.46 pays for 9,000 to 10,000 more rules of genetic programming.

## Pilot

Six patterns (hot set, scan, bursts, reversal of popularity, loop, mixed sizes) with separate seeds for search, validation and test. The best LLM
rule has 3.1% fewer misses than LRU-SP, the opponent chosen on validation. **That says little about the rule.** The loop of 65 objects is the
same trace for every seed, and the prompts named its length. Without the loop the rule is level with LRU-SP and has 4.6% more misses than GDSF. The
pilot shows that the machinery works, and that policies fail where they should: after the reversal of popularity LFU, which never forgets, misses
62.5% and LRU 39.6%. Its decision rule was committed three minutes after its finalists. Details: [report](../results/pilot/report.md),
[loops of other lengths](../results/pilot/loops.md).

## Details of the design

* **What a call of a guided run shows:** statistics of the search traffic, every rule tried so far with its scores by cluster, the model's last predictions
  next to the results, and evictions by the best rule that turned out wrong.
* **Attempts.** A rule that decides like an earlier one uses up an attempt; in genetic programming that happens to 8 of 32. Invalid rules and exact
  copies are drawn again for free.
* **Cache sizes** are typically 0.2 to 3 MB for a Twitter cluster, 35 to 370 MB for a CloudPhysics machine, 11 to 115 MB for an Alibaba volume, 7 to 75 MB for a
  Tencent volume and 2.5 to 25 GB for a Meta CDN log (corrected). The smallest cache of an Alibaba or Tencent volume typically holds only 840 or 550 objects.
* **Left out.** The plans named 22 and 12 Twitter test clusters. A rule fixed in advance removed five of them: in four hardly any object is read twice, and one
  has too few reads ([DATA.md](DATA.md)). Of the established policies LHD is missing. In the run archive of PolicySmith it is about level with GDSF on
  CloudPhysics.
* **Predictions.** Of eight predictions written before the first tests, five came true, one was half right, and two were wrong by a hair
  ([main study](PREREGISTRATION.md), [extension](EXTENSION.md)).
