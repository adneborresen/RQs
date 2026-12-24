"""Figures. Colors, line weights and label rules are set here once for all of them."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.font_manager as fm  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

INK, SOFT, GRID, AXIS, FAINT = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#b5b5b5"
# One color per search method, whatever else is in the figure. The order was checked for
# color-blind readers with neighbours in this sequence.
COLOR = {"LLM-guided": "#257de0", "GP, mixed mutations": "#f47230", "LLM without feedback": "#00b894",
         "GP, textbook": "#f2a600", "Random search": "#ee7fac"}
COLOR["GP"] = COLOR["GP, mixed mutations"]  # the extension has one GP variant, with mixed mutations
CANDIDATE, COMPARATOR, THIRD = "#257de0", "#f47230", "#00b894"
percent = FuncFormatter(lambda v, _: f"{100 * v:g}%")

_HAVE = {f.name for f in fm.fontManager.ttflist}
plt.rcParams.update({
    "font.family": [f for f in ("Inter", "DejaVu Sans") if f in _HAVE], "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT,
    "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "xtick.major.size": 0, "ytick.major.size": 0, "axes.titlesize": 11, "axes.titleweight": "medium", "axes.titlelocation": "left",
    "lines.linewidth": 2, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round", "legend.frameon": False,
    "figure.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.15})


def _title(fig, title: str, subtitle: str) -> None:
    fig.suptitle(title, x=0.01, y=1.0, ha="left", va="bottom", fontsize=13, fontweight="semibold")
    fig.text(0.01, 0.985, subtitle, ha="left", va="top", fontsize=9.5, color=SOFT)


def _save(fig, path: Path) -> None:
    fig.savefig(path)
    plt.close(fig)


def progress(curves: dict[str, list[list[float]]], path: Path) -> None:
    """Best development score after each attempt: median run and the middle half of the runs."""
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    order = [m for m in COLOR if m in curves]
    n = max(len(c[0]) for c in curves.values())
    for m in order[::-1]:
        x = np.array(curves[m])
        t = np.arange(x.shape[1])
        low, mid, high = np.quantile(x, (0.25, 0.5, 0.75), axis=0)
        ax.fill_between(t, low, high, step="post", color=COLOR[m], alpha=0.12, linewidth=0)
        ax.step(t, mid, where="post", color=COLOR[m])
        ax.plot(t[-1], mid[-1], "o", ms=8, color=COLOR[m], mec="white", mew=2, clip_on=False, zorder=5)
    for x in range(8, n - 1, 8):
        ax.axvline(x, color=AXIS, linewidth=0.8, zorder=0)
    ax.set_xlim(0, n - 1)
    ax.set_xticks(range(0, n, 8))
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(percent)
    ax.set_xlabel("attempts spent after the eight starting rules (vertical lines: rounds)")
    handles = [plt.Line2D([], [], color=COLOR[m], lw=2, label=f"{m} ({len(curves[m])} runs)") for m in curves if m in COLOR]
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    fig.legend(handles=handles, loc="lower left", ncols=3, bbox_to_anchor=(0.0, -0.02), labelcolor=INK)
    _title(fig, "Best rule found so far, by number of attempts",
           "Mean object miss ratio on development traffic. Line: median run. Band: middle half of the runs.")
    _save(fig, path)


def two_models(curves: dict[tuple[str, str], list[list[float]]], references: dict[str, float], title: str, path: Path) -> None:
    """Median best score after each attempt for two models. Color: who proposes from round two on. Line style: model."""
    after = {"LLM-guided": "with feedback", "LLM without feedback": "without feedback", "GP": "then genetic programming"}
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ends = {}
    for (model, method), runs in curves.items():
        first = model == "first model"
        y = np.median(np.array(runs), axis=0)[8:]
        t = np.arange(8, 8 + len(y))
        ax.step(t, y, where="post", color=COLOR[method], linestyle="-" if first else (0, (4, 1.6)), zorder=3)
        ax.plot(t[-1], y[-1], "o", ms=8, color=COLOR[method] if first else "white", mec=COLOR[method], mew=2, clip_on=False, zorder=5)
        ends[f"{model}, {after[method]}"] = y[-1]
    for name, y in references.items():
        ax.axhline(y, color=SOFT, linewidth=1.2, linestyle=(0, (1, 2)), zorder=1)
        ax.annotate(name, (32, y), (-2, 4), textcoords="offset points", fontsize=9, color=SOFT, ha="right")
    for x in (16, 24):
        ax.axvline(x, color=AXIS, linewidth=0.8, zorder=0)
    ax.set_xlim(8, 32)
    ax.set_xticks((8, 16, 24, 32))
    ax.margins(y=0.12)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:.1f}%"))
    ax.set_xlabel("attempts (vertical lines: rounds)", loc="left")
    fig.tight_layout(rect=(0, 0, 0.72, 0.93))
    apart, last = 0.05 * (ax.get_ylim()[1] - ax.get_ylim()[0]), -np.inf
    for name, y in sorted(ends.items(), key=lambda e: e[1]):  # labels that would overlap move up
        last = max(y, last + apart)
        ax.annotate(name, (32, y), (32.8, last), textcoords="data", va="center", fontsize=9, annotation_clip=False)
    _title(fig, title, "Best rule on the nine search clusters, share of requests that miss. Median of 20 runs, from the end of round one on.")
    _save(fig, path)


def miss_curves(s, comparator: str, path: Path, names: dict[str, str]) -> bool:
    """Object miss ratio by memory budget, one panel per source with several budgets. False if there is none."""
    sources = [n for n in s.names() if len(s.cell["candidate"][s.sources.index(n)]) > 1]
    if not sources:
        return False
    shown = {"candidate": ("LLM candidate", CANDIDATE), comparator: (comparator, COMPARATOR)}
    if comparator != "S3-FIFO":
        shown["S3-FIFO"] = ("S3-FIFO", THIRD)
    context = [p for p in ("Random", "FIFO", "LRU", "LFU", "CLOCK", "SIEVE", "ARC", "GDSF", "Sampled LRU", "LRU-SP") if p not in shown]
    fig, axes = plt.subplots(1, len(sources), figsize=(3.1 * len(sources) + 0.6, 3.9), squeeze=False)
    x = np.arange(3)
    for ax, n in zip(axes[0], sources):
        at = [i for i, q in enumerate(s.sources) if q == n]
        mean = lambda p: np.mean([s.cell[p][i] for i in at], axis=0)  # noqa: E731
        for p in context:
            ax.plot(x, mean(p), color=FAINT, linewidth=1, zorder=1)
        for p, (_, color) in reversed(shown.items()):
            ax.plot(x, mean(p), color=color, marker="o", ms=7, mec="white", mew=1.5, zorder=3)
        ax.set_title(f"{names[n]} ({len(at)} trace{'s' if len(at) > 1 else ''})")
        ax.set_xticks(x, ["1%", "5%", "10%"])
        ax.set_xlim(-0.15, 2.15)
        ax.yaxis.set_major_formatter(percent)
        ax.grid(axis="x", visible=False)
    axes[0][0].set_xlabel("memory budget, share of the bytes of all objects seen in the warm-up", loc="left")
    handles = [plt.Line2D([], [], color=c, lw=2, marker="o", ms=7, mec="white", label=t) for t, c in shown.values()]
    handles.append(plt.Line2D([], [], color=FAINT, lw=1, label="other baselines"))
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    fig.legend(handles=handles, loc="lower left", ncols=4, bbox_to_anchor=(0.0, -0.01), labelcolor=INK)
    _title(fig, "Object miss ratio by memory budget", "Test traffic, mean over the traces of a source. Scales differ between panels.")
    _save(fig, path)
    return True


def by_source(rows: list[tuple[str, np.ndarray, float, float | None, float | None]], title: str, subtitle: str, path: Path) -> None:
    """Fewer misses than the comparator. Per row: name, one value per trace (may be empty), one minus the ratio
    of the mean miss ratios, interval or None."""
    fig, ax = plt.subplots(figsize=(7.6, 0.56 * len(rows) + 1.5))
    rng = np.random.default_rng(0)
    shown = np.concatenate([np.r_[v, m, low if low is not None else m, high if high is not None else m] for _, v, m, low, high in rows])
    edge = 1.08 * max(abs(np.quantile(shown, 0.01)), abs(np.quantile(shown, 0.99)))
    for i, (_, v, mean, low, high) in enumerate(rows):
        y = len(rows) - 1 - i
        inside = np.abs(v) <= edge
        ax.scatter(v[inside], y + rng.uniform(-0.17, 0.17, inside.sum()), s=22, color=CANDIDATE, alpha=0.35, linewidth=0, zorder=2)
        for side, out in ((-1, np.sort(v[v < -edge])), (1, np.sort(v[v > edge]))):  # too far out: the values, above the dots
            if len(out):
                values = ", ".join(f"{100 * x:+.0f}%" for x in out)
                ax.text(side * edge * 0.99, y + 0.33, f"{values} →" if side > 0 else f"← {values}", fontsize=8, color=SOFT,
                        ha="right" if side > 0 else "left", va="center")
        if low is not None:
            ax.plot([low, high], [y, y], color=INK, linewidth=2, zorder=3)
        ax.plot(mean, y, "o", ms=9, color=INK, mec="white", mew=2, zorder=4)
    ax.axvline(0, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]], color=INK)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(-edge, edge)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:+g}%" if v else "0%"))
    ax.set_xlabel(" ")  # keeps the room; the two halves of the label meet at zero
    for text, dx, side in (("← more misses", -8, "right"), ("fewer misses than the comparator →", 8, "left")):
        ax.annotate(text, (0, 0), xycoords=("data", "axes fraction"), xytext=(dx, -30), textcoords="offset points", ha=side, color=SOFT)
    handles = [plt.Line2D([], [], color=INK, lw=2, marker="o", ms=9, mec="white", mew=2, label="traces taken together, 95% interval"),
               plt.Line2D([], [], color=CANDIDATE, lw=0, marker="o", ms=5, alpha=0.5, label="one trace")]
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    fig.legend(handles=handles, loc="lower left", ncols=2, bbox_to_anchor=(0.0, -0.03), labelcolor=INK)
    _title(fig, title, subtitle)
    _save(fig, path)


def leads(rows: list[tuple[str, dict | None]], series: dict[str, str], rival: str, title: str, subtitle: str, path: Path) -> None:
    """Fewer misses than one rival, averages with 95% intervals. Per row its name and an interval for each series it has, or None if the row is a heading."""
    most = max(len(found or ()) for _, found in rows)
    fig, ax = plt.subplots(figsize=(7.6, (0.12 + 0.16 * most) * len(rows) + 1.4))
    for y, (_, found) in enumerate(rows[::-1]):
        for k, (name, r) in enumerate((found or {}).items()):
            at = y + 0.4 * ((len(found) - 1) / 2 - k)
            ax.plot([r.low, r.high], [at, at], color=series[name], linewidth=2, zorder=3)
            ax.plot(r.value, at, "o", ms=9, color=series[name], mec="white", mew=2, zorder=4)
            ax.annotate(f"{100 * r.value:.1f}%", (r.high, at), (7, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.axvline(0, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
    ends = [x for _, found in rows for r in (found or {}).values() for x in (r.low, r.high)]
    ax.set_xlim(min(ends) - 0.004 if min(ends) < 0 else -0.001, max(ends) + 0.008)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:+g}%" if abs(v) > 1e-9 else "0%"))
    ax.set_yticks(range(len(rows)), [name for name, _ in rows[::-1]], color=INK)
    for label, (_, found) in zip(ax.get_yticklabels(), rows[::-1]):
        label.set(ha="left", fontweight="semibold" if found is None else "normal")
    ax.tick_params(axis="y", pad=8 + 72 / fig.dpi * max(label.get_window_extent(fig.canvas.get_renderer()).width for label in ax.get_yticklabels()))
    ax.set_xlabel(" ")  # keeps the room; the two halves of the label meet at zero
    for text, dx, side in (("← more misses", -8, "right"),) * (min(ends) < 0) + ((f"fewer misses than {rival} →", 8, "left"),):
        ax.annotate(text, (0, 0), xycoords=("data", "axes fraction"), xytext=(dx, -30), textcoords="offset points", ha=side, color=SOFT)
    fig.tight_layout(rect=(0, 0.3 / fig.get_figheight(), 1, 1 - 0.3 / fig.get_figheight()))
    handles = [plt.Line2D([], [], color=c, lw=2, marker="o", ms=9, mec="white", mew=2, label=name) for name, c in series.items()]
    fig.legend(handles=handles, loc="lower left", ncols=len(series), bbox_to_anchor=(0.0, -0.02), labelcolor=INK)
    _title(fig, title, subtitle)
    _save(fig, path)


def budgets(values: dict[int, np.ndarray], references: dict[str, float], title: str, path: Path) -> None:
    """Test score of evolutionary runs by the number of attempts they were given."""
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    x = sorted(values)
    color = COLOR["GP"]
    for n in x:
        ax.scatter(np.full(len(values[n]), n), values[n], s=30, color=color, alpha=0.45, linewidth=0, zorder=2)
    ax.plot(x, [np.median(values[n]) for n in x], color=color, marker="o", ms=8, mec="white", mew=2, zorder=3)
    handles = [plt.Line2D([], [], color=color, lw=2, marker="o", ms=8, mec="white", label="GP (median)")]
    for name, y in references.items():
        handles.append(ax.axhline(y, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1, label=f"{name}: {100 * y:.2f}%"))
    ax.set_xscale("log")
    ax.set_xticks(x, [f"{n:,}" for n in x])
    ax.minorticks_off()
    ax.set_xlim(x[0] / 1.15, x[-1] * 1.15)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(percent)
    ax.set_xlabel("attempts per run")
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    fig.legend(handles=handles, loc="lower left", ncols=3, bbox_to_anchor=(0.0, -0.02), labelcolor=INK)
    _title(fig, title, "Object miss ratio of the runs' finalists on held-out Twitter clusters. One dot per run.")
    _save(fig, path)


def finalists(values: dict[str, np.ndarray], reference: float, name: str, traffic: str, path: Path) -> None:
    """Test score of every run's finalist."""
    order = list(values)
    fig, ax = plt.subplots(figsize=(7.6, 0.62 * len(order) + 1.3))
    rng = np.random.default_rng(0)
    for i, m in enumerate(order):
        v, y = np.sort(values[m]), len(order) - 1 - i
        ax.scatter(v, y + rng.uniform(-0.2, 0.2, len(v)), s=36, color=CANDIDATE, alpha=0.55, linewidth=0)
        ax.plot([np.median(v)] * 2, [y - 0.34, y + 0.34], color=INK, linewidth=2)
    ax.axvline(reference, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
    ax.annotate(f"{name} {100 * reference:.1f}%", (reference, len(order) - 0.45), xytext=(4, 0), textcoords="offset points",
                color=SOFT, fontsize=9, va="bottom")
    ax.set_yticks(range(len(order)), [f"{m} ({len(values[m])})" for m in order[::-1]], color=INK)
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(percent)
    ax.set_xlabel(f"object miss ratio on test traffic, {traffic}")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _title(fig, "One dot per search run", "Test score of the rule that won the run's validation. Bars: medians. Number of runs in brackets.")
    _save(fig, path)


def generalisation(panels: dict[str, dict[str, np.ndarray]], colors: dict[str, str], reference: str, path: Path) -> None:
    """The same finalists on several sets of traffic: misses relative to one published rule, one panel per set."""
    order = list(next(iter(panels.values())))
    fig, axes = plt.subplots(1, len(panels), figsize=(3.1 * len(panels) + 1.6, 0.5 * len(order) + 1.7), sharex=True, sharey=True)
    rng = np.random.default_rng(0)
    for ax, (name, values) in zip(axes, panels.items()):
        for i, m in enumerate(order):
            v, y = np.sort(values[m]), len(order) - 1 - i
            ax.scatter(v, y + rng.uniform(-0.17, 0.17, len(v)), s=26, color=colors[m], alpha=0.45, linewidth=0, zorder=2)
            ax.plot([np.median(v)] * 2, [y - 0.32, y + 0.32], color=INK, linewidth=2.5, zorder=3)
        ax.axvline(0, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
        ax.set_title(name)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:+g}%" if v else "0%"))
    axes[0].set_yticks(range(len(order)), order[::-1], color=INK)
    axes[0].set_ylim(-0.6, len(order) - 0.4)
    axes[0].set_xlabel(f"misses compared with {reference}; left of the line is better", loc="left")
    fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=2)
    _title(fig, "The same finalists on three sets of Twitter clusters", "One dot per run, bars: medians. The search saw only the development clusters.")
    _save(fig, path)


def lead_by_size(panels: dict[str, list], shares: tuple[int, ...], subtitle: str, path: Path) -> None:
    """How many misses fewer than GDSF the program has, by cache size, with 95% intervals. One panel per source."""
    columns = 3
    lines = -(-len(panels) // columns)
    fig, axes = plt.subplots(lines, columns, figsize=(3.3 * columns, 2.4 * lines + 0.5), sharex=True, sharey=True, squeeze=False)
    x = np.arange(len(shares))
    for ax, (name, found) in zip(axes.flat, panels.items()):
        ax.axhline(0, color=SOFT, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
        ax.fill_between(x, [i.low for i in found], [i.high for i in found], color=CANDIDATE, alpha=0.15, linewidth=0, zorder=2)
        ax.plot(x, [i.value for i in found], color=CANDIDATE, marker="o", ms=7, mec="white", mew=1.5, zorder=3)
        ax.set_title(name)
        ax.set_xticks(x, [f"{s}%" for s in shares])
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:+g}%" if abs(v) > 1e-9 else "0%"))
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    axes[0][0].annotate("GDSF", (0, 0), (0, -4), textcoords="offset points", va="top", fontsize=9, color=SOFT)
    axes[-1][0].set_xlabel("cache size, share of the bytes of all objects in the log", loc="left")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    _title(fig, "In large caches the program loses its lead over GDSF", subtitle)
    _save(fig, path)
