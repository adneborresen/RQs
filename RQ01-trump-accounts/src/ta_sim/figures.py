"""Figures, drawn only from the tables in outputs/."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .fetch import ROOT

OUT = ROOT / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
FIFTHS = ["Lowest", "Second", "Middle", "Fourth", "Highest"]
STYLE = {
    "figure.dpi": 100, "savefig.dpi": 300, "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelsize": 8, "axes.edgecolor": "#bdbdbd", "axes.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "axes.labelcolor": INK, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 7.5,
    "pdf.fonttype": 42, "lines.solid_capstyle": "round", "text.parse_math": False}
CLEAR = dict(facecolor="white", edgecolor="none", pad=0.8, alpha=0.9)


def money(x, _=None) -> str:
    return f"{'−' if x < 0 else ''}${abs(x):,.0f}"


def signed(x: float) -> str:
    return "$0" if abs(x) < 0.5 else f"{'+' if x > 0 else '−'}${abs(x):,.0f}"


def save(fig, name: str, title: str, note: str, legend: list | None = None, legend_title: str = "", out: Path = OUT) -> None:
    """Title and legend above, note below, all outside the axes; PNG for reading and PDF for print."""
    h, lines = fig.get_figheight(), textwrap.wrap(note, 154)
    fig.text(0.01, 1 - 0.10 / h, title, fontsize=10.5, fontweight="bold", va="top")
    fig.text(0.01, 0.06 / h, "\n".join(lines), fontsize=6.8, color=MUTED, va="bottom", linespacing=1.35)
    if legend:
        if legend_title:
            fig.text(0.01, 1 - 0.42 / h, legend_title, fontsize=7.5, va="top")
        fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.0, 1 - (0.50 if legend_title else 0.32) / h), ncol=len(legend),
                   handlelength=1.6, columnspacing=1.6)
    above = 0.36 + (0.26 if legend else 0) + (0.16 if legend_title else 0)
    fig.tight_layout(rect=(0, (0.10 + 0.135 * len(lines)) / h, 1, 1 - above / h))
    out.mkdir(exist_ok=True)
    fig.savefig(out / f"{name}.png", metadata={"Software": None})
    fig.savefig(out / f"{name}.pdf", metadata={"CreationDate": None, "Producer": None, "Creator": None})
    plt.close(fig)


def balances(t: dict[str, pd.DataFrame]) -> None:
    """Figure 1: the balance in the account against the gain in everything set aside for the child."""
    panels = {"federal deposit only": ("a  Federal deposit only", "current: central"),
              "contributions education, all moved": ("b  Plus money moved from\n    other child accounts", "contributions education, all moved"),
              "contributions education, new": ("c  Plus the same amount\n    of new saving", "contributions education, new")}
    center, spread = t["saving_by_fifth"], t["market_by_fifth"]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 4.0))
    x, w = np.arange(5), 0.36
    for ax, (key, (title, market)) in zip(axes, panels.items()):
        c, m = center[center.scenario == key], spread[spread.scenario == market]
        same = np.allclose(c.trump_account_balance, c.gain_in_child_assets, rtol=1e-3)
        for k, (col, measure, color) in enumerate((("trump_account_balance", "account", BLUE), ("gain_in_child_assets", "gain", ORANGE))):
            at, v, q = x + (k - 0.5) * (w + 0.04), c[col].values, m[m.measure == measure]
            ax.bar(at, v, w, color=color, zorder=2)
            ax.vlines(at, q.p10, q.p90, color=INK, lw=0.9, zorder=3)
            for i in ((0, 4) if same and k == 0 else () if same else (4,)):
                beside = not same and k == 1  # keep clear of the taller bar on the left
                ax.annotate(money(v[i]), (i if same else at[i], q.p90.values[i]), xytext=(2, -2) if beside else (0, 3), textcoords="offset points",
                            ha="left" if beside else "center", fontsize=7, annotation_clip=False)
        ax.set_title(title, linespacing=1.3)
        ax.set_xticks(x, ["Lowest", "", "Middle", "", "Highest"])
        ax.tick_params(length=0)
        ax.grid(axis="y")
        ax.set_xlabel("Fifth of parental income")
        ax.yaxis.set_major_formatter(money)
        ax.set_ylim(0, 6000 if key == "federal deposit only" else 30000)
    axes[0].set_ylabel("Per eligible child at 18, July 2026 dollars")
    save(fig, "fig1_balances_vs_gains", "A larger account balance is not the same as a larger gain", (
        "Simulated. Panel a has its own scale. Bars: central market path. Vertical lines: 10th to 90th percentile of 2,000 market paths, with behavior held fixed. "
        "Assumed receipt of the federal deposit by fifth: 45, 54, 60, 66 and 70%. Panels b and c add $100 a year per eligible child, given in proportion to planned "
        "education saving (Survey of Consumer Finances, 2022 and 2025)."),
        [Patch(color=BLUE, label="Trump Account balance"), Patch(color=ORANGE, label="Gain in all assets set aside for the child")])


def break_even(t: dict[str, pd.DataFrame]) -> None:
    """Figure 2: the cut in other saving that offsets a gap in receipt, and how private money moves it."""
    d = t["break_even"]
    base = d[d.private_money == "none"]
    x, need, most = 100 * base.receipt_gap.values, base.break_even_cut.values, base.largest_feasible_cut.values
    top = 1200
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.3), sharey=True, sharex=True)
    fine = np.linspace(x[0], x[-1], 701)
    line, limit = np.interp(fine, x, need), np.interp(fine, x, most)
    ax = axes[0]
    ax.fill_between(fine, 0, np.minimum(line, limit), color="#fde9e2", lw=0)
    ax.fill_between(fine, line, limit, where=line < limit, color="#dcebfb", lw=0)
    ax.text(-18.5, 60, "Gap narrows", fontsize=8, fontweight="bold")
    ax.text(32, 60, "Gap widens", fontsize=8, fontweight="bold")
    ax.text(-18.5, 1070, "Out of reach: most recipients have\nno other child savings to cut", fontsize=7.5, color=MUTED, linespacing=1.3)
    scen = t["saving_summary"].set_index("scenario")
    cuts = [scen.cut_per_top_recipient[f"displacement {k}"] for k in ("low", "central", "high")]
    ax.plot([25] * 3, cuts, "o", color=INK, ms=6, mec="white", mew=1.2, zorder=5, clip_on=False)
    for y, label in zip(cuts, ("$0", "$0.50", "$1 per $1 of deposit")):
        ax.annotate(label, (25, y), xytext=(6, 4), textcoords="offset points", fontsize=7)
    ax.annotate(f"Largest possible cut: about {money(round(np.interp(0, x, most), -1))}", (-18.5, most[0]), xytext=(0, 4), textcoords="offset points", fontsize=7, color=MUTED)
    ax.set_title("a  Federal deposit only")
    ax = axes[1]
    curves = {"none": BLUE, "new money, like early sign-ups": ORANGE, "like education saving, all shifted": AQUA}
    for name, color in curves.items():
        c = d[d.private_money == name]
        ax.plot(100 * c.receipt_gap, c.break_even_cut, color=color, lw=2, zorder=3)
    least = d[d.private_money == "like education saving, all new"].break_even_cut.min()
    ax.text(49, 25, f"New money spread like\neducation saving: above\n{money(100 * np.floor(least / 100))} (not shown)", fontsize=7, color=MUTED, ha="right", linespacing=1.3)
    ax.set_title("b  With $45 a year of private money")
    for ax in axes:
        ax.fill_between(fine, limit, top, color="#f1f1f1", lw=0)
        ax.plot(fine, limit, color=MUTED, lw=1.5, ls=(0, (4, 2.7)), zorder=2)
        ax.vlines(0, 0, np.interp(0, fine, limit), color="#bdbdbd", lw=0.8)
        ax.set(xlim=(-20, 50), ylim=(0, top), xlabel="Receipt gap: highest minus lowest fifth, points")
        ax.grid(axis="y")
        ax.tick_params(length=0)
    axes[0].plot(x, need, color=BLUE, lw=2, zorder=3)
    axes[0].yaxis.set_major_formatter(money)
    axes[0].set_ylabel("Cut in other child saving per top-fifth recipient")
    save(fig, "fig2_break_even", "What it would take to keep the dollar gap from widening", (
        "Simulated, central market path. On a line the gap at 18 is unchanged; above it the gap narrows, below it the gap widens. Held fixed: 70% receipt in the highest fifth, receipt "
        "linear in income rank, timing fitted to official payments, no cuts in the other fifths. Dots: central receipt scenario if families with child savings cut them by $0, $0.50 or $1 "
        "per $1 of deposit; the averages are lower because most recipients have none."),
        [Line2D([], [], color=BLUE, lw=2, label="None, or equal in every fifth"), Line2D([], [], color=ORANGE, lw=2, label="New money, spread like sign-ups"),
         Line2D([], [], color=AQUA, lw=2, label="Moved from child accounts, spread like education saving")], "Break-even cut, by type of private contribution:")


def designs(t: dict[str, pd.DataFrame]) -> None:
    """Figure 3: allocation of the same federal deposits; market ranges apart from behavioral scenarios."""
    s, m = t["designs_summary"], t["market_summary"]
    m = m[m.market_model.str.startswith("main")].set_index("scenario")
    row = s[(s.receipt == "central") & (s.behavior == "deposit only")].set_index("scenario")
    names = {"current": "Current election:\n$1,000 if elected", "uniform": f"Uniform, automatic:\n{money(row.federal_deposit_per_child['uniform'])} for every child",
             "progressive": "Progressive, automatic:\n1.5 to 0.5 times the average", "steep": "Steeper, automatic:\n2 to 0 times the average",
             "universal_1000": f"Larger budget: $1,000 for every\nchild ({signed(row.extra_deposit_per_child['universal_1000'])} per child)"}
    at = dict(zip(names, (5.2, 4.2, 3.2, 2.2, 0.8)))
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.3), sharey=True, gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    for name, y in at.items():
        r = m.loc["current: central" if name == "current" else f"design: {name}"]
        ax.plot([r.gap_change_p10, r.gap_change_p90], [y, y], color=BLUE, lw=2, alpha=0.45, zorder=2)
        ax.plot(row.gap_change[name], y, "o", color=BLUE, ms=7, mec="white", mew=1.4, zorder=3)
        ax.annotate(signed(row.gap_change[name]), (row.gap_change[name], y), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=7.5, bbox=CLEAR)
    ax.set_title("a  Deposit only, across market paths")
    ax.set_xlim(-9800, 3000)
    ax, handles = axes[1], []
    for k, (behavior, color, label) in enumerate((("deposit only", BLUE, "Deposit only"), ("with displacement", ORANGE, "Savers cut $0.50 per $1 of deposit"),
                                                    ("with family saving", AQUA, "Same, plus $100 a year of family money"))):
        b = s[s.behavior == behavior]
        for name, y in at.items():
            v, yy = b[b.scenario == name], y + 0.24 - 0.24 * k
            ax.plot([v.gap_change.min(), v.gap_change.max()], [yy, yy], color=color, lw=2, alpha=0.45, zorder=2)
            ax.plot(v.gap_change[v.receipt == "central"], [yy], "o", color=color, ms=6, mec="white", mew=1.2, zorder=3)
        handles.append(Line2D([], [], marker="o", color=color, ms=5, lw=2, label=label))
    ax.set_title("b  One market path, across behavior")
    ax.set_xlim(-6200, 11200)
    for ax in axes:
        ax.axvline(0, color=MUTED, lw=0.9, zorder=1)
        ax.axhline(1.5, color="#bdbdbd", lw=0.8)
        ax.set_yticks(list(at.values()), list(names.values()), color=INK, linespacing=1.25)
        ax.set_ylim(0.2, 5.8)
        ax.grid(axis="x")
        ax.tick_params(length=0)
        ax.xaxis.set_major_locator(plt.MaxNLocator(5))
        ax.xaxis.set_major_formatter(money)
        ax.set_xlabel("Change in the highest-minus-lowest gap at 18")
    save(fig, "fig3_equal_budget_designs", "A progressive grant narrows the gap, but family money can outweigh it", (
        "Simulated, July 2026 dollars. Panel a: dots are the central market path, lines the 10th to 90th percentile of 2,000 market paths. Panel b: dots are the central receipt scenario, "
        "lines the range over six receipt scenarios, which are assumptions and not probabilities. The four designs above the rule spend the same expected federal deposits. Tax and "
        "administrative costs are not included."), handles)


def sensitivity(t: dict[str, pd.DataFrame]) -> None:
    """Figure 4: which assumptions the size of the change depends on."""
    labels = {"contribution_concentration": "How concentrated family money is", "contribution_pace": "How much family money comes in", "contribution_shifted": "How much of it is moved, not new",
              "equity_return_shift": "Equity return", "receipt_mean": "Average receipt of the deposit", "receipt_gap": "Receipt gap between fifths", "late_delay_years": "Waiting time of late electors",
              "displacement_per_saver": "Cuts in other saving", "employer_coverage": "Employer matches", "share_gift": "Donated shares"}
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    y = np.arange(len(labels))[::-1]
    for k, (name, color, label) in enumerate((("sensitivity_indices", BLUE, "$0 to 200 a year per child"), ("sensitivity_low_pace_indices", ORANGE, "$0 to 50 a year per child"))):
        d = t[name].query("output == 'gap_change'").set_index("input").loc[list(labels)]
        yy = y + 0.14 - 0.28 * k
        ax.hlines(yy, 0, d.total_order, color=color, lw=5, zorder=2)
        ax.hlines(yy, d.total_low, d.total_high, color=INK, lw=0.9, zorder=3)
        ax.plot([], [], color=color, lw=5, label=label)
    ax.set_yticks(y, list(labels.values()), color=INK)
    ax.tick_params(length=0)
    ax.set_xlim(0, 0.62)
    ax.grid(axis="x")
    ax.set_xlabel("Total-order Sobol index: share of variance in the change in the gap that involves this input")
    ax.legend(loc="lower right", title="Range allowed for family money", title_fontsize=7.5, alignment="left")
    save(fig, "fig4_sensitivity", "The size of the change depends mostly on private money, not on the deposit", (
        "Simulated. Inputs vary uniformly over the ranges in config.yaml, so the index describes those ranges and not how likely they are. Thin lines: 95% bootstrap intervals. "
        "Interactions are counted for every input involved, so shares can add up to more than one."))


def payments(t: dict[str, pd.DataFrame]) -> None:
    """Figure 5: what official payments can and cannot tell us about eventual receipt."""
    d, ever = t["payments"], t["reach_summary"].set_index("scenario").receipt_mean
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    year = lambda m: 2025 + m / 12
    for name, color, more in (("high", AQUA, " ever elect"), ("central", BLUE, ""), ("low", ORANGE, "")):
        x, label = d[d.scenario == name], f"{100 * ever[f'current: {name}']:.0f}%{more}"
        ax.plot(year(x.months_since_jan_2025), x.model / 1e6, color=color, lw=2, zorder=2)
        ax.annotate(label, (year(48), x.model.values[-1] / 1e6), xytext=(6, 0), textcoords="offset points", va="center", fontsize=7.5)
    o = d[(d.scenario == "central") & d.official.notna()]
    fit = o.used_in_fit.astype(bool)
    ax.plot(year(o.months_since_jan_2025[fit]), o.official[fit] / 1e6, "o", color=INK, ms=6, mec="white", mew=1.2, zorder=4)
    ax.plot(year(o.months_since_jan_2025[~fit]), o.official[~fit] / 1e6, "D", color="white", mec=INK, mew=1.2, ms=5, zorder=4)
    ax.set(xlim=(2026.5, 2029.35), ylim=(0, 7.4), ylabel="Children paid, millions")
    ax.set_xticks([2027, 2028, 2029], ["Jan 2027", "Jan 2028", "Jan 2029"])
    ax.grid(axis="y")
    ax.tick_params(length=0)
    legend = [Line2D([], [], marker="o", color=INK, ls="", ms=5, label="Treasury outlays ÷ $1,000 (used in the fit)"),
              Line2D([], [], marker="D", color="white", mec=INK, mew=1.2, ls="", ms=5, label="White House, 21 December 2026, via press (not used)")]
    save(fig, "fig5_payments", "Payments so far fit very different futures", (
        "Lines: modeled children paid under three assumed shares of parents who ever elect the deposit. All three reproduce the official totals of July to September 2026."), legend)


ALL = (balances, break_even, designs, sensitivity, payments)


def draw(t: dict[str, pd.DataFrame]) -> None:
    with plt.rc_context(STYLE):
        for f in ALL:
            f(t)
