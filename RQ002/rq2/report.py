"""Tables and figures from saved raw counts. Runs no replay and calls no model.

    python -m rq2.report pilot
    python -m rq2.report development

Writes results/<study>/report.md and results/<study>/figures/*.png. The statistics are
those fixed in docs/PREREGISTRATION.md.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import numpy as np

from . import engine, plots, search, select, stats

ROOT = engine.ROOT
TESTS = {"pilot": ("synthetic",), "development": ("twitter", "transfer")}
CONFIRMATORY = ("twitter", "cloudphysics")  # enough independent traces for an interval
SOURCE = {"twitter": "Twitter", "cloudphysics": "CloudPhysics", "wikimedia": "Wikimedia", "metakv": "Meta KV"}
METHOD = {"llm-guided": "LLM-guided", "llm-no-feedback": "LLM without feedback", "gp-textbook": "GP, textbook",
          "gp-mixed": "GP, mixed mutations", "random": "Random search", "session": "This session's own run"}
CONTRASTS = ("gp-textbook", "gp-mixed", "llm-no-feedback", "random")
PAIRED_RUNS = 20


class Scores:
    """Miss ratios per trace, averaged over sampling seeds and memory budgets."""

    def __init__(self, study: str, tests: tuple[str, ...] | None = None):
        self.traces: list[str] = []
        self.sources: list[str] = []
        self.budgets: list[int] = []  # number of budgets per trace
        self.cell: dict[str, list[np.ndarray]] = {}    # label -> per trace: OMR of each budget
        self.byte: dict[str, list[np.ndarray]] = {}
        self.runs: dict[str, dict[int, list[float]]] = {}  # method -> run -> per trace OMR
        self.policy: dict[str, tuple[str, str]] = {}
        for t in tests or TESTS[study]:
            self._add(json.loads((ROOT / "results" / study / "test" / f"{t}.json").read_text()))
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


def pct(x: float, digits: int = 2) -> str:
    return f"{100 * x:.{digits}f}"


def table(head: list[str], rows: list[list], align: str | None = None) -> str:
    align = align or "l" + "r" * (len(head) - 1)
    mark = {"l": "---", "r": "---:"}
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join(mark[a] for a in align) + "|",
                      *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def label_of(label: str) -> str:
    return {"candidate": "**LLM candidate**", "Sampled LRU": "LRU on 8 samples", "GDSF-footprint": "GDSF, metadata counted as size",
            **{f"best of {m}": f"best rule of {v}" for m, v in METHOD.items()}}.get(label, label)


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


def question1(s: Scores, frozen: dict, sources: tuple[str, ...]) -> str:
    base, out = frozen["comparator"]["name"], []
    r = stats.improvement(s.by_source("candidate", sources), s.by_source(base, sources))
    bmr = s.mean("candidate", None, "bmr") - s.mean(base, None, "bmr")
    worst = max(((s.by_source("candidate")[n].mean() - s.by_source(base)[n].mean()), n) for n in s.names())
    out.append(table(["condition", "result", "met"], [
        ["1. fewer misses, interval above zero", str(r), "yes" if r.low > 0 else "no"],
        ["2a. BMR rises by at most 1 point", f"{100 * bmr:+.2f} points", "yes" if bmr <= 0.01 else "no"],
        ["2b. no source's OMR rises by more than 2 points", f"worst: {SOURCE.get(worst[1], worst[1])} {100 * worst[0]:+.2f} points",
         "yes" if worst[0] <= 0.02 else "no"]], "lrl"))
    out.append("\nBy source:\n")
    rows = []
    for n in s.names():
        c, b = s.by_source("candidate")[n], s.by_source(base)[n]
        few = len(c) < 10
        x = stats.improvement({n: c}, {n: b})
        rows.append([SOURCE.get(n, n), len(c), pct(c.mean()), pct(b.mean()),
                     f"{100 * x.value:+.1f}" + ("" if few else f" [{100 * x.low:+.1f}, {100 * x.high:+.1f}]"), f"{int((c < b).sum())} of {len(c)}"])
    out.append(table(["source", "traces", "candidate OMR", "comparator OMR", "fewer misses, %", "traces won"], rows))
    return "\n".join(out)


# ------------------------------------------------------------------ question 2
def run_table(s: Scores, archives: dict[str, list[dict]], frozen: dict) -> str:
    rows = []
    for m in METHOD:
        if m not in s.runs:
            continue
        t = s.run_means(m, None)
        v = [e["validation"] for e in frozen["runs"][m].values()]
        d = [curve(a)[-1] for a in archives[m]]
        waste = statistics.fmean(sum(a["status"] != "ok" for a in x["attempts"]) for x in archives[m])
        rows.append([METHOD[m], len(t), pct(np.median(d)), pct(np.median(v)), pct(np.median(t)), pct(t.mean()), pct(t.min()), pct(t.max()),
                     pct(t.std(ddof=1)) if len(t) > 1 else "-", f"{waste:.1f}"])
    return table(["method", "runs", "development, median", "validation, median", "test, median", "test, mean", "best run", "worst run",
                  "standard deviation", "wasted attempts per run"], rows)


def question2(s: Scores, sources: tuple[str, ...]) -> str:
    """The four planned contrasts of LLM-guided evolution, on one set of sources."""
    n = min(PAIRED_RUNS, *(len(s.runs[m]) for m in ("llm-guided", *CONTRASTS)))
    runs = list(range(1, n + 1))
    keep = np.isin(s.source, sources)
    a = s.run_means("llm-guided", sources, runs)
    p = {m: stats.signed_rank(a - s.run_means(m, sources, runs)) for m in CONTRASTS}
    adjusted = stats.holm(p)
    rows = []
    for m in CONTRASTS:
        b = s.run_means(m, sources, runs)
        d = stats.method_difference(s.matrix("llm-guided", runs)[:, keep], s.matrix(m, runs)[:, keep], s.source[keep].tolist())
        all_a, all_b = s.run_means("llm-guided", sources), s.run_means(m, sources)
        span = lambda i: f"[{100 * i.low:+.2f}, {100 * i.high:+.2f}]"  # noqa: E731
        rows.append([METHOD[m], f"{100 * d['runs'].value:+.2f}", span(d["runs"]), span(d["traffic"]), span(d["both"]),
                     f"{int((a < b).sum())}-{int((a > b).sum())}" + (f"-{int((a == b).sum())}" if (a == b).any() else ""),
                     f"{p[m]:.2g}", f"{adjusted[m]:.2g}", f"{stats.superiority(all_a, all_b):.2f}", f"{stats.mann_whitney(all_a, all_b):.2g}"])
    return table([f"LLM-guided against (runs 1-{n})", "misses, %", "interval over runs", "over traffic", "over both", "wins-losses", "p",
                  "p, Holm", "P(better)", "p, unpaired, all runs"], rows)


def curve(archive: dict) -> list[float]:
    """Best development score after every attempt; index 0 is the best starting rule."""
    best = min(a["omr"] for a in archive["attempts"] if a["round"] == 0)
    out = [best]
    for a in archive["attempts"]:
        if a["round"]:
            best = min(best, a["omr"]) if a["status"] == "ok" else best
            out.append(best)
    return out


def cost_table(archives: dict[str, list[dict]]) -> str:
    rows = []
    for m, runs in archives.items():
        calls = [a["call"] for r in runs for a in r["attempts"] if a.get("call", {}).get("output_tokens")]
        cpu = [sum(a.get("cpu_seconds", 0) for a in r["attempts"] if a["round"]) for r in runs]
        rows.append([METHOD[m], len(runs), f"{statistics.fmean(cpu):.0f}",
                     *([f"{sum(c['output_tokens'] for c in calls) / len(runs):,.0f}", f"{sum(c['input_tokens'] for c in calls) / len(runs):,.0f}",
                        f"{sum(c['seconds'] for c in calls) / len(runs):.0f}"] if calls else ["0", "0", "0"] if m != "session" else ["-"] * 3)])
    return table(["method", "runs", "replay CPU seconds per run", "output tokens per run", "input tokens per run", "model seconds per run"], rows)


# ------------------------------------------------------------------ the report
def build(study: str) -> str:
    frozen = json.loads(select.frozen_path(study).read_text())
    s = Scores(study)
    out_dir = ROOT / "results" / study
    figures = out_dir / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    archives = {m: [d for _, d in select.archives(study, m)] for m in METHOD if m in frozen["runs"]}
    sources = CONFIRMATORY if study == "development" else tuple(s.names())
    base = frozen["comparator"]["name"]
    plots.progress({METHOD[m]: [curve(a) for a in r] for m, r in archives.items() if m != "session"}, figures / "search-progress.png")
    plots.miss_curves(s, base, figures / "miss-ratio-curves.png", {n: SOURCE.get(n, n) for n in s.names()})
    plots.finalists({METHOD[m]: s.run_means(m, None) for m in archives if m != "session"},
                    s.mean(base), base, figures / "finalists-by-run.png")
    text = [f"# Results: {study}", "",
            "Written by `python -m rq2.report " + study + "` from the raw counts in `test/`. OMR and BMR are object and byte",
            "miss ratios in percent. Budgets of a trace, then traces of a source, then sources weigh the same.", "",
            f"* candidate: `{frozen['candidate']['rule']}` ({METHOD[frozen['candidate']['method']]}, run {frozen['candidate']['run']}, "
            f"attempt {frozen['candidate']['id']})", f"* comparator: {base}, the best baseline on validation traffic", "",
            "## Leaderboard", "",
            ("OMR and interval: " + " and ".join(SOURCE[n] for n in sources) + ", equal weight. BMR: all sources." if study == "development"
             else "Synthetic traffic: six patterns with ten test seeds each. Intervals cover only the randomness of the generators."), "",
            leaderboard(s, frozen, sources), "",
            "![Miss ratio by memory budget](figures/miss-ratio-curves.png)" if study == "development" else "", "",
            "## Question 1: candidate against comparator", "", question1(s, frozen, sources), "",
            "## Question 2: search methods", "", "Finalist of every run, on all test sources with equal weight:", "", run_table(s, archives, frozen), ""]
    if study == "development":
        text += ["Planned contrasts, on Twitter test clusters (primary outcome). Negative differences favour LLM-guided search.", "",
                 question2(s, ("twitter",)), "", "The same on the other systems (secondary outcome):", "",
                 question2(s, tuple(n for n in s.names() if n != "twitter")), ""]
    else:
        text += [question2(s, sources), ""]
    text += ["![Search progress](figures/search-progress.png)", "", "![Finalists by run](figures/finalists-by-run.png)", "",
             "## Cost of the searches", "", cost_table(archives), ""]
    (out_dir / "report.md").write_text("\n".join(text))
    return "\n".join(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(TESTS))
    print(build(ap.parse_args().study))


if __name__ == "__main__":
    main()
