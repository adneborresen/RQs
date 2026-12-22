"""Run every experiment and write the tables in outputs/."""
from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import experiments as ex
from . import uncertainty as un
from .fetch import ROOT
from .hypotheses import summary, verdicts
from .illustration import Group, break_even_reduction, gap_change, mean_gain
from .setup import load_config, make_world

OUT = ROOT / "outputs"
WORKERS = 4


def illustration() -> pd.DataFrame:
    """The hand-checkable example from the research plan: 18 years at 4% real, 60% against 90% receipt."""
    low, high = Group(0.6), Group(0.9)
    cut = break_even_reduction(0.9, 0.6)
    return pd.DataFrame([
        ("mean gain, 60% receive $1,000", mean_gain(low)), ("mean gain, 90% receive $1,000", mean_gain(high)),
        ("change in the gap", gap_change(high, low)), ("cut in other saving per recipient that restores the gap", cut),
        ("change in the gap after that cut", gap_change(Group(0.9, reduction=cut), low)),
        ("change in the gap when everyone receives $1,000", gap_change(Group(1), Group(1)))], columns=["quantity", "dollars"])


def _reach(cfg):
    by_fifth, rows, delay = ex.experiment_reach(cfg, w := make_world(cfg))
    return {"combinations": ex.combinations(cfg, w), "reach_by_fifth": by_fifth, "reach_summary": rows, "reach_cost_of_delay": delay, "value_by_deposit_age": ex.value_by_deposit_age(w, un.draw_paths(cfg)),
            "payments": ex.payments(cfg), "child_distribution": ex.child_distribution(cfg, w), "illustration": illustration()}


def _saving(cfg):
    by_fifth, rows = ex.experiment_saving(cfg, w := make_world(cfg))
    return {"saving_by_fifth": by_fifth, "saving_summary": rows, "saving_sources": ex.experiment_sources(w), "saving_patterns": ex.private_money(cfg, w), "levers": ex.levers(cfg, w),
            "unseen_cuts": ex.unseen_cuts(cfg, w), "saving_first_coding": pd.DataFrame({"scenario": ["contributions education, all moved"], "gap_change": [ex.moved_as_first_coded(cfg, w)]})}


def _designs(cfg):
    by_fifth, rows = ex.experiment_designs(cfg, w := make_world(cfg))
    return {"designs_by_fifth": by_fifth, "designs_summary": rows, "designs_patterns": ex.design_patterns(cfg, w)}


def _break_even(cfg):
    return {"break_even": ex.break_even_curves(cfg, w := make_world(cfg)), "break_even_limits": ex.break_even_limits(cfg, w)}


def _grid(cfg):
    return {"saving_grid": ex.saving_grid(cfg, make_world(cfg))}


def _robustness(cfg):
    return {"robustness": un.robustness(cfg)}


def _redraws(cfg):
    return {"redraws": un.redraws(cfg)}


STEPS = (_grid, _break_even, _redraws, _robustness, _designs, _reach, _saving)


def run_all(log=print) -> dict[str, pd.DataFrame]:
    """All tables by file name. Independent jobs share one pool; each uses its own fixed seed."""
    cfg, tables, start = load_config(), {}, time.perf_counter()
    done = lambda what: log(f"{time.perf_counter() - start:6.1f} s  {what}")
    repeats = cfg["sensitivity"]["repeats"]
    designs = {"sensitivity": un.sobol_design(cfg)} | {name: un.sobol_design(cfg, repeats["base_samples"], **settings) for name, settings in repeats["runs"].items()}
    with ProcessPoolExecutor(WORKERS) as pool:
        steps = [pool.submit(step, cfg) for step in STEPS]
        checks = [pool.submit(un.grid_check, cfg, name) for name in un.GRID_CHECKS]
        markets = [pool.submit(un.experiment_markets, cfg, setting) for setting in un.MARKET_SETTINGS]
        chunks = {name: [pool.submit(un.evaluate_rows, cfg, d.names, part, d.money_follows_accounts) for part in np.array_split(d.rows, 32)] for name, d in designs.items()}
        for f in steps:
            tables |= f.result()
        tables["grid_checks"] = pd.concat([f.result() for f in checks])
        done("experiments 1-3, break-even boundary, scenario grid and robustness runs")
        summaries, by_fifth = zip(*(f.result() for f in markets))
        tables["market_summary"], tables["market_by_fifth"] = pd.concat(summaries), by_fifth[0]
        done(f"{cfg['simulation']['market_paths']:,} market paths under {len(markets)} market models")
        for name, d in designs.items():
            tables[f"{name}_indices"], space = un.sobol_indices(cfg, d, np.concatenate([c.result() for c in chunks[name]]))
            if name == "sensitivity":
                tables["sensitivity_space"] = space
            done(f"{name.replace('_', ' ')}: {len(d.rows):,} model runs")
    tables["hypotheses"] = verdicts(tables)
    tables["hypotheses_summary"] = summary(tables["hypotheses"])
    return tables


def write(tables: dict[str, pd.DataFrame], out: Path = OUT) -> None:
    out.mkdir(exist_ok=True)
    for name, d in tables.items():
        d.to_csv(out / f"{name}.csv", index=False, float_format="%.6g")


def read(out: Path = OUT) -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_csv(p) for p in sorted(out.glob("*.csv"))}
