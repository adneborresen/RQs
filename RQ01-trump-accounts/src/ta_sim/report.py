"""Tables for README.md and docs/RESULTS.md, written from outputs/ so that the text and the results cannot drift apart."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .fetch import ROOT
from .figures import by_pattern, money, signed
from .hypotheses import WITHIN

README, RESULTS = ROOT / "README.md", ROOT / "docs" / "RESULTS.md"
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]


def pct(x: float, digits: int = 0) -> str:
    return f"{100 * x:.{digits}f}%"


def points(x: float) -> str:
    """A percentage change that is already in percent, with a proper minus sign."""
    return "0%" if abs(x) < 0.05 else f"{'+' if x > 0 else '−'}{abs(x):.1f}%"


def times(x: float) -> str:
    return f"{x:.0f}×"


def markdown(head: list[str], rows: list[list[str]], left: int = 1) -> str:
    # an invisible word joiner keeps a sign and its amount on one line in narrow columns: a minus left behind would read as a plus
    line = lambda cells: "| " + re.sub(r"([+−])\$", "\\1\u2060$", " | ".join(cells)) + " |"
    return "\n".join([line(head), line(["---"] * left + ["---:"] * (len(head) - left)), *map(line, rows)])


def _main_market(t) -> pd.DataFrame:
    m = t["market_summary"]
    return m[m.market_model.str.startswith("main")].set_index("scenario")


PATTERNS = {"top_stays_out": "The highest fifth adds nothing, the others the same", "equal": "Every fifth adds the same", "signups": "Like early sign-ups (US, 2026)",
            "uk_trust_fund": "Like the UK Child Trust Fund (2011–12)", "pennsylvania": "Like Pennsylvania's Keystone Scholars (2024–25)", "education": "Like planned education saving (SCF)"}
DESIGNS = {"current": "Current opt-in", "uniform": "Uniform, automatic", "progressive": "Progressive, automatic", "steep": "Steeper, automatic",
           "universal_1000": "*Larger budget: $1,000 for every child*"}


def combinations(t) -> str:
    """The main question: change in the gap for each mix of receipt and family response, at the pace of giving seen so far."""
    d = t["combinations"]
    d = d[d.pace == d.pace.min()]
    gap, receipt = d.pivot(index="receipt", columns="scenario", values="gap_change"), d.drop_duplicates("receipt").set_index("receipt")
    responses = {"nothing else changes": "Nothing else changes, or every fifth adds the same new money", "savers cut other saving": "Families that save cut $1 per $1 of deposit",
                 "deposit draws in money, lowest fifth": "Lowest fifth adds $1.12 of its own per $1 of deposit", "top_stays_out, new": "Every fifth except the highest adds new money",
                 "uk_trust_fund, new": "New family money, spread as in the UK program", "education, moved": "Family money spread like education saving, all moved", "education, new": "Same, all new"}
    show = lambda x: f"**{signed(x)}**" if x <= -0.5 else signed(x)
    rows = [[f"{pct(receipt.receipt_lowest[k])} / {pct(receipt.receipt_highest[k])}{note}", *(show(gap.loc[k, c]) for c in responses)]
            for k, note in {"reversed": "", "equal": "", "high": "", "central": " (central)", "low": "", "wide": " (stress test)"}.items()]
    return markdown(["Receives the deposit, lowest / highest fifth", *responses.values()], rows)


def by_fifth(t) -> str:
    """Core case by fifth, next to automatic payment."""
    d, m, s = t["reach_by_fifth"], t["market_by_fifth"], t["reach_summary"].set_index("scenario")
    now, auto = (d[d.scenario == k].reset_index() for k in ("current: central", "automatic"))
    q = m[(m.scenario == "current: central") & (m.measure == "account")].reset_index()
    rows = [[f, pct(now.share_receiving_federal[i]), money(now.child_assets_no_program[i]), money(now.trump_account_balance[i]), money(now.gain_in_child_assets[i]),
             f"{money(q.p10[i])} to {money(q.p90[i])}", f"{pct(now.share_invested_no_program[i], 1)} → {pct(now.share_invested[i])}", money(auto.gain_in_child_assets[i])]
            for i, f in enumerate(FIFTHS)]
    c, a, p = s.loc["current: central"], s.loc["automatic"], _main_market(t).loc["current: central"]
    apart = lambda col: 100 * (now[col][4] - now[col][0])
    rows.append(["**Highest minus lowest**", f"**{100 * (c.receipt_highest - c.receipt_lowest):.0f} points**", f"**{money(c.gap_no_program)}**", f"**{signed(c.account_gap)}**",
                 f"**{signed(c.gap_change)}**", f"**{signed(p.gap_change_p10)} to {signed(p.gap_change_p90)}**",
                 f"**{apart('share_invested_no_program'):.0f} → {apart('share_invested'):.0f} points**", f"**{signed(a.gap_change)}**"])
    table = markdown(["Income fifth", "Receives $1,000 (assumed)", "Child assets without the program", "Mean account balance", "Mean gain in child assets",
                      "Same, 10th–90th percentile of markets", "Has invested assets, without → with", "Mean gain if payment were automatic"], rows)
    return table + (f"\n\nHighest fifth ÷ lowest fifth: {times(c.ratio_no_program)} without the program, {times(c.ratio_after)} with it, {times(a.ratio_after)} with automatic payment. "
                    f"Expected federal deposit per eligible child: {money(c.federal_deposit_per_child)}, or {money(a.federal_deposit_per_child)} with automatic payment.")


def reach(t) -> str:
    """Change in the gap for every receipt scenario."""
    d, m = t["reach_summary"].set_index("scenario"), _main_market(t)
    names = {"automatic": "Automatic payment to every child", "current: central": "Opt-in, central", "current: low": "Opt-in, low", "current: high": "Opt-in, high",
             "current: equal": "Opt-in, equal receipt", "current: reversed": "Opt-in, highest fifth claims less", "current: wide": "Opt-in, wide gap (stress test)"}
    rows = [["No program", "–", "$0", "0%", "–", times(d.ratio_no_program.iloc[0]), "$0"]]
    for key, label in names.items():
        r = d.loc[key]
        spread = f"{signed(m.gap_change_p10[key])} to {signed(m.gap_change_p90[key])}" if key in m.index else "$0"
        rows.append([label, f"{pct(r.receipt_lowest)} / {pct(r.receipt_highest)}", signed(r.gap_change), points(r.gap_change_pct), spread, times(r.ratio_after),
                     money(r.federal_deposit_per_child)])
    return markdown(["Design and receipt", "Receipt, lowest / highest fifth", "Change in the gap", "As a share of the gap", "10th–90th percentile of markets", "Highest ÷ lowest",
                     "Federal deposit per eligible child"], rows)


def _paces(t) -> tuple[float, float]:
    return tuple(sorted(t["combinations"].pace.unique()))


def sources(t) -> str:
    """Family money at two paces: who gives it, and whether it is new to the child or moved."""
    d, given, (low, high) = t["combinations"], t["saving_patterns"].set_index(["pattern", "pace_per_child"]), _paces(t)
    d = d[d.receipt == "central"].set_index(["pace", "scenario"])
    change = lambda col, pace, key: signed(d[col][pace, key]) if (pace, key) in d.index else "–"
    rows = [[label, f"{money(given.dollars_lowest[k, low])} / {money(given.dollars_highest[k, low])}", *(change("gap_change", pace, f"{k}, {s}") for pace in (low, high) for s in ("new", "moved")),
             change("family_wealth_gap_change", high, f"{k}, moved")] for k, label in PATTERNS.items()]
    return markdown(["Who gives", f"Dollars a year at an average of ${low}, lowest / highest fifth", f"${low} a year, all new", f"${low}, all moved", f"${high} a year, all new", f"${high}, all moved",
                     f"${high}, all moved: gap in the family's total"], rows)


def financing(t) -> str:
    """The same yearly contribution from three sources."""
    d = t["saving_sources"]
    names = {"moved from the child's 529": "Moved from the child's 529 plan", "moved from the parents' own saving": "Moved from the parents' own saving",
             "extra saving: the family spends less": "New saving: the family spends less"}
    rows = [[names[r.source_of_500_a_year], money(r.account_at_18), signed(r.change_in_child_assets), signed(r.change_in_family_wealth)] for r in d.itertuples()]
    return markdown(["Source of $500 a year", "Trump Account at 18", "Change in child assets", "Change in the family's total"], rows)


def _grants(t) -> dict[str, list[float]]:
    """Grant per child by fifth in the automatic designs, central receipt."""
    d = t["designs_by_fifth"]
    d = d[(d.receipt == "central") & (d.behavior == "deposit only")]
    return {k: list(d[d.scenario == k].expected_federal_deposit) for k in ("progressive", "steep")}


def designs(t) -> str:
    d, m, g, (low, high) = t["designs_summary"], _main_market(t), by_pattern(t).set_index(["pace", "scenario", "pattern"]).gap_change.sort_index(), _paces(t)
    d = d[d.receipt == "central"].pivot(index="scenario", columns="behavior")
    grant = {"current": "$1,000 if a parent asks", "uniform": money(d[("federal_deposit_per_child", "deposit only")]["uniform"]) + " each"}
    grant |= {k: " / ".join(money(x) for x in v) for k, v in _grants(t).items()}
    giving = lambda k, pace: f"{signed(g[pace, k, 'uk_trust_fund'])} ({signed(g[pace, k].min())} to {signed(g[pace, k].max())})"
    rows = []
    for k, label in DESIGNS.items():
        q = m.loc["current: central" if k == "current" else f"design: {k}"]
        spread = f"{signed(q.gap_change_p10)} to {signed(q.gap_change_p90)}" if abs(q.gap_change_p90 - q.gap_change_p10) > 1 else "$0"
        rows.append([label, grant.get(k, "$1,000 each"), money(d[("federal_deposit_per_child", "deposit only")][k]), signed(d[("gap_change", "deposit only")][k]), spread,
                     giving(k, low), giving(k, high), times(d[("ratio_after", "deposit only")][k])])
    return markdown(["Design", "Grant by fifth, lowest to highest", "Federal deposit per eligible child", "Change in the gap, deposit only", "Same, 10th–90th percentile of markets",
                     f"With cuts and ${low} a year of family money, UK pattern (range over six patterns)", f"Same with ${high} a year", "Highest ÷ lowest, deposit only"], rows, left=2)


CLAIMS = {"H1": "With the deposit only, the receipt gap decides whether the gap widens or narrows", "H2": "The deposit alone changes the gap by less than 5%",
          "H3": "For the lowest fifth, never receiving the deposit costs more than receiving it late", "H4": "Cuts in other saving can offset a small receipt gap but not a large one",
          "H5": "Family money matters more for the size of the change than the federal deposit", "H6": "Whether family money is new or moved decides how much it matters",
          "H7": "The dollar gap and the ratio often disagree", "H8": "With a fixed budget, reallocating the deposit narrows the gap by less than 5%", "H9": "Markets change the size of the effect, not its direction"}
VERDICTS = {"supported": "holds", "partly supported": "holds in part", "not supported": "fails"}
BUILT_IN = ("H1", "H2", "H7", "H9")  # follow almost directly from the setup, so passing says little


def contrary(t) -> dict[str, str]:
    """The strongest result against each hypothesis, whether or not its rule was met."""
    reach, delay, grid = t["reach_summary"].set_index("scenario"), t["reach_cost_of_delay"].query("income_fifth == 'lowest'").set_index("scenario").delay_share_of_shortfall, t["grid_checks"].set_index("baseline")
    parts, robust, market = t["hypotheses"], t["robustness"].set_index(["baseline", "scenario"]).gap_change, t["market_summary"].set_index(["market_model", "scenario"]).share_of_paths_narrowing
    group = lambda table: t[table].query("output == 'gap_change' and inputs_in_group > 1").set_index("input").total_order
    narrow = group("sensitivity_low_pace_and_spread_indices")
    family, deposit = (narrow[[k for k in narrow.index if k.startswith(w)][0]] for w in ("family", "federal"))
    gain = lambda case, name="529s in age-based target portfolios": robust[name, case] - robust[name, "federal deposit only"]
    offset, steep = 100 * t["break_even_limits"].receipt_gap_offset, t["designs_summary"].query("scenario == 'steep' and behavior == 'deposit only'").set_index("receipt")
    auto = t["robustness"].query("scenario == 'automatic'")
    smallest, stock = auto.gap_no_program.min(), "equity return 3 points lower"
    rises, main = grid.loc["income rank persists for 70%"], [k for k in market.index.levels[0] if k.startswith("main")][0]
    moved, within = "contributions education, all moved", parts[(parts.hypothesis == "H4") & parts.part.str.contains("within reach")].observed.iloc[0].split()
    return {
        "H1": f"With equal receipt, but later claims in the lower fifths, the gap still widens by {money(reach.gap_change['current: equal, lowest fifths later'])}",
        "H2": f"If all of the highest fifth received it soon after birth and none of the lowest did, the change would be {100 * reach.gain_highest['automatic'] / reach.gap_no_program['automatic']:.1f}%, "
              f"or {100 * (auto.gain_highest / auto.gap_no_program).max():.1f}% with the smallest starting gap",
        "H3": f"With high receipt, waiting explains {pct(delay['current: high'])} of the shortfall, against {pct(delay['current: central'])} in the central case",
        "H4": f"Cuts were enough in only {within[0]} of the {within[2]} receipt gaps where the rule expected it. The gap in receipt that they can offset "
              f"runs from {offset.min():.0f} to {offset.max():.0f} points, depending on how and when savers cut and how likely they are to claim",
        "H5": f"With at most $50 a year, spread no more unevenly than in Pennsylvania, the deposit explains more of the spread in results: {pct(deposit)} against {pct(family)}",
        "H6": f"As first coded, moved money changed the gap {parts[parts.hypothesis == 'H6 as first coded'].observed.iloc[0]} as much as new money, not under 25%. With one observed 529 mix it is still {pct(gain(moved) / gain('contributions education, new'))}",
        "H7": f"If 30% of children change income rank, the ratio rises in {rises.ratio_rises} of {rises.combinations} combinations",
        "H8": f"The steeper grant narrows it by {-steep.gap_change_pct['central']:.1f}%, by {-steep.gap_change_pct['high']:.1f}% with high receipt and by {-100 * steep.gap_change['central'] / smallest:.1f}% "
              f"with the smallest starting gap. In the last two cases the progressive grant passes 5% too. Where the lowest fifth claims more, automatic payment widens the gap by {money(-reach.gap_change['current: reversed'])} compared with today's program",
        "H9": f"If savers cut $1 per $1 of deposit, the gap narrows on {pct(market[main, 'displacement high'])} of market paths, {pct(market[stock, 'displacement high'])} if stocks return 3 points less. "
              f"If $100 a year of family money is only moved, on {pct(market[main, moved])} and {pct(market[stock, moved])}"}


def scorecard(t) -> str:
    v, against, later = t["hypotheses_summary"].set_index("hypothesis").verdict, contrary(t), t["reach_summary"].set_index("scenario").gap_change["current: equal, lowest fifths later"]
    label = {h: VERDICTS[v[h]] + (" (built in)" if h in BUILT_IN else "") for h in CLAIMS}
    if later > WITHIN:  # the registered counter-test, which was not part of the rule
        label["H1"] = f"{VERDICTS[v['H1']]} if every fifth claims equally fast (built in)"
    if v["H6 as first coded"] == "not supported":
        label["H6"] = "fails as registered, holds after a later change"
    return markdown(["", "Hypothesis", "In the model", "Strongest result against it"], [[h, claim, label[h], against[h]] for h, claim in CLAIMS.items()], left=4)


# ---------------------------------------------------------------- docs/RESULTS.md

def levers(t) -> str:
    names = {"receipt gap": "Receipt gap between the fifths 10 points wider", "new family money, highest fifth": "$10 more new family money a year per highest-fifth child",
             "new family money, lowest fifth": "$10 more new family money a year per lowest-fifth child", "family money moved from other child accounts, highest fifth": "$10 a year moved from other child accounts per highest-fifth child",
             "other child saving, highest fifth": "$100 less other child saving, once, per highest-fifth recipient"}
    d = t["levers"].set_index("lever")
    return markdown(["One change from the central case", "Effect on the gap at 18"], [[label, signed(d.change_in_gap[k])] for k, label in names.items()])


def giving(t) -> str:
    """All sources of family money at the central pace, for the child's assets and for the family's total."""
    d, shown = t["saving_summary"].set_index("scenario"), ("new", "half moved", "all moved")
    rows = [[label, *(signed(d[col][f"contributions {k}, {s}"]) for col in ("gap_change", "family_wealth_gap_change") for s in shown)] for k, label in PATTERNS.items() if k != "top_stays_out"]
    return markdown(["Who gives", *(f"{what}, {s}" for what in ("Child assets", "Family total") for s in shown)], rows)


def other_money(t) -> str:
    d = t["saving_summary"].set_index("scenario").gap_change
    names = {"employer match, equal coverage": "Employers give $1,000 once to 5% of children, equally in every fifth", "employer match, graded coverage": "Same, more often at higher pay",
             "share gifts to claimed accounts": "Two donated shares per claimed account, births to 2026", "existing balances moved in": "A quarter of existing child balances moved in at the claim"}
    return markdown(["Added to the central case", "Change in the gap", "Of which the addition"], [[label, signed(d[k]), signed(d[k] - d["federal deposit only"])] for k, label in names.items()])


def limits(t) -> str:
    names = {"$1 per $1, right after the deposit": "$1 per $1, right after the deposit", "$1 per $1, in equal steps to age 18": "$1 per $1, in equal steps up to age 18",
             "until the child has no more at 18": "Until the child has no more at 18 than without the deposit"}
    rows = [[names[r.highest_fifth_savers_cut], "as likely as others" if r.saver_odds == 1 else f"{r.saver_odds:.0f} times the odds", pct(r.savers_among_highest_fifth_recipients),
             f"{100 * r.receipt_gap_offset:.0f} points", signed(r.gap_change_central)] for r in t["break_even_limits"].itertuples()]
    return markdown(["Highest-fifth families that save cut", "Their chance of claiming", "Savers among recipients", "Receipt gap this can offset", "Change in the gap, central receipt"], rows, left=2)


def unseen(t) -> str:
    d = t["unseen_cuts"]
    rows = [[f"{r.fifth_that_cuts.capitalize()} fifth", r.savings_would_have_grown.capitalize(), signed(r.gap_change)] for r in d.itertuples()]
    return markdown([f"Every recipient family in this fifth cuts ${d.cut_per_dollar[0]:.2f} per $1", "The savings would have grown", "Change in the gap"], rows, left=2)


def design_patterns(t) -> str:
    g = by_pattern(t).set_index(["pace", "pattern", "scenario"]).gap_change
    rows = [[f"${pace}", label, *(signed(g[pace, k, x]) for x in DESIGNS)] for pace in _paces(t) for k, label in PATTERNS.items()]
    return markdown(["A year", "Who gives", *(x.strip("*") for x in DESIGNS.values())], rows, left=2)


def design_sources(t) -> str:
    """The designs with giving like planned education saving, by where the money comes from."""
    names = {"all new": "All of it is new", "as assumed": "Partly new, as in the table above", "child's accounts first": "Same, the rest from the child's accounts first"}
    g = t["designs_patterns"].query("pattern == 'education'").set_index(["pace", "source", "scenario"]).gap_change
    rows = [[f"${pace}", label, *(signed(g[pace, k, x]) for x in DESIGNS)] for pace in _paces(t) for k, label in names.items()]
    return markdown(["A year", "Where the money comes from", *(x.strip("*") for x in DESIGNS.values())], rows, left=2)


def starting(t) -> str:
    """The central case under every alternative reading of the starting data."""
    names = {"main": "Main case", "2025 survey only": "2025 survey only", "four surveys 2016-2025": "Four surveys, 2016–2025", "SIPP child-specific 529 accounts": "SIPP, which names the child of each 529",
             "all code-2 accounts (may include health accounts)": "All merged accounts, may include health accounts", "deposits titled to the child only": "Bank accounts in the child's name only",
             "older siblings share the balance": "Older siblings share the balance", "ranked by usual income": "Ranked by usual income", "donors aged 13-17 only": "Children aged 13–17 only",
             "income rank persists for 70%": "30% of children change income rank", "planned saving 25% higher": "Planned saving 25% higher", "529s invested as in actual accounts": "529s invested like actual accounts",
             "529s in age-based target portfolios": "529s in age-based target portfolios", "529 fee equals the Trump Account fee": "529 fee equals the Trump Account fee",
             "Trump Account fee at the 0.1% cap": "Trump Account fee at the 0.1% cap", "equity return 3 points lower": "Stock return 3 points lower"}
    names |= {k: f"{k.replace(' per child', '')}, the {which} state limit" for k, which in zip((x for x in t["robustness"].baseline.unique() if x.startswith("529 saving stops")), ("lowest", "highest"))}
    d = t["robustness"].pivot(index="baseline", columns="scenario")
    cell = lambda col, case, k: d[(col, case)][k]
    ratios = lambda k: " / ".join(times(cell(col, case, k)) for col, case in (("ratio_no_program", "automatic"), ("ratio_after", "federal deposit only"), ("ratio_after", "automatic")))
    rows = [[label, money(cell("gap_no_program", "automatic", k)), money(cell("gap_no_program", "automatic", k) / (cell("ratio_no_program", "automatic", k) - 1)), ratios(k),
             signed(cell("gap_change", "federal deposit only", k)), points(cell("gap_change_pct", "federal deposit only", k)),
             signed(cell("gap_change", "contributions education, new", k)), signed(cell("gap_change", "contributions education, all moved", k))] for k, label in names.items()]
    return markdown(["Starting data or setting", "Gap without the program", "Lowest fifth without it", "Highest ÷ lowest: no program / current / automatic", "Change in the gap, deposit only", "As a share",
                     "Plus $100 a year like education saving, new", "…moved"], rows)


def waiting(t) -> str:
    d = t["value_by_deposit_age"].set_index("age_at_deposit")
    ages = [0, 1, 2, 5, 10, 15]
    return markdown(["Age at deposit", *map(str, ages)], [["Value at 18, central path", *(money(d.central_path[a]) for a in ages)],
                                                          ["10th–90th percentile of markets", *(f"{money(d.p10[a])} to {money(d.p90[a])}" for a in ages)]])


def markets(t) -> str:
    """The same behavior on every market path, next to the central path."""
    m = _main_market(t)
    central = pd.concat([t["reach_summary"].set_index("scenario").gap_change, t["saving_summary"].set_index("scenario").gap_change,
                         t["designs_summary"].query("receipt == 'central' and behavior == 'deposit only'").set_index("scenario").gap_change.rename(lambda k: f"design: {k}")])
    names = {"current: central": "Deposit only, central receipt", "current: reversed": "Deposit only, highest fifth claims less", "displacement high": "Families that save cut $1 per $1",
             "contributions uk_trust_fund, new": "$100 a year as in the UK program, new", "contributions education, new": "$100 a year like education saving, new",
             "contributions education, all moved": "$100 a year like education saving, all moved", "design: progressive": "Progressive automatic grant", "design: steep": "Steeper automatic grant"}
    rows = [[label, signed(central[k]), signed(m.gap_change_mean[k]), *(signed(m[f"gap_change_p{q}"][k]) for q in (10, 50, 90)), pct(m.share_of_paths_narrowing[k])] for k, label in names.items()]
    return markdown(["Change in the gap", "Central path", "Mean", "10th percentile", "Median", "90th percentile", "Paths on which it narrows"], rows)


TABLES = {"combinations": combinations, "by_fifth": by_fifth, "reach": reach, "financing": financing, "sources": sources, "designs": designs, "scorecard": scorecard}
MORE = {"levers": levers, "giving": giving, "other_money": other_money, "limits": limits, "unseen": unseen, "design_patterns": design_patterns, "design_sources": design_sources, "waiting": waiting, "markets": markets, "starting": starting}
BLOCK = r"(<!-- table:{0} -->\n)(?:(?!<!-- table:).)*?(<!-- /table -->)"


def fill(text: str, t: dict[str, pd.DataFrame], tables: dict = TABLES) -> str:
    for name, make in tables.items():
        text, n = re.subn(BLOCK.format(name), lambda m: m[1] + make(t) + "\n" + m[2], text, flags=re.S)
        if n != 1:
            raise ValueError(f"the text needs exactly one block for table {name!r}, found {n}")
    return text


def update(t: dict[str, pd.DataFrame], text: Path, tables: dict) -> None:
    text.write_text(fill(text.read_text(), t, tables))
