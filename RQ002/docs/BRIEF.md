# RQ006 — Can an LLM evolve a better cache eviction algorithm?

## Assignment for Claude Code

Run a reproducible experiment in `RQ006/`. Give an LLM a cache simulator, a population of eviction rules and feedback about where each rule fails. Let it propose changes, combine promising ideas and compete against established algorithms. The LLM works offline. The winning policy must run on its own on every request.

**Can one frozen policy reduce cache misses on traffic from systems it has never seen, using the same amount of memory as its competitors?**

Answer a second question independently. Given the same number of attempts, does LLM-guided evolution find better policies than ordinary evolutionary search? A great policy and a useful search method are two separate findings.

## Start with a decision you can check by hand

A cache holds two equally sized objects. It receives `A B A C`. When C arrives, A was used most recently and B arrived most recently. Least Recently Used (LRU) evicts B. First In, First Out (FIFO) evicts A. Which one made the right call?

| Full request sequence | LRU misses | FIFO misses | Better choice when C arrived |
|---|---:|---:|---|
| `A B A C A B` | 4 | 5 | Evict B |
| `A B A C B A` | 5 | 4 | Evict A |

Turn both rows into tests. Start empty, admit every miss and count all requests. For every online policy, replay the same prefix with a fixed random seed and many different endings. Its decisions through C must stay identical. A policy that always anticipates the ending deserves a careful look at the simulator.

Also test a four-byte cache with `A=3`, `B=1` and `C=2` bytes. On `A B A C A`, LRU must evict both B and A to fit C. It misses 4 of 5 requests and 9 of 12 requested bytes. Ignore metadata only for these hand checks.

## The smallest useful experiment

1. **Build the evaluator first.** Simulate a read-only object cache. Start with FIFO, LRU, Least Frequently Used (LFU) and a random victim. Fix tie breaking. Admit every object that fits in an empty cache, count oversized requests as misses and bypass them. Evict until the incoming object fits. Check capacity and membership after every operation. Keep experiments with selective admission separate.
2. **Generate difficult traffic.** Start with 20,000 requests per trace, a 64 KiB cache and 1 KiB objects. Try a 32-object hot set, a hot set interrupted by a one-time scan, repeated bursts, a sudden popularity reversal and a loop over 65 objects. In a separate trace, mix 128-byte and 8 KiB objects. Use separate seeds for development, validation and testing. A rule that remembers popular objects forever should struggle when yesterday’s favorites disappear.
3. **Define what can evolve.** On each eviction, sample eight distinct residents uniformly, or all residents if fewer remain. Evict the one with the highest score. Let a rule combine time since last hit or insertion, residence time, hit count, object size and the gap between the last two accesses. Define defaults for missing history. Use a small expression language with arithmetic, safe division, comparisons, minimum, maximum and conditionals. Cap expressions at 31 nodes. The evaluator owns sampling, state updates and scoring.
4. **Run the first search.** Start with eight simple rules, including oldest first, least frequent first and largest first. Rank them by mean object miss ratio on development traffic. Keep the best four distinct rules and generate eight children per round for four rounds. Reselect parents from the full archive after each round. Ask the LLM to explain a failure, propose a mutation or crossover and predict which traffic pattern should improve. Give it the actual results in the next round. Save all 40 proposals, including failures.

For the pilot, Claude Code can propose each batch directly and save it as structured data. Keep the simulator and tests outside the editable policy definition. Save the prompt, model identifier, parent IDs, proposed rule, prediction, measured results and cost. Replaying saved rules must require no model calls.

## Did the LLM help?

Give each method the same eight starting rules, 32 additional attempts, expression language, development traces and evaluation budget. Use identical parent selection in both evolutionary methods. Count duplicate, invalid and timed-out proposals against the budget. Match the model and token allowance across both LLM methods.

| Method | How it proposes new rules |
|---|---|
| Random search | Sample valid expressions independently. |
| Genetic programming | Select parents by measured performance and apply random subtree mutation or crossover. |
| LLM without feedback | Generate all proposals before revealing any scores. |
| LLM-guided evolution | Use parent rules, scores and failure cases to design each successive batch. |

Plot the best development score after each attempt. Advance the top three distinct rules per method to validation and freeze the validation winner. For the larger study, repeat with at least five independent search seeds. Compare LLM-guided evolution directly with genetic programming on the same held-out traffic for each run. Report the paired differences, win count, compute time, tokens and cost. Keep variation across searches separate from uncertainty across traffic sources.

## Test on real traffic

Use [libCacheSim](https://github.com/cacheMon/libCacheSim) for reference implementations and the [cacheMon trace collection](https://github.com/cacheMon/cache_dataset) for public workloads. Cross-check the simulator on identical traces and capacity settings before scaling up.

- **Separate systems.** Allocate entire Twitter cache clusters to development, validation and test sets. Reserve a different source, such as Wikimedia CDN 2019, for a transfer test. Keep all windows from one cluster together. Record trace IDs, checksums, preprocessing, request limits and split assignments before searching. If real traces are unavailable, report the synthetic pilot and leave transfer open.
- **Protect the future.** Remove `next_access_vtime` from `oracleGeneral` records before replay. Give policies opaque keys and access only to current and past information. Preserve request order. Document how operations, changes in size and expiry are handled. State which production behavior the read-only replay omits.
- **Match resources.** Warm up on the first 10% of each trace. Set three total memory budgets at 1%, 5% and 10% of the unique object bytes in that prefix. Score the remainder. Charge payloads, indexes, counters, queues, sampling structures and records of evicted keys against the same budget. Publish the byte accounting and verify peak usage for finalists.
- **Raise the bar.** Add ARC, [SIEVE](https://www.usenix.org/publications/loginonline/sieve-cache-eviction-can-be-simple-effective-and-scalable), [S3-FIFO](https://www.cs.cmu.edu/~rvinayak/papers/s3-fifo-sosp-2023-fifo-queues-are-all-you-need-for-cache-eviction.pdf) and a size-aware policy such as GDSF. Include LRU over the same eight sampled residents to isolate the effect of the learned score. Keep full LRU as a separate baseline.

## What counts as a win?

Before search, commit the splits, budgets, metrics and decision rule. Select the strongest established baseline and one overall LLM-evolved candidate across runs by validation score. Use one configuration per policy across workloads. Freeze all finalists and the comparator before opening the test results. Report every baseline, including any that outperform the selected comparator on test.

The primary metric is **object miss ratio**, missed requests divided by measured requests. Average equally across capacities within each trace, then traces within each source, then sources. Compute relative improvement as `1 − candidate ratio / baseline ratio`. Going from 20% to 18% means 10% fewer misses, a drop of two percentage points.

Use **10% fewer misses** as a stretch goal. For a practical win over the selected baseline, require all three conditions below.

- The paired 95% interval for relative improvement lies above zero. Resample whole independent clusters within sources, keeping all capacities paired. With too few independent clusters, report descriptive results and leave the claim open.
- The overall byte miss ratio, missed bytes divided by requested bytes, rises by at most one percentage point. No source’s object miss ratio rises by more than two percentage points.
- The finalist stays within the memory budget and uses at most 25% more CPU time per request. Benchmark comparable native implementations on the same hardware, report repeated timings and include tail latency. Mark the performance claim unverified if only interpreter timings are available.

## What did the search discover?

Simplify the winning rule into pseudocode. Remove each term in turn and measure what breaks. Compare it with published heuristics and [PolicySmith](https://arxiv.org/abs/2510.08803). Identify any rediscovery, parameter tuning or genuinely different mechanism. If the score language proves limiting, run a separate experiment that allows changes to queue promotion and counter aging. Use fresh test traffic for that extension.

## Return

- A README naming the AI-generated work, human checks, strongest result, worst regression and remaining uncertainty. Answer both research questions even if every evolved rule loses.
- One short request sequence where the finalist saves a miss and one where it makes a worse decision. Show the cache contents at the decisive step and explain why the rule chose that victim.
- A policy leaderboard, miss-ratio curves by capacity, a search-progress plot and a table of CPU and memory costs. Separate synthetic, held-out cluster and transfer results.
- Reproducible code, tests, pinned dependencies, trace preparation instructions, seeds, candidate history and raw scores. Provide one command to rerun the pilot and one to evaluate the frozen finalists.
