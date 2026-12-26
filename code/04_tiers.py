"""Per-tier ablation companion block (exp4_ablation_tiers.csv).

Runs the canonical 90-configuration ablation grid (3 families x 2 rates x
5 PAKS variants x 3 seeds, one_charge=False) through code/01_clean.py. Every
run records per-tier joint-SLO attainment (tier0_slo_pct, tier1_slo_pct,
tier2_slo_pct) and the Jain fairness index (fair_jain); Table 9 caption
tier/Jain changes are computed from these columns (also present in
exp4_ablation.csv, which holds identical values).

Writes to code/results/ and mirrors to data/processed/exp4_ablation_tiers.csv.

Usage:
  python code/04_tiers.py

"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Run the per-tier ablation companion block (exp4_ablation_tiers).")
    parser.add_argument("--blocks", default="exp4_ablation_tiers",
                        help="Comma-separated canonical block names to run (default: %(default)s).")
    args = parser.parse_args()
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
