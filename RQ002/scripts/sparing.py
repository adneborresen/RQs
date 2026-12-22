"""What did eight guided finalists gain from sparing new objects for a fixed time?

    python scripts/sparing.py

Eight of the 20 finalists of the LLM-guided runs spare an object without hits for its first 1,000 to 3,000
requests. The plan predicted, before any test trace was downloaded, that these eight do worse on
test traffic, and they do. That alone does not show that this term is the reason. Here only this term is
replaced by the value it takes later on, and both versions are replayed on the development replays of
the run itself, on the validation clusters and on the Twitter test clusters.

Written after the test had been opened. It explains a result and decides nothing.
Writes results/development/sparing.md.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, final, report, search, select, stats, suite as suites  # noqa: E402

# Run: the term, and what stands in its place without it.
TERMS = {2: ("max(0.4, min(1.5, 1300 / age))", "0.4"), 3: ("if(age < 1500, 0.05, 0.01)", "0.01"), 7: ("if(age < 3000, 0.7, 0.3)", "0.3"),
         14: ("if(age < 1300, 0.8, 0.25)", "0.25"), 16: (" + (age < 1300) * age / 1000", ""), 17: ("min(4, 1 + age / 2000)", "4"),
         18: (" + (age < 1400)", ""), 20: ("if(age > 1500, 4, 2)", "4")}


def main() -> None:
    engine.build()
    runs = json.loads(select.frozen_path("development").read_text())["runs"]["llm-guided"]
    pairs = {}
    for run, (term, instead) in TERMS.items():
        rule = runs[str(run)]["rule"]
        assert rule.count(term) == 1, (run, rule)
        pairs[run] = [engine.rule(rule), engine.rule(rule.replace(term, instead))]
    sets = {"development": (suites.twitter("development", limit=search.DEVELOPMENT_READS), lambda run: run),
            "validation": (suites.twitter("validation"), lambda run: select.VALIDATION_SEED),
            "test": (suites.twitter("test"), lambda run: final.SEEDS[0])}
    change, by_cluster, typical = {}, {}, {}
    for name, (suite, seed) in sets.items():
        scores = [[x.by_trace("omr") for x in suite.measure(pair, seed(run))] for run, pair in pairs.items()]
        omr = np.array([[list(x.values()) for x in pair] for pair in scores])  # runs, with and without the term, clusters
        for run, x in zip(pairs, omr):  # with the term these are the stored scores
            if name != "test":
                assert abs(x[0].mean() - runs[str(run)][name]) < 1e-9, (name, run)
        change[name] = omr[:, 1].mean(axis=1) / omr[:, 0].mean(axis=1) - 1
        typical[name] = dict(sorted(zip(scores[0][0], np.median(omr[:, 1] / omr[:, 0] - 1, axis=0)), key=lambda x: -x[1]))
        by_cluster[name] = stats.improvement({"clusters": omr[:, 0].mean(axis=0)}, {"clusters": omr[:, 1].mean(axis=0)})
    show = lambda x: f"{100 * x:+.2f}"  # noqa: E731
    rows = [[str(run), f"`{term.removeprefix(' + ')}`", f"`{instead or 0}`", *(show(change[n][i]) for n in sets)] for i, (run, (term, instead)) in enumerate(TERMS.items())]
    rows.append(["median", "", "", *(show(np.median(change[n])) for n in sets)])
    rows.append(["all eight, 95% interval over clusters", "", "",
                 *(f"[{show(1 / (1 - by_cluster[n].low) - 1)}, {show(1 / (1 - by_cluster[n].high) - 1)}]" for n in sets)])
    text = ["# Eight finalists without the fixed time during which they spare new objects", "",
            "Written by `python scripts/sparing.py` after the test had been opened. It explains a result and decides nothing.", "",
            "Each row takes one finalist of the LLM-guided runs and replaces a single term by the value it has later on. The numbers",
            "are the change in misses, in percent: positive where the term had saved misses, negative where it had cost some.", "",
            report.table(["run", "term", "instead", "development", "validation", "test"], rows, "lllrrr"), "",
            "Cluster by cluster, median of the eight rules:", "",
            report.table(["traffic", "clusters", "term saves at least 1%", "term costs at least 1%", "largest saving"],
                         [[n, len(x), sum(v >= 0.01 for v in x.values()), sum(v <= -0.01 for v in x.values()),
                           "{}: {}".format(*(f(v) for f, v in zip((str, show), next(iter(x.items())))))] for n, x in typical.items()], "lrrrl"), ""]
    out = engine.ROOT / "results" / "development" / "sparing.md"
    out.write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
