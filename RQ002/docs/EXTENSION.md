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

`start` is 0 and `ghosts` 0 in all of them. The first five make the same decisions as the
hand-written versions of the main engine, eviction for eviction (`tests/test_program.py`).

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

## Changes

Made before any validation score was computed and before any reserve trace was downloaded.

* **2026-12-22, validation** has nine clusters, not ten. Cluster 21 holds only writes; see the
  changes in `docs/PREREGISTRATION.md`, whose choice of interval also applies here.
* **2026-12-22, more text in the model's calls.** After a restart of the machine the harness puts the
  request of this project's owner in front of every prompt: do the research in the assignment, be
  rigorous, be skeptical (1,213 characters, no results). Rounds two to four of `llm-guided` carry
  it, round one does not. It is the same for all runs.
* **2026-12-22, first batch.** `llm-guided` is also looked at after its first eight attempts, as in the
  main study.
* **2026-12-22, two grids as a further control.** The first LLM round had shown that most runs
  arrive at the same two ideas at once: cap the count in GDSF, and remember evicted objects.
  `rq2/tuned.py extension` therefore tries 40 settings of each idea, as many attempts as a
  search run has, with constants from a plain grid. The best setting of each is replayed
  on the reserve traffic. It is reported next to the candidate and used for no decision. The grids
  were chosen with hindsight, which favours them.
