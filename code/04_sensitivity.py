"""Parameter-sensitivity sweep over routing band width and device batch cap (exp11).

Delegates to the canonical exp11_param_sens block in code/01_run_grid.py
(126 runs, one_charge=False), which covers:
  A. block="band": band_rel in {0.02, 0.05, 0.1, 0.3, 0.8, inf} (band_abs=0.005)
     on chat 40, rag 20, longctx 7 and batch 30 req/s with policy=paks.
  B. block="bmax": max_batch of both GPU profiles scaled by {0.75, 1.0, 1.25}
     on chat 40 req/s for all six policies.

The bmax block gives the Section 5 inline value: scaling the batch cap by
0.75 and 1.25 moves PAKS chat attainment between 79.5% and 79.7%.

Writes to code/results/ and mirrors to data/processed/exp11_param_sens.csv.

Usage:
  python code/04_sensitivity.py

"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Run the canonical parameter-sensitivity block (exp11_param_sens).")
    parser.add_argument("--blocks", default="exp11_param_sens",
                        help="Comma-separated canonical block names to run (default: %(default)s).")
    args = parser.parse_args()
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
