# Extension: priority programs

The main study scores eight sampled residents. That language cannot express three things
that published policies rely on: a clock that all residents share (GDSF), renewal of
victims with a lowered counter (CLOCK, the main queue of S3-FIFO), and memory of evicted
objects (ARC, S3-FIFO). The extension allows them. It is a separate experiment with its own
traffic and its own simulator file, `src/program.hpp`.

## What a program is

| part | role |
|---|---|
| `priority` | an expression, evaluated when an object is inserted, hit or renewed. The resident with the lowest priority is the next victim. |
| `renew` | an expression, evaluated for the next victim if its counter is at least 1. A value of 0 or more is the counter with which it stays; a negative value evicts it. |
| `start` | an expression: the counter of a new object. |
| `ghosts` | a number from 0 to 4: how many evicted keys are remembered per resident. |

Together the three expressions have at most 47 nodes, each at most 31. Operators as in the main study.

| feature | meaning |
|---|---|
| `now` | number of the current request |
| `clock` | priority the last evicted object had; 0 at the start |
| `prev` | the object's priority until now; equals `clock` for a new object |
| `hits` | the object's counter: its start value plus one for every hit, the current one included, unless lowered by a renewal; 0 while `start` is evaluated |
| `size` | payload in bytes |
| `gap` | requests since the previous access; for a new object, requests since it was last evicted, or `now` if nothing is remembered |
| `res` | requests since insertion |
| `hit` | 1 when the reason is a hit, 0 for an insertion or renewal |
| `past` | counter the object had when it was last evicted, at most 255; only on insertion, otherwise 0 |
| `away` | requests since that eviction; only on insertion, otherwise 0 |

## Semantics

* **Hit.** The counter rises by one, `priority` is evaluated, then the time of the last
  access is updated.
* **Miss.** If the key is remembered, its record is read and dropped. Victims leave until the
  object fits. Then the object enters, `start` gives its counter (rounded down, 0 to 255)
  and `priority` is evaluated. If no resident is left and ghosts alone take the space, the
  oldest ghosts are dropped.
* **Victim.** Take the lowest priority. If its counter is at least 1 and `renew` gives a value
  of 0 or more, that value, rounded down and capped at one less than before, becomes the
  counter, `priority` is evaluated again and the next victim is chosen. Counters only fall
  this way, so the loop ends. Otherwise the object leaves and `clock` becomes its priority,
  unless that is infinite.
* **Equal priorities.** The object whose priority changed longest ago goes first. A hit that
  leaves the priority unchanged does not count as a change; a renewal always does.
* **Ghosts** are kept in order of eviction. After every eviction the oldest are dropped until
  there are at most `ghosts` per resident. If no expression reads `past` or `away`, nothing is
  remembered.
* A NaN priority counts as minus infinity. A NaN from `renew` evicts, one from `start` gives 0.

## Memory

| part | bytes |
|---|---:|
| base, as for every policy | 20 |
| priority 8, heap position 4, heap slot 4 | 16 |
| counter, if `hits` or `past` is read | 4 |
| time of the last access, if `gap` is read | 4 |
| time of insertion, if `res` is read | 4 |
| per remembered eviction | 8 |

GDSF costs 40 bytes this way, exactly as in the main study.

## Known policies in this language

| policy | priority | renew |
|---|---|---|
| FIFO | `if(hit, prev, now)` | `-1` |
| CLOCK | `if(hit, prev, now)` | `0` |
| LRU | `now` | `-1` |
| LFU | `hits` | `-1` |
| GDSF | `clock + (hits + 1) * 1000000 / size` | `-1` |
| LRU-2 | `now - gap` | `-1` |

`start` is 0 and `ghosts` 0 in all of them. With metadata charges switched off the first five make
the same decisions as the hand-written versions of the main engine, eviction for eviction
(`tests/test_program.py`), and so does GDSF with charges. At equal budgets the others are at a
small disadvantage as programs, because every program pays for a heap: CLOCK costs 36 bytes per object here
instead of 20.

## Plan, committed before the search

**Why at all.** On the development replays used for searching, no rule of the main study gets
below an object miss ratio of 0.397, while GDSF reaches 0.389. Two limits are visible. One is
the sample: with 64 instead of 8 residents per eviction, LRU-SP falls from 0.400 to 0.386. The
other is the language, which has no shared clock, no renewal and no memory of evicted objects.
Priority programs remove both.

**What was tried by hand before this plan**, on development traffic only: about 25 programs, to
check the engine and to see whether there is room. Starting a returning object with its old
counter helps some clusters and hurts others. The best was GDSF with one extra count for keys
that return while remembered: 0.3869 against 0.3887 for GDSF. The `session` arm knows this.

**Search.** Development suite, budget (8 starting points, 32 attempts in four rounds), choice of
parents and archive as in the main study. Starting points are eight known policies, GDSF among
them, so a search that finds nothing ends at GDSF.

| arm | runs | proposals |
|---|---:|---|
| `gp` | 20 | half crossover (whole parts, or subtrees of the same part), half mutation (the five kinds of `gp-mixed`, and the number of ghosts) |
| `llm-guided` | 20 | as in the main study, with a text that describes programs |
| `session` | 1 | proposals by the session that conducts the project, 80 attempts in ten rounds |

**Selection.** As in the main study: the three best distinct programs of every run go to the ten
validation clusters, the best of them is the finalist of the run. Candidate: lowest validation
OMR among `llm-guided` and `session`. Comparator: the comparator of the main study.
`frozen/extension.json` is committed before any reserve trace is downloaded.

**Test C.** The reserve split of `data/splits.json`, opened once: 12 Twitter clusters and 30
CloudPhysics machines (confirmatory, equal weight), 3 Meta CDN and 2 Tencent photo traces
(descriptive). Five million requests per trace.

* *Does the candidate win?* The three conditions of the main study.
* *Does the LLM search better than GP here too?* Runs 1-20 paired by number, OMR on the 12
  Twitter clusters, exact Wilcoxon signed-rank test, one contrast. The margin of 1% applies.
* The candidate of the main study and all baselines are replayed on the same traffic.

Programs draw no random samples, so there are no sampling seeds.

## Predictions, written after validation and before any reserve trace was downloaded

They change no decision. When they were written, the scores of the main study on its Twitter test clusters were known. That test
uses other clusters than this one.

1. The candidate has fewer misses than GDSF on the 12 Twitter clusters, but saves less than the 2.7% it saves
   on development traffic. On validation it saves 1.6% (54.03% against 54.91%).
2. `llm-guided` and `gp` differ by less than 1% on the Twitter clusters, so that the difference counts as negligible.
   On development traffic the guided runs have 2.0% fewer misses (medians 38.11% and 38.87%), on validation 0.05% fewer
   (54.87% and 54.90%).
3. The guided runs do no better with all 32 attempts than with their first eight (validation 54.87% against 54.81%).
4. The best grid setting, a capped count with ghosts, does better than the median guided run (validation 54.46% against 54.87%).
   No language model took part in the 40 attempts of that grid, but hindsight chose what it varies.

**What came of them** (added after the test, which had 10 Twitter clusters left):

| prediction | outcome |
|---|---|
| 1. the candidate beats GDSF on Twitter, by less than 2.7% | **half right**: it beats GDSF, by 3.3% |
| 2. guided runs and genetic programming differ by less than 1% | **wrong**, by a hair: the guided runs have 1.14% fewer misses |
| 3. no gain from attempts 9 to 32 | right: 0.01% fewer misses |
| 4. the best grid setting beats the median guided run | right: 34.36% against 34.93% |

## Changes

Made before any validation score was computed and before any reserve trace was downloaded.

* **2026-12-22, validation** has nine clusters, not ten. Cluster 21 holds only writes; see the
  changes in `docs/PREREGISTRATION.md`, whose choice of interval also applies here.
* **2026-12-22, more text in the calls of round two.** After a restart of the machine the harness put the
  request that started this project in front of these 20 prompts, and again as a note behind them: 1,213
  characters, no results, the same in all calls. It asks to carry out the research in the assignment
  and contains the sentences "Act as the LLM responsible for proposing evolutionary mutations yourself
  wherever practical" and "Prioritize genuine discoveries, scientific rigor and reproducibility". The harness
  adds that the request wins where it conflicts with the task. The calls of the other rounds carry nothing
  of the kind (`other_user_characters` in the archives). It favours no single run, but it confounds the
  comparison of round one with the later rounds: what looks like the value of feedback could in part be the value of this text.
* **2026-12-22, first batch.** `llm-guided` is also looked at after its first eight attempts, as in the
  main study.
* **2026-12-22, grids as a further control.** The first LLM round had shown that most runs arrive at the
  same two ideas at once: cap the count in GDSF, and remember evicted objects. `rq2/tuned.py extension`
  therefore tries 40 settings each of a capped count, of ghosts, and of both together, as many
  attempts as a search run has, with constants from a plain grid. The best setting of each is
  replayed on the reserve traffic, reported next to the candidate and used for no decision. The grids were
  chosen with hindsight: somebody without the LLM's programs might not have picked these knobs.
* **2026-12-22, published relatives.** A literature search after the second LLM round found that both ideas are
  published, and three policies close to the leading programs that the language cannot express: GDSP,
  GreedyDual* and LNC-R-W3. They have their own simulator (`docs/RELATIVES.md`) and their own grids of 40
  settings around the papers' values. (Corrected after the test: this said "the papers' values among them", but GDSP's value for
  a first request, 1/3, is missing. See `results/extension/gdsp-first-request.md`.) A fourth grid covers GDSF with exponents. Same use as the other grids.
* **2026-12-22, a counter that was not charged.** The engine charges the counter only if a formula reads
  `hits` or, with ghosts, `past`. A program that renews victims uses the counter anyway. For validation and
  test such a program gets the term `0 * hits`, which changes no decision and makes it pay the 4 bytes
  (`charged` in `rq2/programs.py`). In the searches such programs were 4 bytes too cheap, worth 0.1% of the
  misses for the two forms found so far. It concerns no program of the LLM so far. Of GP's first children it
  concerns one in eight in the long run, and 26 of the 160 in this study.
* **2026-12-22, ties.** The rule for equal priorities needs to know the order in which priorities
  changed. The simulator keeps it, but it is neither charged nor kept by the native caches. The same holds for
  GDSF of the main study, so the comparison with it is even. It matters only
  for programs with coarse priorities, such as LFU. The timing report lists by how much native and
  simulated misses differ.
* **Correction.** The best rule of the main study reached 0.3944 on the development replays in the end,
  not 0.397. GDSF is still ahead.
* **Handicap of GP.** About one in six of its first children reads `past` or `away` without any ghosts, so that
  both are always 0. A repair that gave such children ghosts made no clear difference on the pilot (30 runs).
* **The CPU limit** is measured as described in the changes of `docs/PREREGISTRATION.md`, on the 12 reserve
  clusters of Twitter.

### Changes after the test

Nothing here changed a rule, a finalist or a decision.

* **2026-12-22, explanation on test traffic.** The variants of the candidate were also replayed on the opened test traffic
  (`results/extension/ablation-test.md`). The same holds as in the main study, see "Changes after the test" in `docs/PREREGISTRATION.md`.
* **2026-12-22, two more relatives.** The rule of the PolicySmith paper (`results/extension/policysmith.md`), and GDSP with the paper's own value for a
  first request, which the grid had missed (`results/extension/gdsp-first-request.md`).
* **2026-12-22, follow-up tests** on the other study's test traffic, with a plan and predictions of their own: `docs/FOLLOWUP.md`.
* **2026-12-22, sensitivity checks** (`results/extension/sensitivity.md`): other memory budgets, free metadata, GDSF that may refuse objects, the published
  binary Twitter files, all operations instead of reads.
* **2026-12-22, two more timings** of the native caches: the control on the Twitter clusters (`results/extension/native-reserve-variants.md`), and candidate,
  control and GDSF on the 30 CloudPhysics machines (`results/extension/native-reserve-cloudphysics-variants.md`). The verdict rests on the planned one.
* **2026-12-22, a third test** of the frozen policies of both studies on 120 disk logs that nobody here had opened, with a plan and predictions of its
  own: `docs/THIRD_TEST.md`.
* **2026-12-22, two faults in the Meta CDN logs,** found after all tests. Objects of unknown size, -1 in the original text logs, have 4,294,967,295 bytes in the
  published files, and the test took that at its word. `results/extension/known-sizes.md` shows the same policies without these objects. And 12 to 23% of the requests ask
  only for a part of a file, which the published files do not say; the test charged the whole file (`results/extension/partial-requests.md`). The two conditions
  that use these logs, on bytes and on single sources, hold in every reading. The raw results and the report of the test stay as they were.
