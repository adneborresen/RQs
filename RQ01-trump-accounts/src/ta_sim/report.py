"""Tables for README.md, written from outputs/ so that the text and the results cannot drift apart."""
from __future__ import annotations

import re

import pandas as pd

from .fetch import ROOT
from .figures import money, signed

README = ROOT / "README.md"
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]
pct = lambda x, digits=0: f"{100 * x:.{digits}f}%"


def markdown(head: list[str], rows: list[list[str]]) -> str:
    line = lambda cells: "| " + " | ".join(cells) + " |"
    return "\n".join([line(head), line(["---"] + ["---:"] * (len(head) - 1)), *map(line, rows)])


def ratio(x: float) -> str:
    return f"{x:.0f}"


def by_fifth(t) -> str:
    """Core case by fifth, next to automatic payment."""
    d, m = t["reach_by_fifth"], t["market_by_fifth"]
    now, auto = (d[d.scenario == s].reset_index() for s in ("current: central", "automatic"))
    q = m[(m.scenario == "current: central") & (m.measure == "account")].reset_index()
    rows = [[f, pct(now.share_receiving_federal[i]), money(now.child_assets_no_program[i]), money(now.trump_account_balance[i]), f"{money(q.p10[i])} to {money(q.p90[i])}",
             money(now.gain_in_child_assets[i]), f"{pct(now.share_invested_no_program[i], 1)} → {pct(now.share_invested[i])}", money(auto.gain_in_child_assets[i])] for i, f in enumerate(FIFTHS)]
    return markdown(["Income fifth", "Receives $1,000 (assumed)", "Child assets, no program", "Mean account balance", "Balance, 10th–90th percentile of markets", "Mean gain in child assets",
                     "Has invested assets, without → with", "Mean gain if payment were automatic"], rows)


def reach(t) -> str:
    """Change in the gap for every receipt scenario."""
    d, m = t["reach_summary"].set_index("scenario"), t["market_summary"]
    m = m[m.market_model.str.startswith("main")].set_index("scenario")
    names = {"no program": "No program", "automatic": "Automatic payment to every child", "current: central": "Election, central", "current: low": "Election, low", "current: high": "Election, high",
             "current: equal": "Election, equal receipt", "current: reversed": "Election, reversed", "current: wide": "Election, wide gap (stress test)"}
    rows = []
    for key, label in names.items():
        r = d.loc[key]
        receipt = "–" if key == "no program" else "100% / 100%" if key == "automatic" else f"{pct(r.receipt_lowest)} / {pct(r.receipt_highest)}"
        spread = f"{signed(m.gap_change_p10[key])} to {signed(m.gap_change_p90[key])}" if key in m.index else "–"
        rows.append([label, receipt, signed(r.gap_change), f"{r.gap_change_pct:+.1f}%" if abs(r.gap_change) > 0.5 else "0%", spread, ratio(r.ratio_after), money(r.federal_deposit_per_child)])
    return markdown(["Design and receipt", "Receipt, lowest / highest fifth", "Change in the gap", "Share of the gap", "10th–90th percentile of markets", "Highest ÷ lowest", "Federal deposit per eligible child"], rows)


def sources(t) -> str:
    """Family money: who gives it and where it comes from."""
    d = t["saving_summary"].set_index("scenario")
    names = {"equal": "Equal in every fifth", "signups": "Like early sign-ups (US, 2026)", "uk_trust_fund": "Like the UK Child Trust Fund (2011–12)", "pennsylvania": "Like Pennsylvania's Keystone Scholars (2024–25)",
             "education": "Like education saving (SCF)"}
    p = t["saving_patterns"].drop_duplicates("pattern").set_index("pattern").highest_to_lowest
    rows = [[label, f"{p[k]:.0f} : 1", *(signed(d.gap_change[f"contributions {k}, {s}"]) for s in ("new", "half moved", "all moved"))] for k, label in names.items()]
    return markdown(["Who gives ($100 a year per eligible child)", "Highest : lowest fifth", "New to the child", "Half moved", "All moved from the child's other accounts"], rows)


def levers(t) -> str:
    names = {"receipt gap": "Receipt gap between the fifths, 10 points wider", "new family money, highest fifth": "$10 more new family money a year per highest-fifth child",
             "new family money, lowest fifth": "$10 more new family money a year per lowest-fifth child", "family money moved from 529s, highest fifth": "$10 a year moved from 529s per highest-fifth child",
             "other child saving, highest fifth": "$100 less other child saving, once, per highest-fifth recipient"}
    d = t["levers"].set_index("lever")
    return markdown(["Change from the central case", "Effect on the gap at 18"], [[label, signed(d.change_in_gap[k])] for k, label in names.items()])


def designs(t) -> str:
    d, m = t["designs_summary"], t["market_summary"]
    m = m[m.market_model.str.startswith("main")].set_index("scenario")
    d = d[d.receipt == "central"].pivot(index="scenario", columns="behaviour")
    names = {"current": "Current election", "uniform": "Uniform, automatic", "progressive": "Progressive, automatic", "steep": "Steeper, automatic", "universal_1000": "*$1,000 for every child (larger budget)*"}
    grant = {"current": "$1,000 if elected", "uniform": "same for all"} | {k: " / ".join(money(x) for x in v) for k, v in grants(t).items()}
    rows = []
    for k, label in names.items():
        q = m.loc["current: central" if k == "current" else f"design: {k}"]
        spread = f"{signed(q.gap_change_p10)} to {signed(q.gap_change_p90)}" if abs(q.gap_change_p90 - q.gap_change_p10) > 1 else "$0"
        rows.append([label, grant.get(k, "$1,000"), money(d[("federal_deposit_per_child", "deposit only")][k]), signed(d[("gap_change", "deposit only")][k]), spread,
                     signed(d[("gap_change", "with displacement")][k]), signed(d[("gap_change", "with family saving")][k]), ratio(d[("ratio_after", "deposit only")][k])])
    return markdown(["Design", "Grant by fifth, lowest to highest", "Federal deposit per eligible child", "Change in the gap, deposit only", "10th–90th percentile of markets", "…with cuts in other saving", "…and family money", "Highest ÷ lowest"], rows)


def grants(t) -> dict[str, list[float]]:
    """Grant per child by fifth in the progressive designs, central receipt."""
    d = t["designs_by_fifth"]
    d = d[(d.receipt == "central") & (d.behaviour == "deposit only")]
    return {k: list(d[d.scenario == k].expected_federal_deposit) for k in ("progressive", "steep")}


def scorecard(t) -> str:
    claims = {"H1": "With the deposit only, the receipt gap decides whether the gap widens or narrows", "H2": "The deposit alone changes the gap by less than 5%",
              "H3": "For the lowest fifth, never receiving the deposit costs more than receiving it late", "H4": "Cuts in other saving can offset a small receipt gap but not a large one",
              "H5": "Private money matters more for the size of the change than the federal deposit", "H6": "Whether private money is new or moved decides how much it matters",
              "H7": "The dollar gap and the ratio often disagree", "H8": "With a fixed budget, reallocating the deposit changes the gap by less than 5%", "H9": "Markets change the size of the effect, not its direction"}
    v, parts = t["hypotheses_summary"].set_index("hypothesis").verdict, t["hypotheses"]
    why = {"H4": "at 71% relative receipt the cut is still out of reach; the limit is near 75%", "H6": f"fails as first coded, see [departures](#departures-from-the-plan)", "H8": "the steeper design narrows it by 7.8%"}
    return markdown(["", "Hypothesis", "Verdict"], [[h, c, v[h] + (f": {why[h]}" if h in why else "")] for h, c in claims.items()]).replace("---:", "---")


TABLES = {"by_fifth": by_fifth, "reach": reach, "sources": sources, "levers": levers, "designs": designs, "scorecard": scorecard}
BLOCK = r"(<!-- table:{0} -->\n).*?(\n<!-- /table -->)"


def fill(text: str, t: dict[str, pd.DataFrame]) -> str:
    for name, make in TABLES.items():
        text, n = re.subn(BLOCK.format(name), lambda m: m[1] + make(t) + m[2], text, flags=re.S)
        if n != 1:
            raise ValueError(f"README.md needs exactly one block for table {name!r}, found {n}")
    return text


def update_readme(t: dict[str, pd.DataFrame]) -> None:
    README.write_text(fill(README.read_text(), t))
