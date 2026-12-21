"""Decision rules: a part that fails must change the verdict."""
import pandas as pd

from ta_sim.hypotheses import summary


def test_verdicts_follow_the_parts():
    parts = pd.DataFrame({"hypothesis": ["A", "A", "B", "B", "C"], "holds": [True, True, True, False, False]})
    assert dict(summary(parts)[["hypothesis", "verdict"]].values) == {"A": "supported", "B": "partly supported", "C": "not supported"}
