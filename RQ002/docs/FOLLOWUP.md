# Follow-up tests: each study's finding on the other study's test traffic

Written on 2026-12-22 at 12:08 UTC and committed at 12:14. Both tests had been opened by then, but nothing named here had been replayed on the traffic
named here, with one exception: a trial of `rq2/sensitivity.py` ten minutes earlier had run the extension's program on two of the 19
Twitter clusters, 02 and 03. There it had 10.4% fewer misses than GDSF. Results are therefore given without these two as well.
`python -m rq2.followup` runs the tests and writes `results/followup/`.

## Why

1. **The extension was tested on 40 systems** (and 5 traces for description). The test traffic of the main study is as new to its program:
   the program was written and committed at 00:35 UTC, the first of these traces was downloaded at 07:22. What is not new: this project knew how the established policies do on that traffic
   when it froze the extension's finalists at 08:37. The choice among them used validation traffic only.
2. **"The rule of the main study does not need its hit count" was noticed after the test**, in a table with 16 variants. The test
   traffic of the extension is new to that variant.
3. **The program got two simpler versions after the test.** The traffic of the main study is new to them, too.

## What is compared

Budgets, metadata charges, warm-up, averages, bootstrap and tests are those of the plans. Confirmatory sources are Twitter and
CloudPhysics with equal weight, the others are described.

| | traffic | comparison |
|---|---|---|
| A | main study: 19 Twitter clusters, 30 CloudPhysics machines; 3 Wikimedia, 3 Meta key-value traces | frozen program of the extension against GDSF |
| B | the same | the frozen control without a language model, and the two simpler programs, against GDSF and against the program |
| C | the same | finalists of the 20 LLM-guided runs against those of the 20 runs of genetic programming, paired; and against their own first eight attempts |
| E | the same | the program against GDSP (2000), the best published policy in the extension's test, twice: with the constants found by a grid of 40 settings, and with the paper's own value for a first request, 1/3, which the grid had missed (`results/extension/gdsp-first-request.md`) |
| D | extension: 10 Twitter clusters, 30 CloudPhysics machines; 3 Meta CDN, 2 Tencent photo traces | main study's rule without the count, `age * (size + 30) / (3 * (res - age) / age + 0.1)`, against the full rule; five sampling seeds; metadata charged and free |

## Predictions

1. A: the program has 1.5 to 4.5% fewer misses than GDSF, with an interval above zero, and wins on at least 44 of the 49 systems. Its
   miss ratio on Wikimedia and on Meta key-value is at most 1 point above that of GDSF.
2. B: the control beats GDSF with an interval above zero, and the program has less than 1% fewer misses than the control. The
   first simpler program is within 1% of the program.
3. C: on Twitter the guided finalists have 0.5 to 2% fewer misses than those of genetic programming, p < 0.05. The first eight
   attempts are as good as all 32 (difference below 0.5%). At least 18 of the 20 guided finalists beat GDSF.
4. D: the two rules are equivalent, that is, the interval lies within plus and minus 1%, and the one without the count is not the worse one
   in the point estimate. With free metadata the difference is closer to zero, because leaving the count out saves 4 bytes per object.
5. E: the program has 0.5 to 2.5% fewer misses than GDSP, with an interval above zero.
6. C, all Twitter clusters of both tests together (10 + 19): the interval over runs and clusters excludes zero.
7. E: the program has 0.3 to 2% fewer misses than GDSP with the paper's first request, with an interval above zero.

Test E and prediction 6 were added at 12:16 UTC, after a reviewer had pointed out that GDSP was missing; no replay had started yet. A, C and E
are also given for both tests together, with 29 Twitter clusters and 60 CloudPhysics machines.

The second version of E and prediction 7 were added at 12:29 UTC, again before any replay. A literature check had shown that the paper counts a first
request as 1/3; the grid had 1/2 and 1. On the test traffic of the extension this version has 1.9% fewer misses than GDSF, the one from the grid 1.5%.

A prediction that fails is reported in the README like one that holds. No rule is changed after these tests.

## What came of them

Added after the replays, which ended at 15:08 UTC on the same day. All seven predictions held, in all 15 parts; the table is at the end of `results/followup/report.md`.
Two of them held by a hair: the program has 0.98% fewer misses than the control (predicted: less than 1%), and the joint interval of prediction 6 ends at
0.04% fewer misses. `tests/test_recheck.py` recomputes the intervals with a second analysis program.

One more look, not planned: in the first test the six guided runs that measure an object's absence on the clock `L` had 0.9% fewer misses on CloudPhysics
than the other fourteen (p = 0.13) and none fewer on Twitter. Here it is the same: 0.8% on CloudPhysics (p = 0.09), 0.0% on Twitter. The clock may help on
disk traffic; twenty runs are too few to tell.

# One more test: the main study's rule with a larger sample

Written and committed on 2026-12-22 at 16:15 UTC, before any of its replays.

**Why.** The rules of the main study compare eight random objects, because the assignment says so. The planned sensitivity check, finished at 16:10, gave the frozen
rule more objects on its own test traffic: with 16 it is level with GDSF, with 32 it has 0.9% fewer misses [0.2, 1.6], with 64 it has 1.3% fewer
[0.7, 1.9]. LRU-SP with 64 still has 0.6% more than GDSF. That was seen after the test. The traffic of the extension is new to all policies with more than eight objects.

**What is compared.** On the extension's test traffic (10 Twitter clusters, 30 CloudPhysics machines; for description 3 Meta CDN and 2 Tencent photo logs), with
metadata charged: the frozen rule with 32 and 64 objects, LRU-SP with 32 and 64, the rule without its hit count with 64, and GDSF. One sampling seed, 201: with eight objects the
five seeds of the tests differ by 0.002 points on this traffic. On the 19 Twitter test clusters of the main study: CPU time of the rule with 32 objects in the native cache.
`python scripts/larger_sample.py` writes `results/followup/larger-sample.md`.

**Predictions.**

1. With 64 objects the rule has 0.3 to 3% fewer misses than GDSF, with an interval above zero. With 32 objects the point estimate is above zero, too.
2. LRU-SP with 64 objects does not beat GDSF in the point estimate, and the rule with 64 has at least 1% fewer misses than LRU-SP with 64, with an interval above zero.
3. On Meta CDN the rule with 64 objects stays more than 2 points above GDSF, so it fails the plan's condition on single sources there.
4. Without its hit count the rule with 64 objects is within 1% of the full rule with 64.
5. The program of the extension still has fewer misses than the rule with 64 objects, with an interval above zero.
6. With 32 objects the rule needs more than 1.25 times the CPU time of GDSF, so it fails the plan's condition on CPU time.

**What came of it.** Added after the replays, which ended at 16:28 UTC, and the timing, which ended at 16:52. All six predictions held, in all eight parts. With 64
objects the rule has 1.7% fewer misses than GDSF [1.1, 2.4], with 32 it has 1.4% fewer [0.5, 2.2]. The CPU time is 3.6 times that of GDSF with 32 objects and 10
times with 64, which was timed along although the plan names only 32.

**Correction,** added after the third test. Prediction 3 held only because of a [fault in the Meta CDN logs](DATA.md). The rule with 64 objects was 4.1 points above GDSF there, but
only 0.7 points without the objects of unknown size (`results/extension/known-sizes.md`), and between 0.3 points above and 0.4 below if requests for parts of files count as such
(`results/extension/partial-requests.md`). So it meets the condition on single sources. It still fails the one on CPU time.
