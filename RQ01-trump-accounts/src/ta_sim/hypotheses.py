"""Apply the decision rules fixed in HYPOTHESES.md to the results.

Each rule is split into its parts. A hypothesis is "supported" if every part holds, "not supported" if none
does, and "partly supported" otherwise. Nothing here is a significance test.
"""
from __future__ import annotations

import pandas as pd

WITHIN = 50.0  # dollars: "unchanged"


def verdicts(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per part of a rule. `t` holds the output tables by file name."""
    rows = []

    def part(h: str, claim: str, observed: str, holds) -> None:
        rows.append({"hypothesis": h, "part": claim, "observed": observed, "holds": bool(holds)})

    reach = t["reach_summary"].set_index("scenario")
    change, pct = reach.gap_change, reach.gap_change_pct
    for name in ("central", "low", "high", "wide"):
        part("H1", f"gap widens in {name}", f"{change[f'current: {name}']:+,.0f}", change[f"current: {name}"] > 0)
    part("H1", "gap narrows in reversed", f"{change['current: reversed']:+,.0f}", change["current: reversed"] < 0)
    for name in ("current: equal", "automatic"):
        part("H1", f"gap within $50 of unchanged in {name.removeprefix('current: ')}", f"{change[name]:+,.0f}", abs(change[name]) <= WITHIN)

    for name in ("central", "low", "high", "equal", "reversed"):
        part("H2", f"change below 5% of the no-program gap in {name}", f"{pct[f'current: {name}']:+.2f}%", abs(pct[f"current: {name}"]) < 5)

    delay = t["reach_cost_of_delay"].query("income_fifth == 'lowest'").set_index("scenario").delay_share_of_shortfall
    part("H3", "delay is under 25% of the lowest fifth's shortfall in central", f"{delay['current: central']:.1%}", delay["current: central"] < 0.25)

    be = t["break_even"].query("private_money == 'none'")
    relative = be.receipt_lowest / be.receipt_highest
    far, near = be[relative < 0.6 - 1e-9], be[relative > 0.7 + 1e-9]
    part("H4", "break-even cut out of reach where lowest-fifth receipt is below 0.6 of the highest", f"{(~far.feasible).sum()} of {len(far)} points", not far.feasible.any())
    part("H4", "break-even cut within reach where it is above 0.7", f"{near.feasible.sum()} of {len(near)} points", near.feasible.all())

    s = t["sensitivity_indices"].query("output == 'gap_change' and inputs_in_group > 1").set_index("input").total_order
    money, deposit = (s[[k for k in s.index if k.startswith(w)][0]] for w in ("family money", "federal deposit"))
    part("H5", "total-order sensitivity of the contribution inputs exceeds that of the federal-deposit inputs", f"{money:.2f} against {deposit:.2f}", money > deposit)

    saving = t["saving_summary"].set_index("scenario").gap_change
    only = saving["federal deposit only"]
    new, moved = saving["contributions education, new"] - only, saving["contributions education, all moved"] - only
    part("H6", "education-pattern money widens the gap by more than the deposit itself if new", f"{new:+,.0f} against {only:+,.0f}", new > only)
    part("H6", "and by less than a quarter as much if moved", f"{moved / new:.0%}", moved < new / 4)
    part("H6", "H6b: change in the gap stays positive when all of it is moved", f"{only + moved:+,.0f}", only + moved > 0)
    first = t["saving_first_coding"].gap_change.iloc[0] - only
    rows.append({"hypothesis": "H6 as first coded", "part": "and by less than a quarter as much if moved", "observed": f"{first / new:.0%}", "holds": first < new / 4})

    g = t["saving_grid"]
    falls, wider = g.ratio_after < g.ratio_no_program, g.gap_change > 0
    part("H7", "ratio falls in at least 90% of the grid", f"{falls.sum()} of {len(g)} cells", falls.mean() >= 0.9)
    part("H7", "including most cells where the dollar gap widens", f"{(falls & wider).sum()} of {wider.sum()} cells", falls[wider].mean() > 0.5)

    d = t["designs_summary"].query("receipt == 'central' and behaviour == 'deposit only'").set_index("scenario")
    part("H8", "uniform automatic grant leaves the gap within $50 of unchanged", f"{d.gap_change['uniform']:+,.0f}", abs(d.gap_change["uniform"]) <= WITHIN)
    for name in ("progressive", "steep"):
        part("H8", f"{name} grant narrows it by less than 5%", f"{d.gap_change_pct[name]:+.1f}%", -5 < d.gap_change_pct[name] < 0)

    m = t["market_summary"].query("market_model.str.startswith('main')").set_index("scenario")
    for name in ("central", "low", "reversed"):
        row = m.loc[f"current: {name}"]
        same = max(row.share_of_paths_widening, row.share_of_paths_narrowing)
        part("H9", f"same sign on at least 95% of market paths in {name}", f"{same:.1%}", same >= 0.95)
    return pd.DataFrame(rows)


def summary(parts: pd.DataFrame) -> pd.DataFrame:
    held = parts.groupby("hypothesis", sort=False).holds.agg(["sum", "size"])
    verdict = ["supported" if s == n else "partly supported" if s else "not supported" for s, n in held.values]
    return pd.DataFrame({"hypothesis": held.index, "verdict": verdict, "parts_that_hold": held["sum"].values, "parts": held["size"].values})
