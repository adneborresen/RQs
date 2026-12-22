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
