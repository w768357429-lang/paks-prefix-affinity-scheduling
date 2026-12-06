"""Tier-aware re-run of the ablation grid (exp4).

exp4_ablation.csv was produced before tenant tiers were added to the simulator,
so it carries no per-tier attainment. This script replays the identical grid
(3 mixes x 2 loads x 5 policies x 3 seeds = 90 runs) with the current simulator
and writes a separate file so the original table stays comparable.

Usage: python exp9_ablation_tiers.py
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from run_experiments import SEEDS, RATES, ABLATIONS, run_grid


def exp_ablation_tiers():
    cfgs = [dict(mix=m, rate=rate, policy=p, seed=s, cluster="hetero_4_4")
            for m in ["chat", "rag", "longctx"]
            for rate in [RATES[m][1], RATES[m][3]]
            for p in ABLATIONS for s in SEEDS]
    return run_grid(cfgs, "exp4_ablation_tiers.csv")


if __name__ == "__main__":
    rows = exp_ablation_tiers()
    print(f"wrote {len(rows)} rows -> results/exp4_ablation_tiers.csv")
