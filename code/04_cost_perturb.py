"""Calibration sensitivity: perturb the cost model by +-20% (Table 12).

Perturbs prefill_rate and decode times of both GPU profiles (Table 5 calibration
constants) with rp/dec = 1.20/0.80 ("fast") and 0.80/1.20 ("slow") at chat 40,
rag 20 and longctx 7 req/s for four policies (paks, vllm, sarathi, preble) x
3 seeds = 72 runs, under shared-cache borrowing accounting (one_charge=True).

Uses the canonical exp7_sens block in code/01_run_grid.py so the generated
data/processed/exp7_sens.csv matches Table 12. Writes to code/results/ and
mirrors to data/processed/.

Usage:
  python code/04_cost_perturb.py

"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Run the Table 12 cost-model perturbation sweep.")
    parser.add_argument("--blocks", default="exp7_sens",
                        help="Comma-separated canonical block names to run (default: %(default)s).")
    args = parser.parse_args()
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
