# Pre-registration

Written and committed before any search ran on real traffic and before any validation, test,
transfer or reserve trace was converted. Later changes are listed at the end with their
date and reason; the text above them is not edited.

## What was already known

* The pilot on synthetic traffic is finished, including its test.
* All baselines and six published scores have been measured on the nine usable development
  clusters. GDSF is the best of them (object miss ratio 0.387; S3-FIFO 0.412, LRU 0.434).
* On the same traffic, a clairvoyant policy that sees the next access but, like the evolved
  rules, only compares eight sampled residents reaches 0.344. That is 11% below GDSF.
  **The stretch goal of 10% fewer misses is therefore practically out of reach for any rule
  in this language**, if the best baseline turns out to be GDSF.
* The first records of some clusters in other splits (10, 13, 17, 18, 24, 29, 35, 44, 45, 50
  and 52) were opened to study how sizes are recorded. No policy ran on them.
* Published work suggests that the language model will know most good scores in advance
  (`docs/RELATED_WORK.md`).

## Traffic, budgets and metric

As in `docs/DATA.md` and `docs/MEMORY.md`; splits in `data/splits.json`, file identities in
`data/sources.json`. The primary metric is the **object miss ratio** (OMR): missed requests
divided by scored requests, averaged over the three budgets of a trace, then over the traces
of a source, then over sources. The byte miss ratio (BMR) is averaged the same way.

| stage | traffic | requests per trace | sampling seed |
|---|---|---|---|
| search | 9 Twitter development clusters | 2 million | the number of the run |
| validation | 10 Twitter validation clusters | 5 million | 101 |
| test A, held-out clusters | 22 Twitter clusters | 5 million | 201-205, averaged |
| test B, other systems | 30 CloudPhysics machines, 3 Wikimedia traces, 3 Meta key-value collections | 5 million | 201-205, averaged |

Finalists of single search runs are tested with seed 201 only.

## Question 2: which search method finds better policies?

### Methods

All start from the same eight rules and spend 32 attempts in four rounds of eight. Invalid,
duplicate and timed-out proposals count. A duplicate is a rule that makes the same decisions
as an earlier one on every development replay.

| method | runs | proposals |
|---|---:|---|
| `random` | 40 | independent draws from the grammar |
| `gp-textbook` | 40 | children of the four best distinct rules; half subtree crossover, half subtree mutation |
| `gp-mixed` | 40 | the same, with five kinds of mutation (subtree, point, constant, hoist, growth) |
| `llm-no-feedback` | 20 | four batches of eight, no score shown before the last batch |
| `llm-guided` | 20 | four batches of eight; sees the four best rules, all scores by cluster, its predictions against the results, and failure cases |

Both evolutionary methods choose parents in the same way: the four best distinct rules of the
whole archive after every round. `random` and the GP variants redraw a child without cost if
it is illegal or repeats a known text. This favours them.

Every LLM call is a fresh context of the same model with the same settings and the same
output form. It gets the prompt stored next to the archive, not the repository, and it may
not use tools. A call that uses one, or returns nothing, is discarded and repeated; both
cases are counted. Both LLM methods make four calls per run. Tokens and time are recorded
per call.

### Outcome

From every run, the three best distinct rules by development score go to validation. The one
with the lowest validation OMR is the finalist of the run. **The outcome of a run is the OMR
of its finalist on test A.** Test B is reported in the same way as a secondary outcome.

### Decision rule

The unit is the search run. Four contrasts are tested on runs 1-20, paired by run number:
`llm-guided` against `gp-textbook`, `gp-mixed`, `llm-no-feedback` and `random`. Each uses the
two-sided exact Wilcoxon signed-rank test, with Holm's correction over the four.

* "LLM-guided evolution finds better policies than genetic programming" needs a significant
  advantage over **both** GP variants.
* "Feedback helps" needs a significant advantage over `llm-no-feedback`.
* A difference below 1% of the OMR is called negligible, significant or not. If the 95%
  interval of a difference lies within ±1%, the methods are called equivalent.

Reported with every contrast: all paired differences, number of wins, the unpaired
Mann-Whitney test over all runs, and the probability that a random run of one method beats a
random run of the other. Uncertainty is split three ways: over search runs with the traffic
fixed, over clusters with the runs fixed, and over both.

## Question 1: does one frozen policy beat the best baseline?

### Selection

* **Candidate**: the validated rule with the lowest validation OMR among all runs of
  `llm-guided` and one extra run, `session`. In that run the proposals come from the Claude
  Code session that conducts this project. It has the same prompts and the same 32 attempts,
  but it knows the baseline scores listed above, so it is not part of question 2.
* **Comparator**: the policy with the lowest validation OMR among Random, FIFO, LRU, LFU,
  CLOCK, SIEVE, S3-FIFO, ARC, GDSF, GDSF with metadata counted as size, sampled LRU, and the
  six published scores in `rq2/engine.py`.

One configuration per policy everywhere. `frozen/development.json` is committed before the
first test trace is downloaded, and the test command refuses to run otherwise. The best
validated rule of every other method is frozen and reported too.

### Decision rule

Relative improvement is `1 - OMR(candidate) / OMR(comparator)`. Its 95% interval comes from
20,000 bootstrap samples that redraw whole clusters or machines within each source and keep
all budgets of a trace together. Sources with fewer than ten independent traces (Wikimedia,
Meta) are **descriptive only**. The confirmatory average gives Twitter test clusters and
CloudPhysics machines equal weight; the average over all four sources is reported next to it.

A **practical win** needs all of the following.

1. The interval lies above zero for the confirmatory average.
2. The BMR averaged over all four sources rises by at most one percentage point, and no
   source's OMR rises by more than two percentage points.
3. The candidate never exceeds its memory budget, and a native implementation needs at most
   25% more CPU time per request than the comparator's on the same machine. If this cannot
   be measured reliably, the claim is marked unverified.

Separately, and with the same interval: does the candidate beat the comparator on held-out
Twitter clusters alone, and on CloudPhysics alone? Ten percent fewer misses is a stretch goal.

Every baseline is reported on every test set, including those that beat the comparator.

## Secondary and exploratory analyses

Fixed in advance, but not used for the decisions above:

* **More attempts for GP**: the better GP variant by median validation score, 10 runs with 320
  attempts, and 3 runs with 1,600 if time allows. How many attempts does it need to catch up?
* **Hidden domain**: 10 guided runs whose prompt hides that this is a cache and what the
  numbers mean. How much of the result is prior knowledge?
* **Tuned baselines**: S3-FIFO and two simple families of published scores, each with 40
  configurations tried on development traffic.
* **Predictions**: does the model foresee which clusters improve, better than always naming
  the clusters that improve most often? How far off are its guesses of the score?
* **Explanation**: simplify the candidate, remove each term, compare with published scores.
  Uses development and validation traffic only; the test is not reopened for tuning.
* **Sensitivity**: metadata free of charge; 16, 32 and 64 samples; the published binary Twitter
  files; all operations instead of reads.
* **Extension**, only if the score language turns out to be the limit: ghosts, promotion and
  counter aging, on reserve traffic that is opened once.

## Changes

All made before any validation score was computed and before any test, transfer or reserve
trace was downloaded.

* **2026-12-22, validation.** Cluster 21 turned out to hold nothing but writes in its first 60
  million lines. The rule in `docs/DATA.md` excludes it, so validation has nine clusters.
* **2026-12-22, new exploratory arm `gp-after-llm`, runs 1-20.** Run *i* starts with the same
  first eight proposals as run *i* of `llm-guided`; the better GP variant (by median validation
  score) then spends the other 24 attempts. Reason: `llm-guided` against GP mixes two things,
  what the model knows and how it searches. These pairs share the knowledge. Reported next to the
  four planned contrasts, outside their correction, and not used for any decision.
* **2026-12-22, the better GP variant** is `gp-mixed`. The median finalist of its 40 runs has a validation OMR of 59.52%, that of
  `gp-textbook` 59.95%. The longer runs and `gp-after-llm` use it.
* **2026-12-22, longer GP runs.** They are also looked at after 32, 80 and 160 of their 320
  attempts, and after 320 and 640 of 1,600, always with the same procedure: three best rules to
  validation, one finalist to the test.
* **2026-12-22, which interval decides equivalence.** The plan speaks of "the 95% interval" but
  defines three. The widest one, over runs and clusters together, decides whether two
  methods are called equivalent. The p-values treat the test clusters as fixed.
* **2026-12-22, run numbers.** The runs with 1,600 attempts get the numbers 11-13. A GP run depends
  only on its method and number, so runs 1-3 would have repeated the first 320 attempts of the
  runs with 320 attempts. For the same reason those are the first ten main runs, continued.
* **2026-12-22, two more checks for question 1.** A simulation based on development clusters showed that
  the bootstrap interval lies above zero in 4-6% of the cases without a true advantage, not in 2.5%.
  A sign-flip test over traces has the same lean. A bootstrap-t interval comes to 2.7-2.8% with the
  planned 22 + 30 traces, and to 4% with the 22 clusters alone. The report shows both next to the
  planned interval, which still decides.

* **2026-12-22, first batches.** `llm-guided` and `llm-no-feedback` are also looked at after their first
  eight attempts, with the usual selection. On development traffic these attempts already hold about
  nine tenths of the lead over random search, although no result of their own had been shown. (The
  guided prompt lists the scores of the eight starting rules, the other one none; both arms get equally
  far with these attempts, 39.84 and 39.81% in the median.) Without this look
  the sentence "LLM-guided evolution finds better policies" would credit evolution with what the
  model knew. Exploratory, like `gp-after-llm`. When both were added, the development scores of all
  LLM runs were known.
* **2026-12-22, wording.** Pairs of `llm-guided` and `gp-after-llm` share the first batch, not all knowledge:
  the model goes on using what it knows. The contrast asks who proposes better in rounds two to four.

* **2026-12-22, how the CPU limit is measured.** Native caches on the Twitter clusters of the split, middle
  budget. Per trace the median over five repeats of CPU time per request, then the geometric mean of
  the ratios to the comparator over the traces. The condition is met if the ratio is at most 1.25 in every single
  repeat, missed if it is above in every one, and otherwise "undecided".
* **2026-12-22, faster native caches.** The heap that GDSF and the programs share and the table of
  evicted keys were rewritten, before any validation score was known, because the first versions were slow
  in ways a real cache would not be. This moves the ratio that the limit is applied to, so here are all values,
  on the nine development clusters and a busy machine. The leading program of the extension took 1.22 times the
  CPU time of GDSF before the change, 1.29 with the new heap alone and 1.19 with both changes. The best rule on
  eight samples went from 0.75 to 1.04, because GDSF gained most from the new heap. From here on the native
  code stays as it is.

* **2026-12-22, gaps in the wording**, found by an AI statistician who recomputed everything from raw counts of
  invented traffic. "Significant" means 5% after Holm's correction. Rules that go to validation only for
  a look (after the first batch, or at a smaller budget) cannot become the candidate. If two rules have the same
  validation OMR, the earlier attempt counts, then the lower run number. The code already did all of this.
  One bug came to light: two runs that differ by equally many misses did not share a rank, because the last digit
  of a floating-point number broke the tie. It moved one p-value from 0.00014 to 0.00017 and is repaired.

### Predictions, written after validation and before any test trace was downloaded

They change no decision. They are here so that nobody has to wonder whether an explanation was found afterwards.

1. GDSF will have fewer misses than the candidate of the main study on the Twitter test clusters. On validation it has 54.91%, the
   best rule of all guided runs 55.70%.
2. `llm-guided` will not beat `llm-no-feedback` on test. It was better on development traffic (median 39.58% against 39.78%) and
   worse on validation (56.20% against 55.82%), so the feedback seems to have taught it the development clusters.
3. One idea carries most of that damage. Eight of the 20 guided finalists spare an object without hits for its first 1,300 to 3,000
   requests (the last property in `rq2/mechanisms.py`); no finalist without feedback does. The model gave its source: the prompt says that
   two development clusters reread 90% of their objects within about 1,200 requests. These eight are the eight worst
   guided finalists on validation (median 56.51% against 55.97% for the other twelve). They will be worse on test too
   (exact two-sided Mann-Whitney test, 5%).
4. The guided runs will do no better on test with all 32 attempts than with their first eight, which the model made before
   it saw any result of its own (validation 56.20% against 55.80%).

**What came of them** (added after the test):

| prediction | outcome |
|---|---|
| 1. GDSF beats the candidate on the Twitter test clusters | **wrong**, by a hair: 38.32% against 38.23% for the candidate |
| 2. no gain from feedback | right: 0.4% more misses with feedback, negligible |
| 3. the eight finalists that spare new objects do worse than the other twelve | right, p = 0.00002; they are again the eight worst |
| 4. no gain from attempts 9 to 32 | right: 0.1% more misses |

Corrections to the description of the methods. The code had these properties from the start.

* **Parents.** GP picks parents from the four best rules only. The guided prompt says to build on them
  but shows all other rules too, and 24% of the model's children name a parent outside the four
  best, half of them in round one.
* **Crossover.** GP draws the operator again whenever a child repeats a known rule. Crossover
  between rules of one node cannot make anything new, so there is hardly any in round one and
  only a fifth to a quarter overall in the pilot, not half. The report lists the shares. On the pilot this
  costs textbook GP 1.0% more misses (`results/pilot/crossover.md`), against a gap of 10.6% to the LLM.
* **Hidden domain.** The disguise failed. Four of ten runs named caching in their first answer, six at
  some point. The arm cannot say how much is prior knowledge.
* **The model** is not named in the files of this repository, because the environment in which the work was
  done forbids model names in them. All calls went to the same model with effort "high". So the
  LLM arms can be replayed from the stored proposals, but not repeated.

Most of these points, and several gaps in the report, were found by AI reviewers who read the plan
and the code before validation.

### Changes after the test

* **2026-12-22, explanation on test traffic.** The plan promised to use only development and validation traffic for this. The
  variants of the candidate were replayed there (`results/development/ablation.md`), but afterwards also on the opened test traffic
  (`ablation-test.md`), to see what each part is worth on unseen systems. So were the eight finalists without their sparing term
  (`sparing.md`). No rule, no finalist and no decision changed. Which variants were written down before the test is marked in the table.
* **2026-12-22, follow-up tests** on the other study's test traffic, with a plan and predictions of their own: `docs/FOLLOWUP.md`.
* **2026-12-22, more sensitivity checks**: memory budgets of 0.3% and 30%, and the GDSF variant that may refuse objects.
* **2026-12-22, a larger sample.** The planned check with 16, 32 and 64 objects showed that the frozen rule then beats GDSF. That was tested on the traffic of
  the extension, again with a plan and predictions of its own (last section of `docs/FOLLOWUP.md`), and timed on the test clusters (`results/development/native-test-variants.md`).
* **2026-12-22, the simulation of the interval** described above was not kept as a script. `scripts/interval_check.py` repeats it with the
  clusters and machines of the two tests (`results/interval-check.md`): the planned interval claims a false advantage in 3.0 and 3.5% of
  the cases, the bootstrap-t interval in 2.5 and 2.3%. An honest interval would do so in 2.5%.

## Where the study departs from the assignment, and why

* **Parents.** The assignment wants the same parent selection in both evolutionary methods. Genetic programming takes the four best distinct rules. The
  model is told to build on the same four but sees all rules, because it is also asked to explain failures and combine ideas. This cannot explain its
  lead: the runs without feedback cannot select by score at all and do as well.
* **Tokens.** Both LLM methods used the same model and settings with four calls per run, but without a common limit on tokens. The prompts with
  feedback are longer: 43,000 tokens per run against 26,000. That favours the runs with feedback, which still did no better.
* **Attempts.** The assignment counts duplicate and invalid proposals against the budget. A rule that decides like an earlier one does count, for all
  methods. A child of genetic programming or random search that is illegal or repeats a known text is drawn again for free, because a program can see that
  without a simulation. A side effect is a lower share of crossover, which cost textbook genetic programming 1.0% [0.3, 1.6] on the pilot
  (`results/pilot/crossover.md`).
* **Proposals.** Runs have 32 attempts plus the eight starting rules, as in the assignment. The extension's `session` run had 80.
* **CPU time** is the condition of the assignment, measured on Twitter clusters at the middle budget only.
* **The model identifier** is missing from the archives, see "The model" above. The last lines of the commit messages name the model.
* **Pilot.** Its decision rule was committed with this plan, three minutes after its finalists had been frozen.
