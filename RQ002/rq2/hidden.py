"""The hidden-domain arm: guided search whose prompt does not say that this is a cache.

    python -m rq2.hidden prompts --runs 1-10 --workflow <file.js>
    python -m rq2.hidden record <answers.json>

The model gets the same feedback as in the guided arm, with neutral names for the five
values and neutral words for everything else. The table that describes the traffic is left
out, because its headings would give the subject away. A prompt that still contains a
telling word is refused. The disguise failed all the same: four of ten runs named caching in
their first answer and six at some point. So this arm cannot say how much is prior knowledge.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

from . import dsl, engine, llm, search

ARM = "llm-hidden"
NAMES = dict(zip(dsl.FEATURES, ("u", "v", "w", "x", "y")))
BACK = {v: k for k, v in NAMES.items()}

BASE = """You design a scoring rule for a selection process.

Answer from this text alone. Do not read files, run commands or search; the only tool you
may use is the one that returns your answer.

## The process

* A population of items changes over time. From time to time {k} distinct items are drawn at
  random from it. Your rule gives each one a score and the one with the HIGHEST score is
  removed.
* Every item is described by five numbers. What they stand for is not disclosed, and neither
  is how a removal causes loss.
* Goal: the lowest mean loss.

## What a rule can use

| name | known facts |
|---|---|
| `u` | non-negative whole number |
| `v` | whole number, at least `u` |
| `w` | non-negative whole number |
| `x` | non-negative whole number, constant for an item |
| `y` | positive whole number; equals `u` as long as `w` is 0 |

Using a value has a small cost that is part of the loss: 4 units each for `u`, `v` and `w`,
4 more for `y` on top of `u`, none for `x`. Every item already costs `x` + 20 units.

## Language

* Numbers, the five names, `+ - * /`, `<` and `>` (1 if true, else 0), `min(a, b)`,
  `max(a, b)`, `if(c, a, b)` (a when c > 0, else b), parentheses.
* `a / b` is safe: it returns `a` when b is 0.
* There is no power, logarithm, square root, `<=`, `==`, `and` or `or`.
* At most {nodes} nodes. Every name, number and operator is one node; `min`, `max` and
  `if` are one node each. `max(x, 3) - y * y` has 7. Constants up to 1e9.
* Only the order of the scores matters.
* A rule that is invalid, too long or makes the same decisions as an earlier one is wasted.

## Development data

Nine data sets, A to I, each used in three settings. The score is the mean loss over all 27
combinations. A large part of the loss is unavoidable.
"""

TASK = """## Your task

Propose exactly {n} new rules. Build on the four best rules above.
For each rule name the operator (mutation of one parent or crossover of two or more), the
ids of its parents, the reason in one or two sentences, the data sets that should improve
most compared with its first parent, and your guess for its mean loss.
Before you propose, use the analysis field to explain the most important failure of the current best rules.
This is round {round_} of {rounds}; you will see the results before the next round.
"""

# Applied in this order to the text of the guided arm.
REPLACE = [
    ("misses / requests", "loss"), ("victims that were requested again", "removals that caused loss"),
    ("avoidable mistakes / misses", "avoidable mistakes / loss"), ("typical victim (medians)", "typical removed item (medians)"),
    ("| trace |", "| data set |"), ("Examples from", "Examples from data set"),
    (", the traffic with the most avoidable mistakes per request:", ", the one with the most avoidable mistakes:"),
    ("* evicted:", "* removed:"), ("it was requested again", "the loss came"), ("requests later", "steps later"),
    ("Also in the sample, never requested again:", "Also in the draw, harmless to remove:"),
]
TELLING = re.compile(r"cach|miss|evict|request|\bhits?\b|\bage\b|\bres\b|\bsize\b|\bgaps?\b|trace|traffic|victim|memor|object|byte|recen|"
                     r"frequen|\bread(s|ing)?\b(?! files)|store", re.I)


def hide(text: str) -> str:
    return re.sub(r"\b(" + "|".join(NAMES) + r")\b", lambda m: NAMES[m[1]], text)


def reveal(rule: str) -> str:
    """Neutral names back to feature names. Feature names in an answer are not legal here."""
    if re.search(r"\b(" + "|".join(NAMES) + r")\b", rule):
        return f"illegal name in: {rule}"
    return re.sub(r"\b(" + "|".join(BACK) + r")\b", lambda m: BACK[m[1]], rule)


def neutral(text: str) -> str:
    for a, b in REPLACE:
        text = text.replace(a, b)
    return hide(text)


def prompt(run: search.Run) -> str:
    round_ = max(a["round"] for a in run.attempts) + 1
    best = run.parents()
    others = [a for a in run.distinct() if a["id"] not in {b["id"] for b in best}]
    text = BASE.format(k=engine.SAMPLE, nodes=dsl.MAX_NODES)
    text += f"\n## The four best rules so far (loss in percent, lower is better)\n\n{neutral(llm.results_table(run, best))}\n"
    text += f"\n## All other distinct rules tried\n\n{neutral(llm.results_table(run, others))}\n"
    if round_ > 1:
        text += f"\n## Your last proposals and what happened\n\n{neutral(llm.predictions_table(run))}\n"
    text += (f"\n## Where rule {best[0]['id']} still fails (middle setting)\n\n"
             "A removal is an avoidable mistake if it caused loss although the same draw held an item with at\n"
             "least the same x whose removal would have caused none.\n\n" + neutral(llm.failures(run, best[0])) + "\n\n")
    text += TASK.format(n=search.CHILDREN, round_=round_, rounds=search.ROUNDS)
    if (found := TELLING.search(text)):
        raise ValueError(f"the prompt gives the subject away: ...{text[max(0, found.start() - 60):found.end() + 20]!r}")
    return text


def schema() -> dict:
    s = copy.deepcopy(llm.SCHEMA)
    item = s["properties"]["proposals"]["items"]
    item["required"] = [{"expected_miss_ratio": "expected_loss"}.get(k, k) for k in item["required"]]
    del item["properties"]["expected_miss_ratio"]
    item["properties"]["expected_loss"] = {"type": "number", "description": "your guess for the mean loss"}
    item["properties"]["improves"]["description"] = "labels of the data sets that should improve most over the first parent"
    if TELLING.search(json.dumps(s).replace('"type": "object"', "")):
        raise ValueError("the answer form gives the subject away")
    return s


def cmd_prompts(runs: list[int], workflow: Path | None, effort: str) -> None:
    calls = {}
    for n in runs:
        run = llm.open_run("development", ARM, n)
        round_, path = llm.next_prompt(run)
        if round_ > search.ROUNDS:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(prompt(run))
        calls[f"{ARM}/{n}/{round_}"] = path.read_text()
        print(f"{path.relative_to(engine.ROOT)}  ({len(path.read_text())} characters)")
    if workflow:
        text = llm.WORKFLOW.replace("One batch of eviction-rule proposals", "One batch of rule proposals")
        workflow.write_text(text.replace("__CALLS__", json.dumps(calls)).replace("__SCHEMA__", json.dumps(schema()))
                            .replace("__EFFORT__", json.dumps(effort)))
        print(f"{len(calls)} calls in {workflow}")


def cmd_record(answers: Path) -> None:
    for key, x in sorted(json.loads(answers.read_text()).items()):
        arm, n, round_ = key.split("/")
        run = llm.open_run("development", arm, int(n))
        if arm != ARM or llm.next_prompt(run)[0] != int(round_):
            print(f"{key}: skipped")
            continue
        a = x["answer"]
        for p in a["proposals"]:
            p["rule"], p["expected_miss_ratio"] = reveal(p["rule"]), p.pop("expected_loss")
        new = llm.record(run, a, x.get("call", {}))
        best = run.distinct()[0]
        print(f"{key}: {sum(b['status'] == 'ok' for b in new)} of {len(new)} ok  best {best['omr']:.5f} #{best['id']} {best['rule']}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompts")
    p.add_argument("--runs", type=llm.seeds, required=True)
    p.add_argument("--workflow", type=Path)
    p.add_argument("--effort", default="high")
    r = sub.add_parser("record")
    r.add_argument("answers", type=Path)
    a = ap.parse_args()
    if a.cmd == "prompts":
        cmd_prompts(a.runs, a.workflow, a.effort)
    else:
        cmd_record(a.answers)


if __name__ == "__main__":
    main()
