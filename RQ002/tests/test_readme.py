"""The tables of README.md and docs/RESULTS.md against the stored raw results, and their links against the files."""
import csv
import json
import re
import statistics

import numpy as np
import pytest

from rq2 import engine, followup, report, stats, third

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
           "only the first 8 attempts of the LLM-guided runs": ("llm-guided@8", "llm-guided@8"), "those 8, then 24 by genetic programming": ("gp-after-llm", "gp-after-llm")}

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


def scores(study: str) -> report.Scores:
    tests = [json.loads((ROOT / "results" / study / "test" / f"{t}.json").read_text()) for t in report.LAYOUT[study].tests]
    if study == "extension":
        tests[0]["policies"] |= json.loads((ROOT / "results/followup/raw/reserve-gdsp.json").read_text())["policies"]
    return report.Scores(tests)


@pytest.mark.parametrize("study", LEADERBOARDS)
def test_leaderboard(study):
    after, sources, labels = LEADERBOARDS[study]
    s, table = scores(study), rows(after)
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


def test_search_methods():
    s = scores("development")
    with open(ROOT / "results/development/runs.csv") as f:
        finalists = list(csv.DictReader(f))
    table = rows("| method, 32 attempts per run |")
    assert {r[0] for r in table} == set(METHODS)
    for name, runs, *medians, against in table:
        method, rival = METHODS[name]
        assert int(runs) == len(s.runs[method])
        mine = [r for r in finalists if r["method"] == method]
        validation, test = ([100 * float(r[k]) for r in mine] for k in ("validation_omr", "test_omr"))
        agree(medians[1], statistics.median(validation))
        agree(medians[2], statistics.median(test))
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
        r"The memory of evicted objects is worth more there, (.*?), and the fine": lead("no memory of evicted objects"),
        r"The hard limit is again (\S+)% better than the smooth one": [-lead("credit with a hard limit of 17")[0]],
        r"with it the program would have had (\S+)% fewer misses than GDSF": [100 * followup.fewer(both, "credit with a hard limit of 17", third.BASE, sources=third.DECIDE).value],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree(found[0], *values)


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
    assert gp.difference["both"].high > 0 and report.compare(report.Scores([first]), ("gp",), ("twitter",))["gp"].difference["both"].high > 0  # "in each test alone it is not"
    prose = " ".join(both_texts().split())
    for pattern, values in {
        r"Over both tests the program has (.*?) of 89 systems\. Its worst result is (.*?)% more":
            [*against(base, both), won(both), 100 * (both.per_trace(program) / both.per_trace(base) - 1).max()],
        r"The best of the 20 separate LLM-guided runs comes out the same: (.*?\])": percent(followup.fewer(both, vote, base)),
        r"as judged by validation traffic, does as well: it saves (\S+)% in the first two tests together": [100 * followup.fewer(both, vote, base).value],
        r"The median run saves (.*?) and \S+% in the three tests": [median(report.Scores([first])), median(second)],
        r"In the first two tests together it misses (.*?) than ARC": [fewer_bytes(base), -fewer_bytes("S3-FIFO"), -fewer_bytes("ARC")],
        r"That is the extension: (.*?)\. On Twitter it is borderline, (.*?)%, and": [-100 * joint.difference["runs"].value, 29, (joint.d < 0).sum(), len(joint.d), -100 * disks["runs"].value, 60,
                                                                                         -100 * disks["both"].high, -100 * disks["both"].low, -100 * joint.difference["both"].high, -100 * joint.difference["both"].low],
        r"1\.0% fewer in the second test \[(.*?)\]": against(followup.CONTROL)[1:],
        r"It saves (\S+)% in the first two tests together \[(.*?)\]": percent(followup.fewer(both, followup.CONTROL, base)),
        r"beforehand, confirm it: (\S+)% on 49 systems \((.*?)%\)": against(base),
        r"without them the program's lead is (.*?)%": [100 * followup.fewer(report.Scores(followup.without(raw("twitter", "transfer"), followup.SEEN)), program, base).value],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree((" ".join(found[0]) if isinstance(found[0], tuple) else found[0]).replace("S3-FIFO", ""), *values)


def test_third_test():
    """The tables and sentences on the third test, and those on all three."""
    counts, program, base, three = json.loads((third.OUT / "raw" / "counts.json").read_text()), third.PROGRAM, third.BASE, third.DECIDE
    preferred = json.loads((ROOT / "frozen/extension.json").read_text())["best_of_method"]["llm-guided"]["run"]
    counts["policies"]["preferred"] = counts["runs"]["llm-guided"][str(preferred)]
    s = report.Scores([counts])
    percent = lambda r: [100 * r.value, 100 * r.low, 100 * r.high]  # noqa: E731
    fewer = lambda a, b, sources=three: followup.fewer(s, a, b, sources=sources)  # noqa: E731
    lead = lambda a, b=base: percent(fewer(a, b))  # noqa: E731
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
    three_tests = rows("| test of the frozen program |")
    for (_, _, against_gdsf, wins, against_gdsp), x, sources in zip(three_tests, (first, second, s), (BOTH, BOTH, three), strict=True):
        signed(against_gdsf, followup.fewer(x, program, base, sources=sources))
        signed(against_gdsp, followup.fewer(x, program, third.PAPER, sources=sources))
        keep = np.isin(x.source, sources)
        agree(wins.replace(" of", ""), int((x.per_trace(program) < x.per_trace(base))[keep].sum()), int(keep.sum()))
    tests = [(first, BOTH), (second, BOTH), (s, three)]
    in_two = lambda label: sum(int((x.per_trace(label) < x.per_trace(base))[np.isin(x.source, BOTH)].sum()) for x in (first, second))  # noqa: E731
    gp = report.compare(s, ("gp",), three)["gp"]
    guided = 1 - s.run_means("llm-guided", three) / s.mean(base, three)
    rule, simple = third.RULE, next(iter(followup.simpler()))
    points = lambda sources: 100 * (s.mean(program, sources, "bmr") - s.mean(base, sources, "bmr"))  # noqa: E731
    in_words = [-100 * gp.difference["both"].value, -100 * gp.difference["both"].high, -100 * gp.difference["both"].low]
    prose = " ".join(both_texts().split())
    bytes_in_third = [100 * stats.improvement(s.by_source(program, three, "bmr"), s.by_source(other, three, "bmr")).value for other in (base, "S3-FIFO", "ARC")]
    for pattern, values in {
        r"in the third (\S+)% fewer than GDSF, (\S+)% more than S3-FIFO and (\S+)% more than ARC": [bytes_in_third[0], -bytes_in_third[1], -bytes_in_third[2]],
        r"evicted objects, saves (.*?)% in the three tests": [100 * followup.fewer(x, third.PAPER, base, sources=q).value for x, q in tests],
        r"The program's lead over it is (.*?)%\.": [100 * followup.fewer(x, program, third.PAPER, sources=q).value for x, q in tests],
        r"at worst it has (\S+)% more misses": [100 * max((x.per_trace(third.CONTROL) / x.per_trace(base) - 1)[np.isin(x.source, q)].max() for x, q in tests)],
        r"confirm it: 3\.1% on 49 systems \([^)]*\) and (.*?) systems whose disk logs nobody here had opened \((.*?)%\)": [lead(program)[0], 104, *lead(program)[1:]],
        r"In the three tests it wins on (.*?) systems": [in_two(program) + won(program), 89 + 104],
        r"it saves 3\.0% in the first two tests together and (\S+)% in the third": lead("preferred")[:1],
        r"The median run saves \S+ \S+ and (\S+)% in the three tests": [100 * float(np.median(guided))],
        r"In the third test it is (.*?) pairs": [*in_words, 20],
        r"in the second test \[0\.6, 1\.4\] and (\S+)% fewer in the third \[(.*?)\]": lead(program, third.CONTROL),
        r"\[1\.8, 2\.9\] and (.*?), and wins on (.*?) systems": [*lead(third.CONTROL), in_two(third.CONTROL) + won(third.CONTROL), 193],
        r"its byte miss ratio is (.*?) points below that of GDSF": [-points(None)],
        r"The control\*\* has (.*?)\], the simpler program \(below\) (.*?)\]": [*lead(third.CONTROL), *lead(simple)],
        r"slightly better than its simpler version, by (.*?)\]": lead(program, simple),
        r"The rule of the main study\*\* has (.*?) more misses than GDSF with eight objects \[(.*?)\], (.*?) with 32 \[(.*?)\] and (.*?) with 64 \[(.*?)\]":
            [-lead(rule.format(8))[0], -lead(rule.format(8))[2], -lead(rule.format(8))[1], *lead(rule.format(32)), *lead(rule.format(64))],
        r"against genetic programming:\*\* (.*?) pairs": [*in_words, int((gp.d < 0).sum()), len(gp.d)],
        r"The one that validation preferred has (.*?)\] and so (\S+)% fewer than the program": [*lead("preferred"), lead("preferred", program)[0]],
    }.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)
    by_length, equal = (report.Scores([json.loads((third.OUT / "raw" / f"{n}.json").read_text())]) for n in ("length", "uniform"))
    other = lambda x, rival, sign=1: (lambda r: [100 * r.value, 100 * r.low, 100 * r.high] if sign > 0 else [-100 * r.value, -100 * r.high, -100 * r.low])(followup.fewer(x, program, rival, sources=three))  # noqa: E731
    for pattern, values in {
        r"address and length together name the object, the program has (.*?)\]": other(by_length, base), r"make all objects equally large, the program has (.*?)\]": other(equal, base),
        r"But then it has (\S+) more than S3-FIFO \[(.*?)\]": other(equal, "S3-FIFO", -1), r"and only (\S+) fewer than ARC \[(.*?)\]": other(equal, "ARC"),
        r"of the third test equally large, it still had (.*?)% fewer misses than GDSF": other(equal, base)[:1]}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, (pattern, len(found))
        agree(" ".join(found[0]) if isinstance(found[0], tuple) else found[0], *values)
    assert (first.per_trace(program) / first.per_trace(base)).max() > (s.per_trace(program) / s.per_trace(base)).max()  # the worst regression of the program is not here
    for source in ("alibaba", "tencentblock", "cloudphysics"):
        assert third.best_established(s, (source,)).startswith("GDSF")
    assert max(100 * (s.mean(program, (n,)) - s.mean(base, (n,))) for n in s.names()) < 0.3
    assert s.mean("LRU", ("metastorage",)) < s.mean(base, ("metastorage",)) and third.best_established(s, ("metastorage",)) == "Size-adjusted LRU"


def test_worst_regression():
    row = next(r for r in rows("## Answers") if r[0] == "Worst regression")[1]
    main, ext = scores("development"), scores("extension")
    more = lambda s, label, trace: 100 * (s.per_trace(label) / s.per_trace("GDSF") - 1)[s.traces.index(trace)]  # noqa: E731
    points = lambda s, label, n: 100 * (s.by_source(label)[n].mean() - s.by_source("GDSF")[n].mean())  # noqa: E731
    second = report.Scores(raw("twitter", "transfer"))
    at_one_size = lambda s, label: max((100 * (x / y - 1), t) for t, c, b in zip(s.traces, s.cell[label], s.cell["GDSF"]) for x, y in zip(c, b))  # noqa: E731
    worst = lambda s, label: max(zip(s.per_trace(label) / s.per_trace("GDSF"), s.traces))[1]  # noqa: E731
    rule = "candidate of the main study"
    assert (worst(main, "candidate"), worst(ext, rule), worst(ext, "candidate")) == ("cloudphysics-75", "twitter-53", "twitter-09")
    disks, eight = report.Scores([json.loads((third.OUT / "raw" / "counts.json").read_text())]), third.RULE.format(8)
    assert more(disks, eight, "cloudphysics-35") > max(more(main, "candidate", "cloudphysics-75"), more(ext, rule, "twitter-53"))
    assert worst(disks, eight) in ("cloudphysics-35", "msr-prxy_0") and round(more(disks, eight, "msr-prxy_0")) == round(more(disks, eight, "cloudphysics-35"))
    assert points(ext, rule, "metacdn") > max(points(s, x, n) for s, x in ((main, "candidate"), (disks, eight)) for n in s.names())
    single = [max(at_one_size(main, "candidate"), at_one_size(ext, rule), at_one_size(disks, eight)), max(at_one_size(s, "candidate") for s in (ext, second, disks))]
    assert single[0][1] == "msr-prxy_0" and more(ext, "candidate", "twitter-09") == max(100 * (s.per_trace("candidate") / s.per_trace("GDSF") - 1).max() for s in (ext, second, disks))
    agree(row.replace("prxy_0", ""), more(disks, eight, "cloudphysics-35"), 35, points(ext, rule, "metacdn"), more(main, "candidate", "cloudphysics-75"), 75, points(main, "candidate", "wikimedia"),
          more(ext, "candidate", "twitter-09"), 9, single[0][0], single[1][0], int(single[1][1].rsplit("-", 1)[1]))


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
        r"far too slow\.\*\* With 32 objects it has (.*?)%\), with 64": percent("the rule, 32 objects", "GDSF"), r", with 64 objects (.*?)%\), as predicted": percent(big, "GDSF"),
        r"it then needs (.*?) times the CPU time of GDSF": [cpu[32], cpu[64]],
        r"its miss ratio stays (.*?) points above that of GDSF": [100 * (new.by_source(big)["metacdn"].mean() - new.by_source("GDSF")["metacdn"].mean())],
        r"With 64 objects each, the evolved rule has (.*?)\]": percent(big, "LRU-SP, 64 objects"),
        r"Without it the rule with 64 objects has (.*?)\]": percent("the rule without its hit count, 64 objects", "GDSF")}.items():
        found = re.findall(pattern, prose)
        assert len(found) == 1, pattern
        agree(re.sub(r"LRU-SP|on 40 further systems", "", found[0]), *values)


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
    anchors = {p: {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.*)$", p.read_text(), re.M)} for p in TEXTS}
    for p in TEXTS:
        for target in re.findall(r"\]\(([^)]+)\)", p.read_text()):
            if "://" not in target:
                file, _, anchor = target.partition("#")
                page = (p.parent / file).resolve() if file else p
                assert page.exists(), target
                assert not anchor or anchor in anchors[page], target
