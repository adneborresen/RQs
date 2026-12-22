"""CPU time, tail latency and memory of native caches (src/native.cpp).

    python -m rq2.native pilot
    python -m rq2.native development [--split test] [--repeats 5] [--core 3]
    python -m rq2.native extension [--split reserve]

Rules and programs are compiled to C++. The caches hold packed entries of exactly the size
charged in docs/MEMORY.md and docs/EXTENSION.md, and their misses are compared with the
simulator's. Run it on an idle machine.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import platform
import statistics
import subprocess
import tempfile
from pathlib import Path

from . import dsl, engine, programs, report, select, suite as suites

ROOT = engine.ROOT
COMPILED = ("FIFO", "CLOCK", "LRU", "SIEVE", "S3-FIFO", "GDSF", "GDSF-footprint")  # written by hand
INEXACT = ("S3-FIFO", "GDSF", "GDSF-footprint")  # misses may differ slightly, so tables get 2% spare room; so do programs
SEED = 1


@dataclasses.dataclass(frozen=True)
class Timing:
    trace: str
    budget: int
    policy: str
    repeat: int
    ns: float         # CPU time per request, no timer in the loop
    p50: float        # latencies in ns, one time stamp before and after each request
    p99: float
    p999: float
    p9999: float
    longest: float
    misses: int
    table_bytes: int  # everything the cache allocated
    objects: int      # residents the tables have room for: the simulator's peak


# ------------------------------------------------------------------ rules to C++
def cpp(node: dsl.Node) -> str:
    op = node[0]
    if len(node) == 1:
        return f"Program::splat({op!r})" if isinstance(op, float) else f"f[rq::{op.upper()}]"  # the rule struct has flags of the same names
    a = [cpp(c) for c in node[1:]]
    one, zero = "Program::splat(1.0)", "Program::splat(0.0)"
    if op == "if":
        return f"Program::pick({a[0]} > {zero}, {a[1]}, {a[2]})"
    if op in "<>":
        return f"Program::pick({a[0]} {op} {a[1]}, {one}, {zero})"
    if op in ("min", "max"):  # the same operand order as the interpreter
        test = f"{a[1]} < {a[0]}" if op == "min" else f"{a[0]} < {a[1]}"
        return f"Program::pick({test}, {a[1]}, {a[0]})"
    return f"quotient({a[0]}, {a[1]})" if op == "/" else f"({a[0]} {op} {a[1]})"


def scalar(node: dsl.Node) -> str:
    """The same for the expressions of a program, which are evaluated on one object at a time."""
    op = node[0]
    if len(node) == 1:
        return repr(op) if isinstance(op, float) else f"f.{op}"
    a = [scalar(c) for c in node[1:]]
    if op == "if":
        return f"({a[0]} > 0.0 ? {a[1]} : {a[2]})"
    if op in "<>":
        return f"double({a[0]} {op} {a[1]})"
    if op in ("min", "max"):
        return f"std::{op}({a[0]}, {a[1]})"  # returns the first argument unless the second is strictly better
    return f"quotient({a[0]}, {a[1]})" if op == "/" else f"({a[0]} {op} {a[1]})"


def struct_of(name: str, p: programs.Program) -> str:
    f = p.features
    remembers = p.ghosts > 0 and bool(f & {"past", "away"})
    renews = p.parts[1] != (-1.0,)
    flags = {"COUNT": "hits" in f or (remembers and "past" in f), "LAST": "gap" in f, "INS": "res" in f, "RENEWS": renews}
    return "\n".join([f"struct {name} {{  // {p.show()}",
                      "  static constexpr bool " + ", ".join(f"{k} = {str(v).lower()}" for k, v in flags.items()) + ";",
                      f"  static constexpr double GHOSTS = {p.ghosts if remembers else 0.0!r};",
                      *(f"  static double {n}([[maybe_unused]] const ProgramFeatures& f) {{ return {scalar(e)}; }}"
                        for n, e in zip(programs.PARTS, p.parts)), "};"])


def header(rules: dict[str, dsl.Node | programs.Program]) -> str:
    out, names, long = ["// Written by rq2/native.py."], [], []
    for i, (name, node) in enumerate(rules.items()):
        if isinstance(node, programs.Program):
            out.append(struct_of(f"Program{i}", node))
            long.append(f"X({json.dumps(name)}, Program{i})")
            continue
        f = dsl.features(node)
        flags = {"LAST": bool(f & {"age", "gap"}), "INS": "res" in f, "HITS": "hits" in f, "GAP": "gap" in f}
        out += [f"struct Rule{i} {{  // {dsl.show(node)}",
                "  static constexpr bool " + ", ".join(f"{k} = {str(v).lower()}" for k, v in flags.items()) + ";",
                f"  static vd score([[maybe_unused]] const vd* f) {{ return {cpp(node)}; }}", "};"]
        names.append(f"X({json.dumps(name)}, Rule{i})")
    return "\n".join(out) + f"\n#define NATIVE_RULES(X) {' '.join(names)}\n#define NATIVE_PROGRAMS(X) {' '.join(long)}\n"


def build(rules: dict[str, dsl.Node], directory: Path = engine.BUILD) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    h = directory / "native_rules.hpp"
    if not h.exists() or h.read_text() != header(rules):
        h.write_text(header(rules))
    subprocess.run(["make", "-s", "-C", str(ROOT), "native", f"BUILD={directory}"], check=True)
    return directory / "native"


# ------------------------------------------------------------------ measuring
def node_of(p: engine.Policy) -> dsl.Node | programs.Program | None:
    """The rule or program behind an engine policy; None if it is neither, or a rule on more than eight samples."""
    if p.kind == "program":
        return programs.from_args(p.args)
    if p.kind != "rule" or not p.args.startswith(f"{engine.SAMPLE}|"):
        return None
    return dsl.from_rpn(p.args.split("|")[1])


def measure(cells, policies: dict[str, engine.Policy], *, limit: int, repeats: int, core: int,
            directory: Path = engine.BUILD) -> tuple[list[Timing], dict]:
    """Time every policy on every cell. Also returns the simulator's misses, by (trace, budget, policy)."""
    rules = {n: node_of(p) for n, p in policies.items() if node_of(p)}
    unknown = set(policies) - set(rules) - set(COMPILED)
    if unknown:
        raise ValueError(f"no native version of {sorted(unknown)}")
    binary = build(rules, directory)
    jobs = [(c, n) for c in cells for n in policies]
    sim = engine.run([engine.Job(str(ROOT / c.path), policies[n], c.budget, c.warmup, limit, True, SEED) for c, n in jobs])
    expected = {(str(ROOT / c.path), c.budget, n): r.misses for (c, n), r in zip(jobs, sim)}
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as f:
        for (c, n), r in zip(jobs, sim):
            room = r.peak_objects + (r.peak_objects // 50 + 16 if n in INEXACT or policies[n].kind == "program" else 0)
            f.write(f"{ROOT / c.path}\t{limit}\t{c.warmup}\t{c.budget}\t{SEED}\t{room}\t{n}\n")
    try:
        p = subprocess.run([str(binary), f.name, str(core), str(repeats)], capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    if p.returncode:
        raise RuntimeError(p.stderr.strip())
    out = []
    for line in p.stdout.splitlines():
        t = line.split("\t")
        out.append(Timing(t[0], int(t[1]), t[2], int(t[3]), *map(float, t[4:10]), *map(int, t[10:13])))
    return out, expected


# ------------------------------------------------------------------ the table
def summary(d: dict, comparator: str) -> str:
    """CPU time, latency and memory by policy. Per trace the median over the repeats, then the mean over
    traces; ratios to the comparator are taken per trace and averaged geometrically. The range shows
    the same average for the single repeats."""
    rows = d["timings"]
    traces_, repeats = list(dict.fromkeys(r["trace"] for r in rows)), sorted({r["repeat"] for r in rows})
    at = {(r["policy"], r["trace"], r["repeat"]): r for r in rows}

    def ratio(p: str, repeat=None) -> float:
        value = lambda q, t: (at[q, t, repeat]["ns"] if repeat is not None  # noqa: E731
                              else statistics.median(at[q, t, k]["ns"] for k in repeats))
        return statistics.geometric_mean(value(p, t) / value(comparator, t) for t in traces_)

    def typical(p: str, what: str) -> float:
        return statistics.fmean(statistics.median(at[p, t, k][what] for k in repeats) for t in traces_)
    out = []
    for p in sorted(dict.fromkeys(r["policy"] for r in rows), key=ratio):
        single = [ratio(p, k) for k in repeats]
        misses = max(abs(at[p, t, 0]["misses"] / at[p, t, 0]["simulated_misses"] - 1) for t in traces_)
        out.append([f"**{p}**" if p.startswith("candidate") else p + (" *(comparator)*" if p == comparator else ""), f"{typical(p, 'ns'):.0f}",
                    f"{ratio(p):.2f} [{min(single):.2f}, {max(single):.2f}]", *(f"{typical(p, q):.0f}" for q in ("p50", "p99", "p999")),
                    f"{statistics.fmean(at[p, t, 0]['table_bytes'] / at[p, t, 0]['objects'] for t in traces_):.0f}", f"{100 * misses:.2f}"])
    return report.table(["policy", "CPU ns per request", "relative to the comparator [range of repeats]", "median latency, ns", "99th percentile", "99.9th",
                         "bytes of metadata per object", "largest difference from the simulator's misses, %"], out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(select.STUDIES))
    ap.add_argument("--split", default="test")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--core", type=int, default=(os.cpu_count() or 1) - 1)
    a = ap.parse_args()
    engine.build()
    frozen = json.loads(select.frozen_path(a.study).read_text())
    s = suites.pilot(a.split) if a.study == "pilot" else suites.twitter(a.split)
    by_trace: dict[str, list] = {}
    for c in s.cells:
        by_trace.setdefault(c.trace, []).append(c)
    cells = [v[len(v) // 2] for v in by_trace.values()]  # the middle memory budget
    if a.study == "pilot":  # one seed per pattern: these replays take milliseconds
        cells = list({c.source: c for c in cells}.values())
    named = {p.name: p for p in select.ESTABLISHED}
    policies = {"candidate": select.STUDIES[a.study].policy(frozen["candidate"]["rule"])}
    if a.study == "extension":
        main_study = json.loads(select.frozen_path("development").read_text())
        policies["candidate of the main study"] = engine.rule(main_study["candidate"]["rule"])
    policies |= {n: named[n] for n in (*COMPILED, "Sampled LRU", "LRU-SP")}
    policies.setdefault(frozen["comparator"]["name"], named[frozen["comparator"]["name"]])
    timings, expected = measure(cells, policies, limit=s.limit, repeats=a.repeats, core=a.core)
    names = {str(ROOT / c.path): c.trace for c in cells}
    out = ROOT / "results" / a.study / f"native-{a.split}.json"
    rows = [{**dataclasses.asdict(t), "trace": names[t.trace], "simulated_misses": expected[t.trace, t.budget, t.policy]}
            for t in timings]
    cpu = next((x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")), platform.processor())
    out.write_text('{"cpu": %s, "candidate": %s, "timings": [\n%s\n]}\n' % (
        json.dumps(cpu), json.dumps(frozen["candidate"]["rule"]), ",\n".join(map(json.dumps, rows))))
    text = [f"# CPU time, latency and memory: {a.study}, {a.split}", "", f"Written by `python -m rq2.native {a.study} --split {a.split}`. {cpu}, one pinned core,",
            f"{a.repeats} repeats in changing order, {len(cells)} traces at their middle memory budget. Payload is neither stored nor copied.",
            "Latency includes the time stamp itself.", "", summary(json.loads(out.read_text()), frozen["comparator"]["name"]), ""]
    out.with_suffix(".md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
