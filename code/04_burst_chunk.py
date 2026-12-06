"""Does the adaptive chunk rule earn its place under bursty arrivals?

The steady-state ablation (exp4) says the chunk rule is neutral, and the
tier-aware repeat (exp4_ablation_tiers) says it does not protect the strict
tenant either. The remaining hypothesis is that the rule's drain mode -- which
switches to a 1024-token chunk when the queue backs up -- pays off when arrivals
are bursty, which is what it was written for.

Grid: 3 families x 3 bursts at the exp5 load points, policies
paks / paks_nochunk / sarathi / vllm, 3 seeds = 36 runs.

Usage: python exp10_burst_chunk.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from run_experiments import SEEDS, run_grid


def exp_burst_chunk():
    cfgs = [dict(mix=m, rate=rate, policy=p, seed=s, cluster="hetero_4_4", burst=4.0)
            for m, rate in [("chat", 20), ("rag", 12), ("longctx", 5)]
            for p in ["paks", "paks_nochunk", "sarathi", "vllm"] for s in SEEDS]
    return run_grid(cfgs, "exp10_burst_chunk.csv")


if __name__ == "__main__":
    print(f"wrote {len(exp_burst_chunk())} rows -> results/exp10_burst_chunk.csv")
