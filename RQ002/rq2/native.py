"""CPU time, tail latency and memory of native caches (src/native.cpp).

    python -m rq2.native pilot
    python -m rq2.native development [--split test] [--repeats 5] [--core 3]
    python -m rq2.native extension [--split reserve]

Not asked for by the plan: --source cloudphysics, and --variants, which times candidate and comparator next to the
control (extension) or to the candidate on 32 and 64 instead of eight residents (main study).

Rules and programs are compiled to C++. The caches hold packed entries of exactly the size
charged in docs/MEMORY.md and docs/EXTENSION.md, and their misses are compared with the
simulator's. Candidate and comparator run once more with tables of a fixed size that are paid
in full from the budget. Run it on an idle machine.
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
import time
from pathlib import Path

from . import dsl, engine, programs, report, select, suite as suites, tuned

ROOT = engine.ROOT
COMPILED = ("FIFO", "CLOCK", "LRU", "SIEVE", "S3-FIFO", "GDSF", "GDSF-footprint")  # written by hand
INEXACT = ("S3-FIFO", "GDSF", "GDSF-footprint")  # misses may differ slightly, so tables get 2% spare room; so do programs
SEED = 1
CONTROL = "GDSF with a capped count and ghosts"  # the best of three grids without a language model
MORE = (32, 64)  # residents per eviction in the variants of the main study's candidate


@dataclasses.dataclass(frozen=True)
class Timing:
    trace: str
    budget: int
    policy: str
    fixed: bool       # tables paid in full from the start, for the mean number of residents
    repeat: int
    ns: float         # CPU time per request, no timer in the loop
    p50: float        # latencies in ns, one time stamp before and after each request
    p99: float
    p999: float
    p9999: float
    longest: float
    misses: int
    table_bytes: int  # everything the cache allocated
    objects: int      # residents the tables have room for: by default the simulator's peak
    peak_bytes: int   # tables, header and the largest payload ever held
    mean_objects: float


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
    # A renewal needs the counter even if no expression reads it; the simulator does not charge it then.
    flags = {"COUNT": "hits" in f or (remembers and "past" in f) or renews, "LAST": "gap" in f, "INS": "res" in f, "RENEWS": renews}
    return "\n".join([f"struct {name} {{  // {p.show()}",
                      "  static constexpr bool " + ", ".join(f"{k} = {str(v).lower()}" for k, v in flags.items()) + ";",
                      f"  static constexpr double GHOSTS = {p.ghosts if remembers else 0.0!r};",
                      *(f"  static double {n}([[maybe_unused]] const ProgramFeatures& f) {{ return {scalar(e)}; }}"
                        for n, e in zip(programs.PARTS, p.parts)), "};"])


def header(rules: dict[str, dsl.Node | programs.Program], samples: dict[str, int]) -> str:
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
                f"  static constexpr unsigned SAMPLES = {samples.get(name, engine.SAMPLE)};",
                f"  static vd score([[maybe_unused]] const vd* f) {{ return {cpp(node)}; }}", "};"]
        names.append(f"X({json.dumps(name)}, Rule{i})")
    return "\n".join(out) + f"\n#define NATIVE_RULES(X) {' '.join(names)}\n#define NATIVE_PROGRAMS(X) {' '.join(long)}\n"


def build(rules: dict[str, dsl.Node], directory: Path = engine.BUILD, samples: dict[str, int] | None = None) -> Path:
    """`samples`: residents per eviction of the rules that look at more than eight."""
    directory.mkdir(parents=True, exist_ok=True)
    h, text = directory / "native_rules.hpp", header(rules, samples or {})
    if not h.exists() or h.read_text() != text:
        h.write_text(text)
    subprocess.run(["make", "-s", "-C", str(ROOT), "native", f"BUILD={directory}"], check=True)
    return directory / "native"


# ------------------------------------------------------------------ measuring
def node_of(p: engine.Policy) -> dsl.Node | programs.Program | None:
    """The rule or program behind an engine policy; None if it is neither."""
    if p.kind == "program":
        return programs.from_args(p.args)
    return dsl.from_rpn(p.args.split("|")[1]) if p.kind == "rule" else None


def run(binary: Path, jobs: list[tuple], core: int, repeats: int) -> list[Timing]:
    """Jobs: trace, limit, warm-up, budget, seed, objects, fixed, policy."""
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as f:
        f.writelines("\t".join(map(str, j)) + "\n" for j in jobs)
    try:
        p = subprocess.run([str(binary), f.name, str(core), str(repeats)], capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    raw = binary.parent / f"native-timings-{int(time.time())}.tsv"  # nothing is lost if this or a later pass fails
    raw.write_text(p.stdout)
    if p.returncode:
        raise RuntimeError(f"{p.stderr.strip()}\nthe {len(p.stdout.splitlines())} timings before that are in {raw}")
    out = []
    for line in p.stdout.splitlines():
        t = line.split("\t")
        out.append(Timing(t[0], int(t[1]), t[2], t[3] == "1", int(t[4]), *map(float, t[5:11]), *map(int, t[11:15]), float(t[15])))
    return out


def measure(cells, policies: dict[str, engine.Policy], *, limit: int, repeats: int, core: int,
            directory: Path = engine.BUILD, fixed: tuple[str, ...] = ()) -> tuple[list[Timing], dict]:
    """Time every policy on every cell, and those in `fixed` once more with fixed tables. Also returns
    the simulator's misses, by (trace, budget, policy)."""
    rules = {n: node_of(p) for n, p in policies.items() if node_of(p)}
    unknown = set(policies) - set(rules) - set(COMPILED)
    if unknown:
        raise ValueError(f"no native version of {sorted(unknown)}")
    binary = build(rules, directory, {n: int(p.args.split("|")[0]) for n, p in policies.items() if p.kind == "rule"})
    jobs = [(c, n) for c in cells for n in policies]
    sim = engine.run([engine.Job(str(ROOT / c.path), policies[n], c.budget, c.warmup, limit, True, SEED) for c, n in jobs])
    expected = {(str(ROOT / c.path), c.budget, n): r.misses for (c, n), r in zip(jobs, sim)}
    job = lambda c, n, room, how: (ROOT / c.path, limit, c.warmup, c.budget, SEED, room, how, n)  # noqa: E731
    out = run(binary, [job(c, n, r.peak_objects + (r.peak_objects // 50 + 16 if n in INEXACT or policies[n].kind == "program" else 0), 0)
                       for (c, n), r in zip(jobs, sim)], core, repeats)
    if fixed:
        mean = {(t.trace, t.budget, t.policy): round(t.mean_objects) for t in out if t.repeat == 0}
        out += run(binary, [job(c, n, mean[str(ROOT / c.path), c.budget, n], 1) for c, n in jobs if n in fixed], core, 1)
    return out, expected


# ------------------------------------------------------------------ the tables
def fixed_table(d: dict, comparator: str) -> str:
    """Misses if the tables are paid in full, so that nothing ever exceeds the budget."""
    rows = [r for r in d["timings"] if r["fixed"]]
    at = {(r["policy"], r["trace"]): r for r in rows}
    traces_ = list(dict.fromkeys(r["trace"] for r in rows))
    known = json.loads(suites.MANIFEST.read_text())
    asked = {t: known[t]["stats"]["requests"] - known[t]["stats"]["prefix_requests"] if t in known else 1 for t in traces_}  # the pilot's patterns are equally long
    omr = lambda p, what: statistics.fmean(at[p, t][what] / asked[t] for t in traces_)  # noqa: E731
    out = []
    for p in dict.fromkeys(r["policy"] for r in rows):
        more = [at[p, t]["misses"] / at[p, t]["simulated_misses"] - 1 for t in traces_]
        against = lambda what: 100 * (omr(p, what) / omr(comparator, what) - 1)  # noqa: E731
        out.append([p, f"{100 * max(at[p, t]['peak_bytes'] / at[p, t]['budget'] for t in traces_):.1f}",
                    f"{100 * statistics.fmean(more):+.1f} [{100 * min(more):+.1f}, {100 * max(more):+.1f}]",
                    f"{against('misses'):+.1f}", f"{against('simulated_misses'):+.1f}",
                    f"{statistics.geometric_mean(at[p, t]['ns'] / at[comparator, t]['ns'] for t in traces_):.2f}"])
    return report.table(["policy", "largest use of the budget, %", "misses against the simulator, % [range over traces]",
                         "misses against the comparator, %", "the same in the simulator, %", "CPU time relative to the comparator, one repeat"], out)


def summary(d: dict, comparator: str) -> str:
    """CPU time, latency and memory by policy. Per trace the median over the repeats, then the mean over
    traces; ratios to the comparator are taken per trace and averaged geometrically. The range shows
    the same average for the single repeats."""
    rows = [r for r in d["timings"] if not r["fixed"]]
    traces_, repeats = list(dict.fromkeys(r["trace"] for r in rows)), sorted({r["repeat"] for r in rows})
    at = {(r["policy"], r["trace"], r["repeat"]): r for r in rows}

    def ratio(p: str, repeat=None) -> float:
        return report.cpu_ratio(rows, p, comparator, repeat)

    def typical(p: str, what: str) -> float:
        return statistics.fmean(statistics.median(at[p, t, k][what] for k in repeats) for t in traces_)
    out = []
    for p in sorted(dict.fromkeys(r["policy"] for r in rows), key=ratio):
        single = [ratio(p, k) for k in repeats]
        misses = max(abs(at[p, t, 0]["misses"] / at[p, t, 0]["simulated_misses"] - 1) for t in traces_)
        by_trace = [report.cpu_ratio([r for r in rows if r["trace"] == t], p, comparator) for t in traces_]
        out.append([f"**{p}**" if p.startswith("candidate") else p + (" *(comparator)*" if p == comparator else ""), f"{typical(p, 'ns'):.0f}",
                    f"{ratio(p):.2f} [{min(single):.2f}, {max(single):.2f}]", f"{min(by_trace):.2f} to {max(by_trace):.2f}",
                    *(f"{typical(p, q):.0f}" for q in ("p50", "p99", "p999")),
                    f"{statistics.fmean(at[p, t, 0]['table_bytes'] / at[p, t, 0]['objects'] for t in traces_):.0f}",
                    f"{100 * max(at[p, t, 0]['peak_bytes'] / at[p, t, 0]['budget'] for t in traces_):.0f}", f"{100 * misses:.2f}"])
    return report.table(["policy", "CPU ns per request", "relative to the comparator [range of repeats]", "single traces", "median latency, ns", "99th percentile", "99.9th",
                         "bytes of metadata per object", "largest use of the budget, %", "largest difference from the simulator's misses, %"], out)


def write_up(study: str, where: str, stored: Path, comparator: str) -> None:
    d = json.loads(stored.read_text())
    repeats, traces_ = (len({r[k] for r in d["timings"]}) for k in ("repeat", "trace"))
    text = [f"# CPU time, latency and memory: {study}, {where.replace('-', ', ')}", "",
            f"Written by `{d.get('command', f'python -m rq2.native {study} --split {where}')}`. {d['cpu']}, one pinned core,",
            f"{repeats} repeats in changing order, {traces_} traces at their middle memory budget. Payload is neither stored nor copied.",
            "Latency includes the time stamp itself, about 20 ns. The relative CPU time is taken per trace and averaged geometrically, so it",
            "is not the quotient of the two averages in the first column.", "", summary(d, comparator), "",
            "The tables have room for the largest number of objects that is ever resident, while the budget only pays for the objects",
            "resident now. So a cache can hold more than its budget. In the next table it cannot: its tables have room for the mean number",
            "of objects, are paid in full from the start, and the payload gets the rest. Misses against the comparator: quotient of the mean",
            "miss ratios.", "", fixed_table(d, comparator), ""]
    stored.with_suffix(".md").write_text("\n".join(text))
    print("\n".join(text))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study", choices=sorted(select.STUDIES))
    ap.add_argument("--split", default="test")
    ap.add_argument("--source", default="twitter", help="another source of the split, which the plan does not ask for: cloudphysics")
    ap.add_argument("--variants", action="store_true", help="only candidate, comparator, and the control (extension) or the candidate on more residents (main study)")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--core", type=int, default=(os.cpu_count() or 1) - 1)
    ap.add_argument("--tables-only", action="store_true", help="write the tables again from the stored timings")
    a = ap.parse_args()
    frozen = json.loads(select.frozen_path(a.study).read_text())
    where = a.split + (f"-{a.source}" if a.source != "twitter" else "") + ("-variants" if a.variants else "")
    out = ROOT / "results" / a.study / f"native-{where}.json"
    if a.tables_only:
        return write_up(a.study, where, out, frozen["comparator"]["name"])
    engine.build()
    s = suites.pilot(a.split) if a.study == "pilot" else suites.twitter(a.split) if a.source == "twitter" else suites.split(a.split, (a.source,))
    by_trace: dict[str, list] = {}
    for c in s.cells:
        by_trace.setdefault(c.trace, []).append(c)
    cells = [v[len(v) // 2] for v in by_trace.values()]  # the middle memory budget
    if a.study == "pilot":  # one seed per pattern: these replays take milliseconds
        cells = list({c.source: c for c in cells}.values())
    named = {p.name: p for p in select.ESTABLISHED}
    policies = {"candidate": select.STUDIES[a.study].policy(frozen["candidate"]["rule"])}
    if a.variants:
        if a.study == "extension":
            grid = json.loads(tuned.path("extension").read_text())["families"][CONTROL]["winner"]
            policies["control"] = engine.Policy("control", grid["kind"], grid["args"])
        else:
            policies |= {f"candidate on {k} residents": engine.rule(frozen["candidate"]["rule"], k=k) for k in MORE}
    else:
        if a.study == "extension":
            main_study = json.loads(select.frozen_path("development").read_text())
            policies["candidate of the main study"] = engine.rule(main_study["candidate"]["rule"])
        policies |= {n: named[n] for n in (*COMPILED, "Sampled LRU", "LRU-SP")}
    policies.setdefault(frozen["comparator"]["name"], named[frozen["comparator"]["name"]])
    fixed = tuple(policies) if a.variants else ("candidate", frozen["comparator"]["name"])
    timings, expected = measure(cells, policies, limit=s.limit, repeats=a.repeats, core=a.core, fixed=fixed)
    names = {str(ROOT / c.path): c.trace for c in cells}
    rows = [{**dataclasses.asdict(t), "trace": names[t.trace], "simulated_misses": expected[t.trace, t.budget, t.policy]}
            for t in timings]
    cpu = next((x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")), platform.processor())
    extra = "" if where == a.split else ', "command": %s' % json.dumps(
        f"python -m rq2.native {a.study} --split {a.split}" + (f" --source {a.source}" if a.source != "twitter" else "") + (" --variants" if a.variants else ""))
    out.write_text('{"cpu": %s, "candidate": %s%s, "timings": [\n%s\n]}\n' % (
        json.dumps(cpu), json.dumps(frozen["candidate"]["rule"]), extra, ",\n".join(map(json.dumps, rows))))
    write_up(a.study, where, out, frozen["comparator"]["name"])


if __name__ == "__main__":
    main()
