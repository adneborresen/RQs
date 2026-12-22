"""Did the tuned GDSP lose anything because its grid left out the paper's value for a first request?

    python scripts/gdsp_first_request.py

The paper counts the first request for an object as 1/3. By mistake the grid of rq2/tuned.py has only 1/2 and 1. This script
scores the 20 settings that were missed on the search clusters. For the other grids the best three settings there went to validation. The
best three of the missed settings go there in any case, and the best of those is replayed on the test traffic of the extension.
A last table shows there what a smaller credit for the first request does to three policies that are otherwise the same.

Written after both tests had been opened. It decides nothing. Writes results/extension/gdsp-first-request.md.
"""
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, report, search, select, suite as suites, tuned  # noqa: E402

HALF_LIVES = (100000, 300000, 1000000, 3000000, 0)
MEMORY = ((0.5, "least"), (1, "least"), (1, "oldest"), (2, "oldest"))
NEW = "GDSP with the first request of the paper"
RAW = engine.ROOT / "results/extension"  # raw counts go to raw/ in this folder


def policy(first: float, half_life: int, ghosts: float, drop: str) -> engine.Policy:
    word = {1 / 3: "1/3", 0.5: "1/2", 1: "1"}[first]
    return engine.Policy(f"half-life {half_life or 'endless'}, first request {word}, {ghosts:g} ghosts, {drop} dropped", "greedydual",
                         f"1|1|40|{first}|{half_life}|{ghosts}|{drop}")


def credit_table() -> str:
    """Three policies with the first request counted as 1, 1/2 and 1/3 on the test traffic of the extension."""
    kinds = {"GDSF, 40 bytes added to the size": (0, 0), "GDSP, endless memory of the count": (0, 1), "GDSP, half-life of 300,000 requests": (300000, 1)}
    ps = {(k, f): policy(f, h, g, "oldest") for k, (h, g) in kinds.items() for f in (1, 0.5, 1 / 3)}
    raw = followup.save("gdsp-first-request", followup.plain(suites.split("reserve"), {f"{k}|{f}": p for (k, f), p in ps.items()}), RAW)
    s, rows = report.Scores([raw]), []
    for k in kinds:
        less = [followup.fewer(s, f"{k}|{f}", f"{k}|1") for f in (0.5, 1 / 3)]
        by = [{n: 100 * (1 - s.by_source(f"{k}|{f}")[n].mean() / s.by_source(f"{k}|1")[n].mean()) for n in followup.CONFIRMATORY} for f in (0.5, 1 / 3)]
        rows.append([k, report.pct(s.mean(f"{k}|1", followup.CONFIRMATORY)), *(f"{followup.span(x)}; Twitter {b['twitter']:+.1f}, CloudPhysics {b['cloudphysics']:+.1f}" for x, b in zip(less, by))])
    return report.table(["policy", "average miss ratio, first request 1", "with 1/2, fewer misses, %", "with 1/3, fewer misses, %"], rows)


def main() -> None:
    engine.build()
    settings = list(itertools.product(HALF_LIVES, MEMORY))
    dev, val = search.SUITES["development"](1), select.STUDIES["development"].validation()
    omr = {first: [s.omr for s in dev.measure([policy(first, h, *m) for h, m in settings])] for first in (1 / 3, 0.5, 1)}
    new = sorted(zip(omr[1 / 3], (policy(1 / 3, h, *m) for h, m in settings)), key=lambda x: x[0])[:select.TOP]
    third = sorted(omr[0.5] + omr[1])[select.TOP - 1]
    frozen = json.loads(tuned.path("extension").read_text())["families"]["GDSP"]["winner"]
    (value, best), *_ = sorted(zip((s.omr for s in val.measure([p for _, p in new])), (p for _, p in new)), key=lambda x: x[0])
    worse = {other: sum(a > b for a, b in zip(omr[1 / 3], omr[other])) for other in (0.5, 1)}
    assert best.args == followup.published()[followup.PAPER].args  # the follow-up test replays the same setting
    stored = json.loads((engine.ROOT / "results/extension/test/reserve.json").read_text())
    stored["policies"][NEW] = followup.save("gdsp-as-in-the-paper", followup.plain(suites.split("reserve"), {NEW: best}), RAW)["policies"][NEW]
    s = report.Scores([stored])
    names = {followup.PROGRAM: "**the program of the extension**", followup.CONTROL: "control, best of 40 settings", NEW: "GDSP, first request 1/3 as in the paper",
             followup.GDSP: "GDSP as frozen, first request 1", followup.BASE: "GDSF"}
    text = ["# GDSP with the paper's value for a first request", "",
            "Written by `python scripts/gdsp_first_request.py` after both tests had been opened. It decides nothing.", "",
            "The paper counts the first request for an object as 1/3. By mistake the grid of `rq2/tuned.py` has only 1/2 and 1. These are the 20",
            "settings that were missed, next to the same settings with the other two values. Miss ratios on the search clusters in percent.", "",
            report.table(["half-life, requests", "evicted objects remembered per resident", "dropped first", "first request 1/3", "1/2", "1"],
                         [[f"{h:,}" if h else "endless", f"{g:g}", d, *(report.pct(omr[f][i]) for f in (1 / 3, 0.5, 1))]
                          for i, (h, (g, d)) in enumerate(settings)], "rrlrrr"), "",
            f"With 1/3 the miss ratio is higher than with 1/2 in {worse[0.5]} of 20 cases and higher than with 1 in {worse[1]} of 20.", "",
            f"**Selection.** For every grid the best three settings on the search clusters went to validation. The third best of the old grid has {report.pct(third)}%, the best",
            f"missed one {report.pct(new[0][0])}%, so " + ("one of the missed settings would have gone to validation." if new[0][0] < third else "none of the missed settings would have got there and the choice would have been the same."),
            f"Taken there all the same, the best of three missed settings has {report.pct(value)}% on the validation clusters ({best.name}), the frozen one {report.pct(frozen['validation'])}%.", "",
            f"**Test traffic of the extension.** Average, interval and wins refer to Twitter and CloudPhysics. {report.CDN_NOTE}", "",
            followup.comparison(s, names, followup.BASE), "",
            f"The program against GDSP with the first request of the paper: {followup.span(followup.fewer(s, followup.PROGRAM, NEW))} % fewer misses, against GDSP as frozen "
            f"{followup.span(followup.fewer(s, followup.PROGRAM, followup.GDSP))}.", "",
            "**Does it pay to count the first request less?** The same policies with the first request counted as 1, 1/2 and 1/3, on the same test traffic.", "",
            credit_table()]
    path = engine.ROOT / "results/extension/gdsp-first-request.md"
    path.write_text("\n".join(text) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
