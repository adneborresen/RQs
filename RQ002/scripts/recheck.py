"""Independent recheck of the cache study, computed from the raw miss counts.

    python recheck.py <project directory> [--json out.json]

Follows docs/PREREGISTRATION.md and docs/EXTENSION.md and shares no code with the project.
Tables and JSON file hold the same numbers, in percent. Miss ratios are exact fractions until
the end: two finalists with equally many misses are a tie, not a win by the last bit of a float.
"""

import argparse
import json
import statistics
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np

BOOTSTRAP_SEED = 8128
BOOTSTRAP_SAMPLES = 20_000

CONFIRMATORY = ("twitter", "cloudphysics")  # equal weight, whatever their numbers of traces
ENOUGH_TRACES = 10  # a source with fewer is descriptive only
MIN_READS, MAX_FIRST_TIME = 500_000, Fraction(95, 100)  # docs/DATA.md leaves out what lies beyond these
MAX_BMR_RISE = 1.0  # condition 2a, in points, average over all sources
MAX_OMR_RISE = 2.0  # condition 2b, in points, every single source
PAIRED_RUNS = range(1, 21)
MARGIN = 1.0  # question 2, in percent: a smaller difference is negligible
ALPHA = 0.05  # the plan says "significant" but names no level
LOSSES_LISTED = 8

METRICS = {"OMR": ("misses", "requests"), "BMR": ("missed_bytes", "bytes")}
STUDIES = {
    "development": {
        # The file with the Twitter clusters comes first: question 2 uses nothing else.
        "files": ("results/development/test/twitter.json", "results/development/test/transfer.json"),
        "splits": ("test", "transfer"),
        "rivals": ("gp-textbook", "gp-mixed", "llm-no-feedback", "random"),
        "claims": {"LLM-guided evolution finds better policies than GP": ("gp-textbook", "gp-mixed"),
                   "Feedback helps": ("llm-no-feedback",)}},
    "extension": {
        "files": ("results/extension/test/reserve.json",),
        "splits": ("reserve",),
        "rivals": ("gp",),
        "claims": {"The LLM searches better than GP here too": ("gp",)}},
}


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def percent(ratio):
    return float(100 * ratio)


def ratios_by_trace(entries, blocks, metric):
    """Exact ratio of every trace: mean over the sampling seeds, then over the budgets."""
    lost, asked = METRICS[metric]
    cells = {}
    for entry, block in zip(entries, blocks, strict=True):
        seeds = entry[lost].values()
        for cell, total, *counts in zip(block["suite"]["cells"], block[asked], *seeds, strict=True):
            assert all(0 <= count <= total for count in counts), f"impossible count in {cell['trace']}"
            cells.setdefault(cell["trace"], []).append(Fraction(sum(counts), len(counts) * total))
    return {trace: mean(ratios) for trace, ratios in cells.items()}


def groups_of(traces):
    """The averages the plan asks for, each as {source: its traces}."""
    sources = {}
    for trace in traces:
        sources.setdefault(trace.split("-")[0], []).append(trace)
    return {"confirmatory": {source: sources[source] for source in CONFIRMATORY},
            **{source: {source: members} for source, members in sources.items()},
            "all sources": sources}


def average(ratios, group):
    """Traces first, then sources, so a source with many traces does not weigh more."""
    return mean(mean(ratios[trace] for trace in members) for members in group.values())


def redraw(rng, n):
    """Weights of n units in every bootstrap sample: how often each one is drawn, over n."""
    return rng.multinomial(n, np.full(n, 1 / n), size=BOOTSTRAP_SAMPLES) / n


def interval(ours, theirs):
    return np.percentile(100 * (1 - ours / theirs), [2.5, 97.5]).tolist()


def question_1(candidate, comparator):
    """Does the candidate beat the comparator? Whole traces are redrawn within their source."""
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    groups, policies = groups_of(candidate["OMR"]), (candidate, comparator)
    redrawn = {source: redraw(rng, len(traces))
               @ np.array([[policy["OMR"][trace] for policy in policies] for trace in traces], dtype=float)
               for source, traces in groups["all sources"].items()}  # samples x policies
    averages = {}
    for name, group in groups.items():
        ours, theirs = (average(policy["OMR"], group) for policy in policies)
        our_bytes, their_bytes = (average(policy["BMR"], group) for policy in policies)
        gains = [comparator["OMR"][t] - candidate["OMR"][t] for traces in group.values() for t in traces]
        averages[name] = {
            "traces": len(gains), "candidate": percent(ours), "comparator": percent(theirs),
            "improvement": percent(1 - ours / theirs),
            "95% interval": interval(*mean(redrawn[source] for source in group).T),
            "won": sum(gain > 0 for gain in gains), "lost": sum(gain < 0 for gain in gains),
            "tied": gains.count(0), "OMR rise": percent(ours - theirs),
            "BMR rise": percent(our_bytes - their_bytes),
            "descriptive": min(map(len, group.values())) < ENOUGH_TRACES}
    low, bmr_rise = averages["confirmatory"]["95% interval"][0], averages["all sources"]["BMR rise"]
    omr_rise, worst = max((averages[source]["OMR rise"], source) for source in groups["all sources"])
    conditions = {
        "1: lower end of the confirmatory interval": {"value": low, "met": low > 0},
        "2a: rise of BMR over all sources": {"value": bmr_rise, "met": bmr_rise <= MAX_BMR_RISE},
        f"2b: largest rise of OMR ({worst})": {"value": omr_rise, "met": omr_rise <= MAX_OMR_RISE}}
    ratio = {trace: ours / comparator["OMR"][trace] for trace, ours in candidate["OMR"].items()}
    worst_first = sorted((trace for trace in ratio if ratio[trace] > 1), key=ratio.get, reverse=True)
    losses = {t: {"candidate": percent(candidate["OMR"][t]), "comparator": percent(comparator["OMR"][t]),
                  "improvement": percent(1 - ratio[t]),
                  "OMR rise": percent(candidate["OMR"][t] - comparator["OMR"][t])}
              for t in worst_first[:LOSSES_LISTED]}
    return {"question 1": averages, "conditions": conditions, "largest losses": losses}


def signed_rank_test(differences):
    """Two-sided exact Wilcoxon test: p, and whether the positive ranks outweigh the negative.

    Zeros are dropped and ties get mid-ranks.
    """
    signed = [d for d in differences if d != 0]
    sizes = [abs(d) for d in signed]
    # Twice the mid-rank, so that all ranks are whole numbers.
    ranks = [sum(s < size for s in sizes) + sum(s <= size for s in sizes) + 1 for size in sizes]
    patterns = [1] + [0] * sum(ranks)  # patterns[t]: how many choices of signs give a positive sum t
    for rank in ranks:
        for total in range(len(patterns) - 1, rank - 1, -1):
            patterns[total] += patterns[total - rank]
    positive = sum(rank for rank, d in zip(ranks, signed) if d > 0)
    tail = min(sum(patterns[:positive + 1]), sum(patterns[positive:]))
    return min(1.0, 2 * tail / 2 ** len(ranks)), 2 * positive > sum(ranks)


def largest_gap_to_scipy():
    from scipy.stats import wilcoxon
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    samples = [rng.normal(0.4, 1, size) for size in range(5, 25) for _ in range(10)]  # no ties
    return max(float(abs(signed_rank_test(s)[0] - wilcoxon(s, method="exact").pvalue)) for s in samples)


def question_2(runs, rivals, claims):
    """llm-guided against every rival, paired by run number. Positive: llm-guided misses less."""
    contrasts, intervals, better = {}, {}, {}
    for rival in rivals:
        guided, other = ([runs[method][n] for n in PAIRED_RUNS] for method in ("llm-guided", rival))
        gains = [mean(theirs) - mean(ours) for ours, theirs in zip(guided, other)]
        ours, theirs = (mean(map(mean, finalists)) for finalists in (guided, other))
        p, better[rival] = signed_rank_test(gains)
        contrasts[rival] = {
            "llm-guided": percent(ours), "rival": percent(theirs), "difference": percent(1 - ours / theirs),
            "wins": sum(gain > 0 for gain in gains), "losses": sum(gain < 0 for gain in gains),
            "ties": gains.count(0), "p value": p}
        # Both methods get the same draws: runs are paired by number and the traffic is shared.
        rng = np.random.default_rng(BOOTSTRAP_SEED)
        tables = [np.array(finalists, dtype=float) for finalists in (guided, other)]  # runs x clusters
        some_runs, some_clusters = (redraw(rng, size) for size in tables[0].shape)
        all_runs, all_clusters = (np.full((1, size), 1 / size) for size in tables[0].shape)
        intervals[rival] = {
            name: interval(*(((by_run @ table) * by_cluster).sum(axis=1) for table in tables))
            for name, by_run, by_cluster in (("over runs", some_runs, all_clusters),
                                             ("over clusters", all_runs, some_clusters),
                                             ("over both", some_runs, some_clusters))}
    holm = 0.0  # the smallest p counts as many times as there are contrasts, the next once less, ...
    for step, (rival, row) in enumerate(sorted(contrasts.items(), key=lambda item: item[1]["p value"])):
        holm = max(holm, min(1.0, (len(rivals) - step) * row["p value"]))
        row |= {"p Holm": holm, "significant": holm < ALPHA, "negligible": abs(row["difference"]) < MARGIN,
                # The plan lets the widest interval decide, the one over runs and clusters together.
                "equivalent": all(-MARGIN < end < MARGIN for end in intervals[rival]["over both"])}
        # A few large differences can outweigh many small ones: test and mean must agree.
        better[rival] &= row["significant"] and row["difference"] > 0
    return {"question 2": contrasts, "question 2, 95% intervals of the difference": intervals,
            "claims": {claim: {"supported": all(better[r] for r in needed)} for claim, needed in claims.items()}}


def left_out(entry):
    """The rule of docs/DATA.md applied to the request counts of a trace; None if the trace stays."""
    reads = entry["conversion"]["reads"]
    if reads < MIN_READS:
        return {"reads": reads, "first-time reads": ""}
    s = entry["stats"]
    first = Fraction(s["first_requests_after_prefix"], s["requests"] - s["prefix_requests"])
    return {"reads": reads, "first-time reads": percent(first)} if first >= MAX_FIRST_TIME else None


def planned_traces(study, splits):
    return [f"{source}-{item:02d}" if isinstance(item, int) else f"{source}-{item}"
            for source, parts in splits.items() if source != "note"
            for split in STUDIES[study]["splits"] for item in parts.get(split, [])]


def problems_in(study, blocks, frozen, planned):
    """Whatever would make the numbers answer another question than the plan's."""
    budgets = Counter(cell["trace"] for block in blocks for cell in block["suite"]["cells"])
    policies, runs, validated = blocks[0]["policies"], blocks[0]["runs"], frozen["validated"]
    candidate, comparator = frozen["candidate"], frozen["comparator"]

    def lowest(*lists):
        return min(rule["validation"] for rules in lists for rule in rules)

    checks = {
        "the traces, or their three budgets, are not the planned ones": dict(budgets) != dict.fromkeys(planned, 3),
        "a policy is not the same in both files": any(
            block["policies"][name]["args"] != policies[name]["args"] for block in blocks for name in policies),
        "a policy has some sampling seeds but not all": any(
            len(entry["misses"]) not in (1, len(block["seeds"]))
            for block in blocks for entry in block["policies"].values()),
        "the candidate is not the frozen finalist":
            policies["candidate"]["args"] != runs[candidate["method"]][str(candidate["run"])]["args"],
        "the candidate does not have the lowest validation OMR": candidate["validation"] != lowest(
            *validated["llm-guided"].values(), *validated["session"].values()),
        "the comparator is not the frozen one": any(
            policies[comparator["name"]][key] != comparator[key] for key in ("kind", "args")),
        "the comparator is not the best baseline": comparator["validation"] != lowest(frozen["baselines"]),
        "a finalist is not the best validated rule of its run": any(
            finalist["validation"] != lowest(validated[method][n])
            for method, finalists in frozen["runs"].items() for n, finalist in finalists.items())}
    return {problem: {} for problem, holds in checks.items() if holds}


def recheck(root, study):
    """All tables of one study, each as {row: {column: value}}."""
    plan = STUDIES[study]
    blocks = [json.loads((root / name).read_text()) for name in plan["files"]]
    frozen = json.loads((root / f"frozen/{study}.json").read_text())
    planned = planned_traces(study, json.loads((root / "data/splits.json").read_text()))
    manifest = json.loads((root / "data/manifest.json").read_text())
    dropped = {name: why for name in planned if (why := left_out(manifest[name]))}
    policies = {name: {metric: ratios_by_trace([block["policies"][name] for block in blocks], blocks, metric)
                       for metric in METRICS} for name in blocks[0]["policies"]}
    groups = groups_of(policies["candidate"]["OMR"])
    ranking = sorted(policies, key=lambda name: average(policies[name]["OMR"], groups["confirmatory"]))
    runs = {method: {int(n): [omr for trace, omr in ratios_by_trace([entry], blocks[:1], "OMR").items()
                              if trace.startswith("twitter-")] for n, entry in finalists.items()}
            for method, finalists in blocks[0]["runs"].items()}
    outcomes = {method: list(map(mean, finalists.values())) for method, finalists in runs.items()}
    return {
        "problems in the files": problems_in(study, blocks, frozen, set(planned) - set(dropped)),
        "traces left out by the rule in docs/DATA.md": dropped,
        **{metric: {name: {"seeds": len(blocks[0]["policies"][name]["misses"]),
                           **{group: percent(average(policies[name][metric], members))
                              for group, members in groups.items()}} for name in ranking} for metric in METRICS},
        **question_1(policies["candidate"], policies[frozen["comparator"]["name"]]),
        **question_2(runs, plan["rivals"], plan["claims"]),
        "finalists of all runs on the Twitter clusters": {
            method: {"planned": method in ("llm-guided", *plan["rivals"]), "runs": len(omrs),
                     "median": percent(statistics.median(omrs)), "best": percent(min(omrs)),
                     "worst": percent(max(omrs)), "mean": percent(mean(omrs))}
            for method, omrs in outcomes.items()}}


def show(title, rows):
    def text(column, value):
        if isinstance(value, list):
            return " to ".join(text(column, end) for end in value)
        if isinstance(value, float):
            return f"{value:#.4g}" if column.startswith("p ") else f"{value:.4f}"
        return str(value)

    columns = list(next(iter(rows.values()), {}))
    lines = [["", *columns], *([name, *(text(c, row[c]) for c in columns)] for name, row in rows.items())]
    widths = [max(map(len, column)) for column in zip(*lines)]
    print(f"\n{title}{'' if rows else ': none'}")
    for first, *others in lines if rows else []:
        print(first.ljust(widths[0]), *(cell.rjust(width) for cell, width in zip(others, widths[1:])), sep="  ")


def main():
    parser = argparse.ArgumentParser(description="Recomputes the main results from the raw miss counts.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", type=Path, help="also write all numbers to this file")
    options = parser.parse_args()
    results = {"largest gap of the signed-rank p to scipy": largest_gap_to_scipy()}
    print(results, "\nNot checked: condition 3 of a win, memory and CPU time.")
    for study in STUDIES:
        results[study] = recheck(options.project, study)
        print(f"\n\n===== {study} =====")
        for title, rows in results[study].items():
            show(title, rows)
    if options.json:
        options.json.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
