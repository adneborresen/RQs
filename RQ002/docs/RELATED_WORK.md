# Related work

Collected before the main search by three AI agents that read the papers, in some cases also
the released code and data (PolicySmith, Vulcan, Evolve, libCacheSim). Sections 6 and 7 were added by two more during the extension, and by
one that searched again after the test. Statements marked *(abstract)* rest on
an abstract or a bibliography entry. No person has checked these notes.

The AI that carried out the project had read sections 1 to 5 before it wrote its first rule, and with them the rule that the PolicySmith
paper prints and two more from its archive. All three give objects that return after an eviction a bonus. The separate model calls saw none of this,
only the prompts stored with their answers.

## 1. Scores that were already published

The idea of expressing many eviction algorithms as one priority function over a few sampled
residents is not new: [Ditto](https://arxiv.org/pdf/2309.10239) runs twelve algorithms that
way, over size, insertion time, last access and frequency.

A rule found by search is a **rediscovery** if it orders candidates like a row of this table,
and **tuning** if it differs only in constants or exponents. `f` stands for `hits + 1`.

| algorithm | published rule | in our language (highest is evicted) |
|---|---|---|
| [Hyperbolic](https://www.cs.princeton.edu/~mfreed/docs/hyperbolic-atc17.pdf) | evict min f / time in cache | `res / f` |
| HC-Size, same paper | divide by size as well | `size * res / f` |
| Size-adjusted LRU, PSS ([survey](https://www.comp.nus.edu.sg/~cs6203/guidelines/topic4/cache/survey-web-cache.pdf)) | evict max size × idle time | `size * age` |
| [LRU-SP](https://www.is.kyusan-u.ac.jp/~chengk/pub/papers/compsac00_A07-07.pdf) | evict max size × idle time / references | `size * age / f` |
| [Streaming proxy](https://xiaodongzhang1911.github.io/Zhang-papers/TR-03-4.pdf) (Chen et al. 2003), without durations | evict min rate × min(1, mean gap / idle time) / size | `size * (res - age) / min(f, (res - age) / age)` |
| [Patent US 9,355,043](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9355043) (Sadok et al., filed 2011), claim 3 | evict min references / idle time × min(1, mean gap / idle time) | `age / min(f, (res - age) / age)` |
| MIX (survey) | latency^0.1 × f / (idle time × size) | `size * age / f` when all latencies are equal |
| [GDSF](https://eclass-b.uoa.gr/modules/document/file.php/D245/2015/HPL-98-69R1_GDS.pdf) | evict min L + f / size, L = last evicted priority | about `age - k * f / size` if L grows steadily; the exact policy needs a global clock |
| [LHD](https://www.usenix.org/system/files/conference/nsdi18/nsdi18-beckmann.pdf) | evict min hit probability / (size × expected remaining lifetime) | `size * g(age, gap)` with a learned g |
| [LRU-2](https://pages.cs.wisc.edu/~yxy/cs764-f20/papers/LRU-k.pdf) | evict the oldest second-to-last access | `age + gap`, infinite before the first hit; history of evicted objects is lost |
| [LRFU](https://www.openu.ac.il/home/wiseman/2os/lru/lrfu.pdf) | exponentially decayed reference counts | about `age - k * log(f)` |
| [Redis](https://redis.io/docs/latest/develop/reference/eviction/) | idle time, or a decaying counter, over 5 samples | `age` |
| [GL-Cache](https://www.usenix.org/system/files/fast23-yang.pdf), [Segcache](https://www.usenix.org/system/files/nsdi21-yang.pdf) | group utility 1 / (size × age); frequency / size | `size * age`; `size / f` |

The two rows with `mean gap / idle time` were found only after the searches, see section 7. Before, this page said that
no published formula combines size with a ratio of idle time and reuse gap. That was wrong.

Two warnings from this literature shaped the study:

* GDSF ranks all residents, and LHD's authors report that sampled versions of it have not
  converged at 128 samples. A GDSF on eight samples would be a strawman, so ours uses a heap.
* The S3-FIFO and SIEVE papers ignore object sizes. With sizes counted, GDSF had fewer object
  misses than both on [103 block traces](https://arxiv.org/pdf/2612.15939) and
  [30 mixed traces](https://arxiv.org/pdf/2605.01055), while S3-FIFO had fewer byte misses.
  On Twitter traffic GDSF and S3-FIFO tied in the second study; on twelve volumes of Alibaba and
  Tencent GDSF missed 44.4% and S3-FIFO 48.0% (added after all tests).

## 2. Cache policies written by language models

**[PolicySmith](https://arxiv.org/abs/2510.08803)** (HotNets 2025) is the direct predecessor.

| | PolicySmith | this study |
|---|---|---|
| what evolves | a priority function; lowest priority leaves | a score of at most 31 nodes; highest of 8 samples leaves |
| data structure | priority queue over all residents, updated on access | dense array, no queue |
| inputs | count, last access, insertion time, size, percentiles over the cache, history of evicted objects | idle time, residence time, hits, size, last gap |
| budget | about 500 candidates per run | 32 candidates per run |
| goal | one specialised rule per trace and cache size | one frozen rule for unseen systems |
| metadata | not charged by default | charged to the byte |
| control searches | none | random, two GP variants, no feedback |
| result | on average only GDSF was better than its best rules | see the README |

[Potemkin Policies](https://arxiv.org/abs/2612.15939) audits PolicySmith's release. It reports
that the time since last access was always zero in the harness, so the recency terms of most
evolved programs did nothing, and that the unevolved template already did about as well as
the evolved functions. It has no GP control either.

The rule that the paper prints was rebuilt and replayed here (`docs/RELATIVES.md`, `results/extension/policysmith.md`). On the log for which it
was evolved it comes within 0.2 points of the authors' run archive, and GDSF agrees to all four digits. On the CloudPhysics machines it is better than S3-FIFO and LRU
and worse than GDSF, as in the paper. On Twitter clusters it has more misses than LRU.

Others: [Vulcan](https://arxiv.org/abs/2512.25065) evolves a ranking function together with its
metadata for each workload and found evolved code that under-reported its memory.
[MetaMuse](https://arxiv.org/abs/2510.03851) compares several LLM search schemes, including
repeated sampling, and selects on the traces it reports. [Evolve](https://arxiv.org/abs/2612.26474)
rewrites whole caches; one run hid its metadata from the evaluator.
[Agentic Architect](https://arxiv.org/abs/2604.25083) works on processor caches and has the
clearest win on held-out programs. None of them includes genetic programming as a control.

Three more were found on 23 December, after all tests: [ArchAgent](https://arxiv.org/abs/2602.22425) and
[CacheForge](https://arxiv.org/abs/2610.07668) for processor caches, and [CacheCraft](https://arxiv.org/abs/2608.14555) for the
key-value cache of language models. None of them compares with a search without a language model, or with the same
model without feedback, at an equal number of attempts. CacheForge says that its gains come from the feedback loop,
but shows no run without it.

What this changed here: metadata is charged by the evaluator and cannot be declared by a
rule; the evaluator owns all state; a test checks that every feature takes the documented
value; the starting rules and all published scores are reported next to the evolved ones.

## 3. Older evolved policies

Evolving cache policies without a language model goes back to the 1990s:
[Altman 1991](https://mcgill.scholaris.ca/handle/20.500.14905/91241) *(abstract)*,
[Paterson and Livesey 1997](https://gpbib.cs.ucl.ac.uk/gp-html/Paterson_1997_ecacGP.html)
*(abstract)*, [O'Neill and Ryan 1999](https://gpbib.cs.ucl.ac.uk/gp-html/oneill_1999_AGCA.html)
*(abstract)*. [Branke, Funes and Thiele 2006](https://gpbib.cs.ucl.ac.uk/gp-html/Branke_2006_ASC.html)
*(abstract)* is the closest ancestor of our set-up: genetic programming evolves a priority for
web documents. For processor caches,
[Jiménez and Teran 2017](https://par.nsf.gov/servlets/purl/10079351) report that most of the
benefit of their feature search came from the initial random phase.

## 4. Do language models search better than genetic programming?

| study | finding |
|---|---|
| [Scheduling rules for RCPSP](https://arxiv.org/abs/2609.03754) | about 1,000 candidates each, 10 runs: LLM evolution beat GP on 5 of 5 test sets and sampling without feedback on 3 of 5. GP with 50 times more candidates was no longer significantly worse on 3 of 5. |
| [EvoDR](https://arxiv.org/abs/2601.15738) | 200 candidates, 5 runs: evolution, sampling and GP ranked in that order. |
| [SEER](https://arxiv.org/abs/2612.26359) | LLM operators inside GP raised success rates. |
| [Zhang et al. 2024](https://arxiv.org/abs/2407.10873) | feedback beat sampling on most tasks. |
| [FunSearch](https://www.nature.com/articles/s41586-023-06924-6) | removing evolution hurt; random program mutation was far worse. |
| [Gideoni et al.](https://arxiv.org/abs/2602.16805), [Tran and Hamid](https://arxiv.org/abs/2612.04951), [Oved et al.](https://arxiv.org/abs/2610.23977) | at equal cost the gain from evolution over plain sampling is small or absent. |
| [ReFrame](https://arxiv.org/abs/2505.20242), [Corrêa et al.](https://arxiv.org/abs/2503.18809) | hiding names and domain terms lowers the quality of LLM heuristics, slightly or a lot. |

From this we expected the LLM arms to beat GP at 32 attempts, a small effect of feedback, and
a contribution of prior knowledge that would need its own control. That is why the study has
a no-feedback arm, a hidden-domain arm and a GP arm with a much larger budget.

**Does the size of the model matter?** This was read on 23 December, after the [runs with a smaller model](SMALLER_MODEL.md) had been scored, and only in
part. Zhang et al. compared nine models, from small open ones to large closed ones: those with more capacity "do not necessarily lead to better performance".
In [CodeEvolve](https://arxiv.org/abs/2510.14150) an open model of 30 billion parameters surpasses the reported scores of a system with larger
models on some tasks. [Pelleriti et al. 2026](https://arxiv.org/abs/2605.20086) find that the advantage of evolution over independent sampling is "highly sensitive"
to the set-up. We found no study that asks whether a smaller model gains more from feedback than a larger one.

## 5. Statistical practice

The search run is the unit when methods are compared, and the cluster is the unit when
policies are compared ([Campelo and Wanner](https://arxiv.org/abs/1908.01720),
[Demšar](https://www.jmlr.org/papers/v7/demsar06a.html)). Five paired runs cannot reach
p < 0.05 in a two-sided signed-rank test, which is why the study uses 20 to 40. Tests are
exact, corrected with Holm's method, and reported with effect sizes
([Arcuri and Briand](https://doi.org/10.1002/stvr.1486)).

## 6. Relatives of the extension's programs

The better programs of the extension are GDSF, `H = L + f / size`, with four changes. An agent looked
for them in about 60 papers, patents and code bases, and another one searched again after the test.

| change | published | not found |
|---|---|---|
| count the first request less than a hit | [GDSP](https://www.cs.bu.edu/faculty/best/res/papers/icdcs00.pdf) (2000): 1/3 | |
| cap the count | [RIPQ](https://www.usenix.org/system/files/conference/fast15/fast15-paper-tang.pdf) (2015, section 4.3): `L + c * min(cap, f) / size`; [GDS-LC](https://www.csc.lsu.edu/~bhou/publish/tos17-gdslc.pdf) (2017); TinyLFU caps its counters | the smooth form `f * c / (f + c)` |
| remember evicted objects and let the count go on | [GDSP](https://www.cs.bu.edu/faculty/best/res/papers/icdcs00.pdf) and [GreedyDual*](https://open.bu.edu/items/bcc5800f-ce12-4518-80ee-b502bda24162) (2000); [LARA](https://arxiv.org/pdf/2611.33977) (2026) restores the count from a ghost queue | |
| extra credit for an object that was evicted just too early | As a yes or no: the [evicted-address filter](https://doi.org/10.1145/2370816.2370868) for processor caches (2012), and [Linux](https://lkml.rescloud.iu.edu/1308.0/03313.html) (2013), which counts the pages evicted since the page left and compares that with the size of the active list. Other searches with language models, both of 2026: [MOSAIC](https://arxiv.org/abs/2611.31733) (p. 25: a quick return shows that "the prior decision was almost right but too early") and [Vulcan](https://arxiv.org/abs/2512.25065v3) (listing 3). Graded by the time away: GDSP lets the old count fade by `2^(-t/T)`, LeCaR discounts by `d^t` | a credit added to the count inside GreedyDual, graded by how far the clock `L` has moved, in units of the object's own credit |

In our ablations a yes or no does as well as the graded credit (`results/extension/ablation-test.md`), so what counts in practice was
published. The graded form has a close relative, too. [LNC-R](https://www.vldb.org/conf/1996/P051.PDF) (1996) ranks by the rate over the last K
requests. For an object requested once before, with K = 2, that is the same curve `1 / (1 + x)`, with
time in place of `L`. So the most that could be claimed is a new combination of known parts.
Exponents on count and size inside GDSF are also published
([Cherkasova and Ciardo 2001](https://shiftleft.com/mirrors/www.hpl.hp.com/personal/Lucy_Cherkasova/projects/papers/taxonomy-gdfs.pdf)).

GDSP, GreedyDual* and LNC-R-W3 are tuned and replayed next to the evolved programs, see
`docs/RELATIVES.md`.

## 7. Counts that fade or are limited by the reuse gap

**Main study: a rediscovery.** Many guided runs end with a count that fades when an object stays idle for much longer
than its mean gap, for example `min(hits, 10 * (res - age) / age)`. This is `hits * min(1, 10 * mean gap / idle time)`, because
the mean gap is `(res - age) / hits`. Chen, Shen, Wee and Zhang published this factor in 2003 for streaming proxies, with 1 in
place of 10 (section 2.3, equation 2). Claim 3 of the patent by Sadok et al. multiplies it with references / idle time. Our
evolved rules are that formula times the size, as in LRU-SP, with other constants. The session that wrote this page compared both formulas
with the documents. `results/development/mechanisms.md` counts how many runs arrived there.

**The same rule without a hit count.** On unseen traffic the main study's rule does no worse if `min(hits, 3 * (res - age) / age)`
is replaced by `3 * (res - age) / age` alone, the time from admission to the last hit over the time since then
(`results/development/ablation-test.md`). The nearest relative found so far is a predictor for processor caches:
[Hu, Kaxiras and Martonosi (2002)](https://doi.org/10.1109/ISCA.2002.1003579) call a block dead once its generation has lasted twice
as long as the live time of its previous generation, where live time is the time from loading the block to its last access. It uses the live time of the generation
before, gives a yes or no, and serves prefetching. In the formula of the patent above the count cancels as well, once the limit applies: references / idle
time times (active time / references) / idle time is active time / idle time². Outside caches the ratio is used without any count:
[Accordion](https://pdos.csail.mit.edu/papers/accordion%3Ansdi05/paper.pdf) (2005, equation 5) drops entries of a routing table with a low `alive / (alive + since)`, and
[SmartTime](https://rishabhpoddar.com/publications/SmartTime.pdf) (2014, rule F5) suggests it for rules in network switches. A cache that ranks objects
this way was not found.

**Extension: a close relative.** The best guided run found `priority: max(prev, clock + (min(hits, c * gap * clock / now * size) + 2) / size)`.
The count is limited to a multiple of what the object needs to survive one more gap like its last one, so a burst earns
little. An agent looked for it in about 80 papers, patents and code bases.

| part | published | not found |
|---|---|---|
| the gap limits what a count earns | the two sources above, with the mean gap and at eviction time; a [network meter](https://www.caida.org/catalog/papers/2001_streamsflowstorrents/sft/) of 2001 drops a stream from its table once it has been idle for 20 times its mean gap; [Ma et al. 2018](https://ieeexplore.ieee.org/ielx7/6287639/8274985/08344541.pdf) multiply the count by the last gap; the first paged computer already threw out a page that was idle for longer than its last period of inactivity ([Kilburn et al. 1962](https://www.dcs.gla.ac.uk/~wpc/grcs/kilburn.pdf)) | the minimum of the count and a multiple of last gap × clock speed × size, inside GreedyDual |
| a hit never lowers the priority | [Landlord](https://arxiv.org/pdf/cs/0205033) (1998) resets the credit "to any value between its current value and cost(g)" | |

The agent could not open four older papers (WRP 2008, IATAC 2005, Phalke and Gopinath 1995, MDPP 2016), so an earlier
version may exist.
