"""The fourth test once more, on 60 volumes that one of its reviewers drew.

    python scripts/reviewers_draw.py prepare     downloads and converts
    python scripts/reviewers_draw.py             replays and writes results/fourth/reviewers-draw.md

The reviewer, an AI, wanted to know whether the 80 volumes of the fourth test were a lucky draw. From the volumes that no test had used and
that meet the conditions of the plan it drew 12 of Alibaba and 12 of Tencent (seed 428053). Tencent came out low, so it drew 36 more of Tencent
(seed 428054). It converted and replayed them with programs of its own, written before it had seen ours: the program, its control, GDSP, GDSF
and S3-FIFO. Its counts are stored in results/fourth/raw/reviewer.json.

This script takes the same volumes through our programs, compares every count, and adds what the reviewer left out: the other policies of part D
of docs/FOURTH_TEST.md, true lengths, and blocks of 4 KB. The reviewer's results were known (4.6% fewer misses than GDSF, 2.3% fewer than GDSP).

Expected, written before the first run:
1. Every count of the reviewer comes out again.
2. In blocks S3-FIFO has fewer misses than the program, with an interval that excludes zero.
3. In blocks the program has fewer misses than GDSF, with an interval above zero.
4. The rule from the PolicySmith paper and the program are less than 5% apart, on whole reads.

It decides nothing.
"""
import concurrent.futures as cf
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import engine, followup, fourth, prepare, report, select, suite as suites, third  # noqa: E402
from rq2.followup import fewer, span  # noqa: E402

ROOT = engine.ROOT
CHOICE, MANIFEST = ROOT / "data" / "reviewers-draw.json", ROOT / "data" / "reviewers-draw-manifest.json"
REVIEWER = fourth.OUT / "raw" / "reviewer.json"
READINGS = ("reads", "read-lengths", "read-blocks")
TITLE = dict(zip(READINGS, ("Whole reads, as in part A", "Address and number of blocks together name the object", "Blocks of 4 KB, the first 5 million blocks read")))


def pin() -> None:
    """The files of the volumes that the reviewer names, in the form of data/fourth.json. Once."""
    drawn, files = {}, {}
    for s in fourth.NEW:
        folder = prepare.SOURCES[s][1].partition("{")[0]
        pattern = re.compile(re.escape(folder) + r"((?:1M/)?\w+Block_(\d+))\.oracleGeneral\.zst")
        every = {m[2]: m[1] for k in fourth.listing(folder) if (m := pattern.fullmatch(k))}
        drawn[s] = [every[n] for n in sorted((x.rpartition("-")[2] for x in json.loads(REVIEWER.read_text()) if x.startswith(s)), key=int)]
        for w in drawn[s]:
            key = "cache_dataset_lcs/" + fourth.LCS[s].format(fourth.number(w))
            files[suites.trace_name(s, w)] = {"log": prepare.head(prepare.SOURCES[s][1].format(w)), "lcs": prepare.head(key)} | fourth.header(key)
    CHOICE.write_text(json.dumps({"note": "Drawn by a reviewer of the fourth test, see scripts/reviewers_draw.py. Same form as data/fourth.json.", "seeds": [428053, 428054], "new": drawn, "files": {}}, indent=1)[:-3]
                      + "\n" + ",\n".join(f'  "{n}": {json.dumps(v)}' for n, v in files.items()) + "\n }\n}\n")


def logs() -> list[tuple[str, str]]:
    return [(s, w) for s, ws in json.loads(CHOICE.read_text())["new"].items() for w in ws]


def fetch() -> None:
    if not CHOICE.exists():
        pin()
    subprocess.run(["make", "-s", "-C", str(ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    with cf.ThreadPoolExecutor(4) as ex:
        for line in ex.map(lambda x: fourth.convert(*x, True), [x for x in logs() if not fourth.complete(*x, True)]):
            print(line, flush=True)


def agrees(d: dict, his: dict) -> tuple[int, int]:
    """Results of the reviewer, and how many of them differ from ours."""
    label = {"program": third.PROGRAM, "control": third.CONTROL, "GDSP": third.PAPER, "GDSF": third.BASE, "S3-FIFO": "S3-FIFO"}
    ours = {}
    for i, c in enumerate(d["suite"]["cells"]):
        ours.setdefault(c["trace"], []).append(i)
    manifest = json.loads(MANIFEST.read_text())
    assert ours.keys() == {n for n, x in his.items() if "misses" in x}, "not the same volumes are left out"
    assert all(manifest[n]["reads"]["excluded"].startswith(f"only {x['reads']:,} reads") for n, x in his.items() if "misses" not in x)
    count = wrong = 0
    for n, at in ours.items():
        assert his[n]["budgets"] == [d["suite"]["cells"][i]["budget"] for i in at] and {his[n]["requests"]} == {d["requests"][i] for i in at}, n
        for p, mine in label.items():
            row = next(iter(d["policies"][mine]["misses"].values()))
            count, wrong = count + len(at), wrong + sum(a != row[i] for a, i in zip(his[n]["misses"][p], at))
    return count, wrong


def main() -> None:
    fourth.CHOICE, fourth.MANIFEST = CHOICE, MANIFEST  # the conversion and the suites of rq2/fourth.py, with other volumes
    if sys.argv[1:] == ["prepare"]:
        return fetch()
    engine.build()
    every = third.policies()
    ps = {n: every[n] for n in (third.PROGRAM, third.CONTROL, third.PAPER, third.BASE, "S3-FIFO", "ARC", "SIEVE", "LRU", fourth.RULE, third.SMITH)}
    raw = {r: followup.save(f"reviewers-draw-{r}", third.measure(fourth.suite(r, logs()), ps, {}), fourth.OUT) for r in READINGS}
    count, wrong = agrees(raw["reads"], json.loads(REVIEWER.read_text()))
    old = {r: json.loads((fourth.OUT / "raw" / f"{'new-volumes' if r == 'reads' else r}.json").read_text()) for r in READINGS}
    text = ["# The fourth test on volumes that a reviewer drew", "", "Written by `python scripts/reviewers_draw.py`. It decides nothing. Volumes and seeds: data/reviewers-draw.json.", "",
            f"The reviewer's own programs and ours agree on {count - wrong} of {count} results (volumes x cache sizes x five policies), and on the volumes that drop out.", ""]
    s = {r: report.Scores([d]) for r, d in raw.items()}
    for r in READINGS:
        shown = {third.PROGRAM: "**the program**", third.CONTROL: "control, best of 40 settings", third.PAPER: "GDSP, first request as in the paper", fourth.RULE: "rule of the main study, 8 objects"}
        order = {n: shown.get(n, n) for n in sorted(ps, key=lambda n: s[r].mean(n, fourth.NEW))}
        text += [f"## {TITLE[r]}", "", followup.comparison(s[r], order, third.BASE, sources=fourth.NEW), ""]
    rivals = {"GDSF": third.BASE, "GDSP": third.PAPER, "control": third.CONTROL, third.SMITH: third.SMITH, "S3-FIFO": "S3-FIFO"}
    both = {r: report.Scores(fourth.keep_common([raw[r], old[r]])) for r in READINGS}
    rows = [[what, f"{TITLE[r]} ({len(x[r].traces)} volumes)", *(span(fewer(x[r], third.PROGRAM, b, sources=fourth.NEW)) for b in rivals.values())]
            for what, x in (("reviewer's draw", s), ("together with the fourth test", both)) for r in READINGS]
    text += ["## The program against single policies", "", "Fewer misses in percent [95% interval].", "", report.table(["volumes", "reading", *rivals], rows, "ll" + "r" * len(rivals)), ""]
    block, base = fewer(s["read-blocks"], third.PROGRAM, "S3-FIFO", sources=fourth.NEW), fewer(s["read-blocks"], third.PROGRAM, third.BASE, sources=fourth.NEW)
    smith, yes = fewer(s["reads"], third.PROGRAM, third.SMITH, sources=fourth.NEW), {True: "yes", False: "**no**"}
    text += ["## What we had expected", "", "Written in the script before its first run.", "",
             report.table(["expected", "result", "held"], [["1. every count of the reviewer comes out again", f"{wrong} of {count} differ", yes[wrong == 0]],
                                                           ["2. in blocks S3-FIFO has fewer misses than the program, interval without zero", span(block), yes[block.high < 0]],
                                                           ["3. in blocks the program has fewer misses than GDSF, interval above zero", span(base), yes[base.low > 0]],
                                                           ["4. on whole reads the PolicySmith rule and the program are less than 5% apart", span(smith), yes[abs(smith.value) < 0.05]]], "lll"), ""]
    (fourth.OUT / "reviewers-draw.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
