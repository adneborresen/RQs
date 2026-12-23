"""The report's statistics against `scripts/recheck.py`, which was written from the plan alone and shares no code."""
import importlib.util
import json

import pytest

from rq2 import engine, followup, fourth, report, select, stats, third

spec = importlib.util.spec_from_file_location("recheck", engine.ROOT / "scripts" / "recheck.py")
independent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(independent)
NOISE = 0.1  # percentage points between the ends of two bootstrap intervals with different random numbers


def noise(r: stats.Interval) -> float:
    """For wide intervals more: with another seed each end moves by about 0.5% of the width (standard deviation), so those of two analyses differ by 0.7%."""
    return max(NOISE, 100 * 0.03 * (r.high - r.low))


@pytest.mark.parametrize("study", ["development", "extension"])
def test_report_agrees_with_an_independent_analysis(study):
    layout = report.LAYOUT[study]
    if not all((engine.ROOT / "results" / study / "test" / f"{t}.json").exists() for t in layout.tests):
        pytest.skip("the test traffic has not been opened yet")
    other, s = independent.recheck(engine.ROOT, study), report.stored(study)
    frozen = json.loads(select.frozen_path(study).read_text())
    assert not other["problems in the files"]
    for what in ("OMR", "BMR"):
        assert set(other[what]) == set(s.cell)
        for name, row in other[what].items():
            assert 100 * s.mean(name, layout.confirmatory, what.lower()) == pytest.approx(row["confirmatory"], abs=1e-9)
            assert 100 * s.mean(name, None, what.lower()) == pytest.approx(row["all sources"], abs=1e-9)

    ours = stats.improvement(*(s.by_source(x, layout.confirmatory) for x in ("candidate", frozen["comparator"]["name"])))
    theirs = other["question 1"]["confirmatory"]
    assert 100 * ours.value == pytest.approx(theirs["improvement"], abs=1e-9)
    assert [100 * ours.low, 100 * ours.high] == pytest.approx(theirs["95% interval"], abs=NOISE)

    for m, c in report.compare(s, layout.contrasts, layout.outcome).items():
        theirs = other["question 2"][m]  # positive if LLM-guided search has fewer misses, the report counts more misses
        assert -100 * c.difference["runs"].value == pytest.approx(theirs["difference"], abs=1e-9)
        assert (int((c.d < 0).sum()), int((c.d > 0).sum())) == (theirs["wins"], theirs["losses"])
        assert (c.p, c.adjusted) == pytest.approx((theirs["p value"], theirs["p Holm"]))
        for name, kind in (("over runs", "runs"), ("over clusters", "traffic"), ("over both", "both")):
            low, high = other["question 2, 95% intervals of the difference"][m][name]
            assert [-100 * c.difference[kind].high, -100 * c.difference[kind].low] == pytest.approx([low, high], abs=NOISE)
    for m, row in other["finalists of all runs on the Twitter clusters"].items():
        runs = 100 * s.run_means(m, layout.outcome)
        assert (len(runs), min(runs), max(runs)) == pytest.approx((row["runs"], row["best"], row["worst"]), abs=1e-9)


@pytest.mark.skipif(not (followup.OUT / "report.md").exists(), reason="the follow-up tests have not run yet")
def test_followup_agrees_with_an_independent_analysis():
    read = lambda name: json.loads((followup.OUT / "raw" / f"{name}.json").read_text())  # noqa: E731
    first = json.loads((engine.ROOT / "results" / "extension" / "test" / "reserve.json").read_text())
    first["policies"] |= read("reserve-gdsp")["policies"]
    second = [read("twitter"), read("transfer")]
    program = [followup.CONTROL, followup.PAPER, followup.GDSP, followup.BASE]
    for blocks, ours, rivals in ((second, followup.PROGRAM, [*program, *followup.simpler()]), ([first, *second], followup.PROGRAM, program),
                                 ([read("reserve")], followup.RATIO, [followup.COUNT, followup.BASE]),
                                 ([read("reserve-metadata-free")], followup.RATIO, [followup.COUNT, followup.BASE])):
        s = report.Scores(blocks)
        omr = {n: {m: independent.ratios_by_trace([b["policies"][n] for b in blocks], blocks, m) for m in ("OMR", "BMR")} for n in (ours, *rivals)}
        for rival in rivals:
            mine, theirs = followup.fewer(s, ours, rival), independent.question_1(omr[ours], omr[rival])["question 1"]["confirmatory"]
            assert 100 * mine.value == pytest.approx(theirs["improvement"], abs=1e-9)
            assert [100 * mine.low, 100 * mine.high] == pytest.approx(theirs["95% interval"], abs=NOISE)

    for blocks in (second, [first, *second]):
        finalists = {m: {int(n): [omr for trace, omr in independent.ratios_by_trace([b["runs"][m][n] for b in blocks], blocks, "OMR").items() if trace.startswith("twitter-")]
                         for n in blocks[0]["runs"][m]} for m in ("llm-guided", "gp")}
        c, other = report.compare(report.Scores(blocks), ("gp",), ("twitter",))["gp"], independent.question_2(finalists, ("gp",), {})
        theirs = other["question 2"]["gp"]
        assert -100 * c.difference["runs"].value == pytest.approx(theirs["difference"], abs=1e-9)
        assert ((int((c.d < 0).sum()), int((c.d > 0).sum())), c.p) == ((theirs["wins"], theirs["losses"]), pytest.approx(theirs["p value"]))
        low, high = other["question 2, 95% intervals of the difference"]["gp"]["over both"]
        assert [-100 * c.difference["both"].high, -100 * c.difference["both"].low] == pytest.approx([low, high], abs=NOISE)


@pytest.mark.parametrize("raw, decide", [(third.OUT / "raw" / "counts.json", third.DECIDE), (fourth.OUT / "raw" / "new-volumes.json", fourth.NEW)], ids=["third", "fourth"])
def test_third_and_fourth_agree_with_an_independent_analysis(monkeypatch, raw, decide):
    if not raw.exists():
        pytest.skip("this test has not run yet")
    monkeypatch.setattr(independent, "CONFIRMATORY", decide)
    block = json.loads(raw.read_text())
    s, names = report.Scores([block]), list(block["policies"])
    omr = {n: {m: independent.ratios_by_trace([block["policies"][n]], [block], m) for m in ("OMR", "BMR")} for n in names}
    for a, b in [(third.PROGRAM, n) for n in names if n != third.PROGRAM] + [(third.RULE.format(k), third.BASE) for k in (8, 32, 64)]:
        mine, theirs = followup.fewer(s, a, b, sources=decide), independent.question_1(omr[a], omr[b])
        average = theirs["question 1"]["confirmatory"]
        assert 100 * mine.value == pytest.approx(average["improvement"], abs=1e-9)
        assert [100 * mine.low, 100 * mine.high] == pytest.approx(average["95% interval"], abs=noise(mine))
        assert 100 * (s.mean(a, None, "bmr") - s.mean(b, None, "bmr")) == pytest.approx(theirs["conditions"]["2a: rise of BMR over all sources"]["value"], abs=1e-9)

    groups = independent.groups_of(omr[third.PROGRAM]["OMR"])
    mean = lambda entry, group: independent.average(independent.ratios_by_trace([entry], [block], "OMR"), group)  # noqa: E731
    for name, sources in (("confirmatory", decide), *((n, (n,)) for n in decide)):
        ours, theirs = ([mean(block["runs"][m][str(r)], groups[name]) for r in independent.PAIRED_RUNS] for m in third.METHODS)
        c = report.compare(s, ("gp",), sources)["gp"]
        assert 100 * c.difference["runs"].value == pytest.approx(float(100 * (sum(ours) / sum(theirs) - 1)), abs=1e-9)
        assert (int((c.d < 0).sum()), int((c.d > 0).sum())) == (sum(a < b for a, b in zip(ours, theirs)), sum(a > b for a, b in zip(ours, theirs)))
        assert c.p == pytest.approx(independent.signed_rank_test([b - a for a, b in zip(ours, theirs)])[0])
