"""Tables and figures from saved raw counts. Runs no replay and calls no model.

    python -m rq2.report pilot
    python -m rq2.report development
    python -m rq2.report extension

Writes results/<study>/report.md, results/<study>/traces.csv and results/<study>/figures/*.png.
The statistics are those fixed in docs/PREREGISTRATION.md and docs/EXTENSION.md.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import re
import statistics
from pathlib import Path

import numpy as np

from . import dsl, engine, plots, search, select, stats

ROOT = engine.ROOT


@dataclasses.dataclass(frozen=True)
class Layout:
    tests: tuple[str, ...]      # files in results/<study>/test
    contrasts: tuple[str, ...]  # methods that LLM-guided search is tested against
    confirmatory: tuple[str, ...] | None = None  # sources with enough independent traces for an interval; None: all
    outcome: tuple[str, ...] | None = None       # sources that decide the outcome of a search run
    native: str = "test"  # split on which the native versions are timed


CONTRASTS = ("gp-textbook", "gp-mixed", "llm-no-feedback", "random")
LAYOUT = {"pilot": Layout(("synthetic",), CONTRASTS),
          "development": Layout(("twitter", "transfer"), CONTRASTS, ("twitter", "cloudphysics"), ("twitter",)),
          "extension": Layout(("reserve",), ("gp",), ("twitter", "cloudphysics"), ("twitter",), "reserve")}
SOURCE = {"twitter": "Twitter", "cloudphysics": "CloudPhysics", "wikimedia": "Wikimedia", "metakv": "Meta KV",
          "metacdn": "Meta CDN", "tencentphoto": "Tencent photo", "alibaba": "Alibaba", "tencentblock": "Tencent block", "msr": "MSR Cambridge", "metastorage": "Meta storage"}
CDN_NOTE = ("Meta CDN is shown as tested. These logs contain objects of unknown size, which the test took for 4 GB each, and requests for parts of files, which it "
            "took for requests for the whole file. `known-sizes.md` and `partial-requests.md` in results/extension show the policies in better readings of these logs: "
            "other numbers for this source, the same verdicts on both studies.")
METHOD = {"llm-guided": "LLM-guided", "llm-no-feedback": "LLM without feedback", "gp-textbook": "GP, textbook",
          "gp-mixed": "GP, mixed mutations", "gp": "GP", "random": "Random search", "session": "This session's own run",
          "llm-guided@8": "LLM-guided, first batch only", "llm-no-feedback@8": "LLM without feedback, first batch only",
          "llm-hidden": "LLM, subject disguised", "gp-after-llm": "GP after the LLM's first batch"}
LONG = {f"{d}@{n}": n for d, budgets in (("gp-long", (32, 80, 160, 320)), ("gp-longest", (320, 640, 1600))) for n in budgets}
METHOD |= {m: f"GP, {n:,} attempts" + (" (runs of 1,600)" if m.startswith("gp-longest") else "") for m, n in LONG.items()}
# Contrasts outside the correction: method, the methods it is compared with, the question. DISGUISED is filled in later.
BLIND = ("gp-textbook", "gp-mixed", "gp", "random")
EXPLORATORY = [
    ("llm-guided@8", BLIND, "How good is the model before it sees any result of its own? Its first eight proposals against the full 32 attempts of blind search."),
    ("llm-guided", ("llm-guided@8",), "What do rounds two to four add when the model sees results? RELAYED"),
    ("llm-no-feedback", ("llm-no-feedback@8",), "What do 24 more proposals add when it sees none?"),
    ("llm-guided", ("gp-after-llm",), "The same first eight proposals. Who makes more of them, the model with knowledge and feedback or GP's blind operators?"),
    ("llm-guided", ("llm-hidden",), "The same loop with a prompt that calls the task a selection of items and the features u, v, w, x and y. The disguise failed: DISGUISED."),
]
RELAYED = ("These rounds bring 24 more attempts, and the calls of round two also carried the request that started this project (see the\n"
           "changes in docs/EXTENSION.md). So the difference is not the effect of feedback alone.")
# The sentences of the plan, and the methods that LLM-guided search must beat significantly for each of them.
CLAIMS = {"LLM-guided evolution finds better policies than genetic programming": ("gp-textbook", "gp-mixed", "gp"),
          "Feedback helps": ("llm-no-feedback",)}
FORMULAS = ("LRU-SP", "tuned LRU-SP")  # published scores that the finalists of all runs are held against
PAIRED_RUNS = 20
MARGIN = 0.01  # a smaller relative difference between methods is called negligible
FEW = 10       # sources with fewer independent traces are described, without an interval
WORST = 8  # traces shown in the table of regressions
PRICE = (4.0, 20.0)  # list price of the model in dollars per million input and output tokens, 2026-12-22


class Scores:
    """Miss ratios per trace, averaged over sampling seeds and memory budgets."""

    def __init__(self, tests: list[dict]):
        self.traces: list[str] = []
        self.sources: list[str] = []
        self.budgets: list[int] = []  # number of budgets per trace
        self.cell: dict[str, list[np.ndarray]] = {}    # label -> per trace: OMR of each budget
        self.byte: dict[str, list[np.ndarray]] = {}
        self.single: dict[str, list[float]] = {}  # label -> per trace OMR with the one sampling seed that the runs' finalists use
        self.runs: dict[str, dict[int, list[float]]] = {}  # method -> run -> per trace OMR
        self.policy: dict[str, tuple[str, str]] = {}
        for t in tests:
            self._add(t)
        self.source = np.array(self.sources)

    def _add(self, d: dict) -> None:
        cells = d["suite"]["cells"]
        names = list(dict.fromkeys(c["trace"] for c in cells))
        where = {n: [i for i, c in enumerate(cells) if c["trace"] == n] for n in names}
        requests, size = np.array(d["requests"], float), np.array(d["bytes"], float)
        self.traces += names
        self.sources += [cells[where[n][0]]["source"] for n in names]

        def ratios(row: dict, key: str, total: np.ndarray) -> list[np.ndarray]:
            mean = np.mean([np.array(v) / total for v in row[key].values()], axis=0)
            return [mean[where[n]] for n in names]
        for label, row in d["policies"].items():
            self.policy[label] = (row["kind"], row["args"])
            self.cell.setdefault(label, []).extend(ratios(row, "misses", requests))
            self.byte.setdefault(label, []).extend(ratios(row, "missed_bytes", size))
            first = {"misses": dict([next(iter(row["misses"].items()))])}
            self.single.setdefault(label, []).extend(float(x.mean()) for x in ratios(first, "misses", requests))
        for m, by in d["runs"].items():
            for r, row in by.items():
                self.runs.setdefault(m, {}).setdefault(int(r), []).extend(float(x.mean()) for x in ratios(row, "misses", requests))

    def names(self) -> list[str]:
        return list(dict.fromkeys(self.sources))

    def per_trace(self, label: str, what: str = "omr") -> np.ndarray:
        return np.array([x.mean() for x in (self.cell if what == "omr" else self.byte)[label]])

    def by_source(self, label: str, sources=None, what: str = "omr") -> dict[str, np.ndarray]:
        x = self.per_trace(label, what)
        return {s: x[self.source == s] for s in sources or self.names()}

    def mean(self, label: str, sources=None, what: str = "omr") -> float:
        return float(np.mean([v.mean() for v in self.by_source(label, sources, what).values()]))

    def matrix(self, method: str, runs=None) -> np.ndarray:
        """runs x traces"""
        by = self.runs[method]
        return np.array([by[r] for r in (runs or sorted(by))])

    def run_means(self, method: str, sources=None, runs=None) -> np.ndarray:
        m = self.matrix(method, runs)
        return np.mean([m[:, self.source == s].mean(axis=1) for s in sources or self.names()], axis=0)


def stored(study: str) -> Scores:
    """The one test of a study."""
    return Scores([json.loads((ROOT / "results" / study / "test" / f"{t}.json").read_text()) for t in LAYOUT[study].tests])


def pct(x: float, digits: int = 2) -> str:
    return f"{100 * x:.{digits}f}"


def table(head: list[str], rows: list[list], align: str | None = None) -> str:
    align = align or "l" + "r" * (len(head) - 1)
    mark = {"l": "---", "r": "---:"}
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join(mark[a] for a in align) + "|",
                      *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def label_of(label: str) -> str:
    return {"candidate": "**LLM candidate**", "Sampled LRU": "LRU on 8 samples", "GDSF-footprint": "GDSF, metadata counted as size",
            "tuned S3-FIFO": "S3-FIFO, best of 40 settings", "tuned LRU-SP": "LRU-SP, best of 40 settings",
            "tuned GreedyDual without a clock": "GreedyDual without a clock, best of 40 settings",
            **{f"tuned {n}": f"{n}, best of 40 settings" for n in (
                "GDSF with a capped count", "GDSF with ghosts", "GDSF with a capped count and ghosts", "GDSF with exponents", "GreedyDual*", "GDSP", "LNC-R-W3")},
            "candidate of the main study": "candidate of the main study (rule on 8 samples)",
            **{f"best of {m}": f"best rule of {v.replace('This', 'this')}" for m, v in METHOD.items()}}.get(label, label)


# ------------------------------------------------------------------ question 1
def leaderboard(s: Scores, frozen: dict, sources: tuple[str, ...] | None) -> str:
    base = frozen["comparator"]["name"]
    names = s.names()
    order = sorted((p for p in s.cell if not p.startswith("(oracle)")), key=lambda p: s.mean(p, sources))
    order += [p for p in s.cell if p.startswith("(oracle)")]
    rows, seen = [], {}
    for p in order:
        r = stats.improvement(s.by_source(p, sources), s.by_source(base, sources))
        what = label_of(p) + (" *(comparator)*" if p == base else "")
        twin = seen.setdefault(s.policy[p], p)
        if twin != p:
            what += f" = {label_of(twin).strip('*')}"
        rows.append([what, pct(s.mean(p, sources)), "" if p == base else f"{100 * r.value:+.1f} [{100 * r.low:+.1f}, {100 * r.high:+.1f}]",
                     *(pct(s.by_source(p)[n].mean(), 1) for n in names), pct(s.mean(p, None, "bmr"), 1)])
    return table(["policy", "OMR", "fewer misses than the comparator, % [95% interval]",
                  *(SOURCE.get(n, n) for n in names), "BMR"], rows)


def cpu_ratio(timings: list[dict], policy: str, comparator: str, repeat: int | None = None) -> float:
    """CPU time per request of one policy over another: per trace the median over the repeats, then the
    geometric mean over the traces. With `repeat`, from this repeat alone."""
    ns: dict[tuple[str, str], list[float]] = {}
    for r in timings:
        if not r["fixed"] and repeat in (None, r["repeat"]):
            ns.setdefault((r["policy"], r["trace"]), []).append(r["ns"])
    return statistics.geometric_mean(statistics.median(ns[policy, t]) / statistics.median(ns[comparator, t])
                                     for t in dict.fromkeys(r["trace"] for r in timings))


CPU_LIMIT = 1.25


def native_conditions(study: str, comparator: str) -> tuple[tuple[str, str], tuple[str, str]]:
    """Results and verdicts for memory and CPU time; unverified until rq2.native has run for the frozen
    candidate, undecided if the repeats lie on both sides of the limit."""
    path = ROOT / "results" / study / f"native-{LAYOUT[study].native}.json"
    d = json.loads(path.read_text()) if path.exists() else {}
    charged = "charged bytes: never, checked by the simulator after every request"
    if d.get("candidate") != json.loads(select.frozen_path(study).read_text())["candidate"]["rule"]:
        return (charged, "yes, as charged"), ("not measured", "unverified")
    rows = d["timings"]
    most = {p: max(r["peak_bytes"] / r["budget"] for r in rows if r["policy"] == p and not r["fixed"]) for p in ("candidate", comparator)}
    single = [cpu_ratio(rows, "candidate", comparator, k) for k in sorted({r["repeat"] for r in rows})]
    traces = [cpu_ratio([r for r in rows if r["trace"] == t], "candidate", comparator) for t in dict.fromkeys(r["trace"] for r in rows)]
    met = "yes" if max(single) <= CPU_LIMIT else "no" if min(single) > CPU_LIMIT else "undecided"
    more = lambda x: f"{100 * (x - 1):+.0f}%"  # noqa: E731
    return ((f"{charged}. Native tables, sized for the largest number of objects: up to {100 * most['candidate']:.0f}% of the budget "
             f"(comparator {100 * most[comparator]:.0f}%)", "yes, as charged"),
            (f"{more(cpu_ratio(rows, 'candidate', comparator))} (single repeats {more(min(single))} to {more(max(single))}, single traces {more(min(traces))} "
             f"to {more(max(traces))}, {sum(x > CPU_LIMIT for x in traces)} of {len(traces)} above the limit)", met))


def question1(study: str, s: Scores, frozen: dict, sources: tuple[str, ...]) -> str:
    base, out = frozen["comparator"]["name"], []
    r = stats.improvement(s.by_source("candidate", sources), s.by_source(base, sources))
    t = stats.studentised(s.by_source("candidate", sources), s.by_source(base, sources))
    p = stats.sign_flip(s.by_source("candidate", sources), s.by_source(base, sources))
    bmr = s.mean("candidate", None, "bmr") - s.mean(base, None, "bmr")
    worst = max(((s.by_source("candidate")[n].mean() - s.by_source(base)[n].mean()), n) for n in s.names())
    yes = lambda x: "yes" if x else "no"  # noqa: E731
    memory, cpu = native_conditions(study, base)
    met = [yes(r.low > 0), yes(bmr <= 0.01), yes(worst[0] <= 0.02), memory[1], cpu[1]]
    verdict_ = next((x for x in ("no", "unverified", "undecided") if x in met), "yes")
    out.append(table(["condition", "result", "met"], [
        ["1. fewer misses, interval above zero", str(r), met[0]],
        ["2a. BMR rises by at most 1 point", f"{100 * bmr:+.2f} points", met[1]],
        ["2b. no source's OMR rises by more than 2 points", f"worst: {SOURCE.get(worst[1], worst[1])} {100 * worst[0]:+.2f} points", met[2]],
        ["3a. memory budget never exceeded", memory[0], met[3]],
        ["3b. at most 25% more CPU time per request", cpu[0], met[4]],
        ["**practical win**", "all of them", f"**{verdict_}**"]], "lrl"))
    out.append(f"\nTwo further checks of condition 1, which decide nothing: a bootstrap-t interval gives {t}, a sign-flip test over traces "
               f"p = {p:.2g}.\n\nBy source:\n")
    rows = []
    for n in s.names():
        c, b = s.by_source("candidate")[n], s.by_source(base)[n]
        x = stats.improvement({n: c}, {n: b})
        rows.append([SOURCE.get(n, n), len(c), pct(c.mean()), pct(b.mean()),
                     f"{100 * x.value:+.1f}" + ("" if len(c) < FEW else f" [{100 * x.low:+.1f}, {100 * x.high:+.1f}]"), f"{int((c < b).sum())} of {len(c)}"])
    won, n = int((s.per_trace("candidate") < s.per_trace(base)).sum()), len(s.traces)
    if len(sources) < len(s.names()):
        keep = np.isin(s.source, sources)
        rows.append([f"**average of {' and '.join(SOURCE[n] for n in sources)}**", int(keep.sum()), pct(s.mean("candidate", sources)), pct(s.mean(base, sources)),
                     f"{100 * r.value:+.1f} [{100 * r.low:+.1f}, {100 * r.high:+.1f}]",
                     f"{int((s.per_trace('candidate') < s.per_trace(base))[keep].sum())} of {keep.sum()}"])
    a, b = s.mean("candidate"), s.mean(base)
    rows.append(["average of all sources" + (", descriptive" if len(sources) < len(s.names()) else ""), n, pct(a), pct(b), f"{100 * (1 - a / b):+.1f}", f"{won} of {n}"])
    out.append(table(["source", "traces", "candidate OMR", "comparator OMR", "fewer misses, %", "traces won"], rows))
    return "\n".join(out)


def pilot_note(s: Scores) -> str:
    """Who proposed run 1 of the guided arm, and what the contrast between the LLM arms is without it."""
    runs = [2, 3, 4]
    d = stats.method_difference(s.matrix("llm-guided", runs), s.matrix("llm-no-feedback", runs), s.sources)["runs"]
    return ("Run 1 of LLM-guided was proposed by the session that conducts this project, runs 2-4 by fresh contexts that saw nothing\n"
            "but the prompt. In the main study such a run is kept apart as `session`. Tokens and costs below rest on runs 2-4. Without run 1 the\n"
            f"contrast with LLM without feedback is {100 * d.value:+.2f}% [{100 * d.low:+.2f}, {100 * d.high:+.2f}] over three pairs.")


def loop_note(s: Scores, base: str) -> str:
    """What is left of the pilot's result without the one pattern whose traces do not differ between splits."""
    rest = tuple(n for n in s.names() if n != "loop")
    r, g = (stats.improvement(s.by_source("candidate", rest), s.by_source(b, rest)) for b in (base, "GDSF"))
    return ("**The loop is not held-out traffic.** Objects are numbered by first appearance, so a loop over 65 objects is the same trace for\n"
            "every seed, in the search as well as in the test, and the prompts of the model named its length. Without the loop the candidate has\n"
            f"{r} fewer misses than {base}, but {-g.value:.1%} [{-g.high:.1%}, {-g.low:.1%}] more misses than GDSF. The loop also\n"
            f"decided who the comparator is: without it GDSF would have been ahead of {base} in the validation too. So the pilot shows that the\n"
            "machinery works, not that the rule is good. `loops.md` shows what happens with loops of other lengths.")


def by_source_rows(s: Scores, base: str, sources: tuple[str, ...], names: dict[str, str] = SOURCE) -> list[tuple]:
    """Input of the figure: every source with its traces, then the confirmatory average."""
    rows = []
    for n in s.names():
        c, b = s.by_source("candidate")[n], s.by_source(base)[n]
        r = stats.improvement({n: c}, {n: b})
        few = len(c) < FEW
        rows.append((f"{names.get(n, n)} ({len(c)})", 1 - c / b, r.value, None if few else r.low, None if few else r.high))
    if len(sources) > 1:
        r = stats.improvement(s.by_source("candidate", sources), s.by_source(base, sources))
        rows.append(("Average of " + " and ".join(SOURCE.get(n, n) for n in sources) if len(sources) < 3 else "Average", np.empty(0), r.value, r.low, r.high))
    return rows


def regressions(s: Scores, base: str) -> str:
    """The traces on which the candidate loses most to the comparator, in points of OMR."""
    c, b = s.per_trace("candidate"), s.per_trace(base)
    order = np.argsort(b - c)[:WORST]
    return table(["trace", "candidate OMR", "comparator OMR", "points", "more misses, %"],
                 [[s.traces[i], pct(c[i]), pct(b[i]), f"{100 * (c[i] - b[i]):+.2f}", f"{100 * (c[i] / b[i] - 1):+.1f}"] for i in order if c[i] > b[i]])


def worst_cell(s: Scores, base: str) -> str:
    """The largest loss at a single memory budget, which the means over budgets hide."""
    loss, i, k = max((x / y - 1, i, k) for i, (c, b) in enumerate(zip(s.cell["candidate"], s.cell[base])) for k, (x, y) in enumerate(zip(c, b)))
    return (f"At a single memory budget the largest loss is {100 * loss:.1f}% more misses, on {s.traces[i]} at budget {k + 1} of {len(s.cell[base][i])} "
            f"({pct(s.cell['candidate'][i][k])} against {pct(s.cell[base][i][k])}).")


def missed_bytes(s: Scores, sources: tuple[str, ...], rivals=("GDSF", "S3-FIFO", "ARC", "SIEVE", "LRU", "LRU-SP", "tuned GDSP")) -> str:
    """The candidate's missed bytes against better known policies. The plan looks at the comparator only."""
    ours, rows = s.by_source("candidate", sources, "bmr"), []
    for p in (x for x in rivals if x in s.cell):
        theirs = s.by_source(p, sources, "bmr")
        r = stats.improvement(ours, theirs)
        rows.append([label_of(p), pct(s.mean(p, sources, "bmr")), f"{-100 * r.value:+.1f} [{-100 * r.high:+.1f}, {-100 * r.low:+.1f}]",
                     f"{sum(int((ours[n] > theirs[n]).sum()) for n in sources)} of {sum(map(len, ours.values()))}", pct(s.mean(p, None, "bmr"))])
    return table(["against", "its BMR", "the candidate misses more bytes, % [95% interval]", "on traces", "its BMR, all sources"], rows)


def write_traces(s: Scores, path: Path) -> None:
    """OMR and BMR of every policy on every trace, averaged over budgets and seeds."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "trace", "policy", "omr", "bmr", "omr_by_budget"])
        for p in s.cell:
            for i, (o, v) in enumerate(zip(s.cell[p], s.byte[p])):
                w.writerow([s.sources[i], s.traces[i], p, f"{o.mean():.6f}", f"{v.mean():.6f}", " ".join(f"{x:.6f}" for x in o)])


# ------------------------------------------------------------------ question 2
def write_runs(s: Scores, archives: dict[str, list[dict]], frozen: dict, outcome: tuple[str, ...], path: Path) -> None:
    """The finalist of every run with its scores. `test_omr` is measured on the sources that decide the outcome."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["method", "run", "attempts", "attempt", "development_omr", "validation_omr", "test_omr", "test_omr_all_sources", "rule"])
        for m, by in frozen["runs"].items():
            runs = sorted(by, key=int)
            means = zip(s.run_means(m, outcome, list(map(int, runs))), s.run_means(m, None, list(map(int, runs))))
            for r, (a, b) in zip(runs, means):
                e = by[r]
                w.writerow([m, r, len(archives[m][0]["attempts"]) - len(search.START), e["id"], f"{e['development']:.6f}", f"{e['validation']:.6f}", f"{a:.6f}", f"{b:.6f}", e["rule"]])


def paired_table(s: Scores, contrasts: tuple[str, ...], sources: tuple[str, ...]) -> str:
    n = min(PAIRED_RUNS, *(len(s.runs[m]) for m in ("llm-guided", *contrasts)))
    a = {m: s.run_means(m, sources, list(range(1, n + 1))) for m in ("llm-guided", *contrasts)}
    return table(["run", "LLM-guided, OMR", *(f"against {METHOD[m]}" for m in contrasts)],
                 [[i + 1, pct(a["llm-guided"][i]), *(f"{100 * (a['llm-guided'][i] - a[m][i]):+.2f}" for m in contrasts)] for i in range(n)])


def run_table(s: Scores, archives: dict[str, list[dict]], frozen: dict, methods: list[str], sources) -> str:
    """One line per method. `sources` decide the test columns."""
    everywhere = set(sources) != set(s.names())
    rows = []
    for m in methods:
        t = s.run_means(m, sources)
        v = [e["validation"] for e in frozen["runs"][m].values()]
        d = [curve(a)[-1] for a in archives[m]]
        waste = statistics.fmean(sum(a["status"] != "ok" for a in x["attempts"]) for x in archives[m])
        rows.append([METHOD[m], len(t), len(archives[m][0]["attempts"]) - len(search.START), pct(np.median(d)), pct(np.median(v)), pct(np.median(t)), pct(t.mean()),
                     pct(t.min()), pct(t.max()), pct(t.std(ddof=1)) if len(t) > 1 else "-", *([pct(np.median(s.run_means(m, None)))] if everywhere else []), f"{waste:.1f}"])
    return table(["method", "runs", "attempts per run", "development, median", "validation, median", "test, median", "test, mean", "best run", "worst run",
                  "standard deviation", *(["test on all sources, median"] if everywhere else []), "wasted attempts per run"], rows)


def verdict(value: float, adjusted: float, both: stats.Interval | None, pairs: int, leaning: int) -> str:
    """The words of the plan: significant after Holm's correction, negligible below 1%, equivalent."""
    if 2 / 2 ** pairs >= 0.05:
        return "too few pairs for the test"
    if adjusted < 0.05 and leaning * value < 0:  # a few large differences against many small ones
        return "test and mean point in opposite directions"
    out = ("fewer misses" if value < 0 else "more misses") if adjusted < 0.05 else "no clear difference"
    if abs(value) < MARGIN:
        out += ", negligible"
    if both and -MARGIN < both.low and both.high < MARGIN:
        out += "; equivalent"
    return out


@dataclasses.dataclass(frozen=True)
class Contrast:
    """One method against another, paired by run number."""
    d: np.ndarray  # difference of every pair of runs; negative if the first method misses less
    difference: dict[str, stats.Interval]
    p: float
    adjusted: float
    words: str


def compare(s: Scores, against: tuple[str, ...], sources: tuple[str, ...], first: str = "llm-guided") -> dict[str, Contrast]:
    many = enough(s, sources)
    n = min(PAIRED_RUNS, *(len(s.runs[m]) for m in (first, *against)))
    runs = list(range(1, n + 1))
    keep = np.isin(s.source, sources)
    pairs = {m: stats.differences(s.run_means(first, sources, runs), s.run_means(m, sources, runs)) for m in against}
    p = {m: stats.signed_rank(pairs[m]) for m in against}
    adjusted, out = stats.holm(p), {}
    for m in against:
        d = stats.method_difference(s.matrix(first, runs)[:, keep], s.matrix(m, runs)[:, keep], s.source[keep].tolist())
        words = verdict(d["runs"].value, adjusted[m], d["both"] if many else None, n, stats.leaning(pairs[m]))
        out[m] = Contrast(pairs[m], d, p[m], adjusted[m], words)
    return out


def enough(s: Scores, sources: tuple[str, ...]) -> bool:
    """Intervals over traffic need enough traces in every source."""
    return all((s.source == n).sum() >= FEW for n in sources)


def question2(s: Scores, against: tuple[str, ...], sources: tuple[str, ...], first: str = "llm-guided") -> str:
    many, rows, n = enough(s, sources), [], 0
    for m, c in compare(s, against, sources, first).items():
        all_a, all_b, n = s.run_means(first, sources), s.run_means(m, sources), len(c.d)
        span = lambda i: f"[{100 * i.low:+.2f}, {100 * i.high:+.2f}]"  # noqa: E731
        rows.append([METHOD[m], f"{100 * c.difference['runs'].value:+.2f}", c.words,
                     span(c.difference["runs"]), *([span(c.difference["traffic"]), span(c.difference["both"])] if many else []),
                     f"{int((c.d < 0).sum())}-{int((c.d > 0).sum())}" + (f"-{int((c.d == 0).sum())}" if (c.d == 0).any() else ""),
                     f"{c.p:.2g}", f"{c.adjusted:.2g}", f"{stats.superiority(all_a, all_b):.2f}", f"{stats.mann_whitney(all_a, all_b):.2g}"])
    return table([f"{METHOD[first]} against (runs 1-{n})", "misses, %", "in words", "interval over runs", *(["over traffic", "over both"] if many else []),
                  "wins-losses", "p", "p, Holm", "P(better)", "p, unpaired, all runs"], rows, "lrl" + "r" * (8 if many else 6))


def claims(found: dict[str, Contrast]) -> str:
    """Do the sentences of the plan hold?"""
    out = []
    for sentence, needed in CLAIMS.items():
        if rivals := [m for m in needed if m in found]:
            small = [METHOD[m] for m in rivals if "negligible" in found[m].words]
            out.append(f'* "{sentence}": **{"supported" if all(found[m].words.startswith("fewer misses") for m in rivals) else "not supported"}**'
                       + (f", and the difference to {' and '.join(small)} is negligible" if small else "") + ".")
    return "\n".join(out)


def formula_table(s: Scores, methods: list[str], comparator: str, sources: tuple[str, ...]) -> str:
    """The finalists of all runs against fixed policies: mean difference with an interval over traffic, and how many runs win."""
    keep, rows = np.isin(s.source, sources), []
    fixed = [f for f in dict.fromkeys((*FORMULAS, comparator)) if f in s.single]
    for m in methods:
        a, row = s.matrix(m)[:, keep], [METHOD[m]]
        for f in fixed:
            b = np.array(s.single[f])[None, keep]
            d = stats.method_difference(a, b, s.source[keep].tolist(), paired=False)["traffic"]
            weight = lambda x: np.mean([x[:, s.source[keep] == n].mean(axis=1) for n in sources], axis=0)  # noqa: E731
            row.append(f"{100 * d.value:+.1f} [{100 * d.low:+.1f}, {100 * d.high:+.1f}], {int((weight(a) < weight(b)).sum())} of {len(a)}")
        rows.append(row)
    return table(["method", *(label_of(f) for f in fixed)], rows)


def children_table(archives: dict[str, list[dict]], methods: list[str]) -> str:
    """How the children were made. GP draws the operator again when a child is no use, so its mix is not half and half."""
    rows = []
    for m in methods:
        made: dict[int, list[bool]] = {}
        outside = []
        for d in archives[m]:
            by_round = {r: [a for a in d["attempts"] if a["round"] == r] for r in range(1, search.ROUNDS + 1)}
            for r, children in by_round.items():
                made.setdefault(r, []).extend(a["how"] == "crossover" for a in children)
                best = {a["id"] for a in select.best([a for a in d["attempts"] if a["round"] < r], search.PARENTS)}
                outside += [bool(set(a["parents"]) - best) for a in children if a.get("parents")]
        rows.append([METHOD[m], *(f"{100 * np.mean(made[r]):.0f}%" for r in sorted(made)),
                     f"{100 * np.mean(outside):.0f}%" if m in ("llm-guided", "gp", "gp-textbook", "gp-mixed") else "-"])
    return table(["method", *(f"crossover in round {r}" for r in range(1, search.ROUNDS + 1)), "children with a parent outside the four best"], rows)


def recognised(archives: list[dict]) -> str:
    """How many disguised runs named the subject in their own words."""
    word = re.compile(r"cach|evict|\bLRU|\bLFU", re.I)
    said = lambda d, rounds: any(word.search(a.get("analysis", "") + " " + a.get("reason", "")) for a in d["attempts"] if a["round"] in rounds)  # noqa: E731
    return (f"{sum(said(d, (1,)) for d in archives)} of {len(archives)} runs named caching in their first answer and "
            f"{sum(said(d, range(1, 5)) for d in archives)} of {len(archives)} at some point")


GENERAL = {"LLM-guided, first 8 attempts": ("llm-guided@8", "LLM-guided"), "LLM-guided, all 32": ("llm-guided", "LLM-guided"),
           "no feedback, first 8": ("llm-no-feedback@8", "LLM without feedback"), "no feedback, all 32": ("llm-no-feedback", "LLM without feedback"),
           "first 8 by the LLM, 24 by GP": ("gp-after-llm", "GP")}


def generalisation(s: Scores, archives: dict[str, list[dict]], frozen: dict, sources: tuple[str, ...], path: Path) -> str:
    """The finalists of the LLM arms on development, validation and test clusters, relative to LRU-SP."""
    rule = engine.PUBLISHED_SCORES["LRU-SP"].args.split("|")[1]
    seen = [a["omr"] for by in archives.values() for d in by for a in d["attempts"] if a["status"] == "ok" and dsl.rpn(dsl.parse(a["rule"])) == rule]
    base = {"development": statistics.fmean(seen), "validation": next(b["validation"] for b in frozen["baselines"] if b["name"] == "LRU-SP"),
            "test": float(np.mean([np.mean(np.array(s.single["LRU-SP"])[s.source == n]) for n in sources]))}
    runs = lambda m: [frozen["runs"][m][r] for r in sorted(frozen["runs"][m], key=int)]  # noqa: E731
    panels = {split: {label: (s.run_means(m, sources) if split == "test" else np.array([e[split] for e in runs(m)])) / base[split] - 1
                      for label, (m, _) in GENERAL.items()} for split in base}
    plots.generalisation({k.capitalize(): v for k, v in panels.items()}, {k: plots.COLOR[c] for k, (_, c) in GENERAL.items()}, "LRU-SP", path)
    return table(["misses compared with LRU-SP, median run, %", *panels], [[label, *(f"{100 * np.median(p[label]):+.2f}" for p in panels.values())] for label in GENERAL])


def curve(archive: dict) -> list[float]:
    """Best development score after every attempt; index 0 is the best starting rule."""
    best = min(a["omr"] for a in archive["attempts"] if a["round"] == 0)
    out = [best]
    for a in archive["attempts"]:
        if a["round"]:
            best = min(best, a["omr"]) if a["status"] == "ok" else best
            out.append(best)
    return out


def progress_table(archives: dict[str, list[dict]], methods: list[str]) -> str:
    """How much of the way is covered after each round? Round one precedes all feedback."""
    marks = [search.CHILDREN * r for r in range(search.ROUNDS + 1)]
    rows = [[METHOD[m], *(pct(statistics.median(curve(a)[n] for a in archives[m])) for n in marks)] for m in methods]
    return table(["method", *(f"{n} attempts" if n else "best starting point" for n in marks)], rows)


def cost_table(study: str, methods: list[str]) -> str:
    """Computing and model cost per run. The calls went through a harness that adds a long prompt of its
    own to every call; a line fitted to all calls (input tokens against characters of our prompt)
    separates its constant share from ours."""
    calls: dict[str, list[tuple[int, dict]]] = {m: [] for m in methods}
    cpu, runs = {}, {}
    rounds = {m: search.ROUNDS for m in methods}
    for m in methods:
        done = select.archives(study, m)
        runs[m] = len(done)
        cpu[m] = statistics.fmean(sum(a.get("cpu_seconds", 0) for a in d["attempts"] if a["round"]) for _, d in done)
        for n, d in done:
            for a in d["attempts"]:
                if a.get("call", {}).get("output_tokens"):
                    text = ROOT / "results" / study / m / f"run-{n:03d}" / f"round-{a['round']}.prompt.md"
                    calls[m].append((len(text.read_text()), a["call"]))
    if "gp-after-llm" in methods:  # its first eight proposals come from the first call of the matching guided run
        rounds["gp-after-llm"] = 1
        for n, d in select.archives(study, "llm-guided"):
            if n <= runs["gp-after-llm"]:
                text = ROOT / "results" / study / "llm-guided" / f"run-{n:03d}" / "round-1.prompt.md"
                calls["gp-after-llm"].append((len(text.read_text()), next(a["call"] for a in d["attempts"] if a["round"] == 1)))
    everything = [c for by in calls.values() for c in by]
    harness = float(np.polyfit([n for n, _ in everything], [c["input_tokens"] for _, c in everything], 1)[1]) if everything else 0.0
    rows = []
    for m in methods:
        row = [METHOD[m], runs[m], f"{cpu[m]:.0f}"]
        if calls[m]:
            n = len(calls[m]) / rounds[m]  # runs whose calls were recorded
            out, own = (sum(x) / n for x in ([c["output_tokens"] for _, c in calls[m]], [c["input_tokens"] - harness for _, c in calls[m]]))
            row += [rounds[m], f"{own:,.0f}", f"{out:,.0f}", f"{sum(c['seconds'] for _, c in calls[m]) / n:.0f}",
                    f"{(own * PRICE[0] + out * PRICE[1]) / 1e6:.2f}"]
        else:
            row += ["-"] * 5 if m == "session" else ["0"] * 5
        rows.append(row)
    text = table(["method", "runs", "replay CPU seconds", "model calls", "input tokens", "output tokens", "model seconds", "model cost, $"], rows)
    if everything:
        text += (f"\n\nPer run. Tokens of our own prompts; the harness added about {harness:,.0f} tokens to every call. List price on 2026-12-22: "
                 f"${PRICE[0]:g} per million input tokens and ${PRICE[1]:g} per million output tokens.")
        d = json.loads((ROOT / "data" / "model_calls.json").read_text())
        started, answered = (sum(x[k] for x in d[study].values()) for k in ("started", "answered"))
        text += f" {started} calls were started and {answered} answered in the required form; {d['repeated']} were repeated and {d['discarded']} answers discarded."
    return text


# ------------------------------------------------------------------ predictions of the model
def by_label(trace_omr: dict[str, float]) -> dict[str, float]:
    """OMR under the labels that the prompts use: letters for real traces, pattern names in the pilot."""
    if "-" in (first := next(iter(trace_omr))) and not first.startswith("twitter"):
        kinds = list(dict.fromkeys(t.rsplit("-", 1)[0] for t in trace_omr))
        return {k: float(np.mean([v for t, v in trace_omr.items() if t.rsplit("-", 1)[0] == k])) for k in kinds}
    return dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", trace_omr.values()))


def predictions(archives: list[dict]) -> str:
    """How well does the model foresee its own results?

    Error: distance between the predicted and the measured mean OMR, against the simplest guess,
    which is that a child scores like its first parent. Clusters: the share of the named data sets
    that are among the k that improve most (k = number of names), against two guesses that need no
    insight: k random data sets, and the k that improve most often over all other runs.
    """
    calls = []
    for run, d in enumerate(archives):
        by_id = {a["id"]: a for a in d["attempts"]}
        for a in d["attempts"]:
            if a["status"] == "ok" and a["round"] and a.get("parents") and by_id[a["parents"][0]]["status"] == "ok":
                parent = by_id[a["parents"][0]]
                before, after = by_label(parent["trace_omr"]), by_label(a["trace_omr"])
                gain = np.array([before[k] - after[k] for k in before])
                named = {list(before).index(x) for x in a.get("improves", [])}
                calls.append((run, a["round"], a.get("expected"), a["omr"], parent["omr"], gain, named))
    if not any(c[2] for c in calls):
        return ""
    often = {}  # how often every data set is among the three that improve most, without one run
    for run in range(len(archives)):
        often[run] = np.sum([np.isin(np.arange(len(c[5])), np.argsort(-c[5])[:3]) for c in calls if c[0] != run], axis=0)
    rows = []
    for name, some in [*((f"round {r}", [c for c in calls if c[1] == r]) for r in range(1, search.ROUNDS + 1)), ("all rounds", calls)]:
        if not some:
            continue
        guess = np.array([abs(c[2] - c[3]) for c in some if c[2] is not None])
        naive = np.array([abs(c[4] - c[3]) for c in some if c[2] is not None])
        up = np.mean([(c[2] < c[4]) for c in some if c[2] is not None])
        came = np.mean([(c[3] < c[4]) for c in some if c[2] is not None])
        hit, rare, chance = [], [], []
        for run, _, _, _, _, gain, named in some:
            if named:
                k = len(named)
                best = set(np.argsort(-gain)[:k].tolist())
                hit.append(len(best & named) / k)
                rare.append(len(best & set(np.argsort(-often[run])[:k].tolist())) / k)
                chance.append(k / len(gain))
        rows.append([name, len(some), f"{100 * np.median(guess):.2f}", f"{100 * np.median(naive):.2f}", f"{100 * up:.0f}%", f"{100 * came:.0f}%",
                     f"{100 * np.mean(hit):.0f}%", f"{100 * np.mean(rare):.0f}%", f"{100 * np.mean(chance):.0f}%"])
    return table(["", "legal children", "median error of the guess, points", "error of 'same as the parent'", "predicted to beat the parent",
                  "did beat the parent", "named data sets among the best", "always naming the usual ones", "chance"], rows)


# ------------------------------------------------------------------ the report
def build(study: str) -> str:
    frozen, layout = json.loads(select.frozen_path(study).read_text()), LAYOUT[study]
    s = stored(study)
    out_dir = ROOT / "results" / study
    figures = out_dir / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    archives = {m: [d for _, d in select.archives(study, m)] for m in METHOD if m in frozen["runs"]}
    equal = [m for m in archives if m in ("llm-guided", *layout.contrasts)]
    sources = layout.confirmatory or tuple(s.names())
    outcome = layout.outcome or tuple(s.names())
    others = tuple(n for n in s.names() if n not in outcome)
    base, candidate = frozen["comparator"]["name"], frozen["candidate"]
    plain = lambda xs: " and ".join(SOURCE.get(n, n) for n in xs)  # noqa: E731
    traffic = plain(outcome) if layout.outcome else "all patterns with equal weight"
    write_traces(s, out_dir / "traces.csv")
    write_runs(s, archives, frozen, outcome, out_dir / "runs.csv")
    plots.progress({METHOD[m]: [curve(a) for a in archives[m]] for m in equal}, figures / "search-progress.png")
    arms = [m for m in archives if m in (*equal, "llm-hidden", "gp-after-llm")]
    plots.finalists({METHOD[m]: s.run_means(m, outcome) for m in archives if m in (*arms, "llm-guided@8")},
                    s.mean(base, outcome), base, traffic, figures / "finalists-by-run.png")
    names = SOURCE | ({"metacdn": "Meta CDN, as tested"} if study == "extension" else {})
    plots.by_source(by_source_rows(s, base, sources, names), f"LLM candidate against {base}",
                    "Test traffic. Mean over three memory budgets per trace. Number of traces in brackets." if study != "pilot"
                    else "Synthetic test traffic. Number of traces in brackets.", figures / "candidate-by-source.png")
    curves = plots.miss_curves(s, base, figures / "miss-ratio-curves.png", {n: names.get(n, n) for n in s.names()})
    text = [f"# Results: {study}", "",
            "Written by `python -m rq2.report " + study + "` from the raw counts in `test/`. OMR and BMR are object and byte",
            "miss ratios in percent. Budgets of a trace, then traces of a source, then sources weigh the same.",
            "All policies on all traces: `traces.csv`. The finalist of every search run: `runs.csv`.", "",
            *([CDN_NOTE, "The figures of this report, `traces.csv` and the column `test_omr_all_sources` in `runs.csv` show these logs as tested, too.", ""] if study == "extension" else []),
            f"* candidate: `{candidate['rule']}` ({METHOD[candidate['method']]}, run {candidate['run']}, attempt {candidate['id']})",
            f"* comparator: {base}, the best baseline on validation traffic", "",
            "## Leaderboard", "",
            (f"OMR and interval: {plain(sources)}, equal weight. BMR: all sources." if layout.confirmatory
             else "Synthetic traffic: six patterns with ten test seeds each. Intervals cover only the randomness of the generators."), "",
            leaderboard(s, frozen, sources), "",
            *(["![Miss ratio by memory budget](figures/miss-ratio-curves.png)", ""] if curves else []),
            "## Question 1: candidate against comparator", "", question1(study, s, frozen, sources), "",
            *([loop_note(s, base), ""] if study == "pilot" else []),
            "![Candidate against comparator by source](figures/candidate-by-source.png)", "",
            f"The traces on which the candidate loses most (at most {WORST}):", "", regressions(s, base), "",
            *([worst_cell(s, base), "", "### Missed bytes", "",
               f"Apart from condition 2a this decides nothing. BMR and interval: {plain(sources)}, equal weight. The candidate has "
               f"{pct(s.mean('candidate', sources, 'bmr'))} there and {pct(s.mean('candidate', None, 'bmr'))} over all sources.", "", missed_bytes(s, sources), ""]
              if study != "pilot" else []),
            "## Question 2: search methods", "", f"Finalist of every run. Test traffic: {traffic}.", "", run_table(s, archives, frozen, [m for m in archives if m not in LONG], outcome), "",
            *([pilot_note(s), ""] if study == "pilot" else []),
            "Best development OMR after so many attempts, median over runs:", "", progress_table(archives, arms), "",
            f"Planned contrasts. Test traffic: {traffic}. Negative differences favour LLM-guided search. p is the exact signed-rank test over",
            "runs with the traffic fixed. \"Equivalent\": the interval over runs and traffic together lies within 1%.", "",
            question2(s, layout.contrasts, outcome), "",
            *(["The sentences of the plan. Each needs a significant advantage over every method named there; below 1% a difference is negligible.", "",
               claims(compare(s, layout.contrasts, outcome)), ""] if study != "pilot" else [])]
    if study == "development":
        text += ["Did the searches learn the task or the development clusters? The same finalists on three sets of clusters:", "",
                 generalisation(s, archives, frozen, outcome, figures / "generalisation.png"), "", "![Generalisation](figures/generalisation.png)", ""]
    text += ["Finalists of all runs against published formulas, more misses in % [interval over traffic], and how many runs beat them:", "",
             formula_table(s, [m for m in archives if m not in LONG and m != "session"], base, outcome), "",
             "How the children were made:", "", children_table(archives, [m for m in arms if m != "random"]), ""]
    if study != "pilot":
        text += ["### Exploratory contrasts", "", "Not planned from the start, outside the correction, used for no decision.", ""]
        for first, against, why in EXPLORATORY:
            if (some := tuple(m for m in against if m in s.runs)) and first in s.runs:
                why = why.replace("DISGUISED", recognised(archives["llm-hidden"]) if "llm-hidden" in archives else "")
                text += [why.replace("RELAYED", RELAYED if study == "extension" else "").strip(), "", question2(s, some, outcome, first), ""]
    for some in [(n,) for n in others if (s.source == n).sum() >= FEW] + ([others] if len(others) > 1 else []):
        text += [f"Secondary outcome, the planned contrasts on {plain(some)}:", "", question2(s, layout.contrasts, some), ""]
    text += ["<details><summary>All paired differences</summary>", "", f"OMR on {traffic} in percent and differences in points; negative differences favour LLM-guided search.", "",
             paired_table(s, layout.contrasts, outcome), "", "</details>", ""]
    if long := [m for m in archives if m in LONG]:
        points = {}
        for m in long:  # where both kinds of long runs reach the same budget, show them together
            points[LONG[m]] = np.concatenate([points.get(LONG[m], np.empty(0)), s.run_means(m, outcome)])
        plots.budgets(points, {f"LLM-guided, {search.ROUNDS * search.CHILDREN} attempts (median)": float(np.median(s.run_means("llm-guided", outcome)))},
                      "What evolution gains from more attempts", figures / "gp-attempts.png")
        variant, = {d["method"] for m in long for d in archives[m]}
        text += ["### More attempts for genetic programming", "",
                 f"The variant with the better validation median ({METHOD[variant]}) with larger budgets, looked at after several numbers of attempts.",
                 "These runs continue the first ten main runs of this variant, so the row with 32 attempts is no new evidence.",
                 f"Test on {plain(outcome)}.", "",
                 run_table(s, archives, frozen, [*long, "llm-guided"], outcome), "", "![GP by number of attempts](figures/gp-attempts.png)", ""]
    text += ["![Search progress](figures/search-progress.png)", "", "![Finalists by run](figures/finalists-by-run.png)", "",
             "## Cost of the searches", "", cost_table(study, [m for m in archives if "@" not in m]), ""]
    if foreseen := predictions(archives["llm-guided"]):
        text += ["## Predictions of the model (LLM-guided runs)", "", foreseen, ""]
    (out_dir / "report.md").write_text("\n".join(text))
    return "\n".join(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(LAYOUT))
    print(build(ap.parse_args().study))


if __name__ == "__main__":
    main()
