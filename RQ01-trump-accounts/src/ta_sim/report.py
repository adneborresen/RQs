"""Tables for README.md, written from outputs/ so that the text and the results cannot drift apart."""
from __future__ import annotations

import re

import pandas as pd

from .fetch import ROOT
from .figures import money, signed

README = ROOT / "README.md"
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]


def pct(x: float, digits: int = 0) -> str:
    return f"{100 * x:.{digits}f}%"


def points(x: float) -> str:
    """A percentage change that is already in percent, with a proper minus sign."""
    return "0%" if abs(x) < 0.05 else f"{'+' if x > 0 else '−'}{abs(x):.1f}%"


def times(x: float) -> str:
    return f"{x:.0f}×"


def markdown(head: list[str], rows: list[list[str]], left: int = 1) -> str:
    line = lambda cells: "| " + " | ".join(cells) + " |"
    return "\n".join([line(head), line(["---"] * left + ["---:"] * (len(head) - left)), *map(line, rows)])


def _main_market(t) -> pd.DataFrame:
    m = t["market_summary"]
    return m[m.market_model.str.startswith("main")].set_index("scenario")


def by_fifth(t) -> str:
    """Core case by fifth, next to automatic payment."""
    d, m, s = t["reach_by_fifth"], t["market_by_fifth"], t["reach_summary"].set_index("scenario")
    now, auto = (d[d.scenario == k].reset_index() for k in ("current: central", "automatic"))
    q = m[(m.scenario == "current: central") & (m.measure == "account")].reset_index()
    rows = [[f, pct(now.share_receiving_federal[i]), money(now.child_assets_no_program[i]), money(now.trump_account_balance[i]), money(now.gain_in_child_assets[i]),
             f"{money(q.p10[i])} to {money(q.p90[i])}", f"{pct(now.share_invested_no_program[i], 1)} → {pct(now.share_invested[i])}", money(auto.gain_in_child_assets[i])]
            for i, f in enumerate(FIFTHS)]
    c, a, p = s.loc["current: central"], s.loc["automatic"], _main_market(t).loc["current: central"]
    rows.append(["**Highest minus lowest**", f"**{100 * (c.receipt_highest - c.receipt_lowest):.0f} points**", f"**{money(c.gap_no_program)}**", f"**{signed(c.account_gap)}**",
                 f"**{signed(c.gap_change)}**", f"**{signed(p.gap_change_p10)} to {signed(p.gap_change_p90)}**", "", f"**{signed(a.gap_change)}**"])
    table = markdown(["Income fifth", "Receives $1,000 (assumed)", "Child assets without the program", "Mean account balance", "Mean gain in child assets",
                      "Same, 10th–90th percentile of markets", "Has invested assets, without → with", "Mean gain if payment were automatic"], rows)
    return table + (f"\n\nHighest fifth ÷ lowest fifth: {times(c.ratio_no_program)} without the program, {times(c.ratio_after)} with it, {times(a.ratio_after)} with automatic payment. "
                    f"Expected federal deposit per eligible child: {money(c.federal_deposit_per_child)}, or {money(a.federal_deposit_per_child)} with automatic payment.")


def reach(t) -> str:
    """Change in the gap for every receipt scenario."""
    d, m = t["reach_summary"].set_index("scenario"), _main_market(t)
    names = {"automatic": "Automatic payment to every child", "current: central": "Election, central", "current: low": "Election, low", "current: high": "Election, high",
             "current: equal": "Election, equal receipt", "current: reversed": "Election, reversed", "current: wide": "Election, wide gap (stress test)"}
    rows = [["No program", "–", "$0", "0%", "–", times(d.ratio_no_program.iloc[0]), "$0"]]
    for key, label in names.items():
        r = d.loc[key]
        spread = f"{signed(m.gap_change_p10[key])} to {signed(m.gap_change_p90[key])}" if key in m.index else "$0"
        rows.append([label, f"{pct(r.receipt_lowest)} / {pct(r.receipt_highest)}", signed(r.gap_change), points(r.gap_change_pct), spread, times(r.ratio_after),
                     money(r.federal_deposit_per_child)])
    return markdown(["Design and receipt", "Receipt, lowest / highest fifth", "Change in the gap", "As a share of the gap", "10th–90th percentile of markets", "Highest ÷ lowest",
                     "Federal deposit per eligible child"], rows)


def sources(t) -> str:
    """Family money: who gives it and where it comes from."""
    d = t["saving_summary"].set_index("scenario")
    names = {"equal": "Equal in every fifth", "signups": "Like early sign-ups (US, 2026)", "uk_trust_fund": "Like the UK Child Trust Fund (2011–12)", "pennsylvania": "Like Pennsylvania's Keystone Scholars (2024–25)",
             "education": "Like planned education saving (SCF)"}
    p = t["saving_patterns"].drop_duplicates("pattern").set_index("pattern").highest_to_lowest
    rows = [[label, f"{p[k]:.0f} : 1", *(signed(d.gap_change[f"contributions {k}, {s}"]) for s in ("new", "half moved", "all moved"))] for k, label in names.items()]
    return markdown(["Who gives", "Highest : lowest fifth", "All new to the child", "Half moved", "All moved from the child's other accounts"], rows)


def financing(t) -> str:
    """The same yearly contribution from three sources."""
    d = t["saving_sources"]
    names = {"moved from the child's 529": "Moved from the child's 529 plan", "moved from the parents' own saving": "Moved from the parents' own saving",
             "extra saving: the family spends less": "New saving: the family spends less"}
    rows = [[names[r.source_of_500_a_year], money(r.account_at_18), signed(r.change_in_child_assets), signed(r.change_in_family_wealth)] for r in d.itertuples()]
    return markdown(["Source of $500 a year", "Trump Account at 18", "Change in child assets", "Change in the family's total"], rows)


def levers(t) -> str:
    names = {"receipt gap": "Receipt gap between the fifths 10 points wider", "new family money, highest fifth": "$10 more new family money a year per highest-fifth child",
             "new family money, lowest fifth": "$10 more new family money a year per lowest-fifth child", "family money moved from 529s, highest fifth": "$10 a year moved from 529s per highest-fifth child",
             "other child saving, highest fifth": "$100 less other child saving, once, per highest-fifth recipient"}
    d = t["levers"].set_index("lever")
    return markdown(["One change from the central case", "Effect on the gap at 18"], [[label, signed(d.change_in_gap[k])] for k, label in names.items()])


def _grants(t) -> dict[str, list[float]]:
    """Grant per child by fifth in the automatic designs, central receipt."""
    d = t["designs_by_fifth"]
    d = d[(d.receipt == "central") & (d.behavior == "deposit only")]
    return {k: list(d[d.scenario == k].expected_federal_deposit) for k in ("progressive", "steep")}


def designs(t) -> str:
    d, m = t["designs_summary"], _main_market(t)
    d = d[d.receipt == "central"].pivot(index="scenario", columns="behavior")
    names = {"current": "Current election", "uniform": "Uniform, automatic", "progressive": "Progressive, automatic", "steep": "Steeper, automatic",
             "universal_1000": "*Larger budget: $1,000 for every child*"}
    grant = {"current": "$1,000 if elected", "uniform": money(d[("federal_deposit_per_child", "deposit only")]["uniform"]) + " each"}
    grant |= {k: " / ".join(money(x) for x in v) for k, v in _grants(t).items()}
    rows = []
    for k, label in names.items():
        q = m.loc["current: central" if k == "current" else f"design: {k}"]
        spread = f"{signed(q.gap_change_p10)} to {signed(q.gap_change_p90)}" if abs(q.gap_change_p90 - q.gap_change_p10) > 1 else "$0"
        rows.append([label, grant.get(k, "$1,000 each"), money(d[("federal_deposit_per_child", "deposit only")][k]), signed(d[("gap_change", "deposit only")][k]), spread,
                     signed(d[("gap_change", "with displacement")][k]), signed(d[("gap_change", "with family saving")][k]), times(d[("ratio_after", "deposit only")][k])])
    return markdown(["Design", "Grant by fifth, lowest to highest", "Federal deposit per eligible child", "Change in the gap, deposit only", "Same, 10th–90th percentile of markets",
                     "…plus cuts in other saving", "…plus family money", "Highest ÷ lowest, deposit only"], rows, left=2)


CLAIMS = {"H1": "With the deposit only, the receipt gap decides whether the gap widens or narrows", "H2": "The deposit alone changes the gap by less than 5%",
          "H3": "For the lowest fifth, never receiving the deposit costs more than receiving it late", "H4": "Cuts in other saving can offset a small receipt gap but not a large one",
          "H5": "Family money matters more for the size of the change than the federal deposit", "H6": "Whether family money is new or moved decides how much it matters",
          "H7": "The dollar gap and the ratio often disagree", "H8": "With a fixed budget, reallocating the deposit narrows the gap by less than 5%", "H9": "Markets change the size of the effect, not its direction"}


def scorecard(t) -> str:
    v, parts = t["hypotheses_summary"].set_index("hypothesis").verdict, t["hypotheses"]
    minus = lambda text: re.sub(r"-(?=\d)", "−", text)
    failed = lambda h: "; ".join(f"“{p.part}” fails ({minus(p.observed)})" for p in parts[(parts.hypothesis == h) & ~parts.holds.astype(bool)].itertuples())
    rows = []
    for h, claim in CLAIMS.items():
        note = failed(h)
        if h == "H6":
            note = f"not supported as first coded ({parts[parts.hypothesis == 'H6 as first coded'].observed.iloc[0]} instead of under 25%), see [departures](#departures-from-the-registered-plan)"
        rows.append([h, claim, v[h], note])
    return markdown(["", "Hypothesis", "Verdict", "What failed"], rows, left=4)


TABLES = {"by_fifth": by_fifth, "reach": reach, "financing": financing, "sources": sources, "levers": levers, "designs": designs, "scorecard": scorecard}
BLOCK = r"(<!-- table:{0} -->\n)(?:(?!<!-- table:).)*?(<!-- /table -->)"


def fill(text: str, t: dict[str, pd.DataFrame], tables: dict = TABLES) -> str:
    for name, make in tables.items():
        text, n = re.subn(BLOCK.format(name), lambda m: m[1] + make(t) + "\n" + m[2], text, flags=re.S)
        if n != 1:
            raise ValueError(f"the README needs exactly one block for table {name!r}, found {n}")
    return text


def update_readme(t: dict[str, pd.DataFrame], readme: Path = README, tables: dict = TABLES) -> None:
    readme.write_text(fill(readme.read_text(), t, tables))
