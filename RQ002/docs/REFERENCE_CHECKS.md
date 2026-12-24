# Independent checks

## A second simulator, written from the text alone

`tests/reference_sim.py` implements all policies in plain Python. It was written from
`docs/SIMULATOR_SPEC.md` and `docs/MEMORY.md` without looking at the C++ engine. Both
replay random traces with random sizes, budgets and settings; compared are misses, missed
bytes, peak memory and every single eviction. 9,000 of 9,000 cases agree. The test suite
repeats 360 of them; `python tests/test_against_reference.py 9000 4` repeats all, on four processes.

Priority programs (`docs/EXTENSION.md`) have their own Python reference in
`tests/test_program.py`: 150 random programs agree, and five known policies written as
programs evict exactly what their hand-written versions evict (with metadata charges switched off,
except GDSF, because programs pay for their heap). An AI reviewer wrote another reference from the text alone and found
no difference in 2,128 random and 186 evolved programs.

The published relatives (`docs/RELATIVES.md`) have a third reference, `tests/reference_relatives.py`, again
written by an AI agent from the text alone. 3,240 random cases agree in every eviction; the test
suite repeats 240 of them.

So does the rule that the PolicySmith paper prints (`tests/reference_policysmith.py`). The agent found one place where the
text could be read in two ways, the rounding of `0.7 * n`; the text now settles it. 300 random cases and three
sequences that separate two readings agree.

The pool of remembered candidates (`docs/RELATIVES.md`, last section) has a second implementation in `tests/test_pool.py`, by the
author of the first. 150 random cases agree in every eviction.

## A second simulator on the real logs

The references above replay short random traces. `tests/second_simulator.cpp` is fast enough for the real ones. An AI reviewer who tried to refute
the third test wrote it from the documents alone, for LRU, GDSF, GDSP and the frozen program of the extension; the program's control was added later.
`python scripts/second_simulator.py` compares it with the stored results of all four tests, for every log and every cache size: misses, missed bytes,
requests and bytes. All 4,410 results agree exactly ([table](../results/second-simulator.md)). `python scripts/second_simulator.py readings` does the same for the disk logs in the five
other readings of the fourth test (reads only, true lengths, blocks of 4 KB; 531 converted logs): all 7,965 results agree. The test suite lets both replay 90 random traces.

In the first run 36 results differed, all of them on the three Meta CDN logs. The second simulator added up bytes in 32 bits, and these logs contain objects
of 4,294,967,295 bytes. So our simulator was right, but the size was not: it stands for "unknown" ([DATA.md](DATA.md)). None of our own checks had asked
whether the sizes in the published files are plausible. Now 30 of the 90 random traces contain such sizes.

Nor had any check asked what the published files leave out. The last reviewer did, and found that 12 to 23% of the requests in these three logs ask only for a part
of a file ([DATA.md](DATA.md)). A check of the simulator cannot find such faults, because both simulators read the same files. The reviewer replayed these requests with
scripts of its own, which treat files of unknown size in another way. There the program has 0.7% fewer misses than GDSF with every part as an object, and 1.0% fewer
with pieces of 1 MB; `scripts/partial_requests.py` gives 0.8 and 1.1%.

## The converter of the fourth test

The disk logs come in two files. One has every request but no operations, the other only the blocks of 4 KB that were read or written
([DATA.md](DATA.md#the-disk-logs-with-operations-and-true-lengths)). `src/disks.cpp` has to find out which blocks belong to which request.

* Hand-made and random logs for which the answer is known come back exactly, with changed lengths, other commands and rounded times among them (`tests/test_disks.py`).
* Two versions that work differently agree. The first looked only at the next few requests, and it gave up on six old machines. The second compares all ways to
  deal the blocks out. For the 80 new volumes both gave the same files. On the old logs at most 2,359 of 5 million reads came out differently, where the first had lost track.
* Of 23.8 billion blocks in 255 logs only those of the very last request of 44 logs have no counterpart. In the 160 logs that were read to their end, the numbers of blocks
  and of blocks read are those in the header of the file.

## The fourth test, attacked by two more reviewers

Two AI reviewers were asked to refute the fourth test. One went through the claims; part D of the [plan](FOURTH_TEST.md) and the correction of prediction 9 come from its report. The other went
through the data. It had finished its own converter and its own simulator before it looked at ours, and it found no error that changes a number:

* **Draw.** The same numbers of volumes to draw from, and with the seed of the plan the same 80 volumes. The same six drop out.
* **Conversion.** 41 of the 74 logs are the same from the first to the last read. For the other 33 it had time for 25.6 of their 132 million reads, and these are the same, too. So are the
  reads in blocks on all 74 volumes, those with true lengths on the 40 it tried, reads and writes with their operations on 53 volumes, and ten logs of the third test. On one more log,
  CloudPhysics machine 87, its converter gives 28 of 3.8 million requests to other blocks; the files leave that open.
* **Results.** 2,610 stored results of six policies (program, control, GDSP, GDSF, S3-FIFO, LRU) are the same, and so are all averages and intervals that it recomputed.
* **Not checked** were the other policies and the finalists of the search runs, all other CloudPhysics logs, MSR Cambridge, and CPU time.

**A second draw.** To see whether the 80 volumes had been a lucky draw, the reviewer drew 60 more from those that no test had used, by the rules of the plan but with seeds of its own, and
replayed them with its own programs: 4.6% fewer misses than GDSF, on 50 of the 53 volumes with enough reads. This was not planned. After the first 24 volumes it added 36 of Tencent,
because Tencent had come out low. We converted and replayed the same volumes with our programs, and all 795 counts agree ([table](../results/fourth/reviewers-draw.md);
[what it says](RESULTS.md#a-fourth-test-that-counts-only-reads)). These 60 volumes are no longer unseen; their names are in `data/reviewers-draw.json`.

**Choices of ours that could flatter the program.** Most do not:

* The files with operations leave out the last block of a request that does not begin at the edge of a block. That concerns more than 5% of the reads on 17 of the 74 volumes. On 39 volumes
  the program has 3.14% more misses than S3-FIFO with these blocks and 3.16% without them.
* If a hit counts as a miss when the data was overwritten since the last read, or when the copy is shorter than what is asked for, the lead over GDSF falls from 6.0 to 5.25% on 40 volumes.
* On three volumes the smallest cache holds only 6 to 10 objects of mean size. Without the five volumes with the smallest caches the lead is 4.9% [4.1, 5.9] instead of 5.4%.

Two doubts were serious. We followed them up on all four tests: the lead vanishes in [large caches](RESULTS.md#larger-caches), and [some disks belong
together](RESULTS.md#disks-that-belong-together).

## The runs with the smaller model

A reviewer, another instance of the author's model that had not taken part, got the finished report on the [runs with a smaller model](SMALLER_MODEL.md) and was
asked to refute it. With code of its own it recomputed all medians, comparisons and intervals from the raw counts; the ends of the intervals agreed within 0.1.
It checked that both models got the same first prompt in all 40 pairs of runs, that all 160 calls went to one model and used nothing but the answer form, and by
the history of commits that every plan came before the runs it describes. It also found errors:

* **States that cannot occur.** The program that counts what rules have in common (`rq2/mechanisms.py`) also compared impossible objects, for example some
  without a hit that had been idle for a shorter time than they had been in the cache. That is repaired. In the main study old hits fade in 15 instead of 13 of
  the 20 guided finalists. In the runs of the smaller model without feedback no finalist evens out small sizes; the report had said five.
* **Conclusions that went too far.** We had written that the smaller model "needs" the results, that they help it "on new systems", and that they lead it to
  both refinements of the first model. But the effect is below our own limit of 1%, there is none on CloudPhysics, and only one of the two refinements is worth
  anything.
* **Order.** The report said that all its predictions were older than the first call. That holds for seven of the nine.

## Checks against libCacheSim

Two builds were compared with this engine: the cacheMon repository named in the brief
(commit `f7c85f8a`, August 2024, "snapshot") and the maintained upstream repository
`1a1a11a/libCacheSim` (v0.3.5, commit `7f5efb59`, December 2026, "upstream"). Both were built with their default options, in
one empty directory each:

```bash
cmake -G Ninja -DCMAKE_BUILD_TYPE=Release <path of the repository> && ninja
```

The script gets the two programs `bin/cachesim` as `--snapshot` and `--upstream`.

`scripts/check_libcachesim.py` replays the first million reads of four development
clusters at two capacities, once with every object counted as one unit and once with
real sizes. Metadata is off on both sides, because the simulators charge for it
differently. libCacheSim prints four decimals, so "agree" means within 0.00005.

| Algorithm | Policy here | Agreement with snapshot | Agreement with upstream |
|---|---|---|---|
| FIFO, LRU, LFU, CLOCK, SIEVE | same | 16/16 each | 16/16 each |
| S3-FIFO | default `s3fifo` | not compared | 16/16 |
| S3-FIFO | `s3fifo 0.1,0.9,2,1` (as published) | 16/16 | not compared |
| GDSF | default `gdsf` (evict, then insert) | 16/16 | not compared |
| GDSF | `gdsf insert_first` | not compared | 16/16 |
| ARC | `arc libcachesim` | 16/16 | 16/16 |
| ARC | default `arc` | 8/8 unit sizes, 0/8 real sizes (intended) | not compared |

Raw numbers: `results/libcachesim.json`.

### What the comparison revealed

**ARC's ghost lists are not bounded when object sizes differ.** ARC promises that its
two resident and two ghost lists together describe at most twice the cache size.
libCacheSim drops at most one ghost per eviction, whatever its size, so the promise
only holds for objects of one size. On Twitter cluster 51, with a cache of 49 KB, the
lists had grown to 189 cache sizes after 5 million reads, with more than 40,000 ghosts.
At 8 bytes each they would occupy 6.7 times the cache itself. Nothing in the
simulator's output shows this.

* Once ghosts are paid for from the budget, that version collapses: object miss ratio
  0.968, against 0.483 for LRU.
* The leak also hurts when metadata is free: 0.467, against 0.432 for the version that
  keeps the published limits.

This project therefore uses the bounded version as its ARC baseline. With objects of
one size and metadata off it equals a transcription of the published pseudocode, eviction
for eviction (`tests/test_published_arc.py`). With metadata on, ghosts take space that the
published algorithm does not know about, so no such comparison exists.

**ARC's target barely moves.** libCacheSim adds a plain ratio (about 1) to a target
that is measured in bytes. The baseline here moves the target by the size of the
object that was found among the ghosts.

**The two builds disagree about GDSF.** Upstream inserts the new object before it
looks for a victim, so an object can be evicted by its own insertion. That is a form
of admission control. The snapshot evicts first. The brief asks to keep selective
admission separate, so the evict-first version is the baseline. The other one is compared with the
finalists in `results/development/sensitivity.md` and `results/extension/sensitivity.md`.

**The two builds disagree about S3-FIFO** while the cache fills for the first time:
upstream puts new objects into the main queue once the small queue is full. Both
versions refuse objects larger than the small queue; this engine admits everything
that fits, as the brief requires.

**The published binary Twitter traces carry wrong object sizes** in some clusters. See
docs/DATA.md.

## A second analysis, written from the plan alone

An AI statistician got the plan, the file formats and raw counts of invented traffic, but neither the analysis code
nor its reports, and wrote `scripts/recheck.py`. It shares no code with `rq2/` and works with exact fractions.
Of 1,061 numbers in two reports 1,059 agreed. The other two were a p-value and its corrected version: the project's rank test
let the last digit of a floating-point number break a tie. The project was wrong and is repaired. The comparison also
showed wording in the plan that could be read in two ways; it is now stated among the changes of the plan.

`python scripts/recheck.py .` recomputes the main results of both studies from the raw counts, and
`tests/test_recheck.py` compares them with the report. That test also lets the same program recount the second, the third and the fourth test: the program and the main
study's rule against their rivals, and the finalists of guided search against those of genetic programming.

`tests/test_readme.py` holds the tables and the most important sentences of the README and of [RESULTS.md](RESULTS.md) against the same raw counts.

## All commands once more in a fresh clone

Near the end the branch was cloned from GitHub into an empty folder, with its own Python packages in the pinned versions. The clone downloaded and converted all
logs itself. Every command ended without an error, and no stored file changed:

* At commits 12451f5 and 20c13ff the commands of the README: `make test`, `make pilot`, `make finalists`, `python3 -m rq2.third`. After 20c13ff only texts
  changed, the tests that compare them with the data, and two figures were added for the README.
* At commit 598cd7e the fourth test and what followed it: `python3 -m rq2.fourth prepare` (streamed about 79 GB, took 21.5 GB of disk), `python3 -m rq2.fourth`,
  and in `scripts/` `read_misses.py`, `cache_sizes.py`, `reviewers_draw.py`, `related_disks.py` and `second_simulator.py readings`.
* At commit 7eb1390 the runs of the smaller model: all 60 archives with `python3 -m rq2.replay`, then `python3 -m rq2.final smaller` and `python3 -m rq2.smaller`.

Replays are remembered in `build/memo`, so that an interrupted command can go on. The clone got the memory of the project's folder without a random 15% of its
entries, and without those of the smaller model. So it repeated 2,525 policies, each on all logs of a split: 87,987 single replays, 9.2 hours of CPU time. All
counts were the same.

## Where the running times and sizes in the README come from

* `make pilot`, 2 minutes: 72 s measured in a fresh clone on the machine of this project, with four cores (Intel Xeon, 2.1 GHz).
* `make finalists`, 4 hours: the CPU times of all its replays, stored when they ran, add up to 15.8 hours, 0.7 of them for the corrected Meta CDN logs. That is 4.0 hours on four cores.
* 7.5 GB to download: an estimate. For each of its 105 logs we took the compressed bytes per line from the first 3 MB of the file, times the number of lines read.
* 4 GB of disk: the converted traces of its three splits take 4.0 GB. The third test needs another 4.1 GB and 7.8 hours of CPU time.

