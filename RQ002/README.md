# RQ002: Can an LLM evolve a better cache eviction algorithm?

A cache keeps copies of objects close at hand. A request for an object that is not there is a miss. When the cache is full, a rule
decides which object has to leave. Here a large language model (LLM) writes such rules, a simulator scores them on logs of real
requests, and the model sees the scores and tries again. The best rule is then frozen and has to work alone, on systems where no rule
had run before. The [assignment](docs/BRIEF.md) calls this project RQ006; in this repository it is RQ002.

Three names to know:

* **GDSF** (1998) is the opponent. Each request gives an object the value `L + requests / size`. The object with the lowest value leaves,
  and `L` rises to that value. So objects that nobody asks for any more fall behind.
* **LRU-SP** (2000) evicts the object with the largest `idle time * size / requests`.
* **Genetic programming** is the ordinary evolutionary search. It changes and recombines the best rules at random.

## Answers

**1. Can one frozen policy reduce cache misses on systems it has never seen, with the same memory as its competitors?**

* **Main study: no.** Here a rule scores eight randomly drawn objects, and one of them leaves. The frozen rule has 1.7% more misses than
  GDSF (95% interval: 0.7 to 2.7% more). It is level on 19 Twitter clusters and 2.9% worse on 30 CloudPhysics machines. It does beat
  15 of the 17 established policies in the test, LRU by 8.0% and S3-FIFO by 2.7%.
* **Extension: yes, by 3%.** Here a program ranks the whole cache and may remember evicted objects. The frozen program has 3.1% fewer
  misses than GDSF (2.1 to 4.0%) and wins on 38 of 40 further systems. It uses the same memory and 20% more CPU time per request, where
  25% was allowed. <!-- ANSWER_FOLLOWUP_A -->
* **Most of that needs no evolution.** GDSP, a policy from 2000 that also remembers evicted objects, saves 1.9% once its constants are tuned. The
  program's lead over it is 1.1% (0.5 to 1.8%). A plain grid of 40 settings over simpler forms of the model's ideas saves 2.5%. The median of 20
  separate LLM runs saves 1.4%.

**2. Given the same number of attempts, does LLM-guided evolution find better policies than ordinary evolutionary search?**

* **Yes, but the lead is there before any evolution.** With 32 attempts per run, the rules of the LLM-guided runs have 7 to 8% fewer
  misses on unseen Twitter clusters than those of genetic programming (95% intervals between 5 and 11%), and they win all 20 pairs of
  runs. The model's first eight proposals, written before it sees any result of its own, hold the whole lead. So does LRU-SP with its two
  constants tuned in 40 plain attempts.
* **In runs of 32 attempts, seeing the results did not help.** Rules written without any feedback do as well on unseen clusters. With
  feedback they improved on the nine clusters used for searching, and only there.
* **In the extension the lead is small**: 1.1%, in 19 of 20 pairs. Both methods start from known policies there, GDSF among them.
  <!-- ANSWER_FOLLOWUP_C -->

| | |
|---|---|
| Strongest result | The program of the extension: 3.1% fewer misses than GDSF on 40 unseen systems, with every condition of the plan met. <!-- STRONG --> The stretch goal of 10% was not reached. |
| Worst regression | Main study: 16% more misses than GDSF on CloudPhysics machine 75, and a miss ratio 3.1 points higher on Wikimedia, which breaks a condition of the plan. Extension: 2.3% more misses on Twitter cluster 09. These are means of three cache sizes. At a single size the worst cases are 45% (machine 66) and 5.9% (cluster 09), both in the largest cache. |
| Largest uncertainty | Whether the 3% survive in a real cache. The tested ones are small (Twitter: typically 0.3 to 3 MB), every request counts as a read, and nothing is deleted or expires. And everything said about LLMs rests on a single model. |

## What was done

| study | what evolves | traffic for the search | traffic for the test |
|---|---|---|---|
| [Pilot](results/pilot/report.md) | a formula that scores eight randomly drawn objects; at most 31 names, numbers and operators | 6 invented patterns | the same patterns, other seeds |
| [Main study](results/development/report.md) | the same | 9 Twitter cache clusters | 19 other Twitter clusters, 30 CloudPhysics machines; for description 3 Wikimedia and 3 Meta key-value logs |
| [Extension](results/extension/report.md) | a program: a value for every object in the cache, a second chance for the next victim, a starting count for new objects, a memory of evicted objects | the same 9 clusters | 10 further Twitter clusters, 30 further CloudPhysics machines; for description 3 Meta CDN and 2 Tencent photo logs |

A cluster is a group of cache servers that works for one application. A CloudPhysics machine is a virtual machine whose disk requests were
logged. All real logs come from the public [cacheMon collection](https://github.com/cacheMon/cache_dataset) (CC BY 4.0).

* **Search.** A run has 32 attempts in four rounds of eight. All runs of a study start from the same eight rules: simple ones in the main
  study, known policies in the extension. A rule that decides like an earlier one counts as an attempt. Genetic programming and
  random search may redraw invalid or repeated rules for free, which favours them.
* **Choice.** The best three rules of a run go to nine other Twitter clusters for validation, and the best of those is the run's finalist. For question 1
  the LLM-guided finalist with the fewest misses there was frozen. GDSF is the opponent because it was the best of 17 established policies there.
* **Memory.** Every policy gets 1, 5 or 10% of the total size of all objects in the first tenth of a log, and its own
  bookkeeping is paid from that ([docs/MEMORY.md](docs/MEMORY.md)). For Twitter this is typically 0.2, 1 and 2 MB, for CloudPhysics 35, 180 and
  350 MB. The first tenth only fills the cache; misses count after it.
* **Order.** The rules for deciding were committed before the searches of each study ([main study](docs/PREREGISTRATION.md),
  [extension](docs/EXTENSION.md)), the finalists before any policy ran on test traffic. The test ran once. Later replays on this traffic explain results
  and decide nothing. The plans list every later change.
* **Left out.** The plans named 22 and 12 Twitter test clusters. A rule fixed in advance removed five of them: in four hardly any object is
  read twice, and one has too few reads ([docs/DATA.md](docs/DATA.md)).
* **Predictions.** Eight were committed before the test traffic was downloaded. Five came true, one by half, and two were wrong by a hair.

The object miss ratio is the share of requests that miss, the byte miss ratio the share of requested bytes that do.

## Question 1: one frozen policy on unseen systems

Object miss ratios in percent, mean of three memory budgets. The verdict rests on the average of Twitter and CloudPhysics, the two sources with enough
independent systems. With all four sources weighted equally, the frozen rule has 3.5% more misses than GDSF and the frozen program 1.9% fewer.

**Main study** ([all policies](results/development/report.md))

| policy | Twitter and CloudPhysics | misses against GDSF [95% interval] | Twitter, 19 | CloudPhysics, 30 | Wikimedia, 3 | Meta key-value, 3 |
|---|---:|---:|---:|---:|---:|---:|
| GDSF (1998) | 48.9 | | 38.3 | 59.4 | 63.8 | 31.6 |
| **frozen rule of the LLM** | 49.7 | 1.7% more [0.7, 2.7] | 38.2 | 61.2 | 66.9 | 33.6 |
| *control: LRU-SP, best of 40 settings* | 50.0 | 2.3% more [1.3, 3.4] | 38.5 | 61.5 | 67.0 | 33.8 |
| LRU-SP (2000) | 50.6 | 3.5% more [2.3, 4.8] | 39.0 | 62.1 | 68.5 | 34.2 |
| S3-FIFO (2023) | 51.1 | 4.5% more [2.8, 6.3] | 39.9 | 62.3 | 68.0 | 37.3 |
| ARC (2003) | 51.5 | 5.4% more [3.5, 7.4] | 40.6 | 62.4 | 68.7 | 38.7 |
| SIEVE (2024) | 52.3 | 7.1% more [4.6, 9.8] | 41.0 | 63.7 | 69.7 | 38.3 |
| LRU | 54.0 | 10.5% more [7.9, 13.3] | 42.5 | 65.6 | 77.6 | 40.9 |

One established policy did better than the opponent on the test, by a hair: GDSF that counts its bookkeeping as part of an object's size. It has
0.1% fewer misses than GDSF here and 0.2% fewer in the extension. LRU that looks at only eight randomly drawn objects, as the LLM's rule does, has as many
misses as full LRU. So the lead over LRU comes from the formula, not from the sampling.

![Rule of the main study against GDSF, by source](results/development/figures/candidate-by-source.png)

*One pale dot per cluster or machine. Right of the dashed line the LLM's rule has fewer misses than GDSF. One Twitter cluster lies outside the
frame, at 28% fewer.*

**Why an extension.** The rule compares only eight randomly drawn objects, and it has no clock that all objects share. GDSF compares the whole cache and has
such a clock, `L`. Even a rule that knows the future saves only 6 to 10% against GDSF if it sees no more than eight objects. The programs of the
extension get both, and a memory of evicted objects.

**Extension** ([all policies](results/extension/report.md))

| policy | Twitter and CloudPhysics | misses against GDSF [95% interval] | Twitter, 10 | CloudPhysics, 30 | Meta CDN, 3 | Tencent photo, 2 |
|---|---:|---:|---:|---:|---:|---:|
| **frozen program of the LLM** | 45.9 | 3.1% fewer [2.1, 4.0] | 34.3 | 57.4 | 47.8 | 82.9 |
| *control: the model's ideas in simpler form, best of 40 settings* | 46.1 | 2.5% fewer [1.8, 3.4] | 34.4 | 57.9 | 47.8 | 83.0 |
| GDSP (2000), tuned | 46.4 | 1.9% fewer [1.1, 2.8] | 34.6 | 58.2 | 48.1 | 83.2 |
| best program of genetic programming | 47.1 | 0.4% fewer [0.1, 0.8] | 35.3 | 58.9 | 47.9 | 83.7 |
| GDSF (1998) | 47.3 | | 35.5 | 59.1 | 47.9 | 84.1 |
| frozen rule of the main study | 47.9 | 1.3% more [0.0, 2.9] | 35.5 | 60.3 | 56.2 | 84.3 |
| S3-FIFO (2023) | 48.9 | 3.4% more [0.8, 6.6] | 37.0 | 60.8 | 60.1 | 85.6 |
| ARC (2003) | 49.8 | 5.3% more [2.5, 8.8] | 38.7 | 60.9 | 60.0 | 85.9 |
| LRU | 52.6 | 11.3% more [8.1, 15.2] | 41.3 | 64.0 | 59.8 | 90.3 |

![Program of the extension against GDSF, by source](results/extension/figures/candidate-by-source.png)

* **Who wrote the program.** The AI that carried out this whole project, in a search run of its own. It had 80 attempts, knew the scores of the
  baselines, had read our notes on related work and had tried about 25 programs by hand. The best of the 20 separate LLM-guided runs, which saw none of this, does as well: 3.3% fewer misses than
  GDSF [2.2, 4.4]. The median run saves 1.4%, and the control beats 18 of the 20.
* **Against GDSP** the program has 1.1% fewer misses [0.5, 1.8]. The setting shown has the paper's own value for a first request. Our grid of 40 had missed
  it; the best setting of that grid saves 1.5% against GDSF ([details](results/extension/gdsp-first-request.md)).
* **Against the control** the program has 0.5% fewer misses [0.2, 1.0], all of it on CloudPhysics. The control limits the count, gives new objects half a
  credit and lets returning ones start with half their old count plus a fixed bonus. These knobs were picked with hindsight, after the model had
  used the ideas.
* **By memory budget** the program saves 1.9, 3.4 and 4.3% against GDSF, from the smallest to the largest.

| condition of the plan | main study | extension |
|---|---|---|
| fewer misses than GDSF, over the whole 95% interval | **no**: 1.7% more [0.7, 2.7] | yes: 3.1% fewer [2.1, 4.0] |
| byte miss ratio at most 1 point above that of GDSF | yes: 2.3 points below | yes: 1.4 points below |
| object miss ratio at most 2 points above that of GDSF on every source | **no**: 3.1 points above on Wikimedia | yes: below on all four |
| memory budget never exceeded | yes in the simulator; for the timed caches see below | the same |
| at most 25% more CPU time per request | yes: 8% more | yes: 20% more |

![Miss ratio by memory budget](results/extension/figures/miss-ratio-curves.png)

*Extension; lower is better. [The same for the main study](results/development/figures/miss-ratio-curves.png).*

## Question 2: LLM-guided search against ordinary evolution

One finalist per run, scored on Twitter clusters that no search had seen. Textbook genetic programming swaps parts of two rules or replaces
one part at random; the mixed form knows four more kinds of change. Random search draws every rule anew.

| method, 32 attempts per run | runs | search clusters | validation clusters | **test clusters** | LLM-guided runs have, on the test clusters |
|---|---:|---:|---:|---:|---|
| LLM-guided | 20 | 39.58 | 56.20 | **38.63** | |
| LLM without feedback | 20 | 39.78 | 55.82 | **38.47** | 0.4% more misses [-0.2, 0.9], negligible |
| genetic programming, textbook | 40 | 41.22 | 59.95 | **41.91** | 8.1% fewer [5.7, 10.7], 20 of 20 pairs |
| genetic programming, mixed | 40 | 41.21 | 59.52 | **41.57** | 7.1% fewer [5.2, 9.2], 20 of 20 pairs |
| random search | 40 | 42.46 | 60.42 | **42.47** | 7.7% fewer [5.3, 10.3], 20 of 20 pairs |
| *only the first 8 attempts of the LLM-guided runs* | 20 | 39.84 | 55.80 | **38.52** | 0.1% more [-0.5, 0.6], negligible |
| *those 8, then 24 by genetic programming* | 20 | 39.83 | 55.77 | **38.52** | 0.1% more [-0.4, 0.7], negligible |

Median miss ratios in percent. The clusters differ, so compare within a column only. The first column shows the best rule of a run, the next two its
finalist. The last column compares means over runs 1 to 20, and its intervals redraw runs and clusters. The rows in italics were added to the plan after
the runs of the LLM and before the test.

![Best rule by number of attempts](results/development/figures/search-progress.png)

*Lower is better. GP is genetic programming, development traffic the nine search clusters.*

* **Where the lead comes from.** From the first eight proposals. In all 20 runs they contain LRU-SP or a near copy with a constant added to the
  size, although no run names it. LRU-SP as published holds 87 to 90% of the lead. With its two constants tuned in 40 plain attempts it holds
  all of it and beats 16 of the 20 guided runs. Whether the model remembers the formula or works it out remains open: ten runs with
  a prompt that hid the subject did as well, but six of them named caching anyway.
* **What evolution adds.** On the search clusters the guided runs keep improving. On unseen clusters attempts 9 to 32 bring nothing, no matter
  whether the model or genetic programming makes them.
* **What feedback taught.** Eight of the 20 guided finalists spare a new object for a fixed time of 1,300 to 3,000 requests. In the median of
  the eight that saves 7% of the misses on one search cluster, number 26, and less than 1% on each of the 28 validation and test clusters. We predicted before the
  test that these eight would do worse. They are the eight worst of the 20, and removing this one term improves each of
  them on test, by 0.5 to 1.5% ([table](results/development/sparing.md)).
* **More attempts for genetic programming** close three quarters of the gap. Its median miss ratio falls from 41.6% after 32 attempts to
  39.3% after 320 (10 runs) and 39.4% after 1,600 (3 runs). The guided runs have 38.6% after 32.
* **Equal attempts are not equal cost.** A guided run costs $0.46 for our prompts and the answers, and $1.43 with the text that the software
  around the model adds. At 4 cents per CPU hour, $0.46 pays for 9,000 to 10,000 more rules of genetic programming.

![The same finalists on three sets of clusters](results/development/figures/generalisation.png)

*One dot per run, compared with LRU-SP; left is better. Feedback helps on the search clusters ("Development") only.*

**Extension.** On the 10 test clusters the finalists of the guided runs have 1.1% fewer misses than those of genetic programming. That holds for
these ten clusters; if the clusters are redrawn too, the interval runs from 2.7% fewer to 0.1% more. On the 30 CloudPhysics machines the lead is 1.4%
[0.9, 2.2]. Again the first eight proposals hold all of it. None of the finalists of genetic programming remembers evicted objects; all 20
guided ones do. <!-- FOLLOWUP_C -->

## What did the search discover?

Nothing fundamentally new. Both frozen policies consist of known parts. The tables of this section were made on the test traffic after the test, although the plan
had named only search and validation traffic for this. They explain and decide nothing. All variants:
[main study](results/development/ablation-test.md), [extension](results/extension/ablation-test.md).

### Main study: LRU-SP from 2000 with two known refinements

```
score(object) = idle time * (size + 30) / (credit + 0.1)          of eight randomly drawn objects the highest score leaves
credit        = min(hits, 3 * active time / idle time)            active time: from admission to the last hit
```

Throw out what has been idle for long, is large and was rarely hit. An object's hits lose their value once it has been idle for more than three
times its usual gap. Without two refinements this is LRU-SP:

* An object that was never hit counts 0.1 instead of 1. GDSP already counted a first request as 1/3 in 2000.
* Hits fade. Chen et al. published this factor in 2003, in a different score for streaming proxies. A patent filed in 2011 has the whole formula except
  the size.

So this is a **rediscovery with tuned constants**. It has 1.7% fewer misses than LRU-SP as published, and 0.6% fewer [0.3, 0.9] than LRU-SP with tuned
constants. 13 of the 20 guided runs arrived at fading hits, and one of the 20 runs without feedback.

| change to the rule | misses the full rule saves on 49 unseen systems, % [95% interval] |
|---|---:|
| no hits: `idle time * size` | 4.7 [3.8, 5.8] |
| no size | 4.2 [3.1, 5.3] |
| an object never hit counts 1 instead of 0.1 | 1.9 [1.5, 2.3] |
| hits never fade | 0.4 [0.1, 0.7] |
| the 30 bytes not added | 0.01 [-0.04, 0.05] |
| no idle time in front of the formula | -0.15 [-0.77, 0.45]; Twitter 1.2, CloudPhysics -1.0 |
| **no hit count: `credit = 3 * active time / idle time`** | **-0.15 [-0.22, -0.08]** |

The last row is the best simplification: **the rule does not need to know how many hits there were, only when the last one was.** This was noticed after
the test, in a table of 16 variants. <!-- FOLLOWUP_D --> The idea has precedents: in the patent's formula the count cancels too once the limit applies, and
[Accordion](https://pdos.csail.mit.edu/papers/accordion%3Ansdi05/paper.pdf) (2005) drops entries of a routing table by the same ratio. We found no cache that ranks objects
this way.

### Extension: GDSF with a head start for objects that were evicted too early

```
hit          count += 1;  value = L + credit(count) / (size + 40)
need room    evict the object with the lowest value;  L = that value;  remember the object's count and the time
admission    count = 0, or if the object is still remembered:  old count / 2 + 6 / (1 + x), rounded down;  value as for a hit

credit(count) = 0.5 if count = 0, otherwise 1 + 25 * count / (count + 25)
x             = about how many more credits would have kept the object in the cache until now
              = requests since its eviction * (L / requests so far) * (size + 40)
```

The cache remembers 1.5 evicted objects for every object it holds, at 8 bytes each.

| change to the program | misses the full program saves on 40 unseen systems, % [95% interval] |
|---|---:|
| no memory of evicted objects | 1.8 [1.2, 2.4] |
| memory, but no bonus: only half the old count returns | 2.0 [1.5, 2.6] |
| the same bonus of 2 for everyone who returns | 1.0 [0.6, 1.5] |
| bonus by requests spent away, one untuned constant | 0.9 [0.5, 1.5] |
| a fixed bonus of 6 if one more credit would have been enough, otherwise none | 0.07 [-0.05, 0.19] |
| old count forgotten, only the bonus | 0.5 [0.4, 0.6] |
| an object never hit gets 1 credit instead of 0.5 | 1.1 [0.7, 1.5] |
| credit without a limit | 0.2 [-0.3, 0.7]; Twitter 0.8, CloudPhysics -0.2 |
| a hard limit of 17 instead of the smooth one | -0.26 [-0.38, -0.15] |

* **The bonus is the core.** Giving back only the old hits is worth nothing: an object that was never hit then returns like a new one. What
  helps is that the return itself counts. GDSP counts it as one more request; the program counts it the more, the closer the object came to
  staying. That beats the same bonus for everyone by 1%.
* **Its fine shading is not needed.** A fixed bonus for objects that one more credit would have kept does as well, and a hard limit on the
  count does a little better than the smooth one.
* **Open:** whether the clock `L` measures the time away better than the number of requests. The version by requests also ignores the size and had one untuned
  constant, and the guided runs that use the clock did no better than the others.
* **In both frozen policies the first request counts less than a hit. Tuning on the search clusters would have advised against it**: there it makes four
  variants of GDSF worse, in 79 of 80 pairs of settings. On the extension's unseen systems it helps. GDSF and GDSP then have 0.4 to 1.0% fewer misses, most
  of it on CloudPhysics ([table](results/extension/gdsp-first-request.md)).

| part | status |
|---|---|
| value `L + count / size` | GDSF, 1998 |
| the first request counts less than a hit; the count survives an eviction | GDSP, 2000 |
| limited count | published, for example RIPQ, 2015 |
| bonus for an object that was evicted just too early | published as a yes or no: a [filter for processor caches](https://doi.org/10.1145/2370816.2370868) (2012), [Linux](https://lkml.rescloud.iu.edu/1308.0/03313.html) (2013). In the table above yes or no does as well as the graded form |
| the same, graded by the missing credit on the clock `L` | not found in two searches through papers, patents and code. LNC-R (1996) has the same curve over time. 6 of the 20 separate guided runs also measure the absence on `L`, two of them with this bonus |

So the most that can be claimed is a new combination of known parts ([docs/RELATED_WORK.md](docs/RELATED_WORK.md)).

### PolicySmith

[PolicySmith](https://arxiv.org/abs/2510.08803) (2025) is the closest earlier project. There, too, a language model writes the function that ranks
objects, but a new one for every log and cache size. We rebuilt the one rule that the paper prints from its text and gave it the best of 40 readings of what the text
leaves open ([details](results/extension/policysmith.md)).

* **On CloudPhysics**, the traffic it was made for, it does well: 60.1% misses on the extension's 30 machines, against 57.4% for our program, 59.1% for GDSF,
  60.8% for S3-FIFO and 64.0% for LRU. In the paper, too, only GDSF is better on average. On the machines of the main study it beats our frozen rule, 60.7
  against 61.2%.
* **On Twitter it fails**: 49.7% misses, against 34.3% for our program and 41.3% for LRU. Its constants probably suit disk blocks only: its term
  `size / 500` hardly tells objects of a few hundred bytes apart.

This is no verdict on PolicySmith, which would evolve a new rule for Twitter. It shows that one frozen rule for all systems is a different and harder
task.

## Two short sequences

Extension against GDSF. Each cache pays 64 bytes for itself and 40 bytes per object. (The program pays 8 more for every evicted object it remembers.) The
tables show what both caches hold when their decisions differ for the first time; values are given times one million. The same for the main study's rule:
[examples](results/development/examples.md).

**The program saves a miss.** Room for 764 bytes. A has 500 bytes, C and D have 60 each.

```
request    1     2     3     4     5     6
object     A     D     A     A     C     A
program    miss  miss  hit   hit   miss  hit
GDSF       miss  miss  hit   hit   miss  miss
```

At request 5 C needs room. Both caches hold A and D, and the lowest value leaves:

| object | size | hits | value, program | value, GDSF |
|---|---:|---:|---:|---:|
| A | 500 | 2 | 5,281 | **6,000, leaves** |
| D | 60 | 0 | **5,000, leaves** | 16,667 |

GDSF counts the first request of D in full, and because D is small it outranks A, which was hit twice. The program gives D only half a
credit until its first hit and adds 40 bytes to the size.

**The program costs a miss.** Room for 1,064 bytes. C has 500 bytes, B and D have 200 each.

```
request    1     2     3     4     5     6
object     C     C     D     B     B     D
program    miss  hit   miss  miss  hit   miss
GDSF       miss  hit   miss  miss  hit   hit
```

At request 4 B needs room. Both caches hold C and D:

| object | size | hits | value, program | value, GDSF |
|---|---:|---:|---:|---:|
| C | 500 | 1 | 3,632 | **4,000, leaves** |
| D | 200 | 0 | **2,083, leaves** | 5,000 |

The same half credit does harm here: D comes back, C does not. A third sequence shows what the memory of evicted objects is good for:
[examples](results/extension/examples.md).

## CPU time, latency and memory

Native caches in C++, one pinned core, five repeats, Twitter test clusters at their middle memory budget. First number: the 19 clusters of the main study, second
number: the 10 of the extension.

| policy | CPU time per request, GDSF = 1 | latency, 99th percentile, ns | 99.9th, ns | bookkeeping per object, bytes |
|---|---:|---:|---:|---:|
| LRU | 0.53 / 0.57 | 126 / 143 | 242 / 295 | 28 |
| S3-FIFO | 0.79 / 0.82 | 206 / 266 | 434 / 677 | 32 |
| GDSF | 1 / 1 (46 / 48 ns) | 323 / 400 | 710 / 943 | 40 |
| frozen rule of the main study | 1.08 / 1.07 | 451 / 554 | 1,223 / 1,418 | 32 |
| frozen program of the extension | - / **1.20** | - / 465 | - / 1,123 | 52, of which 12 for evicted objects |

The five repeats of the program lie between 1.16 and 1.23, the ten clusters between 1.12 and 1.30. The timed caches reserve room for the largest number of objects
they ever hold. That takes them over the budget: in the main study the rule and GDSF by up to 18% and S3-FIFO by up to 23%, in the extension the program by
up to 6%, GDSF by 8% and SIEVE by 14%. We also ran GDSF and our two policies with tables that are paid for from the start. Then none of them exceeds its budget,
and the program has 3.5% fewer misses than GDSF, against 3.6% in the simulator on the same clusters. All numbers: [main study](results/development/native-test.md), [extension](results/extension/native-reserve.md).

What one search run costs:

| run | model calls | tokens in / out, our prompts and the answers | time for the model | list price of these | with all tokens | CPU time for the replays |
|---|---:|---:|---:|---:|---:|---:|
| LLM-guided, main study | 4 | 24,965 / 18,043 | 172 s | $0.46 | $1.43 | 149 s |
| LLM without feedback | 4 | 12,203 / 13,412 | 122 s | $0.32 | $1.28 | 146 s |
| LLM-guided, extension | 4 | 27,902 / 31,392 | 298 s | $0.74 | $1.72 | 485 s |
| genetic programming, main study / extension | 0 | | | 0 | 0 | 135 s / 413 s |

The software around the model added about 60,000 tokens of general instructions and tool descriptions to every call.

<!-- ELSEWHERE -->

## Pilot

Six patterns (hot set, scan, bursts, reversal of popularity, loop, mixed sizes) with separate seeds for search, validation and test. The best LLM
rule has 3.1% fewer misses than LRU-SP, the opponent chosen on validation. **That says little about the rule.** The loop of 65 objects is the
same trace for every seed, and the prompts named its length. Without the loop the rule is level with LRU-SP and has 4.6% more
misses than GDSF. The pilot shows that the machinery works. Details: [report](results/pilot/report.md),
[loops of other lengths](results/pilot/loops.md).

## Limits

* **Traffic.** The search clusters and all 29 Twitter test clusters come from one company and one week in 2020. The logs hold a tenth of
  the keys, and at most five million requests of each are used, so the Twitter caches are small.
* **Replay.** Deletes and expiry are left out. Writes are left out for Twitter and Meta key-value; the other logs do not mark them, so there they count as
  reads. Time is counted in requests ([docs/DATA.md](docs/DATA.md)).
* **One model.** The 20 runs show how repeatable this model with this prompt is. They are not 20 independent discoveries, and another model or
  prompt may do better or worse.
* **Question 2 is about Twitter.** On CloudPhysics the lead over genetic programming is 3 to 4%, against 7 to 8% on Twitter.
* **Not quite equal conditions.** Genetic programming takes parents from the four best rules only. The model also saw the other rules, and in the main study it
  built 24% of its proposals on them. There was no common limit on tokens: a guided run used 43,000, a run without feedback 26,000.
* **Intervals** are a little too narrow. In a simulation without any true advantage they claimed one in 4 to 6% of the cases; 2.5% would be right.

## AI-generated work and human checks

* Everything here was made by an AI: the plan, the simulators, the tests, the analysis, this text and all evolved rules. A person wrote the
  assignment. **No person has checked any of it.**
* The AI that carried out the project wrote the rules of one run per study itself: run 1 of the guided runs in the pilot, the runs called `session` in
  the other two studies. All other rules of the language model come from 308 separate calls of the same model.
* Each call saw the stored prompt and about 60,000 tokens that the software around the model adds: general instructions, descriptions of tools and the name of
  the project's folder. That text is not stored here. The calls could have read files; the transcripts show that none did. One round of the extension also carried the
  user's request ([docs/EXTENSION.md](docs/EXTENSION.md)).
* What stands in for human checks: a second simulator written from the text of the specification alone, comparisons with
  [libCacheSim](https://github.com/cacheMon/libCacheSim), sequences that can be checked by hand, a second analysis program that recomputes the
  verdicts from the raw counts, and AI reviewers who tried to refute code, plan and claims ([docs/REFERENCE_CHECKS.md](docs/REFERENCE_CHECKS.md)).
  They found real errors, also in earlier versions of this text.
* The environment in which the work was done forbids naming the model in files; the last lines of the commit messages name it. Its
  proposals can be replayed from the archives, but the calls cannot be repeated exactly.

## Reproduce

Linux on x86-64, g++ 13, zstd and curl (`apt install g++ make libzstd-dev curl`) and Python 3.12 or later. No command calls a model.

```bash
pip install -r requirements.txt
```

```bash
make test
```

```bash
make pilot
```

```bash
make finalists
```

* `make pilot` repeats the pilot with all its searches in about 2 minutes and compares every number with the stored ones.
* `make finalists` downloads the test traffic, replays the frozen finalists, compares every count with the stored ones and rebuilds the reports. It
  streams about 7.5 GB, needs 4 GB of disk and about 3 hours on four cores.
* `python -m rq2.prepare development` and `python -m rq2.search gp-mixed 1 40` repeat a search on real traffic.
* Random seeds: the number of the run in the searches, 101 for validation, 201 to 205 for the test ([docs/PREREGISTRATION.md](docs/PREREGISTRATION.md)).
* How logs become traces: [docs/DATA.md](docs/DATA.md).

## Files

| path | content |
|---|---|
| `docs/` | assignment, plans with later changes, simulator specification, memory accounting, data, related work, checks |
| `src/` | the simulators, the converter and the native caches (C++) |
| `rq2/` | rule language, searches, prompts, selection, tests, statistics, reports (Python) |
| `tests/`, `scripts/` | tests; one-off checks |
| `data/` | splits, file identities, checksums and budgets of every trace, number of model calls |
| `frozen/` | the finalists, committed before the test |
| `results/<study>/` | `pilot`, `development` (the main study), `extension`, `followup`: reports with all tables and figures |
| `results/<study>/<method>/run-*.json` | every attempt: rule, parents, reason, prediction, raw counts, tokens; prompts next to them |
| `results/<study>/test/` | raw counts of the one test |
