"""The two LLM arms: write prompts, collect answers, spend attempts.

The language model never runs code and never sees the repository. A round is:

    python -m rq2.llm prompts --suite development --arms llm-guided llm-no-feedback --runs 1-10
    ... every prompt goes to a fresh model context; answers come back as JSON ...
    python -m rq2.llm record --suite development <answers.json>

`prompts` writes one Markdown file per call. `record` checks and scores the answers and
stores them in the same archive format as the other methods. Replaying an archive needs
no model.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import functools
import json
import statistics
from pathlib import Path

import numpy as np

from . import dsl, engine, search, suite as suites, traces

ROOT = engine.ROOT
GUIDED, BLIND = "llm-guided", "llm-no-feedback"
SESSION = "session"  # guided prompts answered by the session that conducts the study, not by a fresh context

SCHEMA = {
    "type": "object",
    "required": ["analysis", "proposals"],
    "properties": {
        "analysis": {"type": "string", "description": "What goes wrong now and why. At most 120 words."},
        "proposals": {
            "type": "array", "minItems": search.CHILDREN, "maxItems": search.CHILDREN,
            "items": {
                "type": "object",
                "required": ["operator", "parents", "rule", "reason", "improves", "expected_miss_ratio"],
                "properties": {
                    "operator": {"type": "string", "enum": ["mutation", "crossover"]},
                    "parents": {"type": "array", "items": {"type": "integer"}, "description": "ids of the rules it builds on"},
                    "rule": {"type": "string"},
                    "reason": {"type": "string", "description": "At most 40 words."},
                    "improves": {"type": "array", "items": {"type": "string"},
                                 "description": "labels of the traffic that should improve most over the first parent"},
                    "expected_miss_ratio": {"type": "number", "description": "your guess for the mean miss ratio"},
                },
            },
        },
    },
}

BASE = """You design the eviction rule of an in-memory object cache.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The cache

* Read-only cache with a fixed memory budget in bytes. A request for a resident object is
  a hit. A miss loads the object and always stores it.
* When memory is short, {k} distinct residents are drawn at random. Your rule gives each
  one a score and the one with the HIGHEST score is evicted. This repeats until the new
  object fits.
* Goal: the lowest object miss ratio, misses divided by requests. Every miss counts the
  same, whatever the size of the object.

## What a rule can use

Values describe the candidate at the moment of the eviction. Time is counted in requests.

| name | meaning | before the first hit |
|---|---|---|
| `age` | requests since its last hit, or since insertion | time since insertion |
| `res` | requests since insertion | |
| `hits` | hits since insertion | 0 |
| `size` | payload in bytes | |
| `gap` | requests between its last two accesses | equals `age` |

Nothing is remembered about an object once it is evicted. Metadata is paid from the same
memory budget: 20 bytes per resident, plus 4 bytes for each value a rule needs stored
(`age` 4, `res` 4, `hits` 4, `gap` 4 on top of `age`; `size` is free). Rules that use
fewer values hold slightly more objects.

## Language

* Numbers, the five names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most {nodes} nodes. Every name, number and operator is one node; `min`, `max` and
  `if` are one node each. `max(size, 3) - gap * gap` has 7. Constants up to 1e9.
* Only the order of the scores matters.
* A rule that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development traffic

{traffic}
"""

TASK = """## Your task

Propose exactly {n} new rules. {basis}
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the traffic that should improve
most compared with its first parent, and your guess for its mean miss ratio.
{closing}"""


def _k(n: float) -> str:
    return f"{n:,.0f}"


# ------------------------------------------------------------------ the traffic table
def groups(s: suites.Suite) -> dict[str, list[str]]:
    """label -> traces. Pilot traces are grouped by pattern; real ones get letters."""
    names = list(dict.fromkeys(c.trace for c in s.cells))
    if s.name.startswith("pilot"):
        out: dict[str, list[str]] = {}
        for c in s.cells:
            if c.trace not in out.setdefault(c.source, []):
                out[c.source].append(c.trace)
        return out
    return {chr(ord("A") + i): [n] for i, n in enumerate(names)}


@functools.cache
def _facts(path: str, limit: int, warmup: int) -> dict:
    ids, sizes = traces.read(ROOT / path, limit)
    order = np.argsort(ids, kind="stable")
    same = ids[order][1:] == ids[order][:-1]
    gaps = np.diff(order)[same]
    first = np.unique(ids, return_index=True)[1]
    counts = np.bincount(ids)
    top = np.sort(counts)[::-1][: max(1, len(counts) // 100)].sum() / len(ids)
    q = np.percentile(sizes[first], (10, 50, 90, 99))
    return {"objects": len(first), "first": float((first >= warmup).sum() / (len(ids) - warmup)),
            "once": float((counts == 1).sum() / len(counts)), "top": float(top), "mean": float(sizes[first].mean()),
            "sizes": [int(x) for x in q],
            "gap50": float(np.median(gaps)) if len(gaps) else 0.0,
            "gap90": float(np.percentile(gaps, 90)) if len(gaps) else 0.0}


PILOT_TEXT = {
    "hot": "a stable hot set of 32 objects takes 80% of requests, the rest goes to a cold tail of 20,000",
    "scan": "the same hot set, interrupted once by a scan over 2,000 new objects",
    "bursts": "groups of 24 new objects are popular for about 400 requests and then never again; 16 steady objects underneath",
    "reversal": "Zipf popularity over 400 objects; halfway through, the ranking is reversed",
    "loop": "a loop over 65 objects",
    "mixed": "half of the requests go to 600 small objects (128 B), half to 60 large ones (8 KiB), both Zipf",
}


def traffic_table(s: suites.Suite) -> str:
    g = groups(s)
    if s.name.startswith("pilot"):
        rows = "\n".join(f"* `{k}`: {PILOT_TEXT[k]}." for k in g)
        return (f"Synthetic traces of 20,000 requests. The cache has 64 KiB; objects have 1 KiB unless stated.\n"
                f"The score is the mean miss ratio over {len(g)} patterns with {len(next(iter(g.values())))} seeds each.\n\n{rows}\n")
    by_trace: dict[str, list[suites.Cell]] = {}
    for c in s.cells:
        by_trace.setdefault(c.trace, []).append(c)
    head = ("| trace | distinct objects | first-time reads | objects read once | reads to top 1% of objects | "
            "requests between reads of the same object (median / 90%) | object size in bytes (10% / 50% / 90% / 99%) | "
            "objects that fit (three cache sizes) |\n|---|---|---|---|---|---|---|---|\n")
    rows = []
    for label, (name,) in g.items():
        cells = by_trace[name]
        f = _facts(cells[0].path, s.limit, cells[0].warmup)
        fit = " / ".join(_k(c.budget / (f["mean"] + 28)) for c in cells)
        rows.append(f"| {label} | {_k(f['objects'])} | {f['first']:.0%} | {f['once']:.0%} | {f['top']:.0%} | "
                    f"{_k(f['gap50'])} / {_k(f['gap90'])} | {' / '.join(map(_k, f['sizes']))} | {fit} |")
    n = s.limit
    return (f"Reads from {len(g)} production key-value caches, {_k(n)} requests each, replayed at three cache sizes.\n"
            f"The score is the mean miss ratio over all {len(s.cells)} replays, counted after a warm-up. First-time reads miss\n"
            f"under every rule.\n\n{head}" + "\n".join(rows) + "\n")


# ------------------------------------------------------------------ feedback
def group_omr(run: search.Run, attempt: dict) -> dict[str, float]:
    return {k: statistics.fmean(attempt["trace_omr"][t] for t in v) for k, v in groups(run.suite).items()}


def _pct(x: float) -> str:
    return f"{100 * x:.2f}"


def results_table(run: search.Run, chosen: list[dict]) -> str:
    g = list(groups(run.suite))
    out = [f"| id | mean | {' | '.join(g)} | rule |", "|---" * (len(g) + 3) + "|"]
    for a in chosen:
        per = group_omr(run, a)
        out.append(f"| {a['id']} | {_pct(a['omr'])} | {' | '.join(_pct(per[k]) for k in g)} | `{a['rule']}` |")
    return "\n".join(out)


def predictions_table(run: search.Run) -> str:
    """Last round: what the model expected and what happened."""
    last = max(a["round"] for a in run.attempts)
    by_id = {a["id"]: a for a in run.attempts}
    out = ["| id | rule | you expected | result | change against its first parent, in points |", "|---|---|---|---|---|"]
    for a in (a for a in run.attempts if a["round"] == last):
        want = f"mean {_pct(a['expected'])}; better on {', '.join(a['improves']) or 'nothing'}" if a.get("expected") is not None else "-"
        if a["status"] == "ok":
            got, parent = f"mean {_pct(a['omr'])}", next((by_id[p] for p in a["parents"] if by_id.get(p, {}).get("trace_omr")), None)
            change = "-"
            if parent:
                x, y = group_omr(run, a), group_omr(run, parent)
                change = ", ".join(f"{k} {100 * (x[k] - y[k]):+.2f}" for k in x)
        else:
            got = {"invalid": f"invalid: {a.get('error')}", "timeout": "timed out"}.get(
                a["status"], f"wasted: same decisions as #{a.get('same_as')}")
            change = "-"
        out.append(f"| {a['id']} | `{a['rule']}` | {want} | {got} | {change} |")
    return "\n".join(out)


def _show(names: tuple[str, ...], values: list[int]) -> str:
    return ", ".join(f"{n} {_k(v)}" for n, v in zip(names, values))


def failures(run: search.Run, attempt: dict) -> str:
    """Avoidable mistakes of one rule on the development traces."""
    g, show = groups(run.suite), functools.partial(_show, run.shown)
    cells = {}
    for c in run.suite.cells:
        cells.setdefault(c.trace, []).append(c)
    picks = {k: cells[v[0]][len(cells[v[0]]) // 2] for k, v in g.items()}  # middle cache size, first seed
    with cf.ThreadPoolExecutor(engine.THREADS) as pool:
        found = dict(zip(picks, pool.map(lambda c: run.diagnose(attempt, c), picks.values())))
    rows = ["| trace | misses / requests | victims that were requested again | avoidable mistakes / misses | typical victim (medians) | "
            "typical better choice (medians) |", "|---|---|---|---|---|---|"]
    for k, d in found.items():
        if not d["cases"]:
            rows.append(f"| {k} | {_pct(d['misses'] / d['requests'])}% | {d['returned'] / max(1, d['evictions']):.0%} | 0% | - | - |")
            continue
        med = [[statistics.median(c[w][i] for c in d["cases"]) for i in range(len(run.shown))] for w in ("victim", "better")]
        rows.append(f"| {k} | {_pct(d['misses'] / d['requests'])}% | {d['returned'] / d['evictions']:.0%} | "
                    f"{d['avoidable'] / max(1, d['misses']):.0%} | {show(med[0])} | {show(med[1])} |")
    worst = max(found, key=lambda k: found[k]["avoidable"] / found[k]["requests"])
    examples = [f"* evicted: {show(c['victim'])}; it was requested again {_k(c['back_in'])} requests later. "
                f"Also in the sample, never requested again: {show(c['better'])}." for c in found[worst]["cases"][:4]]
    text = "\n".join(rows)
    if examples:
        text += f"\n\nExamples from {worst}, the traffic with the most avoidable mistakes per request:\n\n" + "\n".join(examples)
    return text


# ------------------------------------------------------------------ prompts
def prompt(run: search.Run) -> str:
    text = BASE.format(k=engine.SAMPLE, nodes=dsl.MAX_NODES, traffic=traffic_table(run.suite))
    left = search.ROUNDS - max(a["round"] for a in run.attempts)
    if run.method != BLIND:
        best = run.parents()
        others = [a for a in run.distinct() if a["id"] not in {b["id"] for b in best}]
        text += (f"\n## The four best rules so far (miss ratio in percent, lower is better)\n\n{results_table(run, best)}\n"
                 f"\n## All other distinct rules tried\n\n{results_table(run, others)}\n")
        if any(a["round"] for a in run.attempts):
            text += f"\n## Your last proposals and what happened\n\n{predictions_table(run)}\n"
        one_size = len({c.budget for c in run.suite.cells}) == 1
        text += (f"\n## Where rule {best[0]['id']} still fails{'' if one_size else ' (middle cache size)'}\n\n"
                 "An eviction is an avoidable mistake if the victim was requested again although the same sample held\n"
                 "an object of at least the same size that was never requested again.\n\n" + failures(run, best[0]) + "\n\n")
        basis = "Build on the four best rules above."
        closing = ("Before you propose, use the analysis field to explain the most important failure of the current best rules.\n"
                   f"This is round {search.ROUNDS - left + 1} of {search.ROUNDS}; you will see the results before the next round.\n")
    else:
        text += "\n## Starting rules\n\n| id | rule | |\n|---|---|---|\n"
        text += "\n".join(f"| {a['id']} | `{a['rule']}` | {a['note']} |" for a in run.attempts if a["round"] == 0) + "\n"
        own = [a for a in run.attempts if a["round"]]
        if own:
            text += "\n## Rules you proposed earlier\n\n| id | rule |\n|---|---|\n"
            text += "\n".join(f"| {a['id']} | `{a['rule']}` |" for a in own) + "\n"
        text += "\n"
        basis = "Build on any of the rules above."
        closing = ("Before you propose, use the analysis field to explain the most important failure you expect from the\n"
                   f"starting rules. This is batch {search.ROUNDS - left + 1} of {search.ROUNDS}. No results are shown until all batches are in.\n")
    return text + TASK.format(n=search.CHILDREN, basis=basis, closing=closing)


# ------------------------------------------------------------------ command line
def run_path(suite_name: str, arm: str, seed: int) -> Path:
    return ROOT / "results" / suite_name / arm / f"run-{seed:03d}.json"


def open_run(suite_name: str, arm: str, seed: int) -> search.Run:
    p, s = run_path(suite_name, arm, seed), search.SUITES[suite_name](seed)
    return search.Run.load(p, s) if p.exists() else search.Run(arm, seed, s, p)


def next_prompt(run: search.Run) -> tuple[int, Path]:
    round_ = max(a["round"] for a in run.attempts) + 1
    return round_, run.path.with_suffix("") / f"round-{round_}.prompt.md"


def cmd_prompts(suite_name: str, arms: list[str], seeds: list[int], workflow: Path | None, effort: str, model: str | None = None) -> None:
    calls = {}
    for arm in arms:
        for seed in seeds:
            run = open_run(suite_name, arm, seed)
            round_, path = next_prompt(run)
            if round_ > search.ROUNDS:
                print(f"{arm} {seed}: finished")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(prompt(run))
            calls[f"{arm}/{seed}/{round_}"] = path.read_text()
            print(f"{path.relative_to(ROOT)}  ({len(calls[f'{arm}/{seed}/{round_}'])} characters)")
    if workflow:
        workflow.parent.mkdir(parents=True, exist_ok=True)
        workflow.write_text(WORKFLOW.replace("__CALLS__", json.dumps(calls)).replace("__SCHEMA__", json.dumps(SCHEMA))
                            .replace("__EFFORT__", json.dumps(effort) + (f", model: {json.dumps(model)}" if model else "")))
        print(f"{len(calls)} calls in {workflow}")


WORKFLOW = """export const meta = {
  name: 'rule-proposals',
  description: 'One batch of eviction-rule proposals per search run, each from a fresh context',
  phases: [{ title: 'Propose' }],
}
const CALLS = __CALLS__
const SCHEMA = __SCHEMA__
phase('Propose')
const out = await parallel(Object.entries(CALLS).map(([key, text]) => () =>
  agent(text, { label: key, phase: 'Propose', schema: SCHEMA, effort: __EFFORT__ }).then(r => ({ key, ok: !!r }))))
return out.filter(Boolean)
"""


def record(run: search.Run, answer: dict, call: dict, budget: int = search.ROUNDS * search.CHILDREN) -> list[dict]:
    """Spend the attempts of one answer. `call` holds tokens and time."""
    labels = set(groups(run.suite))
    known = {a["id"] for a in run.attempts}
    proposals = []
    for p in answer["proposals"][:search.CHILDREN]:
        e = p.get("expected_miss_ratio")
        if isinstance(e, (int, float)) and e > 1:
            e = e / 100  # some answers are in percent, like the tables
        proposals.append({"rule": p["rule"], "how": p["operator"], "parents": [i for i in p["parents"] if i in known],
                          "reason": p["reason"], "improves": [x for x in p["improves"] if x in labels], "expected": e})
    new = run.spend(proposals, budget)
    new[0]["analysis"] = answer["analysis"]
    new[0]["call"] = call
    run.save()
    return new


def cmd_record(suite_name: str, answers: Path) -> None:
    for key, x in sorted(json.loads(answers.read_text()).items()):
        arm, seed, round_ = key.split("/")
        run = open_run(suite_name, arm, int(seed))
        expected, _ = next_prompt(run)
        if expected != int(round_):
            print(f"{key}: already recorded")
            continue
        new = record(run, x["answer"], x.get("call", {}))
        best = run.distinct()[0]
        counts = {k: sum(a["status"] == k for a in new) for k in ("ok", "duplicate", "invalid", "timeout")}
        print(f"{key}: {counts}  best {best['omr']:.5f} #{best['id']} {best['rule']}")


def seeds(text: str) -> list[int]:
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompts")
    p.add_argument("--suite", choices=sorted(search.SUITES), required=True)
    p.add_argument("--arms", nargs="+", choices=[GUIDED, BLIND, SESSION], required=True)
    p.add_argument("--runs", type=seeds, required=True)
    p.add_argument("--workflow", type=Path, help="also write a script that sends every prompt to a fresh context")
    p.add_argument("--effort", default="high")
    p.add_argument("--model", help="another model for the calls; default: the one that runs the session")
    r = sub.add_parser("record")
    r.add_argument("--suite", choices=sorted(search.SUITES), required=True)
    r.add_argument("answers", type=Path)
    a = ap.parse_args()
    if a.cmd == "prompts":
        cmd_prompts(a.suite, a.arms, a.runs, a.workflow, a.effort, a.model)
    else:
        cmd_record(a.suite, a.answers)


if __name__ == "__main__":
    main()
