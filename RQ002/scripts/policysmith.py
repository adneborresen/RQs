"""How does the rule printed in the PolicySmith paper do on the test traffic of this study?

    python scripts/policysmith.py

Replays "Heuristic A" as specified in docs/RELATIVES.md. The paper leaves three switches and the length of the
history open. As for the other control grids, 40 settings are scored on the development replays, the best three go to
validation and the best of those is the setting to compare. To show that nothing hangs on this choice, the first table also
gives the setting that does best on the test traffic of the extension itself, which no real user could pick.

Written after both tests had been opened. It decides nothing. Writes results/extension/policysmith.md.
"""
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, final, followup, report, search, select, stats, suite as suites  # noqa: E402

GRID = [(first, born, keep, length) for first, born, keep, length in itertools.product((1, 0), (0, 1), (1, 0), (0.25, 0.5, 1, 2, 4))]
HOME, SHARE = "cloudphysics-89", 0.1  # the trace and the cache size for which the paper evolved the rule


def policy(setting: tuple) -> engine.Policy:
    first, born, keep, length = setting
    return engine.Policy(f"last access {'updated first' if first else 'updated after the score'}, age at eviction since {'insertion' if born else 'the last access'}, "
                         f"history entry {'stays' if keep else 'leaves'} on return, {length:g} entries per resident", "policysmith", "|".join(map(str, setting)))


def by_source(score: suites.Score) -> dict[str, np.ndarray]:
    source = {c.trace: c.source for c in score.cells}
    out: dict[str, list[float]] = {}
    for t, v in score.by_trace().items():
        out.setdefault(source[t], []).append(v)
    return {s: np.array(v) for s, v in out.items()}


def more(rule: dict, other: dict, sources) -> str:
    """Misses of the rule relative to another policy, with the bootstrap interval over traces."""
    r = stats.improvement({s: other[s] for s in sources}, {s: rule[s] for s in sources})  # 1 - other / rule
    return "{:+.1f} [{:+.1f}, {:+.1f}]".format(*(100 * (1 / (1 - x) - 1) for x in (r.value, r.low, r.high)))


def section(title: str, raw: str, s: suites.Suite, settings: dict[str, engine.Policy], others: dict[str, engine.Policy], sources) -> list[str]:
    every = settings | others
    measured = dict(zip(every, s.measure(list(every.values()), final.SEEDS[0])))
    first = next(iter(measured.values()))
    followup.save(raw, {"suite": s.describe(), "seeds": [final.SEEDS[0]], "requests": list(first.requests), "bytes": list(first.bytes), "runs": {},
                        "policies": {n: final.row(every[n], {final.SEEDS[0]: x}) for n, x in measured.items()}}, engine.ROOT / "results" / "extension")
    scores = {n: by_source(x) for n, x in measured.items()}
    mean = lambda n: float(np.mean([scores[n][q].mean() for q in sources]))  # noqa: E731
    chosen, rows = next(iter(settings)), []
    lucky = min(settings, key=mean)
    names = {chosen: "**Heuristic A**, setting chosen by validation", lucky: "Heuristic A, best of the 40 settings on this very traffic"}
    if lucky == chosen:
        names = {chosen: "**Heuristic A**, setting chosen by validation" + (", also the best of the 40 here" if len(settings) > 1 else "")}
    for n in (*names, *others):
        rows.append([names.get(n, n), report.pct(mean(n)), *("" if n == m else more(scores[n], scores[m], sources) for m in others),
                     *(report.pct(v.mean()) for v in scores[n].values())])
    head = ["policy", "average", *(f"misses against {m}, %" for m in others), *(f"{report.SOURCE[q]} ({len(v)})" for q, v in scores[chosen].items())]
    keep = 2 + 2  # the comparisons with the first two of `others` are enough
    return [f"## {title}", "", report.table([*head[:keep], *head[2 + len(others):]], [[*r[:keep], *r[2 + len(others):]] for r in rows]), "",
            f"Best setting here: {lucky}." if lucky != chosen else "", ""]


def home(settings: dict[str, engine.Policy]) -> list[str]:
    c = next(c for c in suites.split("reserve", ["cloudphysics"]).cells if c.trace == HOME)
    whole = suites.json.loads(suites.MANIFEST.read_text())[HOME]["stats"]["object_bytes"]
    s = suites.Suite("home", [suites.dataclasses.replace(c, budget=int(whole * SHARE), warmup=0)], metadata=False)
    known = {p.name: p for p in select.ESTABLISHED if p.kind not in ("rule", "random")}
    omr = {n: x.omr for n, x in zip([*settings, *known], s.measure([*settings.values(), *known.values()], final.SEEDS[0]))}
    mine = sorted(omr[n] for n in settings)
    rows = [["Heuristic A, 40 settings: best, median, worst", ", ".join(report.pct(mine[i]) for i in (0, 20, -1))]]
    rows += [[n, report.pct(omr[n])] for n in sorted(known, key=omr.get)]
    return ["## On the trace it was evolved for", "",
            f"CloudPhysics machine 89, cache of {100 * SHARE:g}% of the bytes of all its objects, metadata free, no warm-up, as in the paper; but",
            f"only the first {c.warmup * 10:,} requests. In the paper the rule matches or beats all 14 baselines there. The run archive that the",
            "authors published has 22.05% for the rule and 21.78% for GDSF, says the agent that read it for docs/RELATED_WORK.md.", "",
            report.table(["policy", "object miss ratio, %"], rows, "lr"), ""]


def main() -> None:
    engine.build()
    settings = {p.name: p for p in map(policy, GRID)}
    assert len(settings) == 40
    ps = list(settings.values())
    dev, val = search.SUITES["development"](1), select.STUDIES["development"].validation()
    scored = sorted(zip((x.omr for x in dev.measure(ps)), ps), key=lambda x: x[0])
    top = [p for _, p in scored[:select.TOP]]
    validated = sorted(zip((x.omr for x in val.measure(top)), top), key=lambda x: x[0])
    winner = validated[0][1]
    settings = {winner.name: winner} | settings
    named = {p.name: p for p in select.ESTABLISHED}
    mine = {study: select.STUDIES[study].policy(final.load(study)["candidate"]["rule"]) for study in ("extension", "development")}
    plain = {n: named[n] for n in ("GDSF", "S3-FIFO", "LRU")}
    confirmatory = report.LAYOUT["development"].confirmatory
    both = suites.Suite("main test", suites.twitter("test").cells + suites.split("transfer", ["cloudphysics"]).cells)
    text = ["# The rule printed in the PolicySmith paper on this study's test traffic", "",
            "Written by `python scripts/policysmith.py` after both tests had been opened. It decides nothing. The rule is rebuilt from the",
            "paper alone, its open points are listed in docs/RELATIVES.md. Percentiles are free of charge. Positive numbers: more misses.",
            report.CDN_NOTE + " The rule of this page was not replayed in them.", "",
            f"Of 40 settings the best three on development traffic went to validation. Chosen: {winner.name}",
            f"(development {report.pct(next(o for o, p in scored if p is winner))}, validation {report.pct(validated[0][0])}; "
            f"GDSF {report.pct(dev.measure([named['GDSF']])[0].omr)} and {report.pct(val.measure([named['GDSF']])[0].omr)}).", "",
            *section("Test traffic of the extension", "policysmith-extension", suites.split("reserve"), settings, {"the evolved program": mine["extension"]} | plain, confirmatory),
            *section("Test traffic of the main study, confirmatory sources", "policysmith-main", both, {winner.name: winner}, {"the evolved rule": mine["development"]} | plain, confirmatory),
            *home({p.name: p for p in ps})]
    out = engine.ROOT / "results" / "extension" / "policysmith.md"
    out.write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
