"""01_clean.py - raw -> processed.

"Raw" for this study is the workload specification (family parameters, Zipf
exponent, prefix scale, arrival rates, seeds) in code/paks/workload.py; there is
no external raw file for the synthetic families. This step runs 01_run_grid.py and
mirrors the CSV blocks it produced into data/processed/, so the aggregation,
analysis and figure steps read from the standard layout.

Blocks skipped in a given run (for example exp8_trace when public traces are not
installed, or blocks excluded via --blocks) do not overwrite the corresponding
CSV already in data/processed/.

Usage:
    python code/01_clean.py [--blocks exp5_burst,exp1_mem]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
PROC = os.path.normpath(os.path.join(HERE, "..", "data", "processed"))


def main():
    parser = argparse.ArgumentParser(description="Run grids and mirror generated CSVs to data/processed/.")
    parser.add_argument("--blocks", default=None,
                        help="Comma-separated CSV names (or stems) to run and mirror. Default: all blocks.")
    args = parser.parse_args()

    cmd = [sys.executable, os.path.join(HERE, "01_run_grid.py")]
    if args.blocks:
        cmd += ["--blocks", args.blocks]
    subprocess.check_call(cmd)

    os.makedirs(PROC, exist_ok=True)
    selected = None
    if args.blocks:
        wanted = {s.strip() for s in args.blocks.split(",") if s.strip()}
        selected = {s if s.endswith(".csv") else s + ".csv" for s in wanted}

    copied = []
    for name in sorted(os.listdir(RES)):
        if name.endswith(".csv") and (selected is None or name in selected):
            shutil.copy2(os.path.join(RES, name), os.path.join(PROC, name))
            copied.append(name)
    print(f"data/processed updated from {len(copied)} generated CSV(s): {', '.join(copied)}", flush=True)


if __name__ == "__main__":
    main()
