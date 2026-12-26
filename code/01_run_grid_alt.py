"""Compatibility grid entry point (superseded by code/01_run_grid.py).

Kept for users of the earlier script name; delegates to the canonical grid
definitions in code/01_clean.py and code/01_run_grid.py so it cannot produce
outdated grid shapes or policy lists.

Modes:
  all    (default) Run canonical load, heterogeneity, prefix, ablation and burst
                   blocks into code/results/ and mirror them to data/processed/.
  probe            Quick interactive probe of PAKS vs vLLM joint-SLO attainment
                   across all four workload families and their rate ladders
                   (40 runs, writes no CSV files).

Usage:
  python code/01_run_grid_alt.py                 # canonical 5-block grid
  python code/01_run_grid_alt.py all --blocks exp5_burst
  python code/01_run_grid_alt.py probe
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

DEFAULT_BLOCKS = "exp1_load,exp2_hetero,exp3_prefix,exp4_ablation,exp5_burst"


def run_probe():
    from paks import Simulator, Worker, make_requests  # noqa: F401

    spec = importlib.util.spec_from_file_location("paks_grid_driver", os.path.join(HERE, "01_run_grid.py"))
    grid = importlib.util.module_from_spec(spec)
    sys.modules["paks_grid_driver"] = grid
    spec.loader.exec_module(grid)

    rates = {"chat": [20, 30, 40, 50, 60], "rag": [8, 12, 16, 20, 24],
             "longctx": [3, 5, 7, 9, 11], "batch": [10, 20, 30, 40, 50]}
    for mix in ("chat", "rag", "longctx", "batch"):
        for r in rates[mix]:
            vals = {}
            for p in ("vllm", "paks"):
                m = grid.run_one(dict(mix=mix, rate=r, policy=p, seed=0), one_charge=False, keep_cluster=False)
                vals[p] = m
            a, b = vals["vllm"], vals["paks"]
            print(f"{mix:8s} r={r:5.1f} joint: vllm={a['joint_slo_pct']:5.1f}% paks={b['joint_slo_pct']:5.1f}% | "
                  f"ttft99(paks)={b['ttft_p99_ms']:7.0f} ms tpot99(paks)={b['tpot_p99_ms']:6.1f} ms "
                  f"mem_peak(paks)={b['mem_peak_pct']:5.1f}%", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Compatibility wrapper around code/01_clean.py and 01_run_grid.py.")
    parser.add_argument("mode", nargs="?", default="all", choices=("all", "probe"),
                        help="Grid mode: 'all' (default) or quick 'probe'.")
    parser.add_argument("--blocks", default=DEFAULT_BLOCKS,
                        help="Comma-separated canonical block names for mode=all (default: %(default)s).")
    args = parser.parse_args()

    if args.mode == "probe":
        run_probe()
        return
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
