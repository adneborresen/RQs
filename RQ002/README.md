# RQ002: Can an LLM evolve a better cache eviction algorithm?

A language model proposes rules that decide which object a full cache throws out. A simulator scores
them on real request logs. The best rule is frozen and then has to work alone, on systems nobody
looked at before. The [assignment](docs/BRIEF.md) calls this project RQ006; in this repository it is RQ002.

> **Status, 2026-12-22: in progress.** The searches on real traffic are still running. No test traffic has been
> downloaded, so neither question has an answer yet. Finished so far: the simulators and their checks, the plan, the
> [synthetic pilot](results/pilot/report.md) and all proposals of the language model.

The two questions:

1. Can one frozen policy reduce cache misses on traffic from systems it has never seen, with the same memory as its competitors?
2. Given the same number of attempts, does LLM-guided evolution find better policies than ordinary evolutionary search?

## What was done

| study | what evolves | search traffic | test traffic, opened once |
|---|---|---|---|
| Pilot | a score for eight sampled residents, at most 31 nodes | 6 synthetic patterns | the same patterns, other seeds |
| Main study | the same | 9 Twitter cache clusters | 22 other Twitter clusters; 30 CloudPhysics machines; 3 Wikimedia and 3 Meta key-value traces |
| Extension | a priority for all residents, a start value for new ones, a memory of evicted ones | the same 9 clusters | 12 further Twitter clusters, 30 further CloudPhysics machines, 3 Meta CDN and 2 Tencent photo traces |

* Every search starts from the same eight simple rules and gets 32 attempts. Duplicates and invalid rules count.
* The best three rules of a run go to nine validation clusters, and the best of those is the run's finalist.
* All policies get the same memory: 1, 5 and 10% of the bytes seen in the first tenth of a trace, with every
  byte of metadata charged ([docs/MEMORY.md](docs/MEMORY.md)).
* Splits, metric and decision rules were committed before the first search on real traffic
  ([docs/PREREGISTRATION.md](docs/PREREGISTRATION.md), [docs/EXTENSION.md](docs/EXTENSION.md)). Later changes are listed there with their reasons.
  The finalists are committed before the test traffic is downloaded, and the test runs once.

## AI-generated work and human checks

* Everything here was made by an AI: the plan, the simulators, the tests, the analysis, this text and all
  evolved rules. A person wrote the assignment. **No person has checked any of it.**
* The session that conducted the project wrote the rules of the `session` arms. The rules of all other
  language-model arms come from 308 separate calls of the same model. Each saw only the stored prompt
  (one round of the extension also carried the user's request, see [docs/EXTENSION.md](docs/EXTENSION.md)).
* What stands in for human checks: a second simulator written from the text of the specification alone,
  comparisons with [libCacheSim](https://github.com/cacheMon/libCacheSim), the assignment's sequences that can be checked by
  hand, and three rounds of AI reviewers who tried to refute code, plan and claims
  ([docs/REFERENCE_CHECKS.md](docs/REFERENCE_CHECKS.md)). They found real errors. All were repaired, and those that
  touched the plan are listed at its end.
* The environment forbids naming the model in files. Its proposals can be replayed from the archives, but not repeated.

## Reproduce

Linux on x86-64, g++ 13 and zstd are needed (`apt install g++ make libzstd-dev`), and a few GB of disk for the converted
traces. No command calls a model.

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

* `make pilot` repeats the pilot with all its searches in about two minutes and compares every number with the stored ones.
* `make finalists` will download the test traffic, replay the frozen finalists and compare every count with the stored ones. It
  works once the finalists are frozen.
* `python -m rq2.prepare development` and `python -m rq2.search gp-mixed 1 40` repeat a search on real traffic.
  `python -m rq2.replay results/development/*/run-*.json` scores the archives again.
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
| `results/<study>/<method>/run-*.json` | every attempt: rule, parents, reason, prediction, raw counts, tokens; prompts next to them |
| `results/<study>/test/` | raw counts of the one test |
| `results/<study>/report.md` | all tables and figures |
