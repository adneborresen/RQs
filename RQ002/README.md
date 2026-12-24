# RQ002: Can an LLM evolve a better cache eviction algorithm?

*An AI did all of this, from the plan to this text. No person has checked it.*

A cache keeps copies of objects close at hand. A request for an object that is not there is a miss. When the cache is full, a rule decides which object has to
leave. Here a large language model (LLM) writes such rules, a simulator scores them on logs of real requests, and the model sees the scores and tries again. The
best rule is then frozen and has to work alone, on systems where no rule had run before. The [assignment](docs/BRIEF.md) calls this project RQ006; in this
repository it is RQ002.

## In short

**A slightly better one, yes. But hardly by evolving it.**

**Is the best rule better than the known ones?** A little. With the same memory and 1.2 times the CPU time, the best program has 3 to 5% fewer misses than GDSF
(1998), the best of 17 known policies when we chose the opponent. It wins on 256 of 267 systems that no search had used. But more than half of this gain was
already known: GDSP (2000) gets it, too. The simpler kind of rule that the assignment describes, which compares only eight random objects, has 1.7% more misses
than GDSF.

![Fewer misses than GDSF in the four tests: the best program 3.1 to 5.4%, GDSP 1.7 to 3.1%](results/fourth/four-tests.png)

**Does the LLM search better than ordinary evolution?** With 32 attempts each, its rules have 7 to 8% fewer misses on new Twitter clusters. But most or all of
this lead is there after its first eight proposals, before it has seen how any of its own rules did. These proposals nearly always contain LRU-SP (2000) or a
near copy, and that formula alone gets almost as far.

![Lead over genetic programming: 6.0 to 7.4% for two models, with and without scores or after eight attempts; LRU-SP 6.2%, random search none](results/smaller/lead.png)

*Genetic programming in the better of its two forms; 20 runs of every search.*

**What to be careful about**

* **Only AI has checked this.** Other instances of the same AI tried to refute it and found real errors, which are corrected. A second simulator, written from
  the documents alone, gives the same counts for the rules in the first chart.
* **32 attempts are few for ordinary evolution.** With so few it is not clearly better than random search on new clusters. With ten times as many it closes more
  than half of the gap.
* **Everything is simulated, with small caches.** In a cache that holds half of all data nothing is left of the gain. And if a disk cache keeps its data in
  equal blocks, S3-FIFO (2023) is better.
* **It is one task, with two models of one maker.**

**What may be new.** We found no other project in which an LLM writes cache policies and ordinary evolutionary search is the control. On other tasks some
studies also found that evolving adds little, others that it helps ([related work](docs/RELATED_WORK.md)).

**A fault in public data.** In the public Meta CDN logs some objects carry a false size of 4 GB ([details](docs/RESULTS.md#two-faults-in-the-meta-cdn-logs)).

The rest of this page explains the words, gives both answers in full and says how to repeat everything.

## Words and set-up

**Who the LLM is.** It is the same AI that did everything else here, an online service and not a model on this machine. For the searches it was called afresh
308 times. Each call saw its prompt and [general instructions](#ai-generated-work-and-human-checks) of the software around it, but no file and no result of this
project beyond that. In one [later check](docs/SMALLER_MODEL.md) a smaller model took its place. The simulator, genetic programming and the finished rules are
ordinary programs without any AI.

Some names to know:

* **GDSF** (1998) is the opponent. Each request gives the object the value `L + its requests so far / its size`. `L` is one number for the whole
  cache and starts at 0. The object with the lowest value leaves, and `L` rises to that value. So objects that nobody asks for any more fall behind.
* **GDSP** (2000) is GDSF with a memory: an object that comes back after its eviction goes on with its old count.
* **LRU-SP** (2000) evicts the object with the largest `idle time * size / requests`. Here it chooses among eight randomly drawn objects, like the
  rules of the main study.
* **LRU** evicts what has been idle longest. S3-FIFO, ARC and SIEVE are other known policies. None of these four looks at sizes.
* **Genetic programming** is the ordinary evolutionary search. It changes and recombines the best rules at random.
* A **system** is a group of Twitter's cache servers that works for one application (a cluster), a virtual machine whose disk requests were logged (a
  CloudPhysics machine) or a cloud disk (a volume of Alibaba or Tencent).

The **miss ratio** is the share of requests that miss. If it falls from 47.3 to 45.9%, we write "3% fewer misses" or "1.4 points".

**The test.** There are two studies. In the **main study** a rule scores eight randomly drawn objects, and one of them leaves; that is what the
assignment asks for. In the **extension** a program ranks the whole cache and remembers some of the objects it evicted. A **run** is one search with 32
attempts. The best rule of each study was chosen on other Twitter clusters (**validation**), frozen, and then tested on systems that no search had used; the
program of the extension was tested four times. A **95% interval**, often in brackets, shows how much a result depends on which systems happened to be tested.
**The plan**, written before the tests, demands fewer misses than GDSF over the whole interval and sets limits for missed bytes, single sources (Twitter,
CloudPhysics and so on), memory and CPU time.

## Answers

**1. Can one frozen policy reduce cache misses on systems it has never seen, with the same memory as its competitors?**

Yes, by 3 to 5% against GDSF and by 1 to 2% against GDSP, if it may rank the whole cache and remember evicted objects, and if the cache is small against the
data. But for disks it is hardly the best choice: if the cache keeps their data in equal blocks, S3-FIFO is better, and on their reads a rule that another
project had published, PolicySmith, is about as good. The simpler rule that the assignment describes, which compares eight random objects, has more misses than
GDSF.

* **Main study: no.** The frozen rule has 1.7% more misses than GDSF (95% interval: 0.7 to 2.7% more). None of the 160 search runs beat GDSF; on Twitter
  alone two did.
* **The same rule with a larger sample: a small gain at best, and far too slow.** When it compares 32 objects, it has 1.4% fewer misses than GDSF on 40 further
  systems and 0.5% fewer on 104 disks, but 0.4% more on 74 others; with 64 objects 1.7, 1.0 and 0.4% fewer. The numbers for the 74 are not certain. It needs 3.6
  and 10 times the CPU time of GDSF; the plan allows 1.25.
* **Extension: yes.** On the same 40 systems (first test) the frozen program has 3.1% fewer misses than GDSF (2.1 to 4.0%). Three more tests, with predictions
  written down beforehand, confirm it: 3.1% on 49 systems (2.2 to 4.1%), 4.1% on 104 systems whose disk logs nobody here had opened (3.4 to 4.9%), and 5.4% on
  the reads of 74 more cloud disks (4.5 to 6.4%). In the four tests it wins on 256 of 267 systems. A reviewer then drew 53 more volumes, half of them related to
  earlier disks; there it is 4.6% (3.4 to 5.9%).
* **In large caches the lead is gone.** The assignment sets the cache sizes, and they are small: about 0.2, 1 and 2% of all data in a log. With 10% of all data the
  program still has 2.2 to 6.3% fewer misses than GDSF, with 50% it is no better ([table](docs/RESULTS.md#larger-caches)).
* **The lead over GDSF does not come from writes.** The first three tests replayed reads and writes to disks alike, because the published logs do not mark them;
  in the middle Alibaba and Tencent volume of the third test 98 and 97% of the requests are writes. So the fourth test replays only reads. With reads only the
  lead in the first three is 3.3, 3.1 and 4.7% on the 31, 45 and 57 systems with enough reads; with the writes it was 3.3, 3.2 and 4.1% there. If writes share the
  cache and only missed reads count, it is 5.3% on 102 old disk logs and 6.5% on 53 new ones.
* **For blocks of equal size S3-FIFO is better.** If every request to the disks is cut into blocks of 4 KB, the program still has 2.6% fewer misses than GDSF,
  but 0.6% more than S3-FIFO (0.1 to 1.1%). If only the reads of the fourth test are cut, it has 3.8% more than S3-FIFO (3.0 to 4.7%), and GDSP is ahead of it,
  too. The rule of the main study beats GDSF there (1.4 and 2.5%), but not S3-FIFO.
* **Much of the gain was already known.** GDSP saves 1.9, 1.7, 2.1 and 3.1% in the four tests; the program's lead over it is 1.1, 1.4, 2.1 and 2.4%. The rule
  that the PolicySmith paper (2025) prints is far behind GDSF on Twitter and in the third test. But on the reads of the fourth test the program has only 2.2% fewer
  misses than it (-0.1 to 4.7%), on those of the reviewer's 53 volumes 0.1% (-1.4 to 1.7%), and on the reads of 86 CloudPhysics machines 1.3% more (0.3 to 2.3%).
* **The AI that ran this project wrote the program itself, with a head start over the search runs** (80 attempts instead of 32, and more, see below). But the
  best of 20 ordinary runs of the same model, as judged by validation traffic, does as well: it saves 3.0% in the first two tests together, 4.3% in the third
  and 5.8% in the fourth. The median run saves 1.4, 1.1, 2.0 and 1.9% in the four tests, less than GDSP.
* **The program is made to save requests, not bytes.** It misses about 3% fewer bytes than GDSF, but 3 to 6% more than S3-FIFO and ARC.

**2. Given the same number of attempts, does LLM-guided evolution find better policies than ordinary evolutionary search?**

With 32 attempts per run it does. But all or most of the lead comes from the model's first eight proposals, not from the evolution.

* **The lead is there from the start.** On unseen Twitter clusters the rules of the LLM-guided runs have 7 to 8% fewer misses than those of
  genetic programming (95% intervals between 5 and 11%) and win all 20 pairs of runs with the same number. But the first eight proposals, written before the model
  sees any result of its own, already account for the whole lead. In all 20 runs they contain LRU-SP or a near copy of it.
* **Seeing the results did not help this model on new systems.** Rules written without any feedback do as well there. With feedback they improved on the nine
  clusters used for searching, and only there.
* **With a smaller model the lead is the same, and feedback helps a little.** We repeated these runs with a [smaller model](docs/SMALLER_MODEL.md) of the same
  maker. It has the same lead of 7 to 8% over genetic programming, and 6.5 to 7.5% without any feedback. It starts with the plain formula of LRU-SP, while the
  first model adds good constants at once and has 1.2% fewer misses after eight attempts. With feedback the smaller one finds such constants, too, and draws
  level: its rules have 0.7% fewer misses on new Twitter clusters than without (0.3 to 1.2%), and 0.9% fewer than if genetic programming goes on from the same
  first eight proposals (0.2 to 1.8%). We call less than 1% negligible, and on the CloudPhysics machines feedback makes no clear difference.
* **Genetic programming had hardly begun.** A quarter of its 32 attempts decide like earlier ones. Ten times as many attempts close 57% of its gap to
  the LLM-guided runs by means and 76% by medians.
* **When both start from good policies, the lead is small.** That is the extension: its guided runs have 1.1% fewer misses than genetic programming on the 29
  Twitter clusters of the first two tests (0.04 to 2.3%), 1.3% on their 60 CloudPhysics machines (0.8 to 1.8%), 2.2% in the third test (1.6 to 2.9%) and 2.0% in
  the fourth (1.2 to 2.8%).

| | |
|---|---|
| Strongest result | The program of the extension: 3.1% fewer misses than GDSF on 40 unseen systems, with every condition of the plan met (the one on memory only in the simulator, see [below](#cpu-time-latency-and-memory)), again 3.1% on 49 others, 4.1% on 104 disk logs that nobody here had opened, and 5.4% on the reads of 74 more cloud disks. The assignment's stretch goal of 10% was not reached. |
| Worst regression | Rule of the main study with eight objects: 60% more misses than GDSF on two disks of the third test, CloudPhysics machine 35 and volume prxy_0 of Microsoft's servers (MSR). The plan allows a miss ratio 2 points higher on a source; it is 3.1 points higher on Wikimedia and 4.2 on the reads of Alibaba's volumes. Program of the extension: 2.3% more misses on Twitter cluster 09. These are means of three cache sizes. At a single size it is 107% for the rule (Alibaba volume 477) and 5.9% for the program (cluster 09). If writes share the cache and only missed reads count, the program has 22% more of them than GDSF on Tencent volume 4851 (1.7 instead of 1.4% of the reads), and 58% more in the smallest cache. |
| Largest uncertainty | Whether the gain survives in a real cache. Nothing here is ever deleted or expires, and the caches are small, on Twitter typically 0.2 to 3 MB; where a cache holds half of the data, nothing is left of it. About half of the gain there depends on remembering an evicted object in 8 bytes. 238 of the 267 systems are disks, and a cache that keeps their data in equal blocks should rather use S3-FIFO, which takes less CPU time, too. What is said about LLMs rests on two models of the same maker. |

## What was done

| study | what evolves | traffic for the search | traffic for the test |
|---|---|---|---|
| [Pilot](results/pilot/report.md) | a formula that scores eight randomly drawn objects; at most 31 names, numbers and operators | 6 invented patterns | the same patterns, other seeds |
| [Main study](results/development/report.md) | the same | 9 Twitter cache clusters | 19 other Twitter clusters, 30 CloudPhysics machines; outside the average 3 Wikimedia and 3 Meta key-value logs |
| [Extension](results/extension/report.md) | a program: a value for every object in the cache, a second chance for the next victim, a starting count for new objects, a memory of evicted objects | the same 9 clusters | 10 further Twitter clusters, 30 further CloudPhysics machines; outside the average 3 Meta CDN and 2 Tencent photo logs |
| [Second test](results/followup/report.md) | nothing, it replays frozen rules | none | the test systems of the main study for the extension, and the other way round |
| [Third test](results/third/report.md) | nothing, it replays frozen rules | none | 45 further CloudPhysics machines, 30 disk volumes of Alibaba and 29 of Tencent; outside the average 11 disk volumes of MSR Cambridge and 5 logs of Meta's storage |
| [Fourth test](results/fourth/report.md) | nothing, it replays frozen rules | none | only the reads of 38 more disk volumes of Alibaba and 36 of Tencent, drawn from the quarter of the volumes that read most |
| [Smaller model](results/smaller/report.md) | the LLM runs of the main study once more with a smaller model, and genetic programming that goes on from its first eight proposals | the same 9 clusters | the test systems of the main study, all known by then |

All logs come from the public [cacheMon collection](https://github.com/cacheMon/cache_dataset) (CC BY 4.0).

* **A run** has 32 attempts in four rounds of eight and starts from eight given rules: simple ones in the main study, known policies in the
  extension. LLM-guided runs show the model all scores so far, its last predictions and evictions that turned out wrong. Runs without feedback make the same
  four calls and see no scores. Genetic programming and random search get as many attempts on the same traffic.
* **Choice.** The best three rules of a run go to nine other Twitter clusters for validation, and the best of those is the run's finalist. For question 1 we
  froze the finalist with the fewest misses there. Next to the 20 guided runs, one run that the AI of this project wrote itself took part in this choice, and in
  the extension it won. GDSF is the opponent because it was the best there of 17 [established policies](docs/PREREGISTRATION.md#selection), GDSP not among them.
* **Controls** are formulas whose constants we tuned in 40 plain attempts on the same traffic, without a language model: LRU-SP in the main study, the
  model's ideas in simpler form in the extension.
* **Memory.** Every policy gets 1, 5 or 10% of the total size of all objects in the first tenth of a log and pays its own bookkeeping from
  that ([docs/MEMORY.md](docs/MEMORY.md)). The first tenth only fills the cache; misses count after it. The assignment sets it so. On the middle system the
  three sizes are 0.2, 1 and 2% of all data in the log.
* **Order.** The rules for deciding were committed before the searches ([main study](docs/PREREGISTRATION.md), [extension](docs/EXTENSION.md)), the finalists
  before any policy ran on that study's test traffic. Each test ran once; later replays decide nothing. [Known
  beforehand](docs/RESULTS.md#a-second-test-on-other-systems) was how the established policies do on the systems of the second test, and from publications their
  averages on [CloudPhysics](docs/PREREGISTRATION.md#what-was-already-known) and on [twelve other volumes](docs/THIRD_TEST.md#a-correction-to-the-plan) of
  Alibaba and Tencent.
* **Intervals.** For a 95% interval we draw clusters, machines and volumes again at random from those tested, 20,000 times, always with all three cache sizes.

**[docs/RESULTS.md](docs/RESULTS.md) has the results in detail**: more tables, what each part of the winners is worth, three further tests, other assumptions, and
the pilot.

## Question 1: one frozen policy on unseen systems

The object miss ratio is the share of requests that miss, the byte miss ratio the share of requested bytes that do. Both are in percent here, means of three
cache sizes. "Fewer misses" refers to the average of the sources with enough independent systems: Twitter and CloudPhysics, in the third test CloudPhysics,
Alibaba and Tencent, in the fourth Alibaba and Tencent. The others count only in the conditions on bytes and single sources. The Twitter columns show new
clusters of the source that the searches used, all others show transfer to sources that no search had used. The [pilot](docs/RESULTS.md#pilot) on invented
traffic counts for neither question.

**Main study** ([all policies](results/development/report.md))

| policy | Twitter and CloudPhysics | misses against GDSF [95% interval] | Twitter, 19 clusters | CloudPhysics, 30 machines | Wikimedia, 3 logs | Meta key-value, 3 logs | byte miss ratio, Twitter and CloudPhysics |
|---|---:|---:|---:|---:|---:|---:|---:|
| GDSF (1998) | 48.9 | | 38.3 | 59.4 | 63.8 | 31.6 | 59.8 |
| **frozen rule of the LLM** | 49.7 | 1.7% more [0.7, 2.7] | 38.2 | 61.2 | 66.9 | 33.6 | 57.1 |
| *control: LRU-SP with two added constants, best of 40 settings* | 50.0 | 2.3% more [1.3, 3.4] | 38.5 | 61.5 | 67.0 | 33.8 | 57.6 |
| LRU-SP (2000) | 50.6 | 3.5% more [2.3, 4.8] | 39.0 | 62.1 | 68.5 | 34.2 | 58.5 |
| S3-FIFO (2023) | 51.1 | 4.5% more [2.8, 6.3] | 39.9 | 62.3 | 68.0 | 37.3 | 55.1 |
| ARC (2003) | 51.5 | 5.4% more [3.5, 7.4] | 40.6 | 62.4 | 68.7 | 38.7 | 55.7 |
| SIEVE (2024) | 52.3 | 7.1% more [4.6, 9.8] | 41.0 | 63.7 | 69.7 | 38.3 | 57.0 |
| LRU | 54.0 | 10.5% more [7.9, 13.3] | 42.5 | 65.6 | 77.6 | 40.9 | 58.9 |
| LRU among eight random objects | 54.0 | 10.5% more [7.9, 13.3] | 42.5 | 65.6 | 77.7 | 40.9 | 58.8 |

The rule is level with GDSF on Twitter and loses on CloudPhysics. It still beats 15 of the 17 established policies; seven of these, LRU-SP among them, also see
only eight random objects here. One of the 17 beat the opponent on the test, by a hair: GDSF that counts its bookkeeping as part of an object's size has 0.1%
fewer misses than GDSF here and 0.2% fewer in the extension.

**Extension** ([all policies](results/extension/report.md)). The programs of the extension rank the whole cache and get what the rules of the main study lack:
GDSF's clock `L` and a memory of evicted objects. This was planned before the test of the main study.

| policy | Twitter and CloudPhysics | misses against GDSF [95% interval] | Twitter, 10 clusters | CloudPhysics, 30 machines | Meta CDN, 3 logs, corrected | Tencent photo, 2 logs | byte miss ratio, Twitter and CloudPhysics |
|---|---:|---:|---:|---:|---:|---:|---:|
| **frozen program of the project's AI** | 45.9 | 3.1% fewer [2.1, 4.0] | 34.3 | 57.4 | 53.6 | 82.9 | 56.3 |
| *control: the model's ideas in simpler form, best of 40 settings* | 46.1 | 2.5% fewer [1.8, 3.4] | 34.4 | 57.9 | 53.6 | 83.0 | 55.9 |
| GDSP (2000), first request as in the paper | 46.4 | 1.9% fewer [1.1, 2.8] | 34.6 | 58.2 | 54.3 | 83.2 | 54.8 |
| best program of genetic programming | 47.1 | 0.4% fewer [0.1, 0.8] | 35.3 | 58.9 | 54.2 | 83.7 | 57.3 |
| GDSF (1998) | 47.3 | | 35.5 | 59.1 | 54.1 | 84.1 | 57.8 |
| frozen rule of the main study | 47.9 | 1.3% more [0.0, 2.9] | 35.5 | 60.3 | 57.5 | 84.3 | 55.4 |
| S3-FIFO (2023) | 48.9 | 3.4% more [0.8, 6.6] | 37.0 | 60.8 | 61.7 | 85.6 | 53.3 |
| ARC (2003) | 49.8 | 5.3% more [2.5, 8.8] | 38.7 | 60.9 | 61.3 | 85.9 | 54.5 |
| SIEVE (2024) | 50.0 | 5.8% more [2.6, 9.6] | 37.8 | 62.2 | 61.4 | 86.6 | 54.8 |
| LRU | 52.6 | 11.3% more [8.1, 15.2] | 41.3 | 64.0 | 60.7 | 90.3 | 57.3 |

*Meta CDN, corrected:* 0.3 to 0.4% of the objects in these logs carry a size of 4 GB that really means "unknown". The test took it at its word; the column leaves
them out. As tested, the rule of the main study was 8.3 points above GDSF there, corrected it is 3.4. No verdict depends on it ([details, and a second
fault](docs/RESULTS.md#two-faults-in-the-meta-cdn-logs)).

| test of the frozen program | systems | misses against GDSF [95% interval] | systems won | misses against GDSP (2000) |
|---|---|---|---:|---|
| first, decides | 10 Twitter, 30 CloudPhysics | **3.1% fewer** [2.1, 4.0] | 38 of 40 | 1.1% fewer [0.5, 1.8] |
| second | 19 Twitter, 30 CloudPhysics | 3.1% fewer [2.2, 4.1] | 45 of 49 | 1.4% fewer [0.8, 2.1] |
| third, logs that nobody here had opened | 45 CloudPhysics, 30 Alibaba, 29 Tencent | 4.1% fewer [3.4, 4.9] | 101 of 104 | 2.1% fewer [1.7, 2.5] |
| fourth, likewise, but only the reads of volumes that read much | 38 Alibaba, 36 Tencent | 5.4% fewer [4.5, 6.4] | 72 of 74 | 2.4% fewer [1.8, 3.0] |
| *not planned: more such volumes, drawn by a reviewer* | 12 Alibaba, 41 Tencent | 4.6% fewer [3.4, 5.9] | 50 of 53 | 2.3% fewer [1.5, 3.2] |

![Program of the extension against GDSF in all four tests, by source](results/fourth/all-tests.png)

*One pale dot per system or log. Right of the dashed line the program has fewer misses than GDSF. Meta CDN corrected. That the lead grows from test to test is
no trend: the sources change.*

| condition of the plan | main study | extension |
|---|---|---|
| fewer misses than GDSF, over the whole 95% interval | **no**: 1.7% more [0.7, 2.7] | yes: 3.1% fewer [2.1, 4.0] |
| byte miss ratio, average of all four sources, at most 1 point above that of GDSF | yes: 2.3 points below | yes: 1.4 points below (1.5 to 2.3 in better readings of Meta CDN) |
| object miss ratio at most 2 points above that of GDSF on every source | **no**: 3.1 points above on Wikimedia | yes: below on all four, in every reading of Meta CDN |
| memory budget never exceeded | yes in the simulator; for the timed caches see below | the same |
| at most 25% more CPU time per request, measured on the Twitter clusters | yes: 8% more | yes: 20% more |

* **The author's head start** over the 20 LLM-guided runs: 80 attempts instead of 32, the scores of the baselines, about 25 programs tried by hand, and our
  notes on related work.
* **What tuning achieves.** Against GDSF the control saves 2.5%. The program has 0.5% fewer misses than the control here [0.2, 1.0], 1.0% fewer in the
  second test [0.6, 1.4], 1.4% fewer in the third [1.1, 1.8] and 2.3% fewer in the fourth [1.8, 2.8].
* **The condition on bytes says little**, because GDSF is weak there: on the same average 10 of the 17 established policies miss fewer bytes in the main study
  and 15 in the extension. The program fits a cache where every miss costs the same, not one that has to save traffic. With GDSP as the opponent it would just
  miss this condition: 1.2 points above.
* **Where it does not help.** On the five logs of Meta's storage it has 0.5% more misses than GDSF (but [these logs say little](docs/DATA.md)). On Meta CDN it
  gains only 0.8 to 1.1%, and over all four sources of the first test 2.0%. And its lead over S3-FIFO and ARC comes from the sizes; without them S3-FIFO is better.
* **Predictions.** Of 81 statements committed before the tests and replays 69 came true: 5 of 8 for the first tests ([main study](docs/PREREGISTRATION.md),
  [extension](docs/EXTENSION.md)), all 23 for the [second test and the larger samples](docs/FOLLOWUP.md) (one only because of a fault in the logs), 12 of 13 for
  the [third test](docs/THIRD_TEST.md), 23 of 28 for the [fourth](docs/FOURTH_TEST.md) and 6 of 9 for the [smaller model](docs/SMALLER_MODEL.md). Four of the
  five misses in the fourth had expected a smaller lead. Not counted are expectations that stand only in the scripts of later checks. Some of these failed as
  well, two of six for the [larger caches](docs/RESULTS.md#larger-caches) for example.
* **Other assumptions.** The program also stays ahead with caches of 0.3 and 30% instead of 1 to 10%, with free bookkeeping and with other ways to read the Twitter
  logs, by 1.8 to 3.3% ([tables](docs/RESULTS.md#do-the-results-hold-up)). On Twitter, where objects are small, the price of its memory matters: with 20 instead of 8
  bytes for every evicted object its lead there shrinks from 3.3 to 1.3% in the first test, where it is no longer certain, and from 3.0 to 1.7% in the second
  (0.04 to 3.4%). Over the 29 clusters of both tests it is still 1.6% (0.2 to 3.0%). On disks nothing changes.

![Miss ratio by cache size](results/extension/figures/miss-ratio-curves-corrected.png)

*Extension; lower is better. Meta CDN corrected ([as tested](results/extension/figures/miss-ratio-curves.png)). [The same for the main
study](results/development/figures/miss-ratio-curves.png).*

## Question 2: LLM-guided search against ordinary evolution

One finalist per run, scored on Twitter clusters that no search had seen. Textbook genetic programming swaps parts of two rules or replaces
one part at random; the mixed form has four more kinds of change. Random search draws every rule anew.

| method, 32 attempts per run | runs | search clusters | validation clusters | **test clusters** | misses of the first model's guided runs against it, test clusters |
|---|---:|---:|---:|---:|---|
| LLM-guided | 20 | 39.58 | 56.20 | **38.63** | |
| LLM without feedback | 20 | 39.78 | 55.82 | **38.47** | 0.4% more [-0.2, 0.9], negligible |
| genetic programming, textbook | 40 | 41.22 | 59.95 | **41.91** | 8.1% fewer [5.7, 10.7], 20 of 20 pairs |
| genetic programming, mixed | 40 | 41.21 | 59.52 | **41.57** | 7.1% fewer [5.2, 9.2], 20 of 20 pairs |
| random search | 40 | 42.46 | 60.42 | **42.47** | 7.7% fewer [5.3, 10.3], 20 of 20 pairs |
| *only the first 8 attempts of the LLM-guided runs* | 20 | 39.84 | 55.80 | **38.52** | 0.1% more [-0.5, 0.6], negligible |
| *those 8, then 24 by genetic programming* | 20 | 39.83 | 55.77 | **38.52** | 0.1% more [-0.4, 0.7], negligible |
| *smaller model, LLM-guided* | 20 | 39.79 | 55.96 | **38.57** | 0.1% more [-0.4, 0.6], negligible |
| *smaller model without feedback* | 20 | 39.99 | 56.24 | **38.98** | 0.6% fewer [0.0, 1.3], negligible |

Median miss ratios in percent. Compare within a column only, because the clusters differ. The first column is the best rule of a run, the next two its finalist.
The last compares averages over runs 1 to 20, run 1 against run 1 and so on; its intervals cover the choice of runs and of clusters. Differences below 1% count
as negligible. The first two rows in italics were added to the plan after the model's runs, but before the test, those of the [smaller
model](docs/SMALLER_MODEL.md) after all tests. GDSF has 38.32 on the test clusters; only two of the 20 guided finalists beat it.

![Best rule by number of attempts](results/development/figures/search-progress.png)

*Lower is better. GP is genetic programming, development traffic the nine search clusters.*

* **Where the lead comes from.** The published formula of LRU-SP already accounts for 87 to 90% of it, and with constants tuned in 40 plain attempts for all of
  it. On unseen clusters attempts 9 to 32 add nothing for this model, no matter whether it or genetic programming makes them. The smaller one saves 1.2% with
  them if it gets feedback.
* **What it costs.** A guided run costs $0.46 for our prompts and the answers, and $1.43 with the instructions that the software around the model adds. If an
  hour on a processor core costs 4 cents, genetic programming could test 9,000 to 10,000 more rules even for $0.46. We gave three runs 1,600, and that closed
  about three quarters of the gap.

## What did the search discover?

Nothing new that matters. The rule of the main study is LRU-SP with two known refinements: a first request counts only a tenth, and old hits fade
([formula](docs/RESULTS.md#main-study-lru-sp-from-2000-with-two-known-refinements)). The program of the extension is GDSF with a head start for objects that were
evicted too early. Only the fine grading of this head start was not found elsewhere, and it brings nothing measurable. The program:

```
hit          count += 1
admission    count = 0, or if the object is still remembered:  old count / 2 + 6 / (1 + x), rounded down
after both   value = L + credit(count) / (size + 40)
need room    evict the object with the lowest value;  L = that value;  remember the object's count and the time

credit(count) = 0.5 if count = 0, otherwise 1 + 25 * count / (count + 25)
x             = about how many more credits would have kept the object in the cache until now
              = requests since its eviction * (L / all requests so far) * (size + 40)
```

It remembers 1.5 evicted objects for every object in the cache, at 8 bytes each.

| part of the program | misses saved against the program without it, %: first test, 40 systems | third test, 104 systems | status |
|---|---:|---:|---|
| the clock `L` | 22.7 [15.6, 29.5] | 14.8 [11.5, 18.3] | GDSF, 1998 |
| the size | 6.9 [4.7, 9.8] | 8.6 [7.2, 10.1] | GDSF, 1998 |
| hits and the memory of evicted objects | 7.6 [6.0, 9.4] | 5.8 [4.8, 6.9] | GDSF, 1998, and GDSP, 2000 |
| memory of evicted objects alone | 1.8 [1.2, 2.4] | 3.3 [2.7, 4.1] | GDSP, 2000 |
| first request counts half, not in full | 1.1 [0.7, 1.5] | 0.9 [0.7, 1.1] | GDSP, 2000, where it counts a third |
| limited credit | 0.2 [-0.3, 0.7] | 0.3 [0.1, 0.5] | published, for example RIPQ, 2015 |
| bonus only if the object was evicted just too early, instead of one for everyone | 1.0 [0.6, 1.5] | 1.4 [1.0, 1.8] | published as a yes or no: a [filter for processor caches](https://doi.org/10.1145/2370816.2370868) (2012), [Linux](https://lkml.rescloud.iu.edu/1308.0/03313.html) (2013) |
| the same graded by `x`, instead of yes or no | 0.07 [-0.05, 0.19] | -0.02 [-0.16, 0.12] | not found in two searches through papers, patents and code, but no better than yes or no |

So the most that can be claimed is a new combination of known parts ([docs/RELATED_WORK.md](docs/RELATED_WORK.md), section 6). The rows overlap, so they do not
add up. They were measured on the test traffic after the test; they explain and decide nothing.

[PolicySmith](https://arxiv.org/abs/2510.08803) (2025), the closest earlier project, lets a language model write a new rule for every log and cache size. The one
rule that its paper prints does badly on Twitter. On disks it depends on the writes: on 57 logs of the third test it has 7.2% more misses than GDSF, but 3.6% fewer
if only the reads are replayed. There it is about as good as our program. We had not planned this comparison ([details](docs/RESULTS.md#policysmith)).

**What a GDSF cache could adopt.** Use `value = L + min(count + 0.5, 16) / (size + 40)`; `count` is 0 for a new object. Remember the key and the count of one
evicted object per object in the cache. Let an object that returns start with half its old count plus 2, rounded down. This is the control of the extension. It
saves 2.3% in the first two tests together [1.8, 2.9], 2.7% in the third [2.2, 3.4] and 3.2% in the fourth [2.6, 3.9], and wins on 248 of 267 systems; at worst
it has 6.3% more misses. (If writes share the cache and only missed reads count, 40% more on one volume, Tencent 4851.) It takes 1.23 times the CPU time of
GDSF, the full program 1.21 in the same measurement. All this assumes 8 bytes for every remembered object, three of them for the key. With the whole key, 20
bytes, the gain on the 29 Twitter clusters falls from 2.6 to 1.6% [0.5, 2.8]; on disks nothing changes.

## Two short sequences

Extension against GDSF. Each cache pays 64 bytes for itself and 40 bytes per object. (The program pays 8 more for every evicted object it remembers.) The tables
show what both caches hold when their decisions differ for the first time. Values are given times one million; GDSF's is `(hits + 1) / size`, because the first
request counts, too.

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
[examples](results/extension/examples.md). The same for the main study's rule: [examples](results/development/examples.md).

## CPU time, latency and memory

C++ caches that do the bookkeeping but store no objects, one pinned core, five repeats, Twitter test clusters at their middle cache size. First number: the 19
clusters of the main study, second number: the 10 of the extension.

| policy | CPU time per request, GDSF = 1 | latency, 99th percentile, ns | 99.9th, ns | bookkeeping per object, bytes |
|---|---:|---:|---:|---:|
| LRU | 0.53 / 0.57 | 126 / 143 | 242 / 295 | 28 |
| S3-FIFO | 0.79 / 0.82 | 206 / 266 | 434 / 677 | 32 |
| GDSF | 1 / 1 (46 / 48 ns) | 323 / 400 | 710 / 943 | 40 |
| frozen rule of the main study | 1.08 / 1.07 | 451 / 554 | 1,223 / 1,418 | 32 |
| frozen program of the extension | - / **1.20** | - / 465 | - / 1,123 | 52, of which 12 for evicted objects |

* On individual clusters the program takes 1.12 to 1.30 times the CPU time of GDSF, on 2 of the 10 more than the permitted 1.25. On the 30 CloudPhysics
  machines, which the plan did not ask for, it takes [1.22 times as much](results/extension/native-reserve-cloudphysics-variants.md), on 7 of them more than 1.25.
* The timed caches reserve room for the largest number of objects they ever hold. That takes all of them over the budget, GDSF and our policies by up to 18%,
  others by up to 23%. In a second version that pays for its tables from the start GDSF and our policies stay within it; there the program keeps its lead to within
  0.1% and takes 1.2 times the CPU time of GDSF.

All numbers: [main study](results/development/native-test.md), [extension](results/extension/native-reserve.md), [cost of the search
runs](docs/RESULTS.md#cost-of-a-search-run).

## Limits

* **Traffic.** The search clusters and all 29 Twitter test clusters come from one company and one week in 2020. The logs hold a tenth of the keys, and at most
  five million requests of each are used, so the Twitter caches are small. All other systems that count are disks, where an object is an address with the length
  of its first request; of web, photo and video caches there are only eight logs. The logs are public: "unseen" means that no search here used them. The model
  may have met results about them in its training.
* **Replay.** Deletes and expiry are left out, and time is counted in requests. Writes are left out for Twitter, for Meta key-value and in the fourth test;
  everywhere else they count like reads ([docs/DATA.md](docs/DATA.md)).
* **Two models of one maker.** Twenty runs show how repeatable a model with this prompt is. They are not 20 independent discoveries. With feedback both models
  end near the 38.45% that LRU-SP reaches with two tuned constants, so the end results may hide how different they are.
* **Not quite equal conditions.** The model also learns what the search traffic looks like, sees wrong evictions, and may build on all earlier rules. Genetic
  programming gets only scores, takes parents from the four best rules, and wastes 8 of its 32 attempts on rules that decide like earlier ones. The assignment
  asked for the same choice of parents and a common limit on tokens; what we did instead and why: [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md).
* **Intervals** are a little too narrow. In a [simulation without any true advantage](results/interval-check.md) 3.0 to 3.5% of them lie wholly on the side of
  an advantage; 2.5% would be right. And they treat all disks as independent, but some [belong together](docs/RESULTS.md#disks-that-belong-together): if whole
  families of disks are drawn, the program's lead over GDSF is 3.0 to 4.9% in the third test and 4.2 to 6.5% in the fourth.

## AI-generated work and human checks

* Everything here was made by an AI: the plan, the simulators, the tests, the analysis, this text and all evolved rules. A person wrote the
  assignment. **No person has checked any of it.**
* The AI that carried out the project wrote the rules of one run per study itself: run 1 of the guided runs in the pilot, the runs called `session` in
  the other two studies. All other rules of the language model come from 308 separate calls of the same model, those of the smaller model from 160 calls.
* Each call saw the stored prompt and about 60,000 tokens that the software around the model adds; that text is not stored here. The calls could have read files;
  the transcripts show that none did. One round of the extension also carried the user's request ([docs/EXTENSION.md](docs/EXTENSION.md)).
* What stands in for human checks: second simulators written from the text of the documents alone, one of which repeats all four tests exactly for the program,
  its control and three known policies; a reviewer's own converter and simulator, which give the same reads and misses for the fourth test; comparisons with
  [libCacheSim](https://github.com/cacheMon/libCacheSim), sequences that can be checked by hand, a second analysis program that recomputes the verdicts from the
  raw counts, and AI reviewers who tried to refute code, plan and claims ([docs/REFERENCE_CHECKS.md](docs/REFERENCE_CHECKS.md)). They found real errors, also in
  earlier versions of this text. But all of them were instances of the same model as the author, so they may share its blind spots. Only libCacheSim is
  independent.
* The environment in which the work was done forbids naming the model in files; the last lines of the commit messages name the first one. Its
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

* `make pilot` repeats the pilot in about 2 minutes: random search and genetic programming run again, the stored rules of the model are replayed, and every number is
  compared with the stored one.
* `make finalists` downloads the test traffic, replays the frozen finalists, compares every count with the stored ones and rebuilds the reports. It
  streams about 7.5 GB, needs 4 GB of disk and about 4 hours on four cores.
* After that, every other report can be repeated with the command in its first lines; the third test, the fourth and the checks under other assumptions first
  need `python -m rq2.prepare third`, `python -m rq2.fourth prepare` (streams about 80 GB, needs 22 GB of disk), `python scripts/reviewers_draw.py prepare` and
  `python -m rq2.prepare sensitivity`.
* `python -m rq2.prepare development` and `python -m rq2.search gp-mixed 1 40` repeat a search on real traffic.
* Random seeds: the number of the run in the searches, 101 for validation, 201 to 205 for the tests (in the last two only 201). How logs become traces:
  [docs/DATA.md](docs/DATA.md).

## Files

| path | content |
|---|---|
| `docs/` | assignment, plans with later changes, results in detail, simulator specification, memory accounting, data, related work, checks |
| `src/` | the simulators, the converter and the native caches (C++) |
| `rq2/` | rule language, searches, prompts, selection, tests, statistics, reports (Python) |
| `tests/`, `scripts/` | tests; one-off checks |
| `data/` | splits, file identities, checksums and budgets of every trace, number of model calls |
| `frozen/` | the finalists, committed before the test |
| `results/<study>/` | `pilot`, `development` (the main study), `smaller` (its runs with a smaller model), `extension`, `followup` (second test), `third`, `fourth`: reports with all tables and figures |
| `results/cache-sizes/`, `results/*.md` | larger caches, disks that belong together, and other single checks |
| `results/<study>/<method>/run-*.json` | every attempt: rule, parents, reason, prediction, raw counts, tokens; prompts next to them |
| `results/<study>/test/`, `raw/` | raw counts of the one test and of later replays |
