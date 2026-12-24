"""The tables of README.md and docs/RESULTS.md against the stored raw results, and their links against the files."""
import csv
import importlib.util
import json
import re
import statistics

import numpy as np
import pytest

from rq2 import engine, final, followup, fourth, mechanisms, report, select, smaller, stats, third
from test_second_simulator import second

ROOT = engine.ROOT
TEXTS = (ROOT / "README.md", ROOT / "docs/RESULTS.md")
BOTH = ("twitter", "cloudphysics")
ROUNDING = 1.0001  # the texts may round the last digit up or down when the next one is a 5

LEADERBOARDS = {
    "development": ("**Main study** ([all policies]", ("twitter", "cloudphysics", "wikimedia", "metakv"), {
        "GDSF (1998)": "GDSF", "frozen rule of the LLM": "candidate", "control: LRU-SP with two added constants, best of 40 settings": "tuned LRU-SP", "LRU-SP (2000)": "LRU-SP",
        "S3-FIFO (2023)": "S3-FIFO", "ARC (2003)": "ARC", "SIEVE (2024)": "SIEVE", "LRU": "LRU", "LRU among eight random objects": "Sampled LRU"}),
    "extension": ("**Extension** ([all policies]", ("twitter", "cloudphysics", "metacdn", "tencentphoto"), {
        "frozen program of the project's AI": "candidate", "control: the model's ideas in simpler form, best of 40 settings": "tuned GDSF with a capped count and ghosts",
        "GDSP (2000), first request as in the paper": "GDSP, first request as in the paper", "best program of genetic programming": "best of gp", "GDSF (1998)": "GDSF",
        "frozen rule of the main study": "candidate of the main study", "S3-FIFO (2023)": "S3-FIFO", "ARC (2003)": "ARC", "SIEVE (2024)": "SIEVE", "LRU": "LRU"})}

METHODS = {"LLM-guided": ("llm-guided", None), "LLM without feedback": ("llm-no-feedback", "llm-no-feedback"),
           "genetic programming, textbook": ("gp-textbook", "gp-textbook"), "genetic programming, mixed": ("gp-mixed", "gp-mixed"), "random search": ("random", "random"),
           "only the first 8 attempts of the LLM-guided runs": ("llm-guided@8", "llm-guided@8"), "those 8, then 24 by genetic programming": ("gp-after-llm", "gp-after-llm"),
           "smaller model, LLM-guided": (smaller.SMALL("llm-guided"),) * 2, "smaller model without feedback": (smaller.SMALL("llm-no-feedback"),) * 2}

ABLATIONS = {
    "development": ("| change to the rule |", {
        "no hits": "without hits: idle time x size", "no size": "without size", "the first request counts 1": "never hit counts 1", "hits never fade": "hits never fade",
        "the 30 bytes not added": "30 bytes of metadata not added", "no idle time in front": "without the factor idle time", "no hit count": "no count, only the ratio of active to idle time"}),
    "extension": ("| change to the program |", {
        "without the clock": "without the clock L", "without the size": "without the size", "the 40 bytes not added": "the 40 bytes of metadata not added to the size",
        "without the hit count": "without the count of hits and the memory of evicted objects, which feeds it",
        "no memory of evicted objects": "no memory of evicted objects", "memory, but no bonus": "on return only half the old count, no bonus", "the same bonus of 2": "constant bonus of 2",
        "bonus by requests": "bonus graded by requests, not by the clock", "a fixed bonus of 6": "bonus of 6 only if one more hit would have kept the object",
        "old count forgotten": "on return only the bonus, old count forgotten", "an object never hit gets 1": "an object never hit gets 1 credit instead of 0.5",
        "credit without a limit": "credit without limit", "a hard limit of 17": "credit with a hard limit of 17"})}


PARTS = {"the clock": "without the clock L", "the size": "without the size", "hits and the memory": "without the count of hits and the memory of evicted objects, which feeds it",
         "memory of evicted objects alone": "no memory of evicted objects", "first request counts half": "an object never hit gets 1 credit instead of 0.5",
         "limited credit": "credit without limit", "bonus only if": "constant bonus of 2", "the same graded by": "bonus of 6 only if one more hit would have kept the object"}


READINGS = ("meta-cdn-parts", "meta-cdn-pieces", "meta-cdn-later")  # scripts/partial_requests.py


def both_texts() -> str:
    return "\n\n".join(p.read_text() for p in TEXTS)


def plain(cell: str) -> str:
    return cell.strip().strip("*").strip()


def rows(after: str) -> list[list[str]]:
    """The first table that starts at or behind a piece of text, without its two header lines."""
    text = both_texts()
    assert text.count(after) == 1, after
    lines = text[text.index(after):].splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("|"))
    last = next(i for i, line in enumerate(lines) if i > first and not line.startswith("|"))
    return [[plain(c) for c in re.split(r"(?<!\\)\|", line)[1:-1]] for line in lines[first + 2:last]]


def numbers(text: str) -> list[tuple[float, float]]:
    """Every number in a text, with half a unit of its last digit."""
    return [(float(x.replace(",", "")), 0.5 * 10.0 ** -len(x.partition(".")[2])) for x in re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)]


def agree(text: str, *expected: float) -> None:
    found = numbers(text)
    assert len(found) == len(expected), (text, expected)
    for (shown, half), true in zip(found, expected):
        assert abs(shown - true) <= half * ROUNDING, f"{text!r}: {shown} is not {true:.4f}"


def with_preferred(path) -> report.Scores:
    """Raw counts of the third or the fourth test; "preferred" is the guided finalist with the fewest misses in validation."""
    counts = json.loads(path.read_text())
    run = json.loads((ROOT / "frozen/extension.json").read_text())["best_of_method"]["llm-guided"]["run"]
    counts["policies"]["preferred"] = counts["runs"]["llm-guided"][str(run)]
    return report.Scores([counts])


def scores(study: str) -> report.Scores:
    tests = [json.loads((ROOT / "results" / study / "test" / f"{t}.json").read_text()) for t in report.LAYOUT[study].tests]
    if study == "extension":
        tests[0]["policies"] |= json.loads((ROOT / "results/followup/raw/reserve-gdsp.json").read_text())["policies"]
    return report.Scores(tests)


@pytest.mark.parametrize("study", LEADERBOARDS)
def test_leaderboard(study):
    after, sources, labels = LEADERBOARDS[study]
    s, table = scores(study) if study == "development" else report.Scores(followup.repaired()), rows(after)
    assert {r[0] for r in table} == set(labels)
    for name, average, against, *by, missed_bytes in table:
        label = labels[name]
        agree(missed_bytes, 100 * s.mean(label, BOTH, "bmr"))
        agree(average, 100 * s.mean(label, BOTH))
        if label == "GDSF":
            assert against == ""
        else:
            r = stats.improvement(s.by_source(label, BOTH), s.by_source("GDSF", BOTH))
            sign = 1 if "fewer" in against else -1
            assert ("fewer" in against) == (r.value > 0) and ("more" in against) == (r.value < 0)
            low, high = sorted((sign * 100 * r.low, sign * 100 * r.high))
            agree(against, sign * 100 * r.value, low, high)
        assert len(by) == len(sources)
        for shown, source in zip(by, sources):
            agree(shown, 100 * s.by_source(label)[source].mean())


def frozen_runs() -> dict[str, dict[str, dict]]:
    """The finalists of all runs of the main study and of its runs with the smaller model."""
    return {name(m): by for study, name in (("development", str), ("smaller", smaller.SMALL)) for m, by in final.load(study)["runs"].items()}


def test_search_methods():
    s, frozen = smaller.scores(), frozen_runs()
    with open(ROOT / "results/development/runs.csv") as f:
        finalists = list(csv.DictReader(f))
    table = rows("| method, 32 attempts per run |")
    assert {r[0] for r in table} == set(METHODS)
    for name, runs, *medians, against in table:
        method, rival = METHODS[name]
        assert int(runs) == len(s.runs[method])
        agree(medians[0], 100 * statistics.median(smaller.best_rules(method)))
        agree(medians[1], 100 * statistics.median(e["validation"] for e in frozen[method].values()))
        agree(medians[2], 100 * float(np.median(s.run_means(method, ("twitter",)))))
        for k, shown in (("validation_omr", medians[1]), ("test_omr", medians[2])):
            if mine := [100 * float(r[k]) for r in finalists if r["method"] == method]:
                agree(shown, statistics.median(mine))
        if rival is None:
            assert against == ""
            continue
        c = report.compare(s, (rival,), ("twitter",))[rival]
        both, sign = c.difference["both"], -1 if "fewer" in against else 1
        low, high = sorted((sign * 100 * both.low, sign * 100 * both.high))
        won = [float((c.d < 0).sum()), float(len(c.d))] if "pairs" in against else []
        agree(against, sign * 100 * c.difference["runs"].value, low, high, *won)
        assert ("negligible" in against) == ("negligible" in c.words)


@pytest.mark.parametrize("study", ABLATIONS)
def test_ablations(study):
    after, names = ABLATIONS[study]
    listed = {v["what"]: v for v in json.loads((ROOT / "results" / study / "ablation-test.json").read_text())}
    table = rows(after)
    assert len(table) == len(names)
    for change, saved in table:
        v = listed[next(long for short, long in names.items() if change.startswith(short))]
        expected = [100 * x for x in v["candidate_saves"]]
        if "Twitter" in saved:
            expected += [100 * v["candidate_saves_by_source"][n] for n in BOTH]
        agree(saved, *expected)


def test_parts_of_the_program():
    listed = {v["what"]: v["candidate_saves"] for v in json.loads((ROOT / "results/extension/ablation-test.json").read_text())}
    s = report.Scores([json.loads((third.OUT / "raw" / "parts.json").read_text())])
    lead = lambda other: [100 * x for x in (lambda i: (i.value, i.low, i.high))(followup.fewer(s, third.PROGRAM, other, sources=third.DECIDE))]  # noqa: E731
    table = rows("| part of the program |")
    assert len(table) == len(PARTS)
    for part, saved, later, _ in table:
        without = next(long for short, long in PARTS.items() if part.startswith(short))
        agree(saved, *(100 * x for x in listed[without]))
        agree(later, *lead(without))
    prose = " ".join(both_texts().split())
    base = json.loads((third.OUT / "raw" / "counts.json").read_text())["policies"][third.BASE]
    counts = json.loads((third.OUT / "raw" / "parts.json").read_text())
    counts["policies"][third.BASE] = base
    both = report.Scores([counts])
    for pattern, values in {
        r"the clock is worth less there, (.*?), and the memory of evicted objects more, (.*?)\. The fine": [*lead("without the clock L"), *lead("no memory of evicted objects")],
        r"The hard limit is again (\S+)% better than the smooth one": [-lead("credit with a hard limit of 17")[0]],
        r"with it the program would have had (\S+)% fewer misses than GDSF": [100 * followup.fewer(both, "credit with a hard limit of 17", third.BASE, sources=third.DECIDE).value],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)


def test_times():
    labels = {"LRU": ("LRU", "LRU"), "S3-FIFO": ("S3-FIFO", "S3-FIFO"), "GDSF": ("GDSF", "GDSF"),
              "frozen rule of the main study": ("candidate", "candidate of the main study"), "frozen program of the extension": (None, "candidate")}
    timings = [json.loads((ROOT / f).read_text())["timings"] for f in ("results/development/native-test.json", "results/extension/native-reserve.json")]

    def typical(rows_: list[dict], policy: str, what: str) -> float:
        of: dict[str, list[float]] = {}
        for r in rows_:
            if r["policy"] == policy and not r["fixed"]:
                of.setdefault(r["trace"], []).append(r[what])
        return statistics.fmean(statistics.median(v) for v in of.values())

    table = rows("| policy | CPU time per request, GDSF = 1 |")
    assert {r[0] for r in table} == set(labels)
    for name, ratio, p99, p999, _ in table:
        used = [(t, x) for t, x in zip(timings, labels[name]) if x]
        ratios = [report.cpu_ratio(t, x, "GDSF") for t, x in used]
        agree(ratio.replace("- /", ""), *ratios, *([typical(t, x, "ns") for t, x in used] if name == "GDSF" else []))
        for shown, what in ((p99, "p99"), (p999, "p999")):
            agree(shown.replace("- /", ""), *(typical(t, x, what) for t, x in used))


def raw(*names: str) -> list[dict]:
    return [json.loads((followup.OUT / "raw" / f"{n}.json").read_text()) for n in names]


def test_second_test():
    """The table on the follow-up test. Differences are quoted without a sign, so the words "fewer" and "below" are checked, too."""
    second, first = report.Scores(raw("twitter", "transfer")), json.loads((ROOT / "results/extension/test/reserve.json").read_text())
    first["policies"] |= raw("reserve-gdsp")[0]["policies"]
    both = report.Scores([first, *raw("twitter", "transfer")])
    program, base = followup.PROGRAM, followup.BASE
    percent = lambda r: [100 * r.value, 100 * r.low, 100 * r.high]  # noqa: E731
    against = lambda other, s=second: percent(followup.fewer(s, program, other))  # noqa: E731
    won = lambda s: int((s.per_trace(program) < s.per_trace(base))[np.isin(s.source, BOTH)].sum())  # noqa: E731
    points = [100 * (second.by_source(base)[n].mean() - second.by_source(program)[n].mean()) for n in ("wikimedia", "metakv")]
    gp, joint = (report.compare(s, ("gp",), ("twitter",))["gp"] for s in (second, both))
    batch = report.compare(second, ("llm-guided@8",), ("twitter",))["llm-guided@8"].difference["runs"].value
    charged, free = (report.Scores(raw(n)) for n in ("reserve", "reserve-metadata-free"))
    count = lambda s: percent(followup.fewer(s, followup.RATIO, followup.COUNT))  # noqa: E731
    expected = [
        ("program against GDSF, 19", [*against(base), won(second)]), ("... its miss ratio on Wikimedia", points),
        ("program against GDSP, first request as in the paper", against(followup.PAPER)), ("program against GDSP as our grid had tuned it", against(followup.GDSP)),
        ("program against the control", against(followup.CONTROL)), ("program against its simpler version", against(next(iter(followup.simpler())))),
        ("finalists of the guided runs", [-100 * gp.difference["runs"].value, (gp.d < 0).sum(), len(gp.d), gp.p]),
        ("... with the ten clusters", [-100 * joint.difference["both"].value, -100 * joint.difference["both"].high, -100 * joint.difference["both"].low]),
        ("... against their own first eight", [abs(100 * batch)]),
        ("rule of the main study without its hit count", count(charged)), ("... with free bookkeeping", count(free))]
    table = rows("### A second test on other systems")
    assert len(table) == len(expected)
    for (question, _, result), (start, values) in zip(table, expected):
        assert question.startswith(start)
        agree(result.replace("**", ""), *values)
        assert values[0] > 0 or not any(word in result for word in ("fewer", "below"))

    vote, median = "best of llm-guided", lambda s: 100 * float(np.median([1 - x for x in s.run_means("llm-guided", BOTH) / s.mean(base, BOTH)]))  # noqa: E731
    fewer_bytes = lambda other: 100 * stats.improvement(both.by_source(program, BOTH, "bmr"), both.by_source(other, BOTH, "bmr")).value  # noqa: E731
    disks = report.compare(both, ("gp",), ("cloudphysics",))["gp"].difference

    prose = " ".join(both_texts().split())
    for pattern, values in {
        r"Over both tests the program has (.*?) of 89 systems\. Its worst result is (.*?)% more":
            [*against(base, both), won(both), 100 * (both.per_trace(program) / both.per_trace(base) - 1).max()],
        r"The best of the 20 separate LLM-guided runs comes out the same: (.*?\])": percent(followup.fewer(both, vote, base)),
        r"as judged by validation traffic, does as well: it saves (\S+)% in the first two tests together": [100 * followup.fewer(both, vote, base).value],
        r"The median run saves (\S+ \S+), \S+ and \S+% in the four tests": [median(report.Scores([first])), median(second)],
        r"In the first two tests together it misses (.*?) than ARC": [fewer_bytes(base), -fewer_bytes("S3-FIFO"), -fewer_bytes("ARC")],
        r"its guided runs have (\S+)% fewer misses than genetic programming on the (29) Twitter clusters of the first two tests \((.*?)%\), (\S+)% on their (60) CloudPhysics machines \((.*?)%\)":
            [-100 * joint.difference["runs"].value, 29, -100 * joint.difference["both"].high, -100 * joint.difference["both"].low, -100 * disks["runs"].value, 60, -100 * disks["both"].high, -100 * disks["both"].low],
        r"1\.0% fewer in the second test \[(.*?)\]": against(followup.CONTROL)[1:],
        r"It saves (\S+)% in the first two tests together \[(.*?)\]": percent(followup.fewer(both, followup.CONTROL, base)),
        r"beforehand, confirm it: (\S+)% on 49 systems \((.*?)%\)": against(base),
        r"without them the program's lead is (.*?)%": [100 * followup.fewer(report.Scores(followup.without(raw("twitter", "transfer"), followup.SEEN)), program, base).value],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree((" ".join(found[0]) if isinstance(found[0], tuple) else found[0]).replace("S3-FIFO", ""), *values)


def test_third_test():
    """The tables and sentences on the third test, and those on all four."""
    program, base, three, cloud = third.PROGRAM, third.BASE, third.DECIDE, fourth.NEW
    s, last = with_preferred(third.OUT / "raw" / "counts.json"), with_preferred(fourth.OUT / "raw" / "new-volumes.json")
    percent = lambda r: [100 * r.value, 100 * r.low, 100 * r.high]  # noqa: E731
    fewer = lambda a, b, sources=three: followup.fewer(s, a, b, sources=sources)  # noqa: E731
    lead = lambda a, b=base, q=three: percent(fewer(a, b, q))  # noqa: E731
    in_fourth = lambda a, b=base: percent(followup.fewer(last, a, b, sources=cloud))  # noqa: E731
    won = lambda label, sources=three: int((s.per_trace(label) < s.per_trace(base))[np.isin(s.source, sources)].sum())  # noqa: E731
    names = {"CloudPhysics": ("cloudphysics",), "Alibaba": ("alibaba",), "Tencent": ("tencentblock",), "average of these three": three, "MSR Cambridge": ("msr",), "Meta storage": ("metastorage",)}
    table = rows("### A third test on disk logs")
    assert [r[0] for r in table] == list(names)
    for name, systems, *ratios, result, wins in table:
        sources = names[name]
        assert (int(systems), int(wins)) == (int(np.isin(s.source, sources).sum()), won(program, sources))
        for shown, label in zip(ratios, (program, third.PAPER, base), strict=True):
            agree(shown, 100 * s.mean(label, sources))
        if set(sources) <= set(three):
            signed(result, fewer(program, base, sources))
        else:
            value = 100 * fewer(program, base, sources).value
            assert ("fewer" in result, "more" in result) == (value > 0, value < 0)
            agree(result, abs(value))

    first, second = scores("extension"), report.Scores(raw("twitter", "transfer"))
    tests = [(first, BOTH), (second, BOTH), (s, three), (last, cloud)]
    drawn = report.Scores([json.loads((fourth.OUT / "raw" / "reviewers-draw-reads.json").read_text())])
    for (_, systems, against_gdsf, wins, against_gdsp), (x, sources) in zip(rows("| test of the frozen program |"), [*tests, (drawn, cloud)], strict=True):
        assert [int(n) for n, _ in numbers(systems)] == [int((x.source == n).sum()) for n in sources]
        signed(against_gdsf, followup.fewer(x, program, base, sources=sources))
        signed(against_gdsp, followup.fewer(x, program, third.PAPER, sources=sources))
        keep = np.isin(x.source, sources)
        agree(wins.replace(" of", ""), int((x.per_trace(program) < x.per_trace(base))[keep].sum()), int(keep.sum()))
    in_all = lambda label: sum(int((x.per_trace(label) < x.per_trace(base))[np.isin(x.source, q)].sum()) for x, q in tests)  # noqa: E731
    systems = sum(int(np.isin(x.source, q).sum()) for x, q in tests)
    gp, gp_last = (report.compare(x, ("gp",), q)["gp"] for x, q in tests[2:])
    median = lambda x, q: 100 * float(np.median(1 - x.run_means("llm-guided", q) / x.mean(base, q)))  # noqa: E731
    rule, simple = third.RULE, next(iter(followup.simpler()))
    points = lambda sources: 100 * (s.mean(program, sources, "bmr") - s.mean(base, sources, "bmr"))  # noqa: E731
    in_words, in_last = ([-100 * getattr(c.difference["both"], end) for end in ("value", "high", "low")] for c in (gp, gp_last))
    prose = " ".join(both_texts().split())
    established = [p.name for p in select.ESTABLISHED]
    bytes_below = lambda label: sum(s.mean(n, three, "bmr") < s.mean(label, three, "bmr") for n in established)  # noqa: E731
    than_gdsp = stats.improvement(s.by_source(program, three, "bmr"), s.by_source(third.PAPER, three, "bmr"))
    described = {n: report.compare(s, ("gp",), (n,))["gp"] for n in ("msr", "metastorage")}
    prose += " " + " ".join((ROOT / "docs" / "THIRD_TEST.md").read_text().split())
    more_bytes = lambda x, q, other: -100 * stats.improvement(x.by_source(program, q, "bmr"), x.by_source(other, q, "bmr")).value  # noqa: E731
    found = re.findall(r"It misses about (\S+)% fewer bytes than GDSF, but (\d+) to (\d+)% more than S3-FIFO and ARC", prose)
    assert len(found) == 1 and {round(-more_bytes(x, q, base)) for x, q in tests} == {int(found[0][0])}
    others = [more_bytes(x, q, other) for x, q in tests for other in ("S3-FIFO", "ARC")]
    agree(" ".join(found[0][1:]), min(others), max(others))
    bytes_in_third = [100 * stats.improvement(s.by_source(program, three, "bmr"), s.by_source(other, three, "bmr")).value for other in (base, "S3-FIFO", "ARC")]
    for pattern, values in {
        r"in the third (\S+)% fewer than GDSF, (\S+)% more than S3-FIFO and (\S+)% more than ARC": [bytes_in_third[0], -bytes_in_third[1], -bytes_in_third[2]],
        r"GDSP saves (.*?)% in the four tests; the program's lead over it is (.*?)%\.": [100 * followup.fewer(x, a, b, sources=q).value for a, b in ((third.PAPER, base), (program, third.PAPER)) for x, q in tests],
        r"at worst it has (\S+)% more misses": [100 * max((x.per_trace(third.CONTROL) / x.per_trace(base) - 1)[np.isin(x.source, q)].max() for x, q in tests)],
        r"confirm it: 3\.1% on 49 systems \([^)]*\), (.*?) systems whose disk logs nobody here had opened \((.*?)%\), and (.*?) more cloud disks \((.*?)%\)":
            [lead(program)[0], 104, *lead(program)[1:], in_fourth(program)[0], 74, *in_fourth(program)[1:]],
        r"In the four tests it wins on (.*?) systems": [in_all(program), systems],
        r"On the same 40 systems \(first test\) the frozen program has (\S+)% fewer misses than GDSF \((.*?)%\)": percent(followup.fewer(first, program, base)),
        r"Against GDSF the control saves (\S+)%\. The program has (\S+)% fewer misses than the control here \[(.*?)\]": [percent(followup.fewer(first, third.CONTROL, base))[0], *percent(followup.fewer(first, program, third.CONTROL))],
        r"a smaller one than on the same two sources in the third test \((\S+)%\)": lead(program, base, cloud)[:1],
        r"it saves 3\.0% in the first two tests together, (\S+)% in the third and (\S+)% in the fourth": [lead("preferred")[0], in_fourth("preferred")[0]],
        r"The median run saves \S+ \S+, (\S+) and (\S+)% in the four tests": [median(x, q) for x, q in tests[2:]],
        r"on their 60 CloudPhysics machines \([^)]*\), (\S+)% in the third test \((.*?)%\) and (\S+)% in the fourth \((.*?)%\)": [*in_words, *in_last],
        r"in the second test \[0\.6, 1\.4\], (\S+)% fewer in the third \[(.*?)\] and (\S+)% fewer in the fourth \[(.*?)\]": lead(program, third.CONTROL) + in_fourth(program, third.CONTROL),
        r"\[1\.8, 2\.9\], (.*?) in the third (.*?) and (.*?) in the fourth (.*?), and wins on (.*?) systems": [*lead(third.CONTROL), *in_fourth(third.CONTROL), in_all(third.CONTROL), systems],
        r"on 40 further systems and (\S+)% fewer on (104) disks, but (\S+)% more on (74) others; with 64 objects \S+ (\S+) and (\S+)% fewer\. The numbers for the 74 are not certain":
            [lead(rule.format(32))[0], 104, -in_fourth(rule.format(32))[0], 74, lead(rule.format(64))[0], in_fourth(rule.format(64))[0]],
        r"its byte miss ratio, average of all five sources, is (.*?) points below that of GDSF": [-points(None)],
        r"the condition on bytes is easy: (\d+) of the other (\d+) established policies miss fewer bytes than GDSF on the three sources, and (\d+) fewer than the program":
            [bytes_below(base), len(established) - 1, bytes_below(program)],
        r"The program misses (\S+)% more bytes than GDSP \[(.*?)\]": [-100 * than_gdsp.value, -100 * than_gdsp.high, -100 * than_gdsp.low],
        r"over twelve other volumes\. On these two sources alone the program has (.*?) volumes": [*percent(fewer(program, base, cloud)), won(program, cloud), 59],
        r"Another reviewer found this later\. On these two sources alone the program has (.*?) volumes": [*percent(fewer(program, base, cloud)), won(program, cloud), 59],
        r"not one of the 17, has (\S+) and (\S+)% fewer misses than GDSF there": [100 * fewer(third.PAPER, base, (n,)).value for n in cloud],
        r"The program is ahead of GDSP, too: by (.*?)\.\s": [v for n in three for v in percent(fewer(program, third.PAPER, (n,)))],
        r"the guided runs have (\S+)% fewer misses than genetic programming \(MSR, (\d+) of 20 pairs\) and (\S+)% more \(Meta storage, (\d+) of 20\)":
            [-100 * described["msr"].difference["runs"].value, (described["msr"].d < 0).sum(), 100 * described["metastorage"].difference["runs"].value, (described["metastorage"].d < 0).sum()],
        r"The control\*\* has (.*?)\], the simpler program \(below\) (.*?)\]": [*lead(third.CONTROL), *lead(simple)],
        r"slightly better than its simpler version, by (.*?)\]": lead(program, simple),
        r"The rule of the main study\*\* has (.*?) more misses than GDSF with eight objects \[(.*?)\], (.*?) with 32 \[(.*?)\] and (.*?) with 64 \[(.*?)\]":
            [-lead(rule.format(8))[0], -lead(rule.format(8))[2], -lead(rule.format(8))[1], *lead(rule.format(32)), *lead(rule.format(64))],
        r"against genetic programming:\*\* (2\.2.*?) pairs": [*in_words, int((gp.d < 0).sum()), len(gp.d)],
        r"The one that validation preferred has (.*?)\] and so (\S+)% fewer than the program": [*lead("preferred"), lead("preferred", program)[0]],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)
    def at_size(x, label, k):
        return {n: np.array([x.cell[label][i][k] for i in np.where(x.source == n)[0]]) for n in three}
    by_length, equal = (report.Scores([json.loads((third.OUT / "raw" / f"{n}.json").read_text())]) for n in ("length", "uniform"))
    by_size = [percent(stats.improvement(at_size(equal, program, k), at_size(equal, "S3-FIFO", k))) for k in range(3)]
    other = lambda x, rival, sign=1: (lambda r: [100 * r.value, 100 * r.low, 100 * r.high] if sign > 0 else [-100 * r.value, -100 * r.high, -100 * r.low])(followup.fewer(x, program, rival, sources=three))  # noqa: E731
    for pattern, values in {
        r"address and length together name the object, the program has (.*?)\]": other(by_length, base), r"make all objects equally large, the program has (.*?)\]": other(equal, base),
        r"But then it has (\S+) more than S3-FIFO \[(.*?)\]": other(equal, "S3-FIFO", -1), r"and only (\S+) fewer than ARC \[(.*?)\]": other(equal, "ARC"),
        r"the program has (\S+)% fewer misses in the smallest cache, (\S+)% more in the middle one and (\S+)% more in the largest \[(.*?)\]":
            [by_size[0][0], -by_size[1][0], -by_size[2][0], -by_size[2][2], -by_size[2][1]]}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)
    assert int((gp_last.d < 0).sum()) == int((gp.d < 0).sum()) == 20  # "in 20 of 20 pairs", twice
    assert all(in_fourth(rule.format(k))[1] < 0 < in_fourth(rule.format(k))[2] for k in (32, 64))  # "not certain"
    assert [third.best_established(s, (n,)) for n in three] == ["GDSF", "GDSF", "GDSF-footprint"]
    assert 0 < followup.fewer(s, "GDSF-footprint", base, sources=("tencentblock",)).value < 0.0001
    assert max(100 * (s.mean(program, (n,)) - s.mean(base, (n,))) for n in s.names()) < 0.3
    assert abs(s.mean("LRU", ("metastorage",)) / s.mean(base, ("metastorage",)) - 1) < 0.001  # "level with GDSF"


def test_fourth_test():
    """The tables and sentences on the fourth test and on the other readings of the disk logs."""
    program, base, paper, control, smith, rule, new, three = third.PROGRAM, third.BASE, third.PAPER, third.CONTROL, third.SMITH, third.RULE, fourth.NEW, third.DECIDE
    stored = {p.stem: json.loads(p.read_text()) for p in (fourth.OUT / "raw").glob("*.json")}
    s = with_preferred(fourth.OUT / "raw" / "new-volumes.json")
    less = lambda x, a, b, sources=new, what="omr": [100 * v for v in (lambda r: (r.value, r.low, r.high))(followup.fewer(x, a, b, what, sources))]  # noqa: E731
    more = lambda *a, **k: (lambda v: [-v[0], -v[2], -v[1]])(less(*a, **k))  # noqa: E731
    won = lambda x, label, sources: int((x.per_trace(label) < x.per_trace(base))[np.isin(x.source, sources)].sum())  # noqa: E731
    names = {"Alibaba": new[:1], "Tencent": new[1:], "average": new}
    table = rows("### A fourth test that counts only reads")
    assert [r[0] for r in table] == list(names)
    for name, systems, *ratios, result, wins in table:
        sources = names[name]
        assert (int(systems), int(wins)) == (int(np.isin(s.source, sources).sum()), won(s, program, sources))
        for shown, label in zip(ratios, (program, paper, base), strict=True):
            agree(shown, 100 * s.mean(label, sources))
        signed(result, followup.fewer(s, program, base, sources=sources))

    # the earlier logs in other readings
    longer = json.loads((third.OUT / "raw" / "length.json").read_text())
    true = [stored["lengths"], fourth.only(longer, lambda t, x: x not in ("cloudphysics", "msr"))]
    table, tests = rows("| reading of the disk logs |"), fourth.tests()
    lead = {}
    for column, test in enumerate(("first test of the program", "second test", "third test", "main study, its rule"), 1):
        blocks, sources, policy = tests[test]
        as_tested = report.Scores(fourth.keep_common([d | {"runs": {}} for d in blocks]))
        (reads, remaining), (lengths, _), (in_blocks, _) = (fourth.with_reading(blocks, x, tuple(fourth.UNIT)) for x in ([stored["reads"]], true, [stored["blocks"]]))
        for row, x in zip(table, (as_tested, remaining, reads, lengths, in_blocks), strict=True):
            signed(row[column], followup.fewer(x, policy, base, sources=sources))
        lead[test] = [100 * followup.fewer(x, policy, base, sources=sources).value for x in (as_tested, remaining, reads, lengths, in_blocks)]
        lead[test, "systems"] = int(np.isin(reads.source, sources).sum())
        lead[test, "blocks"] = less(in_blocks, policy, base, sources)
    ours, left = list(tests)[1:], [lead[t, "systems"] for t in ("first test of the program", "second test", "third test", "main study, its rule")]
    known, dropped = fourth.known(), fourth.left_out("reads", fourth.known())
    agree(re.search(r"only reads; (.*?) logs drop out", both_texts())[1].replace(" of", ""), len(dropped), len(known))

    cut = report.Scores([stored["blocks"]])
    at = lambda label, k: {n: np.array([cut.cell[label][i][k] for i in np.where(cut.source == n)[0]]) for n in three}  # noqa: E731
    size = [[100 * v for v in (lambda r: (r.value, r.low, r.high))(stats.improvement(at(program, k), at("S3-FIFO", k)))] for k in range(3)]
    shared = {g: {w: report.Scores([stored["read-misses"][g][w]]) for w in ("reads", "all requests")} for g in ("new", "known")}
    fresh, old = shared["new"]["reads"], shared["known"]["reads"]
    worst, next_one = (fresh.traces.index(f"tencentblock-{n}") for n in (4851, 1746))
    change = lambda x, i, label=program: 100 * (x.per_trace(label)[i] / x.per_trace(base)[i] - 1)  # noqa: E731
    more_reads = [int((x.per_trace(program) > x.per_trace(base))[np.isin(x.source, q)].sum()) for x, q in ((fresh, new), (old, three))]
    assert sorted(range(len(fresh.traces)), key=lambda i: -change(fresh, i))[:2] == [worst, next_one]
    assert max(change(x["reads"], i) for x in shared.values() for i in range(len(x["reads"].traces))) == change(fresh, worst)
    everything = shared["new"]["all requests"]
    of_third = json.loads((third.OUT / "raw" / "counts.json").read_text())
    remain = {c["trace"] for c in stored["reads"]["suite"]["cells"]}
    with_writes = report.Scores([fourth.only(of_third, lambda t, x: x in three and t in remain)])
    without = report.Scores([fourth.only(stored["reads"] | {"policies": stored["reads"]["policies"] | stored["reads-policysmith"]["policies"]}, lambda t, x: t in with_writes.traces)])
    gp = report.compare(s, ("gp",), new)["gp"]
    median = lambda m: 100 * float(np.median(1 - s.run_means(m, new) / s.mean(base, new)))  # noqa: E731
    in_words = [-100 * getattr(gp.difference["both"], end) for end in ("value", "high", "low")]
    held = [line.rsplit("|", 2)[1].strip() for name in ("report", "readings", "read-misses") for part in re.split(r"\n##+ Predictions\n", (fourth.OUT / f"{name}.md").read_text())[1:]
            for line in part.split("\n#")[0].splitlines() if line.startswith("|") and not line.startswith(("|---", "| prediction |"))]
    later = re.findall(r"\| (yes|\*\*no\*\*) \|\n", (smaller.OUT / "report.md").read_text().split("## What we had predicted")[1])  # the nine for the smaller model
    assert len(later) == 9
    same_reads = [s, *(report.Scores([stored[r]]) for r in ("read-lengths", "read-blocks"))]
    for (reading, *cells), x in zip(rows("| the program against | GDSF |"), same_reads, strict=True):
        assert numbers(reading)[-1][0] == len(x.traces)
        for cell, other in zip(cells, (base, paper, smith, "S3-FIFO", "ARC"), strict=True):
            signed(cell, followup.fewer(x, program, other, sources=new))
    lengths_only, block_reads = same_reads[1:]
    found_reads = {t: e["found"]["reads_found"] for t, e in json.loads(fourth.MANIFEST.read_text()).items() if t in s.traces}
    each_size = [100 * stats.improvement(*({n: np.array([block_reads.cell[x][i][k] for i in np.where(block_reads.source == n)[0]]) for n in new} for x in (program, "S3-FIFO"))).value for k in range(3)]
    assert all(-4.5 < x < -3.5 for x in each_size) and block_reads.mean("S3-FIFO", new) == min(block_reads.mean(n, new) for n in block_reads.cell)  # "at every cache size, by about 4%"
    share = {n: [100 * e["reads"] / e["requests"] for c in dict.fromkeys(c["trace"] for c in of_third["suite"]["cells"] if c["source"] == n) for e in [json.loads(fourth.MANIFEST.read_text())[c]["found"]]] for n in three}
    printed = [100 * (s.per_trace(smith) / s.per_trace(base) - 1).max()]
    ahead = lambda x, sources: int((x.per_trace(program) < x.per_trace(smith))[np.isin(x.source, sources)].sum())  # noqa: E731
    every = report.Scores([stored["reads"] | {"policies": stored["reads"]["policies"] | stored["reads-policysmith"]["policies"]}])
    machines, cp = fourth.machines_with_writes(remain), three[:1]
    by_size = lambda other: [100 * stats.improvement(*({n: np.array([s.cell[x][i][k] for i in np.where(s.source == n)[0]]) for n in new} for x in (program, other))).value for k in range(3)]  # noqa: E731
    files, drawn = json.loads(fourth.CHOICE.read_text())["files"], json.loads(fourth.CHOICE.read_text())["new"]
    volumes = [[fourth.suites.trace_name(n, w) for w in ws] for n, ws in (*drawn.items(), *((n, [w for x, w in known if x == n]) for n in new))]
    read = [statistics.median(100 * files[t]["blocks_read"] / files[t]["blocks"] for t in ts) for ts in volumes]
    counts = json.loads(fourth.CHOICE.read_text())["drawn from"]
    assert all(0.23 < c["at least 5 million blocks read"] / c["never used, never seen"] < 0.26 for c in counts.values()) and {len(x) for x in drawn.values()} == {40}  # "a quarter of all"
    drawn_later = report.Scores([stored["reviewers-draw-reads"]])
    prose = " ".join((both_texts() + "\n\n" + "\n\n".join((ROOT / "docs" / n).read_text() for n in ("FOURTH_TEST.md", "THIRD_TEST.md", "DATA.md"))).split())
    for pattern, count, values in (
        (r"Its byte miss ratio is (\S+) points below that of GDSF, but it misses (\S+)% more bytes than GDSP \[(.*?)\]", 1, [100 * (s.mean(base, new, "bmr") - s.mean(program, new, "bmr")), *more(s, program, paper, what="bmr")]),
        (r"Its worst volume has (\S+)% more misses", 1, [100 * (s.per_trace(program) / s.per_trace(base) - 1).max()]),
        (r"at most 1\.5% over the control\. It is (\S+)% \[(.*?)\]; the control has (\S+)% fewer misses than GDSF \[(.*?)\]", 1, less(s, program, control) + less(s, control, base)),
        (r"From the smallest to the largest cache it has (.*?)% fewer misses than GDSF and (.*?)% fewer than GDSP\.", 1, by_size(base) + by_size(paper)),
        (r"a quarter of all: there (.*?)% of the blocks are read in the middle volume, in the third test it was (.*?)%\.", 1, read),
        (r"is as good as the full one: (\S+)% fewer than GDSF \[(.*?)\]", 1, less(s, next(iter(followup.simpler())), base)),
        (r"The rule of the main study\*\* has (\S+)% more misses than GDSF with eight objects \[([^]]*)\]\. A larger sample", 1, more(s, rule.format(8), base)),
        (r"only draws level here: (\S+)% more with 32 \[(.*?)\], (\S+)% fewer with 64 \[(.*?)\]", 1, more(s, rule.format(32), base) + less(s, rule.format(64), base)),
        (r"against genetic programming:\*\* 2\.0(% fewer) misses \[(.*?)\], in 20 of 20 pairs", 1, in_words[1:]),
        (r"The median guided run has (\S+)% fewer misses than GDSF, the median run of genetic programming (\S+)% fewer\.", 1, [median("llm-guided"), median("gp")]),
        (r"validation preferred has (\S+)% fewer \[([^]]*)\], (\S+)% fewer than the program \[(.*?)\]", 1, less(s, "preferred", base) + less(s, "preferred", program)),
        (r"the program then has (\S+)% fewer misses than GDSF \[(.*?)\], but (\S+)% more than S3-FIFO \[(.*?)\]", 1, less(cut, program, base, three) + more(cut, program, "S3-FIFO", three)),
        (r"On the (\d+) disks of CloudPhysics, Alibaba and Tencent the program", 1, [int(np.isin(cut.source, three).sum())]),
        (r"still has (\S+)% fewer than S3-FIFO \[(.*?)\], in the largest (\S+)% more \[(.*?)\]", 1, [*size[0], -size[2][0], -size[2][2], -size[2][1]]),
        (r"the program still has (\S+)% fewer misses than GDSF, but (\S+)% more than S3-FIFO \((.*?)%\)", 1, [less(cut, program, base, three)[0], *more(cut, program, "S3-FIFO", three)]),
        (r"If only the reads of the fourth test are cut, it has (\S+)% more than S3-FIFO \((.*?)%\), and GDSP is ahead of it, too", 1, more(block_reads, program, "S3-FIFO")),
        (r"The rule of the main study beats GDSF there \((\S+) and (\S+)%\), but not S3-FIFO", 1, [less(x, rule.format(8), base, q)[0] for x, q in ((cut, three), (block_reads, new))]),
        (r"it beats the program on (\d+) of (\d+) volumes and at every cache size, by about 4%", 1, [int((block_reads.per_trace("S3-FIFO") < block_reads.per_trace(program)).sum()), len(block_reads.traces)]),
        (r"The rule of the main study has (\S+)% fewer misses than GDSF there \[(.*?)\], but that only shows", 1, less(block_reads, rule.format(8), base)),
        (r"only missed reads count, (\S+)% more on one volume, Tencent 4851", 1, [change(fresh, worst, control)]),
        (r"Only (\d+) of the volumes have 5 million reads in their first 60 million requests; the middle one has (\S+) million at Alibaba and (\S+) million at Tencent", 1,
         [sum(x == 5_000_000 for x in found_reads.values()), *(statistics.median(x / 1e6 for t, x in found_reads.items() if t.startswith(n)) for n in new)]),
        (r"into 22 statements, of which (\d+) came true", 1, [held[:12].count("yes") + held[18:].count("yes")]),
        (r"With the true lengths the lead over GDSF is (\S+)% \[(.*?)\], practically", 1, less(lengths_only, program, base)),
        (r"in blocks the program has (\S+)% more misses than S3-FIFO \[(.*?)\] and more than GDSP, too: (\S+)% \[(.*?)\]", 1, more(block_reads, program, "S3-FIFO") + more(block_reads, program, paper)),
        (r"The rule of the main study has (\S+)% fewer misses than GDSF on these disks \[(.*?)\], but (\S+)% more than S3-FIFO \[(.*?)\]", 1, less(cut, rule.format(8), base, three) + more(cut, rule.format(8), "S3-FIFO", three)),
        (r"the rule of the main study has fewer misses than GDSF: (\S+)% on the (\d+) disks \[(.*?)\], (\S+)% on the systems of its own test \[(.*?)\]", 1,
         [less(cut, rule.format(8), base, three)[0], int(np.isin(cut.source, three).sum()), *less(cut, rule.format(8), base, three)[1:], *lead["main study, its rule", "blocks"]]),
        (r"S3-FIFO is the best of the nine policies there, with (\S+)% fewer misses than the program \[(.*?)\]", 1, less(cut, "S3-FIFO", program, three)),
        (r"With reads only the lead in the first three is (.*?)% on the (.*?) systems with enough reads; with the writes it was (.*?)% there", 1, [lead[t][2] for t in ours] + left[:3] + [lead[t][1] for t in ours]),
        (r"With reads only it has (.*?)% fewer misses in its three tests, about as much as with the writes on the same logs \((.*?)%\)", 1, [lead[t][2] for t in ours] + [lead[t][1] for t in ours]),
        (r"in the third test, where Alibaba and Tencent count, too, they bring the lead from (\S+) to (\S+)%", 1, [lead["third test"][0], lead["third test"][3]]),
        (r"and (\S+)% with the true lengths of the CloudPhysics requests", 1, [lead["third test"][3]]),
        (r"With only reads (.*?) systems remain, in the third test only (\d+) of them from Tencent", 1, [*left, sum(t.startswith("tencentblock") for t in with_writes.traces)]),
        (r"only missed reads count, it is (\S+)% on (\d+) old disk logs and (\S+)% on (\d+) new ones", 1, [less(old, program, base, three)[0], int(np.isin(old.source, three).sum()), less(fresh, program, base)[0], len(fresh.traces)]),
        (r"the program has (\S+)% fewer of them than GDSF on the new volumes \[(.*?)\] and (\S+)% fewer on the earlier logs \[(.*?)\]", 1, less(fresh, program, base) + less(old, program, base, three)),
        (r"as far as they have enough reads \((\d+) of (\d+) and (\d+) of (\d+) systems", 1, [len(fresh.traces), 80, int(np.isin(old.source, three).sum()), sum(n in three for n, _ in known)]),
        (r"it misses more reads than GDSF on (\d+) of the (\d+) and (\d+) of the (\d+)\.", 1, [more_reads[0], len(fresh.traces), more_reads[1], int(np.isin(old.source, three).sum())]),
        (r"On volume 1746 it has (\S+)% more, (\S+) instead of (\S+)%\. The control is worse there, with (\S+) and (\S+)% more", 1,
         [change(fresh, next_one), 100 * fresh.per_trace(program)[next_one], 100 * fresh.per_trace(base)[next_one], change(fresh, worst, control), change(fresh, next_one, control)]),
        (r"it has (\S+)% fewer misses than GDSF, but (\S+)% more missed reads: (\S+) instead of (\S+)% of them", 2,
         [-change(everything, everything.traces.index("tencentblock-4851")), change(fresh, worst), 100 * fresh.per_trace(program)[worst], 100 * fresh.per_trace(base)[worst]]),
        (r"the program has (\S+)% more of them than GDSF on Tencent volume 4851 \((\S+) instead of (\S+)% of the reads\), and (\S+)% more in the smallest cache", 1,
         [change(fresh, worst), 100 * fresh.per_trace(program)[worst], 100 * fresh.per_trace(base)[worst], 100 * (fresh.cell[program][worst][0] / fresh.cell[base][worst][0] - 1)]),
        (r"In the third test the rule has (\S+)% more misses than GDSF \[(.*?)\]\. (\d+) of those logs have enough reads", 1, [*more(report.Scores([of_third]), smith, base, three), len(with_writes.traces)]),
        (r"On these the rule has (\S+)% more misses than GDSF with the writes \[(.*?)\] and (\S+)% fewer without them \[(.*?)\]", 1, more(with_writes, smith, base, three) + less(without, smith, base, three)),
        (r"On the reads of the fourth test it has (\S+)% fewer \[(.*?)\], but up to (\S+)% more", 1, less(s, smith, base) + printed),
        (r"on (\d+) logs of the third test it has (\S+)% more misses than GDSF, but (\S+)% fewer if only the reads are replayed", 1, [len(with_writes.traces), more(with_writes, smith, base, three)[0], less(without, smith, base, three)[0]]),
        (r"on the reads of the fourth test the program has only (\S+)% fewer misses than it \((.*?)%\), on those of the reviewer's (\d+) volumes (\S+)% \((.*?)%\), and on the reads of (\d+) CloudPhysics machines (\S+)% more \((.*?)%\)", 1,
         less(s, program, smith) + [len(drawn_later.traces), *less(drawn_later, program, smith), len(machines.traces)] + more(every, program, smith, cp)),
        (r"On the new volumes the program has (\S+)% fewer misses than the rule \[(.*?)\] and wins on (\d+) of (\d+)\.", 1, less(s, program, smith) + [ahead(s, new), len(s.traces)]),
        (r"On the earlier logs it has (\S+)% fewer \[(.*?)\] but wins on only (\d+) of (\d+), and on the (\d+) CloudPhysics machines among them it has (\S+)% more \[(.*?)\]\. With the writes it was (\S+)% ahead on the same machines \[(.*?)\]", 1,
         less(every, program, smith, three) + [ahead(every, three), int(np.isin(every.source, three).sum()), len(machines.traces)] + more(every, program, smith, cp) + less(machines, program, smith, cp)),
        (r"in the middle Alibaba and Tencent volume of the third test (\S+) and (\S+)% of the requests are writes", 1, [100 - statistics.median(share[n]) for n in new]),
        (r"in the middle volume of Alibaba only (\S+)% of the requests are reads, at Tencent (\S+)%", 1, [statistics.median(share[n]) for n in new]),
        (r"Of (\d+) statements committed before the tests and replays (\d+) came true", 1, [8 + 23 + 13 + len(held) + len(later), 5 + 23 + 12 + held.count("yes") + later.count("yes")]),
        (r"and (\d+) of (\d+) for the \[smaller model\]", 1, [later.count("yes"), len(later)]),
        (r", (\d+) of (\d+) for the \[fourth\]", 1, [held.count("yes"), len(held)]),
        (r"The program has (\S+)% fewer misses than GDSF \[(.*?)\] and wins on (\d+) volumes\. Its byte miss ratio is (\S+) points lower", 1,
         [*less(s, program, base), won(s, program, new), 100 * (s.mean(base, new, "bmr") - s.mean(program, new, "bmr"))]),
        (r"when writes share the cache\*\* \([^)]*\)[^:]*: (\S+)% fewer missed reads than GDSF on the new volumes \[(.*?)\], (\S+)% fewer on the old logs \[(.*?)\]", 1, less(fresh, program, base) + less(old, program, base, three)),
    ):
        found = re.findall(pattern, prose)
        assert len(found) == count, (pattern, len(found))
        for one in found:
            agree((" ".join(one) if isinstance(one, tuple) else one).replace("% fewer", ""), *values)
    assert round(in_words[0], 1) == 2.0
    assert all(x.mean(rule.format(8), q) > x.mean("S3-FIFO", q) for x, q in ((cut, three), (block_reads, new)))  # "but not S3-FIFO"
    assert abs(statistics.median(share["cloudphysics"]) - 50) < 1  # "half"
    assert cut.mean("S3-FIFO", three) == min(cut.mean(n, three) for n in cut.cell)  # "the best of the nine policies"
    assert less(fresh, program, base)[0] > less(everything, program, base)[0] and less(old, program, base, three)[0] > less(shared["known"]["all requests"], program, base, three)[0]


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def checked(prose: str, *expected) -> None:
    """Every pattern occurs exactly once, and its numbers are right."""
    for pattern, *values in expected:
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)


def test_second_draw():
    """The sentences on the 60 volumes that a reviewer drew, and on what it found in the fourth test."""
    program, base, smith, new = third.PROGRAM, third.BASE, third.SMITH, fourth.NEW
    stored = lambda n: json.loads((fourth.OUT / "raw" / f"{n}.json").read_text())  # noqa: E731
    less = lambda x, a, b, sources=new: [100 * v for v in (lambda r: (r.value, r.low, r.high))(followup.fewer(x, a, b, sources=sources))]  # noqa: E731
    draw, same = script("reviewers_draw"), report.Scores([stored("reviewers-draw-reads")])
    count, wrong = draw.agrees(stored("reviewers-draw-reads"), stored("reviewer"))
    assert wrong == 0
    won, usable = int((same.per_trace(program) < same.per_trace(base)).sum()), len(same.traces)
    both = report.Scores(fourth.keep_common([stored("reviewers-draw-reads"), stored("new-volumes")]))
    blocks = report.Scores([stored("reviewers-draw-read-blocks")])
    lead, fifo = less(same, program, base), less(blocks, program, "S3-FIFO")
    assert {n: len(v) for n, v in json.loads(draw.CHOICE.read_text())["new"].items()} == {"alibaba": 12, "tencentblock": 48}
    of_third = {c["trace"] for c in json.loads((third.OUT / "raw" / "counts.json").read_text())["suite"]["cells"]}
    few = report.Scores([fourth.only(stored("reads"), lambda t, s: t in of_third and s in third.DECIDE)])
    read = {t: e["reads"]["stats"] for t, e in json.loads(fourth.MANIFEST.read_text()).items() if "stats" in e["reads"]}
    fourth_ = json.loads((fourth.OUT / "raw" / "new-volumes.json").read_text()) | {"runs": {}}
    smallest = {}
    for c in fourth_["suite"]["cells"]:
        smallest.setdefault(c["trace"], c["budget"])
    tiny = sorted(smallest, key=smallest.get)[:5]
    without = report.Scores([fourth.only(fourth_, lambda t, _: t not in tiny)])
    in_objects = sorted(b / (read[t]["object_bytes"] / read[t]["objects"]) for t, b in smallest.items())
    assert all(5.5 < x < 10.5 for x in in_objects[:3]) and in_objects[3] > 50  # "only 6 to 10 objects of mean size"
    small = {t: read[t]["objects"] for t in smallest if read[t]["objects"] <= 100_000}
    prose = " ".join("\n\n".join((ROOT / "docs" / f"{n}.md").read_text() for n in ("../README", "RESULTS", "FOURTH_TEST", "REFERENCE_CHECKS")).split())
    checked(prose,
            (r"A reviewer then drew (\d+) more volumes, half of them related to earlier disks; there it is (\S+)% \((.*?)%\)", usable, *lead),
            (r"On the (\d+) with enough reads the program has (\S+)% fewer misses than GDSF \[(.*?)\] and wins on (\d+)\. It has (\S+)% fewer than GDSP \[(.*?)\] and (\S+)% fewer than the control \[(.*?)\]",
             usable, *lead, won, *less(same, program, third.PAPER), *less(same, program, third.CONTROL)),
            (r"On all (\d+) volumes together it is (.*?)%\.", len(both.traces), *(less(both, program, n)[0] for n in (base, third.PAPER, third.CONTROL))),
            (r"On the (\d+) usable volumes of the second draw it is (\S+)% \[(.*?)\]", len(blocks.traces), -fifo[0], -fifo[2], -fifo[1]),
            (r"On the (\d+) volumes of the second draw the two are level: (\S+)% fewer \[(.*?)\]", usable, *less(same, program, smith)),
            (r"and then on (\d+) more volumes: (\S+)% fewer misses than GDSF \[(.*?)\]", usable, *lead),
            (r"replayed them with its own programs: (\S+)% fewer misses than GDSF, on (\d+) of the (\d+) volumes with enough reads", lead[0], won, usable),
            (r"and all (\d+) counts agree", count),
            (r"in the third test only (\d+) of them from Tencent and (\d+) from Alibaba", *(int((few.source == n).sum()) for n in new[::-1])),
            (r"just (\d+) Alibaba and (\d+) Tencent volumes of the third test remain", *(int((few.source == n).sum()) for n in new)),
            (r"On the (\d+) CloudPhysics machines alone the program has (\S+)% fewer misses than GDSF \[(.*?)\]", int((few.source == "cloudphysics").sum()), *less(few, program, base, third.DECIDE[:1])),
            (r"of the (\d+) replayed logs of reads (\d+) have fewer, Tencent (\d+) only (\S+)\.", len(smallest), len(small), int(min(small, key=small.get).rpartition("-")[2]), min(small.values())),
            (r"Without the five volumes with the smallest caches the lead is (\S+)% \[(.*?)\] instead of (\S+)%", *less(without, program, base), less(report.Scores([fourth_]), program, base)[0]))


def test_larger_caches():
    """The table and the sentences on caches of 1 to 50% of all data in a log, and how large the caches of the tests are on that scale."""
    sizes, program, base = script("cache_sizes"), third.PROGRAM, third.BASE
    raw_ = {g: json.loads((sizes.OUT / "raw" / f"{g.replace(' ', '-')}.json").read_text()) for g in sizes.GROUPS}
    s = {g: [report.Scores([sizes.of_size(d, k)]) for k in range(len(sizes.SHARES))] for g, d in raw_.items()}
    lead = lambda k, other=base, label=program: [100 * followup.fewer(s[g][k], label, other, sources=q).value for g, q in sizes.GROUPS.items()]  # noqa: E731
    for k, ((size, *cells, won), share) in enumerate(zip(rows("### Larger caches"), sizes.SHARES, strict=True)):
        agree(size, share)
        for cell, (g, q) in zip(cells, sizes.GROUPS.items(), strict=True):
            signed(cell, followup.fewer(s[g][k], program, base, sources=q))
        agree(won, sum(int((x[k].per_trace(program) < x[k].per_trace(base)).sum()) for x in s.values()))
    every = [lead(k) for k in range(len(sizes.SHARES))]
    assert all(max(range(len(every)), key=lambda k: every[k][g]) == 1 for g in range(len(s)))  # "largest at about 3%"
    assert all(abs(np.median(1 - x[k].per_trace(program) / x[k].per_trace(base))) < 0.005 for x in s.values() for k in (4, 5))  # "level from 30% on"
    assert all(max(lead(k, label=third.PAPER)) < 0 for k in (3, 4, 5))  # GDSP against GDSF
    assert all(max(lead(k, label=fourth.RULE)) < 0 for k in range(6)) and min(min(lead(k, "S3-FIFO")) for k in range(6)) > 6
    found, facts = sizes.logs()
    assert [len({c.trace for c in cells}) for cells in found.values()] == [len(x[0].traces) for x in s.values()]
    tested = np.array([[100 * b / e["stats"]["object_bytes"] for b in e["budgets"]] for e in facts.values()])
    first = [100 * np.mean([np.mean([(e := facts[c.trace]["stats"])["first_requests_after_prefix"] / (e["requests"] - e["prefix_requests"]) for c in found[g] if c.source == n]) for n in q]) for g, q in sizes.GROUPS.items()]
    still = [100 * s[g][-1].mean(base, q) for g, q in sizes.GROUPS.items()]
    tenth = [100 * facts[c.trace]["stats"]["prefix_bytes"] / facts[c.trace]["stats"]["object_bytes"] for c in found["first and second test"]]
    checked(" ".join(both_texts().split()),
            (r"89 systems \| third test, (\d+) systems \| fourth test, (\d+) systems, only reads \| systems won, of (\d+) \|", *(len(found[g]) for g in list(found)[1:]), len(facts)),
            (r"Of all data in the log that is little, (.*?)% on the middle system of the four tests and never more than (\S+)%", *np.median(tested, axis=0), tested.max()),
            (r"With half of the data (\d+) to (\d+)% of the requests still miss in GDSF, and (\d+) to (\d+)% are first requests", min(still), max(still), min(first), max(first)),
            (r"The program has at least (\d+)% fewer misses than S3-FIFO at every size", min(min(lead(k, "S3-FIFO")) for k in range(6))),
            (r"with half of the data the program still has (\S+) to (\S+)% fewer misses than it; we had expected less than 3%", min(lead(5, "S3-FIFO")), max(lead(5, "S3-FIFO"))),
            (r"the reviewer had reported 7\.4% for the fourth test, but its own counts give (\S+)%, like ours", every[1][2]),
            (r"and they are small: about (.*?)% of all data in a log\.", *np.median(tested, axis=0)),
            (r"With 10% of all data the program still has (\S+) to (\S+)% fewer misses than GDSF, with 50% it is no better", min(every[2]), max(every[2])),
            (r"On the middle system the three sizes are (.*?)% of all data in the log\.", *np.median(tested, axis=0)),
            (r"caches of 30%, likewise; that is about (\d+)% of all data", 0.3 * statistics.median(tenth)))


def test_related_disks():
    """The tables and the sentences on families of disks, recounted from the stored shares and the raw counts."""
    related = script("related_disks")
    stored = json.loads((ROOT / "results/related-disks.json").read_text())
    names, pairs = list(stored["different places among the first reads and among the first requests"]), stored["pairs above 1%"]
    head = related.families(names, pairs, 0.1)
    size = sorted(((sum(h == f for h in head.values()), f.rpartition("-")[0]) for f in set(head.values())), reverse=True)
    new = json.loads((fourth.OUT / "raw" / "new-volumes.json").read_text()) | {"runs": {}}
    tests = [(report.Scores(b), q) for b, q, _ in list(fourth.tests().values())[1:]] + [(report.Scores([new]), fourth.NEW)]
    whole = []
    for (_, *cells, wins), (s, q) in zip(rows("| every disk by itself, as reported |"), tests, strict=True):
        a, b = s.by_source(third.PROGRAM, q), s.by_source(third.BASE, q)
        label = {n: np.array([head.get(x, x) for x, y in zip(s.traces, s.source) if y == n]) for n in q}
        once = [{n: np.array([v[n][label[n] == f].mean() for f in dict.fromkeys(label[n])]) for n in q} for v in (a, b)]
        for cell, r in zip(cells, (stats.improvement(a, b), stats.by_family(a, b, label), stats.improvement(*once)), strict=True):
            signed(cell, r)
        agree(wins.replace(" of", ""), sum(int((once[0][n] < once[1][n]).sum()) for n in q), sum(map(len, once[0].values())))
        whole.append(stats.by_family(a, b, label))
    of_third, of_fourth = tests[2][0].traces, tests[-1][0].traces
    kin = {x for a, b, share in pairs if share >= 0.1 for x, y in ((a, b), (b, a)) if x in of_fourth and y in of_third}
    others = report.Scores([fourth.only(new, lambda t, _: t not in kin)])
    lead = followup.fewer(others, third.PROGRAM, third.BASE, sources=fourth.NEW)
    drawn = json.loads((fourth.OUT / "raw" / "reviewers-draw-reads.json").read_text())
    later = {c["trace"]: c["source"] for c in drawn["suite"]["cells"]}
    known = {x for a, b, share in stored["their pairs above 1%"] if share >= 0.1 for x, y in ((a, b), (b, a)) if x in later and y in head}
    tencent = [followup.fewer(report.Scores([fourth.only(drawn, lambda t, n: n == "tencentblock" and (t in known) == r)]), third.PROGRAM, third.BASE, sources=("tencentblock",)) for r in (False, True)]  # noqa: B023
    count = lambda *w: sum(n in w for n in later.values())  # noqa: E731
    assert round(100 * tencent[0].value, 1) == round(100 * tencent[1].value, 1)  # "as many as on the 15 that do"
    assert 0.45 < len(known) / len(later) < 0.55  # "half of them related to earlier disks"
    strangers = [line.split("|") for line in (ROOT / "results/related-disks.md").read_text().splitlines() if "two disks of different sources" in line]
    checked(" ".join(both_texts().split()),
            (r"Of the (\S+) pairs from different sources, which cannot belong together, (\d+) share at least a tenth of the places that they read and (\d+) a tenth of all places",
             *(float(x) for x in (strangers[0][3], strangers[0][8], strangers[1][8]))),
            (r"Then the (\d+) disks are only (\d+) families\. The largest have (\d+) and (\d+) volumes of Alibaba and (\d+) of Tencent", len(names), len(size),
             *[n for n, x in size if x == "alibaba"][:2], next(n for n, x in size if x == "tencentblock")),
            (r"if whole families of disks are drawn, the program's lead over GDSF is (\S+) to (\S+)% in the third test and (\S+) to (\S+)% in the fourth", *(100 * v for r in whole[2:] for v in (r.low, r.high))),
            (r"(\d+) of the (\d+) volumes of the fourth share a tenth of their places with a volume of the third\. On the other (\d+) the program has (\S+)% fewer misses than GDSF \[(.*?)\]", len(kin), len(of_fourth),
             len(others.traces), *(100 * v for v in (lead.value, lead.low, lead.high))),
            (r"(\d+) of its (\d+) volumes share a tenth of their places with a disk of the four tests, among them (\d+) of the (\d+) from Alibaba\. On the (\d+) volumes of Tencent that do not, the program has (\S+)% fewer misses than GDSF \[(.*?)\], as many as on the (\d+) that do",
             len(known), len(later), sum(later[x] == "alibaba" for x in known), count("alibaba"), sum(n == "tencentblock" and t not in known for t, n in later.items()),
             *(100 * v for v in (tencent[0].value, tencent[0].low, tencent[0].high)), sum(later[x] == "tencentblock" for x in known)))


def test_smaller_model():
    s, small, frozen = smaller.scores(), smaller.SMALL, frozen_runs()
    guided, blind, early, then_gp = (small(m) for m in ("llm-guided", "llm-no-feedback", "llm-guided@8", "gp-after-llm"))
    runs = smaller.archives((*smaller.ARMS, smaller.HYBRID))
    published = smaller.formula(runs)

    def fewer(a: str, b: str, source: str = "twitter", runs_out: tuple = (), system_out: int | None = None) -> tuple[float, float, float]:
        """Fewer misses of a than of b in percent, with the interval over runs and systems."""
        numbers, keep = [i for i in range(1, 21) if i not in runs_out], np.flatnonzero(s.source == source)
        keep = keep if system_out is None else np.delete(keep, system_out)
        d = stats.method_difference(s.matrix(a, numbers)[:, keep], s.matrix(b, numbers)[:, keep], s.source[keep].tolist(), samples=stats.BOOTSTRAPS if system_out is None else 100)["both"]
        return -100 * d.value, -100 * d.high, -100 * d.low

    def finalists(m: str) -> list[str]:
        return [e["rule"] for _, e in sorted(frozen[m].items(), key=lambda x: int(x[0]))]

    def lead(source: str) -> float:
        """How much of the lead over the mixed form is there after eight attempts?"""
        gp, a, b = (s.run_means(m, (source,), range(1, 21)).mean() for m in ("gp-mixed", early, guided))
        return 100 * (gp - a) / (gp - b)
    of = {m: 100 * s.run_means(m, ("twitter",)) for m in (guided, blind, early, small("llm-no-feedback@8"), then_gp, "llm-guided", "llm-guided@8")}
    median = {m: float(np.median(x)) for m, x in of.items()}
    gain = {m: [smaller.gain(d) for d in runs[m]] for m in runs}
    improved = {m: sum(g > 1e-9 for g in x) for m, x in gain.items()}
    formula, tuned = 100 * s.mean("LRU-SP", ("twitter",)), 100 * s.mean("tuned LRU-SP", ("twitter",))
    more_bytes = [x for x, rule in zip(of[guided], finalists(guided)) if (smaller.lru_sp(rule) or (0, 0))[1] == 1]  # only a constant added to the size
    less = {m: smaller.discounted(runs[m], published) for m in runs}
    extreme = {m: sum(always for _, always, _ in x) for m, x in less.items()}
    extra = smaller.extra_from_feedback(s)
    spare = tuple(i for i, rule in enumerate(finalists("llm-guided"), 1) if smaller.with_property([rule], smaller.SPARED))
    better_at_once = {m: sum(any(a["round"] == 1 and a["status"] == "ok" and a["omr"] < published[d["seed"]] - 1e-9 for a in d["attempts"]) for d in runs[m]) for m in (guided, blind)}
    disks = sorted((x, m, rule) for m in (guided, blind) for x, rule in zip(s.run_means(m, ("cloudphysics",)), finalists(m)))
    extreme_disks = sum((smaller.discount(rule) or 0) > smaller.ALWAYS_FIRST for _, _, rule in disks[:5])
    changed = [a for d in runs[then_gp] for a in d["attempts"] if a["round"] > 1]
    prose = " ".join((ROOT / "docs/SMALLER_MODEL.md").read_text().split("## Results")[1].split())
    checked(prose, (r"have (.*?)% \[(.*?)\] and (.*?)% \[(.*?)\] fewer misses than the two forms", *fewer(guided, "gp-textbook"), *fewer(guided, "gp-mixed")),
            (r"Without any feedback it is (.*?) and (.*?)%\.", fewer(blind, "gp-textbook")[0], fewer(blind, "gp-mixed")[0]),
            (r"level with the first one: (.*?) and (.*?)% misses, on average (.*?)% fewer \[(.*?)\]", median[guided], median["llm-guided"], *fewer(guided, "llm-guided")),
            (r"and in only (\d+) of its (\d+) runs something better", sum(better_at_once.values()), len(runs[guided]) + len(runs[blind])),
            (r"At that point the first model has (.*?)% \[(.*?)\] fewer", *fewer("llm-guided@8", early)),
            (r"With feedback the smaller model has (.*?)% \[(.*?)\] fewer", *fewer(guided, blind)),
            (r"and on CloudPhysics it is (.*?)% \[(.*?)\]", *fewer(guided, blind, "cloudphysics")),
            (r"Attempts 9 to 32 save (.*?)% \[(.*?)\] with feedback and (.*?)% \[(.*?)\] without; on CloudPhysics (.*?)% \[(.*?)\] and (.*?)% \[(.*?)\]\.", *fewer(guided, early), *fewer(blind, small("llm-no-feedback@8")),
             *fewer(guided, early, "cloudphysics"), *fewer(blind, small("llm-no-feedback@8"), "cloudphysics")),
            (r"The first model has (.*?)% \[(.*?)\] more misses with feedback", *(-x for x in (fewer("llm-guided", "llm-no-feedback")[i] for i in (0, 2, 1)))),
            (r"The two effects differ by (.*?) percentage points \[(.*?)\]", -100 * extra.value, -100 * extra.high, -100 * extra.low),
            (r"damage to the first model: (\d+) of its runs", len(spare)), (r"The other (\d+) have (.*?)% fewer misses with feedback", 20 - len(spare), fewer("llm-guided", "llm-no-feedback", runs_out=spare)[0]),
            (r"in (\d+) of (\d+) such proposals objects without a hit always leave first, and none of the (\d+) beats", extreme[blind], len(less[blind]), extreme[blind]),
            (r"With feedback (\d+) of (\d+) are less extreme, and (\d+) of these beat it", len(less[guided]) - extreme[guided], len(less[guided]), sum(better and not always for _, always, better in less[guided])),
            (r"only (\d+) of its (\d+) such proposals go to the extreme", extreme["llm-no-feedback"], len(less["llm-no-feedback"])), (r"(\d+) of the (\d+) best finalists on CloudPhysics are", extreme_disks, 5),
            (r"with nothing else have (.*?) to (.*?)% misses, LRU-SP has (.*?)%\.", min(more_bytes), max(more_bytes), formula),
            (r"it improves the best rule in (\d+) of 20 runs, by (.*?) points in the median; the model with feedback improves all (\d+), by (.*?) points", improved[then_gp], statistics.median(gain[then_gp]),
             improved[guided], statistics.median(gain[guided])),
            (r"the guided runs have (.*?)% \[(.*?)\] fewer misses than these runs, on CloudPhysics (.*?)% \[(.*?)\]", *fewer(guided, then_gp), *fewer(guided, then_gp, "cloudphysics")),
            (r"without it the (.*?)% are (.*?)% \[(.*?)\]", fewer(guided, then_gp)[0], *fewer(guided, then_gp, runs_out=(11,))),
            (r"(\d+) of its (\d+) attempts decide like earlier ones, and only (\d+) change", sum(a["status"] == "duplicate" for a in changed), len(changed), sum(a["how"] == "constant mutation" for a in changed)),
            (r"pairs of constants has (.*?)% misses on the new Twitter clusters, on average (.*?)% \[(.*?)\] fewer than the guided runs of the smaller model, and beats (\d+) of", tuned, *fewer("tuned LRU-SP", guided), int((of[guided] > tuned).sum())),
            (r"Without feedback it is behind, by (.*?)% \[(.*?)\]", *fewer("llm-no-feedback", blind)),
            (r"bring the smaller model (.*?) points with feedback, less than the (.*?) of the first", statistics.median(gain[guided]), statistics.median(gain["llm-guided"])),
            (r"only (\d+) of ([\d,]+) attempts were wasted", sum(a["status"] != "ok" for m in (guided, blind) for d in runs[m] for a in d["attempts"] if a["round"]), 40 * 32),
            (r"(\d+) of the 20 finalists have fewer misses than LRU-SP, against (\d+) after", int((of[blind] < formula - 0.01).sum()), int((of[small("llm-no-feedback@8")] < formula - 0.01).sum())),
            (r"and (\d+)% of the smaller one's over the mixed form \(CloudPhysics: (\d+)%\)", lead("twitter"), lead("cloudphysics")))
    assert len(more_bytes) == 3 and not any(better for _, always, better in less[blind] if always)  # "The three guided finalists", "none of the 215"
    assert improved[guided] == 20 and smaller.with_property(["age * size * (1 + 8 * (hits < 1)) / (hits + 1)"], smaller.REFINED["a first request counts for less"])
    assert 0.3 < 1 - fewer(guided, blind)[0] / (-100 * extra.value) < 0.4  # "A third of it is damage"
    assert {d["seed"] for d in runs[guided] if smaller.first_with_lru_sp(d) != 1} == {11}
    for one_less in ([fewer(guided, blind, runs_out=(i,))[0] for i in range(1, 21)], [fewer(guided, blind, system_out=i)[0] for i in range(19)]):
        assert 0.6 <= round(min(one_less), 1) and round(max(one_less), 1) <= 0.8  # "still 0.6 to 0.8%"
    assert [m for _, m, _ in disks[:6]] == [blind] * 5 + [guided]  # "The five best of its finalists there"
    for a, b in ((guided, blind), ("llm-guided", "llm-no-feedback")):  # no clear difference on CloudPhysics
        assert fewer(a, b, "cloudphysics")[1] < 0 < fewer(a, b, "cloudphysics")[2]
    assert max(fewer("llm-guided", "llm-guided@8")[0], fewer("llm-no-feedback", "llm-no-feedback@8")[0]) < 0.05  # "all of the first model's lead"
    tokens = {m: statistics.fmean(a["call"]["output_tokens"] for d in runs[m] for a in d["attempts"] if a.get("call", {}).get("output_tokens")) for m in (guided, blind, "llm-guided", "llm-no-feedback")}
    assert 2.5 < tokens[guided] / tokens["llm-guided"] < tokens[blind] / tokens["llm-no-feedback"] < 3.5  # "about three times as many"
    checked(" ".join(TEXTS[0].read_text().split()),
            (r"finds such constants, too, and draws level: its rules have (.*?)% fewer misses on new Twitter clusters than without \((.*?)%\), and (.*?)% fewer than if genetic programming goes on from the same first eight proposals "
             r"\((.*?)%\)", *fewer(guided, blind), *fewer(guided, then_gp)),
            (r"lead of 7 to 8% over genetic programming, and (.*?) to (.*?)% without any feedback", fewer(blind, "gp-mixed")[0], fewer(blind, "gp-textbook")[0]),
            (r"adds good constants at once and has (.*?)% fewer misses after eight attempts", fewer("llm-guided@8", early)[0]), (r"The smaller one saves (.*?)% with them if", fewer(guided, early)[0]),
            (r"both models end near the (.*?)% that LRU-SP reaches", tuned))
    checked(" ".join(TEXTS[1].read_text().split()), (r"Its guided runs have (.*?) and (.*?)% fewer misses than the two forms", fewer(guided, "gp-textbook")[0], fewer(guided, "gp-mixed")[0]),
            (r"Without feedback it is (.*?) and (.*?)%\.", fewer(blind, "gp-textbook")[0], fewer(blind, "gp-mixed")[0]),
            (r"\(median (.*?)% after eight attempts, the first model (.*?)%\)", median[early], median["llm-guided@8"]),
            (r"finalist then reaches (.*?)%, without feedback (.*?)%, and", median[guided], median[blind]), (r"from the same first proposals (.*?)%\.", median[then_gp]),
            (r"is ahead of (\d+) of these 20 runs", int((of[guided] > tuned).sum())),
            (r"In (\d+) of the 20 guided runs the finalist lets old hits lose their value, against one", smaller.with_property(finalists("llm-guided"), mechanisms.RULES[4][1])))


def test_in_short():
    """The short version at the top of the README."""
    prose = " ".join((ROOT / "README.md").read_text().split("## In short")[1].split("\n## ")[0].split())
    program, base, paper = third.PROGRAM, third.BASE, third.PAPER
    of = [(blocks, sources) for blocks, sources, policy in fourth.tests().values() if policy == program] + [([json.loads((fourth.OUT / "raw" / "new-volumes.json").read_text())], fourth.NEW)]
    found = [(report.Scores(fourth.keep_common([b | {"runs": {}} for b in blocks])), sources) for blocks, sources in of]
    lead, known = ([100 * followup.fewer(s, label, base, sources=q).value for s, q in found] for label in (program, paper))
    won = [(s.per_trace(program) < s.per_trace(base))[np.isin(s.source, q)] for s, q in found]
    s, main = smaller.scores(), report.stored("development")
    ahead = lambda a, b: (lambda d: [-100 * d.value, -100 * d.high, -100 * d.low])(report.compare(s, (b,), ("twitter",), a)[b].difference["both"])  # noqa: E731
    models = [ahead(name(m), "gp-mixed")[0] for name in (str, smaller.SMALL) for m in ("llm-guided", "llm-no-feedback", "llm-guided@8")]
    cpu = report.cpu_ratio(json.loads((ROOT / "results/extension/native-reserve.json").read_text())["timings"], "candidate", "GDSF")
    checked(prose, (r"and (\S+) times the CPU time, the best program has (\d) to (\d)% fewer misses than GDSF", cpu, min(lead), max(lead)),
            (r"wins on (\d+) of (\d+) systems", sum(map(sum, won)), sum(map(len, won))), (r"eight random objects, has (\S+)% more", -100 * followup.fewer(main, "candidate", base).value),
            (r"the best program (\S+) to (\S+)%, GDSP (\S+) to (\S+)%\]", min(lead), max(lead), min(known), max(known)),
            (r"its rules have (\d) to (\d)% fewer misses on new Twitter clusters", ahead("llm-guided", "gp-mixed")[0], ahead("llm-guided", "gp-textbook")[0]),
            (r"programming: (\S+) to (\S+)% for two models", min(models), max(models)), (r"LRU-SP (\S+)%, random search none", ahead("LRU-SP", "gp-mixed")[0]))
    assert all(old > new / 2 for old, new in zip(known, lead))  # "more than half of this gain was already known"
    assert models[2] > models[0] and models[5] > 0.8 * models[3]  # "most or all of this lead is there after its first eight proposals"
    runs = [d for by in smaller.archives().values() for d in by]
    assert len(runs) == 80 and sum(smaller.first_with_lru_sp(d) == 1 for d in runs) == 77  # "nearly always"
    assert all(low < 0 < high for _, low, high in (ahead("random", m) for m in smaller.GP))  # "not clearly better than random search"


def test_worst_regression():
    row = next(r for r in rows("## Answers") if r[0] == "Worst regression")[1]
    main, ext, corrected = scores("development"), scores("extension"), report.Scores(followup.repaired())

    more = lambda s, label, trace: 100 * (s.per_trace(label) / s.per_trace("GDSF") - 1)[s.traces.index(trace)]  # noqa: E731
    points = lambda s, label, n: 100 * (s.by_source(label)[n].mean() - s.by_source("GDSF")[n].mean())  # noqa: E731
    second = report.Scores(raw("twitter", "transfer"))
    at_one_size = lambda s, label: max((100 * (x / y - 1), t) for t, c, b in zip(s.traces, s.cell[label], s.cell["GDSF"]) for x, y in zip(c, b))  # noqa: E731
    worst = lambda s, label: max(zip(s.per_trace(label) / s.per_trace("GDSF"), s.traces))[1]  # noqa: E731
    rule = "candidate of the main study"
    assert (worst(main, "candidate"), worst(ext, rule), worst(ext, "candidate")) == ("cloudphysics-75", "twitter-53", "twitter-09")
    (disks, last), eight = (with_preferred(p) for p in (third.OUT / "raw" / "counts.json", fourth.OUT / "raw" / "new-volumes.json")), third.RULE.format(8)
    assert more(disks, eight, "cloudphysics-35") > max(more(main, "candidate", "cloudphysics-75"), more(ext, rule, "twitter-53"))
    assert worst(disks, eight) in ("cloudphysics-35", "msr-prxy_0") and round(more(disks, eight, "msr-prxy_0")) == round(more(disks, eight, "cloudphysics-35"))
    assert max(100 * (last.per_trace(eight) / last.per_trace("GDSF") - 1)) < more(disks, eight, "cloudphysics-35")
    assert points(last, eight, "alibaba") > max(points(s, x, n) for s, x in ((main, "candidate"), (disks, eight), (corrected, rule)) for n in s.names())
    single = [max(at_one_size(main, "candidate"), at_one_size(ext, rule), at_one_size(corrected, rule), at_one_size(disks, eight), at_one_size(last, eight)),
              max(at_one_size(s, "candidate") for s in (ext, corrected, second, disks, last))]

    assert "on two disks of the third test, CloudPhysics machine 35 and volume prxy_0" in row
    assert single[0][1] == "alibaba-477" and more(ext, "candidate", "twitter-09") == max(100 * (s.per_trace("candidate") / s.per_trace("GDSF") - 1).max() for s in (ext, second, disks, last))
    row = re.sub(r" If writes share the cache .*", "", row)  # test_fourth_test has the numbers of this sentence
    agree(row.replace("prxy_0", ""), more(disks, eight, "cloudphysics-35"), 35, 2, points(main, "candidate", "wikimedia"), points(last, eight, "alibaba"),
          more(ext, "candidate", "twitter-09"), 9, single[0][0], 477, single[1][0], int(single[1][1].rsplit("-", 1)[1]))


def test_other_assumptions():
    names = {"as in the test": "as registered", "GDSF may refuse": "GDSF inserts before it evicts", "caches of 0.3%": "memory budget 0.3%", "caches of 30%": "memory budget 30%",
             "bookkeeping is free": "metadata free of charge", "the published Twitter files": "published binary Twitter files", "all operations": "all operations, Twitter"}
    stored = {study: {r["variant"]: r for r in json.loads((ROOT / "results" / study / "sensitivity.json").read_text())["rows"]} for study in LEADERBOARDS}
    table = rows("### Other assumptions")
    assert {next(long for short, long in names.items() if r[0].startswith(short)) for r in table} == {v for rows_ in stored.values() for v in rows_ if "samples" not in v}
    for assumption, *cells in table:
        variant = next(long for short, long in names.items() if assumption.startswith(short))
        for shown, study in zip(cells, ("extension", "development"), strict=True):
            r = stored[study].get(variant)
            if r is None:
                assert shown == ""
                continue
            value, low, high = (100 * x for x in r["improvement"])
            fewer = "fewer" in shown
            assert fewer == (value > 0) and ("more" in shown) != fewer
            agree(shown, *((value, low, high) if fewer else (-value, -high, -low)))


def signed(text: str, r: stats.Interval) -> None:
    """A cell like "1.7% more [0.7, 2.7]" against the interval of the relative reduction."""
    value, low, high = (100 * x for x in (r.value, r.low, r.high))
    fewer = "fewer" in text
    assert ("more" in text) != fewer and (fewer == (value > 0) or round(value, 1) == 0)
    agree(text.replace("**", ""), *((value, low, high) if fewer else (-value, -high, -low)))


def test_larger_sample():
    eight = json.loads((ROOT / "results/extension/test/reserve.json").read_text())["policies"]
    counts = raw("reserve-larger-sample")[0]
    counts["policies"] |= {"the rule, 8 objects": eight["candidate of the main study"], "LRU-SP, 8 objects": eight["LRU-SP"]}
    new = report.Scores([counts])
    seen = {r["variant"]: r["improvement"] for r in json.loads((ROOT / "results/development/sensitivity.json").read_text())["rows"]}
    timings = json.loads((ROOT / "results/development/native-test-variants.json").read_text())["timings"]
    cpu = {k: report.cpu_ratio(timings, "candidate" + (f" on {k} residents" if k > 8 else ""), "GDSF") for k in (8, 32, 64)}
    table = rows("| objects per decision |")
    assert [int(r[0]) for r in table] == [8, 16, 32, 64]
    for k, here, there, old, time in table:
        signed(here, stats.Interval(*seen["as registered" if k == "8" else f"{k} samples"]))
        if k == "16":
            assert (there, old, time) == ("", "", "")
            continue
        signed(there, followup.fewer(new, f"the rule, {k} objects", "GDSF"))
        signed(old, followup.fewer(new, f"LRU-SP, {k} objects", "GDSF"))
        agree(time, cpu[int(k)])
    percent = lambda a, b: [100 * x for x in (lambda r: (r.value, r.low, r.high))(followup.fewer(new, a, b))]  # noqa: E731
    big, prose = "the rule, 64 objects", " ".join(both_texts().split())
    for pattern, values in {
        r"When it compares 32 objects, it has (\S+)% fewer misses than GDSF on 40 further systems": percent("the rule, 32 objects", "GDSF")[:1], r"others; with 64 objects (\S+), \S+ and \S+% fewer": percent(big, "GDSF")[:1],
        r"It needs (.*?) times the CPU time of GDSF; the plan allows": [cpu[32], cpu[64]],
        r"With 64 objects each, the evolved rule has (.*?)\]": percent(big, "LRU-SP, 64 objects"),
        r"Without it the rule with 64 objects has (.*?)\]": percent("the rule without its hit count, 64 objects", "GDSF")}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree(re.sub(r"LRU-SP|on 40 further systems", "", found[0]), *values)


def test_unknown_sizes():
    """Everything that is said about the faults in the Meta CDN logs."""
    before, after, cdn = report.Scores([with_later_policies()]), report.Scores(followup.repaired()), ("metacdn",)
    program, base, rule = followup.PROGRAM, followup.BASE, "candidate of the main study"
    fewer = lambda s, a, b=base, sources=cdn: 100 * followup.fewer(s, a, b, sources=sources).value  # noqa: E731
    points = lambda s, a, what="omr", sources=cdn: 100 * (s.mean(a, sources, what) - s.mean(base, sources, what))  # noqa: E731
    times = lambda s, a: s.mean(a, cdn, "bmr") / s.mean("LRU", cdn, "bmr")  # noqa: E731
    facts = [[*map(numbers, line.split("|")[2:7])] for line in (ROOT / "results/extension/known-sizes.md").read_text().splitlines() if line.startswith("| metacdn-") and " / " in line]
    of_objects, of_bytes = ([f[i][0][0] for f in facts] for i in (1, 2))
    tested, new = ({(c["trace"], i % 3): c["budget"] for i, c in enumerate(c for c in d["suite"]["cells"] if c["source"] == "metacdn")} for d in (with_later_policies(), followup.repaired()[-1]))
    larger = [tested[k] / new[k] for k in tested]
    assert len(facts) == 3 and len(tested) == len(new) == 9
    origin = json.loads((ROOT / "results/extension/raw/unknown-sizes-origin.json").read_text()).values()
    assert all(o["without a row in the text"] == 0 and o["4,294,967,295 bytes"] == o["of these -1 in the text"] for o in origin)
    largest = [v["stats"]["size_max"] for k, v in json.loads((ROOT / "data/manifest.json").read_text()).items() if "stats" in v and not k.startswith("metacdn")]

    replays = [followup.repaired(r) for r in READINGS]
    parts, pieces, later = map(report.Scores, replays)
    every, better = (before, after, parts, pieces), (after, parts, pieces, later)
    in_gb = lambda d: [f(c["budget"] for c in d["suite"]["cells"] if c["source"] == "metacdn") / 1e9 for f in (min, max)]  # noqa: E731
    gap = lambda label: [points(s, label) for s in every]  # noqa: E731
    expected = {
        "cache sizes": [in_gb(d) for d in (with_later_policies(), followup.repaired()[-1], replays[0][-1], replays[1][-1])],
        "program against GDSF": [[fewer(s, program)] for s in every], "S3-FIFO against GDSF": [[-fewer(s, "S3-FIFO")] for s in every],
        "rule of the main study": [[abs(x)] for x in gap(rule)], "... 32 objects": [[abs(x)] for x in gap("the rule, 32 objects")], "... 64 objects": [[abs(x)] for x in gap("the rule, 64 objects")],
        "missed bytes": [[times(s, program)] for s in every], "byte miss ratio of the program": [[-points(s, program, "bmr", None)] for s in every]}
    table = rows("| Meta CDN | as tested |")
    assert len(table) == len(expected)
    for (what, *cells), (start, values) in zip(table, expected.items()):
        assert what.startswith(start)
        for cell, value in zip(cells, values, strict=True):
            agree(cell.replace("1 MB", ""), *value)
    for i, label in ((3, rule), (4, "the rule, 32 objects"), (5, "the rule, 64 objects")):
        assert ["lower" in c for c in table[i][1:]] == [x < 0 for x in gap(label)]
    logs = json.loads((ROOT / "results/extension/raw/meta-cdn-logs.json").read_text()).values()
    share = lambda f: [g(100 * f(x) for x in logs) for g in (min, max)]  # noqa: E731
    in_parts, their_bytes, sized_later = share(lambda x: x["for less than the whole file"]), share(lambda x: x["bytes counted for parts"] / x["bytes counted"]), share(lambda x: x["of these with a size later"])
    terabytes = [sum(x[k] for x in logs) / 1e12 for k in ("bytes counted for parts", "bytes asked for by parts")]
    by_gdsp = report.Scores([with_later_policies()])
    below, gains = [-points(s, program, "bmr", None) for s in better], [fewer(s, program) for s in better]
    changed = max(abs(100 * (later.mean(n, cdn, w) - after.mean(n, cdn, w))) for n in later.cell for w in ("omr", "bmr"))
    prose = " ".join((both_texts() + " " + " ".join((ROOT / f"docs/{n}.md").read_text() for n in ("DATA", "FOLLOWUP", "EXTENSION"))).split())
    for pattern, values in {
        r"leave out: (\d+ to \d+)% of the requests ask only": in_parts, r"And (\d+ to \d+)% of the requests ask only": in_parts,
        r"for parts of files\.\*\* (.*?)% of the requests ask": in_parts, r"for another part for a hit\. (.*?)% of the bytes that it counted come": their_bytes, r"Such requests make up (.*?)% of": their_bytes,
        r"come from such requests: (\S+) TB, where (\S+) TB were asked": terabytes, r"largest object has 236 MB\. (.*?)% of the objects without a size": sized_later,

        r"On the Meta CDN logs it misses (.*?)% more bytes than LRU, if": [100 * (times(s, program) - 1) for s in (pieces, parts)],
        r"it would just miss this condition: (\S+) points above": [100 * (by_gdsp.mean(program, None, "bmr") - by_gdsp.mean(followup.PAPER, None, "bmr"))],
        r"corrected:\* (.*?)% of the objects in these logs carry": [min(of_objects), max(of_objects)], r"They are only (.*?)% of the objects, but": [min(of_objects), max(of_objects)],
        r"The original text logs give (.*?)% of the objects": [min(of_objects), max(of_objects)], r"but (\d+)% of all bytes, so the caches": [min(of_bytes)], r"make up (\d+)% of all bytes, so the budgets": [min(of_bytes)],
        r"of these logs were (.*?) times larger": [min(larger), max(larger)], r"three logs were (.*?) times too large": [min(larger), max(larger)],
        r"No other log has an object larger than (\d+) MB": [max(largest) / 1e6], r"In all other logs the largest object has (\d+) MB": [max(largest) / 1e6],
        r"all (\S+) records of 4,294,967,295 bytes have -1": [sum(o["4,294,967,295 bytes"] for o in origin)],
        r"As tested, the rule of the main study was (\S+) points above GDSF there, corrected it is (\S+)\.": [points(before, rule), points(after, rule)],
        r"yes: (\S+) points below \((.*?) in better readings": [f(x) for f, x in ((max, [-points(before, program, "bmr", None)]), (min, below), (max, below))],
        r"On Meta CDN it gains only (.*?)%, and over all four sources of the first test (\S+)%\.": [min(gains), max(gains), fewer(after, program, sources=None)],
        r"photo and (\S+)% on Meta CDN \((\S+)% ": [fewer(after, program), fewer(before, program)], r"With all four sources weighted equally that makes (\S+)%\. From": [fewer(after, program, sources=None)],
        r"on Meta CDN a miss ratio (\S+) points higher \(\[(\S+) as tested": [points(after, rule), points(before, rule)],
        r"It was (\S+) points in the test, but only (\S+) once the objects": [points(s, "the rule, 64 objects") for s in (before, after)],
        r"The rule with 64 objects was (\S+) points above GDSF there, but only (\S+) points without": [points(s, "the rule, 64 objects") for s in (before, after)],
        r"between (\S+) points above and (\S+) below if requests for parts of files count": [points(parts, "the rule, 64 objects"), -points(pieces, "the rule, 64 objects")]}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)
    assert changed < 0.4 and "changes no miss ratio by more than 0.4 points" in prose and min(sized_later) > 50
    assert max(100 * (s.mean(program, (n,)) - s.mean(base, (n,))) for s in (before, *better) for n in s.names()) < 0  # "below on all four, in every reading"
    assert min(points(s, rule) for s in better) > 0  # "with eight objects the rule of the main study always loses there"


def test_dearer_memory():
    """What is said about 20 instead of 8 bytes for every remembered object, and about longer requests."""
    stored, blocks = json.loads(second.OUT.with_suffix(".json").read_text()), second.tests()
    lead, both_tests, paid = {}, None, lambda counts: {"kind": "", "args": "", "misses": {"1": counts}, "missed_bytes": {"1": counts}}  # noqa: E731
    both = (second.PROGRAM, second.CONTROL)
    for test, members in second.GROUPS.items():
        sources, tested = second.DECIDE[members[0]], []
        for m in members:
            dear = stored[f"20 bytes per remembered object, {m} test"]
            assert [d["traces"] for d in dear] == [[c["trace"] for c in b["suite"]["cells"]] for b in blocks[m]]
            tested += [b | {"runs": {}, "policies": {n: b["policies"][n] for n in (*both, second.BASE)} | {f"dear {n}": paid(d[n]) for n in both}} for b, d in zip(blocks[m], dear)]
        s = report.Scores(tested)
        both_tests = s if test == "first and second" else both_tests
        for where in (sources, *((n,) for n in sources)):
            for n in both:
                lead[test, where, n] = [[100 * x for x in (r.value, r.low, r.high)] for r in (followup.fewer(s, name, second.BASE, sources=where) for name in (n, f"dear {n}"))]
    (first8, first20), (second8, second20), (all8, all20) = (lead[t, ("twitter",), second.PROGRAM] for t in ("first", "second", "first and second"))
    control8, control20 = lead["first and second", ("twitter",), second.CONTROL]
    level = followup.fewer(both_tests, f"dear {second.PROGRAM}", f"dear {second.CONTROL}", sources=("twitter",))
    disks = [abs(x[0][0] - x[1][0]) for (_, where, _), x in lead.items() if len(where) == 1 and where != ("twitter",)]
    assert len(disks) == 16 and max(disks) < 0.06 and first20[1] < 0 < second20[1]  # "on disks nothing changes", "no longer certain"
    prose = " ".join(both_texts().split())
    for pattern, values in {
        r"its lead there shrinks from (\S+) to (\S+)% in the first test, where it is no longer certain, and from (\S+) to (\S+)% in the second \((.*?)%\)": [first8[0], first20[0], second8[0], *second20],
        r"Over the 29 clusters of both tests it is still (.*?)%\)": all20, r"over the 29 clusters of both tests it is (.*?)\]": all20,
        r"over GDSF on Twitter shrinks from (\S+) to (\S+)% in the first test \[(.*?)\] and from (\S+) to (\S+)% in the second \[(.*?)\]": [first8[0], *first20, second8[0], *second20],
        r"the gain on the 29 Twitter clusters falls from (.*?)\]": [control8[0], *control20], r"So is the control: it falls from (.*?)\]": [control8[0], *control20],
        r"and the program has (\S+)% more misses than it \[(.*?)\]": [-100 * level.value, -100 * level.high, -100 * level.low],
        r"Together with CloudPhysics (\S+) and (\S+)% remain": [lead[t, BOTH, second.PROGRAM][1][0] for t in ("first", "second")]}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(re.sub(r"clusters of both|there", "", " ".join(found[0]) if isinstance(found[0], tuple) else found[0]), *values)
    assert 0.45 < all20[0] / all8[0] < 0.55 and "About half of the gain there depends on remembering an evicted object in 8 bytes" in prose
    counted = [int(line.split("|")[3]) for line in second.OUT.with_suffix(".md").read_text().splitlines() if re.match(r"\| (first|second|third|fourth) \| \d", line)]
    assert len(counted) == 4 and f"All {sum(counted):,} results agree exactly" in " ".join((ROOT / "docs/REFERENCE_CHECKS.md").read_text().split())
    apart = []
    for test in ("first", "second"):
        dear = stored[f"20 bytes per remembered object, {test} test"]
        s = report.Scores([b | {"runs": {}, "policies": {n: {"kind": "", "args": "", "misses": {"1": d[n]}, "missed_bytes": {"1": d[n]}} for n in (second.PROGRAM, second.PAPER)}} for b, d in zip(blocks[test], dear)])
        apart.append(followup.fewer(s, second.PROGRAM, second.PAPER, sources=("twitter",)))
    found = re.findall(r"is then as good on Twitter \((\S+) and (\S+)% apart, neither certain\)", prose)
    assert len(found) == 1 and all(r.low < 0 < r.high for r in apart)
    agree(" ".join(found[0]), *(abs(100 * r.value) for r in apart))
    longer = next(line for line in second.OUT.with_suffix(".md").read_text().splitlines() if line.startswith("| **the program** |"))
    found = re.findall(r"longer than the cached copy counts as a miss, it has (.*?)\]", prose)
    assert len(found) == 1 and numbers(found[0]) == numbers(longer.split("|")[3])


def with_later_policies() -> dict:
    """The raw counts of the extension's test and of the two later replays of the same traffic."""
    first = json.loads((ROOT / "results/extension/test/reserve.json").read_text())
    for later in ("reserve-gdsp", "reserve-larger-sample"):
        first["policies"] |= raw(later)[0]["policies"]
    return first


def test_times_not_asked_for():
    """The control, and all of it on CloudPhysics."""
    twitter, disks = (json.loads((ROOT / f"results/extension/native-reserve{w}-variants.json").read_text())["timings"] for w in ("", "-cloudphysics"))
    prose = " ".join(both_texts().split())
    found = re.findall(r"It takes (\S+) times the CPU time of GDSF, the full program (\S+) in the same measurement", prose)
    assert len(found) == 1
    agree(" ".join(found[0]), report.cpu_ratio(twitter, "control", "GDSF"), report.cpu_ratio(twitter, "candidate", "GDSF"))
    agree(found[0][0], report.cpu_ratio(disks, "control", "GDSF"))
    single = [report.cpu_ratio([r for r in disks if r["trace"] == t], "candidate", "GDSF") for t in dict.fromkeys(r["trace"] for r in disks)]
    found = re.findall(r"it takes \[(\S+) times as much\]\(\S+\), on (\d+) of them more than 1\.25", prose)
    assert len(found) == 1
    agree(" ".join(found[0]), report.cpu_ratio(disks, "candidate", "GDSF"), sum(x > 1.25 for x in single))


def test_links():
    texts = {*TEXTS, *(ROOT / "docs").glob("*.md")} - {ROOT / "docs" / "BRIEF.md"}
    anchors = lambda p: {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.*)$", p.read_text(), re.M)}  # noqa: E731
    for p in sorted(texts):
        for target in re.findall(r"\]\(([^)]+)\)", p.read_text()):
            if "://" not in target:
                file, _, anchor = target.partition("#")
                page = (p.parent / file).resolve() if file else p
                assert page.exists(), target
                assert not anchor or anchor in anchors(page), target
