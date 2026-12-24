"""Can a small pool of remembered candidates replace a larger random sample?

    python scripts/pool.py

With 32 or 64 random objects per eviction the main study's rule beats GDSF, but the many memory accesses take too much CPU time
(docs/RESULTS.md). Redis keeps good candidates of earlier draws in a pool and compares them again. This script gives the
frozen rule such a pool (src/pool.hpp) and replays it on the search and validation clusters only.

Written after the tests. It decides nothing. Writes results/development/pool.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rq2 import dsl, engine, final, report, search, select  # noqa: E402

SIZES = [(8, 0), (12, 0), (16, 0), (32, 0), (64, 0), (4, 4), (4, 12), (8, 8), (8, 16), (8, 24), (16, 8), (16, 16)]  # new objects, remembered ones


def main() -> None:
    engine.build()
    rule = dsl.rpn(dsl.parse(final.load("development")["candidate"]["rule"]))
    policies = [engine.Policy(f"{new}+{kept}", "pooled", f"{new}|{kept}|{rule}") if kept else engine.Policy(f"{new}", "rule", f"{new}|{rule}") for new, kept in SIZES]
    columns = []
    for s in (search.SUITES["development"](1), select.STUDIES["development"].validation()):
        plain, empty, gdsf, *scores = s.measure([policies[0], engine.Policy("8+0", "pooled", f"8|0|{rule}"), engine.BASELINES["GDSF"], *policies])
        assert (plain.misses, plain.signature) == (empty.misses, empty.signature)  # an empty pool changes nothing
        columns.append([(x.omr, 1 - x.omr / gdsf.omr) for x in scores])
    rows = [[new, kept, *(cell for omr, gain in found for cell in (report.pct(omr), f"{100 * gain:+.1f}"))] for (new, kept), *found in zip(SIZES, *columns)]
    text = ["# A pool of remembered candidates", "",
            "Written by `python scripts/pool.py`, after the tests. The frozen rule of the main study with more random objects per eviction, and with a pool: the",
            "best objects that were compared but not evicted are compared again at the next eviction, with new scores. Object miss ratios in percent.", "",
            report.table(["new random objects per eviction", "remembered ones", "nine search clusters", "fewer misses than GDSF, %", "nine validation clusters", "fewer misses than GDSF, %"], rows, "rrrrrr"), "",
            "A pool helps little, and its size hardly matters: eight new and eight remembered objects are about as good as 12 to 16 new ones. The reason is",
            "arithmetic. With eight new objects per eviction, the cache has to evict one of every eight objects that it sees, pool or not.", ""]
    out = engine.ROOT / "results/development/pool.md"
    out.write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
