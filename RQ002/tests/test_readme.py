"""The tables of the README against the stored raw results, and its links against the files."""
import csv
import json
import re
import statistics

import numpy as np
import pytest

from rq2 import engine, report, stats

ROOT = engine.ROOT
README = ROOT / "README.md"
BOTH = ("twitter", "cloudphysics")
ROUNDING = 1.0001  # the README may round the last digit up or down when the next one is a 5

LEADERBOARDS = {
    "development": ("**Main study** ([all policies]", ("twitter", "cloudphysics", "wikimedia", "metakv"), {
        "GDSF (1998)": "GDSF", "frozen rule of the LLM": "candidate", "control: LRU-SP, best of 40 settings": "tuned LRU-SP", "LRU-SP (2000)": "LRU-SP",
        "S3-FIFO (2023)": "S3-FIFO", "ARC (2003)": "ARC", "SIEVE (2024)": "SIEVE", "LRU": "LRU"}),
    "extension": ("**Extension** ([all policies]", ("twitter", "cloudphysics", "metacdn", "tencentphoto"), {
        "frozen program of the LLM": "candidate", "control: the model's ideas in simpler form, best of 40 settings": "tuned GDSF with a capped count and ghosts",
        "GDSP (2000), tuned": "GDSP, first request as in the paper", "best program of genetic programming": "best of gp", "GDSF (1998)": "GDSF",
        "frozen rule of the main study": "candidate of the main study", "S3-FIFO (2023)": "S3-FIFO", "ARC (2003)": "ARC", "LRU": "LRU"})}

METHODS = {"LLM-guided": ("llm-guided", None), "LLM without feedback": ("llm-no-feedback", "llm-no-feedback"),
           "genetic programming, textbook": ("gp-textbook", "gp-textbook"), "genetic programming, mixed": ("gp-mixed", "gp-mixed"), "random search": ("random", "random"),
           "only the first 8 attempts of the LLM-guided runs": ("llm-guided@8", "llm-guided@8"), "those 8, then 24 by genetic programming": ("gp-after-llm", "gp-after-llm")}

ABLATIONS = {
    "development": ("| change to the rule |", {
        "no hits": "without hits: idle time x size", "no size": "without size", "an object never hit counts 1": "never hit counts 1", "hits never fade": "hits never fade",
        "the 30 bytes not added": "30 bytes of metadata not added", "no idle time in front": "without the factor idle time", "no hit count": "no count, only the ratio of active to idle time"}),
    "extension": ("| change to the program |", {
        "no memory of evicted objects": "no memory of evicted objects", "memory, but no bonus": "on return only half the old count, no bonus", "the same bonus of 2": "constant bonus of 2",
        "bonus by requests": "bonus graded by requests, not by the clock", "a fixed bonus of 6": "bonus of 6 only if one more hit would have kept the object",
        "old count forgotten": "on return only the bonus, old count forgotten", "an object never hit gets 1": "an object never hit gets 1 credit instead of 0.5",
        "credit without a limit": "credit without limit", "a hard limit of 17": "credit with a hard limit of 17"})}


def plain(cell: str) -> str:
    return cell.strip().strip("*").strip()


def rows(after: str) -> list[list[str]]:
    """The first table that starts at or behind a piece of text, without its two header lines."""
    text = README.read_text()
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
    for name, average, against, *by in table:
        label = labels[name]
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


def test_links():
    for target in re.findall(r"\]\(([^)#]+)\)", README.read_text()):
        if "://" not in target:
            assert (ROOT / target).exists(), target
