"""The report's statistics against `scripts/recheck.py`, which was written from the plan alone and shares no code."""
import importlib.util
import json

import pytest

from rq2 import engine, report, select, stats

spec = importlib.util.spec_from_file_location("recheck", engine.ROOT / "scripts" / "recheck.py")
independent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(independent)
NOISE = 0.1  # percentage points between the ends of two bootstrap intervals with different random numbers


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
