"""The main study's LLM runs with a smaller model, next to those of the first model.

    python -m rq2.smaller

Plan and predictions: docs/SMALLER_MODEL.md. The runs are in results/smaller/: `rq2.llm --suite smaller` wrote the prompts and scored the answers,
`rq2.select smaller` chose the finalists, `rq2.final smaller` replayed them on the test traffic of the main study. `rq2.hybrid gp-mixed 1 20 --study
smaller` let genetic programming go on from the model's first eight proposals. This writes results/smaller/report.md from the stored counts. It
decides nothing.
"""
from __future__ import annotations

import functools
import json
import random
import statistics
from collections import defaultdict

import numpy as np

from . import dsl, engine, final, mechanisms, plots, report, search, select, stats
from .report import pct, table

ROOT = engine.ROOT
OUT = ROOT / "results" / "smaller"
ARMS = ("llm-guided", "llm-no-feedback")
HYBRID = "gp-after-llm"  # the first eight proposals of the guided runs, then genetic programming
NAME = {"llm-guided": "with feedback", "llm-no-feedback": "without feedback", "llm-guided@8": "with feedback, first 8 attempts", "llm-no-feedback@8": "without feedback, first 8 attempts",
        HYBRID: "with feedback, first 8 attempts, then 24 by genetic programming"}
TUNED = "tuned LRU-SP"  # the best of 40 pairs of constants on the search clusters, without a language model
SMALL = "smaller {}".format
TWITTER, DISKS = ("twitter",), ("cloudphysics",)
GP = ("gp-textbook", "gp-mixed")


@functools.lru_cache(None)
def lru_sp(rule: str) -> tuple[float, float] | None:
    """(c, d) if the rule is a multiple of age * (size + c) / (hits + d) with c >= 0 and d > 0, otherwise None."""
    try:
        node = dsl.parse(rule)
    except dsl.RuleError:
        return None

    def score(age: float, size: float, hits: float, res: float = 9e6, gap: float = 7.0) -> float:
        return dsl.evaluate(node, {"age": float(age), "res": float(res), "hits": float(hits), "size": float(size), "gap": float(gap)})
    small, large, hit = score(1000, 1000, 0), score(1000, 3000, 0), score(1000, 1000, 1)
    if not (small > 0 and large > small and 0 < hit < small):
        return None
    c, d = (3000 - 1000 * large / small) / (large / small - 1), hit / (small - hit)  # (3000 + c) / (1000 + c) and d / (1 + d) are known
    if c < -1e-6:
        return None
    rng, scale = random.Random(1), small / (1000 * (1000 + c) / d)
    for _ in range(1000):  # every order of magnitude, so that a rule cannot treat small values differently unseen
        age, size, more, gap = (round(10 ** rng.uniform(0, top)) for top in (6, 5, 6, 6))
        hits = rng.choice((0, 1, 2, 3, 5, 10, 40, 300))
        want = scale * age * (size + c) / (hits + d)
        if abs(score(age, size, hits, age + (more if hits else 0), gap if hits else age) - want) > 1e-6 * want:
            return None
    return round(c, 3), round(d, 3)


# What a rule can do that LRU-SP does not.
REFINED = {
    "small sizes are evened out": mechanisms.RULES[1][1],
    "a first request counts for less": lambda r, at: mechanisms.above(mechanisms.shield(r, at, 1, 0.5), 2.2)}  # 2 in LRU-SP
SPARED = mechanisms.RULES[6][1]
ALWAYS_FIRST = 50  # if objects without a hit score this many times higher, they practically always leave before all others; between 40 and 75 there is nothing


def with_property(rules: list[str], *tests) -> int:
    """How many rules have at least one of the properties?"""
    return sum(any(mechanisms.has(dsl.parse(r), t, mechanisms.RULE_POINTS) for t in tests) for r in rules)


@functools.lru_cache(None)
def discount(rule: str) -> float | None:
    """How many times higher an object without a hit scores than one with a hit that was idle as long (median, 2 in LRU-SP), if a first request counts for less."""
    if not with_property([rule], REFINED["a first request counts for less"]):
        return None
    node = dsl.parse(rule)
    return statistics.median(x for at in mechanisms.RULE_POINTS if (x := mechanisms.shield(node, at, 1, 0.5)) is not None)


def archives(arms: tuple[str, ...] = ARMS) -> dict[str, list[dict]]:
    """The finished runs of both models."""
    return {name(m): [d for _, d in select.archives(study, m)] for study, name in (("development", str), ("smaller", SMALL)) for m in arms}


def first_with_lru_sp(run: dict) -> int | None:
    """The round that brings LRU-SP or a near copy for the first time."""
    return next((a["round"] for a in run["attempts"] if a["round"] and lru_sp(a["rule"])), None)


def refined_at_once(run: dict) -> bool:
    """Do the first eight proposals contain LRU-SP with a constant other than those of the published formula?"""
    return any(found not in (None, (0, 1)) for found in (lru_sp(a["rule"]) for a in run["attempts"] if a["round"] == 1))


def formula(runs: dict[str, list[dict]]) -> dict[int, float]:
    """LRU-SP on the search clusters, for every run number. If the same formula is written in another order it can round differently, which changes a few
    decisions, so we take the most frequent score."""
    seen = defaultdict(list)
    for by in runs.values():
        for d in by:
            seen[d["seed"]] += [a["omr"] for a in d["attempts"] if a["round"] and a["status"] == "ok" and lru_sp(a["rule"]) == (0, 1)]
    return {seed: statistics.mode(x) for seed, x in seen.items() if x}


def discounted(runs: list[dict], published: dict[int, float]) -> list[tuple[bool, bool, bool]]:
    """All proposals in which a first request counts for less. Is it one of the first eight, do objects without a hit always leave first, is it better than LRU-SP?"""
    return [(a["round"] == 1, x > ALWAYS_FIRST, a["omr"] < published[d["seed"]] - 1e-9)
            for d in runs for a in d["attempts"] if a["round"] and a["status"] == "ok" and (x := discount(a["rule"]))]


def scores() -> report.Scores:
    """The test of the main study, with the finalists of the smaller model as further methods, and LRU-SP as if all runs had ended with it."""
    tests = []
    for t in report.LAYOUT["development"].tests:
        old, new = (json.loads((ROOT / "results" / study / "test" / f"{t}.json").read_text()) for study in ("development", "smaller"))
        if any(old[k] != new[k] for k in ("suite", "requests", "bytes")):
            raise SystemExit(f"{t}: the two tests replayed different traffic")
        old["runs"] |= {SMALL(m): by for m, by in new["runs"].items()}
        tests.append(old)
    s = report.Scores(tests)
    s.runs |= {f: dict.fromkeys(range(1, report.PAIRED_RUNS + 1), s.single[f]) for f in report.FORMULAS}
    return s


def best_rules(method: str) -> list[float]:
    """The best score of every run on the search clusters."""
    own = method.startswith(SMALL(""))
    return [report.curve(d)[-1] for _, d in select.archives("smaller" if own else "development", method.removeprefix(SMALL("")))]


def draw(runs: dict[str, list[dict]]) -> None:
    """The progress of all runs in `runs`, those of the hybrid included."""
    who = {**{m: report.METHOD[m] for m in ARMS}, HYBRID: "GP"}
    plots.two_models({(model, who[m]): [report.curve(d) for d in runs[name(m)]] for model, name in (("first model", str), ("smaller model", SMALL)) for m in who},
                     {"LRU-SP": statistics.fmean(formula(runs).values())}, "The smaller model starts at LRU-SP; with feedback it improves by 0.2 points", OUT / "search-progress.png")


def draw_lead(s: report.Scores) -> None:
    """How far everybody is ahead of the better form of genetic programming on the new Twitter clusters. Stands at the top of the README."""
    def lead(method: str) -> stats.Interval:
        d = report.compare(s, ("gp-mixed",), TWITTER, method)["gp-mixed"].difference["both"]
        return stats.Interval(-d.value, -d.high, -d.low)
    rows = []
    for heading, name in (("The larger model", str), ("The smaller model", SMALL)):
        rows += [(heading, None), *((text, {"rules written by an LLM": lead(name(m))}) for text, m in (
            ("sees how its rules do, 32 attempts", "llm-guided"), ("sees no scores, 32 attempts", "llm-no-feedback"), ("only the first 8 attempts", "llm-guided@8")))]
    rows += [("No LLM", None), *((text, {"without an LLM": lead(m)}) for text, m in (
        ("random search, 32 attempts", "random"), ("LRU-SP, published in 2000", "LRU-SP"), ("LRU-SP, two constants tuned", TUNED)))]
    plots.leads(rows, {"rules written by an LLM": plots.CANDIDATE, "without an LLM": plots.SOFT}, "ordinary evolution", "The LLM is about as far ahead without feedback, or after eight attempts",
                "Compared with genetic programming, on 19 Twitter clusters that no search had used. 95% intervals.", OUT / "lead.png")


def gain(run: dict) -> float:
    """By how much attempts 9 to 32 improve the best rule on the search clusters, in points."""
    curve = report.curve(run)
    return 100 * (curve[search.CHILDREN] - curve[-1])


def wasted(runs: list[dict]) -> float:
    own = [a["status"] != "ok" for d in runs for a in d["attempts"] if a["round"]]
    return sum(own) / len(own)


def extra_from_feedback(s: report.Scores, sources: tuple[str, ...] = TWITTER, samples: int = stats.BOOTSTRAPS, seed: int = 1) -> stats.Interval:
    """How much more feedback helps the smaller model than the first one: misses with / without feedback - 1, smaller minus first. Negative: it
    helps the smaller model more. Runs with the same number and systems are drawn again together for all four arms."""
    keep = np.isin(s.source, sources)
    if len(set(s.source[keep].tolist())) != 1:
        raise ValueError("one source at a time")
    arms = [s.matrix(m, range(1, report.PAIRED_RUNS + 1))[:, keep] for m in (SMALL(ARMS[0]), SMALL(ARMS[1]), *ARMS)]
    (n, k), rng = arms[0].shape, np.random.default_rng(seed)
    runs, traces = (rng.multinomial(x, np.full(x, 1 / x), samples) / x for x in (n, k))
    a, b, c, d = (((runs @ x) * traces).sum(1) for x in arms)
    means = [x.mean() for x in arms]
    low, high = np.quantile(a / b - c / d, (0.025, 0.975))
    return stats.Interval(float(means[0] / means[1] - means[2] / means[3]), float(low), float(high))


def write_up() -> str:
    s, runs, hybrid = scores(), archives(), archives((HYBRID,))
    frozen = {name(m): e for study, name in (("development", str), ("smaller", SMALL)) for m, e in final.load(study)["runs"].items()}
    label = {m: f"first model, {what}" for m, what in NAME.items()} | {SMALL(m): f"smaller model, {what}" for m, what in NAME.items()} | {m: report.METHOD[m] for m in (*GP, "random")} | {TUNED: "LRU-SP with two tuned constants"}
    guided, blind, early, then_gp = SMALL("llm-guided"), SMALL("llm-no-feedback"), SMALL("llm-guided@8"), SMALL(HYBRID)

    def versus(a: str, b: str, sources: tuple[str, ...] = TWITTER):
        """Misses of `a` against `b`, pairs of runs with the same number."""
        return report.compare(s, (b,), sources, a)[b]

    def row(a: str, b: str) -> list[str]:
        out = [f"{label[a]} against {label[b]}"]
        for sources in (TWITTER, DISKS):
            c = versus(a, b, sources)
            r = c.difference["both"]
            out += [f"{-100 * r.value:+.1f} [{-100 * r.high:+.1f}, {-100 * r.low:+.1f}]", f"{int((c.d < 0).sum())} of {len(c.d)}"]
        return out

    methods = [*NAME, *map(SMALL, NAME), *GP, "random"]
    found = {m: [first_with_lru_sp(d) for d in runs[m]] for m in runs}
    in_first = {m: sum(r == 1 for r in x) for m, x in found.items()}
    lead = lambda a, where: float(np.mean(s.run_means("gp-mixed", where, range(1, 21)) - s.run_means(a, where, range(1, 21))))  # noqa: E731
    share, gains = [lead(early, where) / lead(guided, where) for where in (TWITTER, DISKS)], {m: statistics.median(map(gain, x)) for m, x in (runs | hybrid).items()}
    against_gp = [versus(guided, m).difference["both"] for m in GP]
    models, feedback, blindly = (versus(guided, m).difference["both"] for m in ("llm-guided", blind, then_gp))
    extra = {n: extra_from_feedback(s, (n,)) for n in (*TWITTER, *DISKS)}
    spare = [int(r) for r, e in frozen["llm-guided"].items() if with_property([e["rule"]], SPARED)]
    harm = [100 * float(s.run_means("llm-guided", TWITTER, r).mean() / s.run_means("llm-no-feedback", TWITTER, r).mean() - 1) for r in (spare, [r for r in range(1, 21) if r not in spare])]
    everything = runs | hybrid
    less = {m: discounted(x, formula(everything)) for m, x in everything.items()}
    yes = {True: "yes", False: "**no**"}
    calls = {m: [a["call"] for d in runs[m] for a in d["attempts"] if a.get("call", {}).get("output_tokens")] for m in runs}
    held = [
        ("1. LRU-SP or a near copy among the first eight proposals in at least 15 of 20 guided runs", f"{in_first[guided]} of 20", in_first[guided] >= 15),
        ("2. at least 4% fewer misses than both forms of genetic programming, intervals above zero", " and ".join(f"{-100 * r.value:.1f}% [{-100 * r.high:.1f}, {-100 * r.low:.1f}]" for r in against_gp),
         all(-r.value >= 0.04 and r.high < 0 for r in against_gp)),
        ("3. more misses than the first model, but less than 3% more", f"{100 * models.value:+.1f}% [{100 * models.low:+.1f}, {100 * models.high:+.1f}]", 0 < models.value < 0.03),
        ("4. at least 80% of the lead over the mixed form after eight attempts", f"{100 * share[0]:.0f}%", share[0] >= 0.8),
        ("5. with and without feedback less than 1% apart on the test clusters", f"{100 * feedback.value:+.1f}% [{100 * feedback.low:+.1f}, {100 * feedback.high:+.1f}]", abs(feedback.value) < 0.01),
        ("6. attempts 9 to 32 improve the best rule on the search clusters by more than 0.26 points", f"{gains[guided]:.2f} points", gains[guided] > 0.26),
        ("7. more than 2% of the attempts wasted", f"{100 * wasted(runs[guided] + runs[blind]):.1f}%", wasted(runs[guided] + runs[blind]) > 0.02),
        ("8. genetic programming after the first eight proposals improves the best rule on the search clusters by less than 0.10 points", f"{gains[then_gp]:.2f} points", gains[then_gp] < 0.10),
        ("9. the guided runs have fewer misses than these runs, interval above zero", f"{-100 * blindly.value:.1f}% [{-100 * blindly.high:.1f}, {-100 * blindly.low:.1f}]", blindly.high < 0)]
    text = ["# The LLM runs once more with a smaller model", "", "Written by `python -m rq2.smaller`. Plan and predictions: [docs/SMALLER_MODEL.md](../../docs/SMALLER_MODEL.md). Predictions 1 to 7 were committed before the first",
            "call, 8 and 9 after these runs had been tested and before genetic programming went on from them. This decides nothing: the test traffic had been open since", "the main study.", "",
            "## Finalists of the runs", "", "Median miss ratios in percent, 20 runs each (genetic programming and random search 40). First column: the best rule of a run on the nine search clusters; then its finalist.", "",
            table(["runs", "search clusters", "validation clusters", "**test clusters** (Twitter)", "CloudPhysics", "best and worst run, test clusters"],
                  [[label[m], pct(statistics.median(best_rules(m))), pct(statistics.median(e["validation"] for e in frozen[m].values())), pct(np.median(s.run_means(m, TWITTER))), pct(np.median(s.run_means(m, DISKS))),
                    f"{pct(s.run_means(m, TWITTER).min())} - {pct(s.run_means(m, TWITTER).max())}"] for m in methods], "lrrrrr"), "",
            "## Comparisons", "", "Fewer misses in percent [95% interval over runs and clusters], and how many of the 20 pairs of runs the first one wins. Positive: the first has fewer misses.", "",
            table(["", "Twitter test clusters", "pairs won", "CloudPhysics", "pairs won"],
                  [row(guided, m) for m in (*GP, "random")] + [row(a, b) for a, b in (
                      (blind, GP[0]), (blind, GP[1]), (early, GP[1]), (guided, blind), (guided, early), (blind, SMALL("llm-no-feedback@8")), (guided, then_gp), ("llm-guided", guided),
                      ("llm-no-feedback", blind), ("llm-guided@8", early), ("llm-guided", "llm-no-feedback"), (TUNED, guided))], "lrrrr"), "",
            f"Of the lead over the mixed form of genetic programming {100 * share[0]:.0f}% is there after eight attempts on the Twitter test clusters and {100 * share[1]:.0f}% on CloudPhysics.", "",
            f"Not planned: does feedback help the smaller model more than the first? Its effect on the misses of the finalists, smaller model minus first: {100 * extra['twitter'].value:+.1f}% "
            f"[{100 * extra['twitter'].low:+.1f}, {100 * extra['twitter'].high:+.1f}] on the Twitter test clusters, {100 * extra['cloudphysics'].value:+.1f}% [{100 * extra['cloudphysics'].low:+.1f}, "
            f"{100 * extra['cloudphysics'].high:+.1f}] on CloudPhysics. Negative: it helps the smaller model more. Part of this is damage to the first model: the {len(spare)} of its guided runs whose finalist spares "
            f"new objects have {harm[0]:.1f}% more misses on the Twitter test clusters than the runs without feedback that have the same numbers, the other {20 - len(spare)} have {-harm[1]:.1f}% fewer.", "",
            "## What the model brings along, and what the other attempts add", "",
            table(["runs", "LRU-SP or a near copy in the first eight proposals", "... with constants of its own", "LRU-SP only in a later round", "never", "best rule on the search clusters after 8 attempts, median", "improvement by attempts 9 to 32, median, points", "attempts wasted"],
                  [[label[m], f"{in_first[m]} of {len(x)}", sum(map(refined_at_once, runs[m])), sum(r is not None and r > 1 for r in x), sum(r is None for r in x), pct(statistics.median(report.curve(d)[8] for d in runs[m])), f"{gains[m]:.2f}", f"{100 * wasted(runs[m]):.1f}%"]
                   for m, x in found.items()], "lrrrrrrr"), "",
            f"Genetic programming, when it goes on from the same first eight proposals, improves the best rule on the search clusters in {sum(gain(d) > 1e-9 for d in hybrid[then_gp])} of 20 runs of the smaller model, "
            f"by {gains[then_gp]:.2f} points in the median, and in {sum(gain(d) > 1e-9 for d in hybrid[HYBRID])} of 20 runs of the first model, by {gains[HYBRID]:.2f}. With feedback the smaller model "
            f"improves it in {sum(gain(d) > 1e-9 for d in runs[guided])} runs, without in {sum(gain(d) > 1e-9 for d in runs[blind])}.", "",
            "## What the finalists share", "", "Counted by behaviour, not by text, as in [mechanisms.md](../development/mechanisms.md): 100 bytes score less than 1.7 times as high as 50; an object without a hit scores more than 2.2 times",
            "as high as one with a hit that was idle as long (2 in LRU-SP); and an object without hits gets a grace period, which hurts on new systems.", "",
            table(["runs", *REFINED, "one of the two or both", "new objects are spared at first"],
                  [[label[m], *(f"{with_property(rules, *tests)} of {len(rules)}" for tests in (*zip(REFINED.values()), tuple(REFINED.values()), (SPARED,)))]
                   for m in (*NAME, *map(SMALL, NAME)) for rules in [[e["rule"] for e in frozen[m].values()]]], "lrrrr"), "",
            "## How much less a first request counts", "", f"Only proposals in which it counts for less than in LRU-SP, on the search clusters. \"Always first\": objects without a hit score more than {ALWAYS_FIRST} times as high as others that were",
            "idle as long, so they practically always leave before them. \"Better\": fewer misses than LRU-SP on the search clusters.", "",
            table(["runs", "first 8 attempts, always first", "first 8 attempts, less extreme", "attempts 9 to 32, always first", "attempts 9 to 32, less extreme"],
                  [[label[m], *(f"{len(b)}, {sum(b)} better" for early_, always in ((True, True), (True, False), (False, True), (False, False)) for b in [[z for x, y, z in less[m] if (x, y) == (early_, always)]])]
                   for m in (*runs, then_gp)], "lrrrr"), "",
            "## What we had predicted", "", table(["prediction", "result", "held"], [[a, b, yes[bool(c)]] for a, b, c in held], "lll"), "",
            "## The calls", "", table(["runs", "calls", "output tokens per call", "seconds per call", "other tools used"],
                                       [[label[m], len(c), f"{statistics.fmean(x['output_tokens'] for x in c):,.0f}", f"{statistics.fmean(x['seconds'] for x in c):.0f}", sum(x["tools"] != ["StructuredOutput"] for x in c)] for m, c in calls.items()], "lrrrr"), ""]
    return "\n".join(text)


def main() -> None:
    text = write_up()
    draw(archives((*ARMS, HYBRID)))
    draw_lead(scores())
    (OUT / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
