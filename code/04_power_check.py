"""Powered check on the closest comparison: PAKS vs the affinity router.

Adds seeds 3..19 to the exp1 grid for the two policies that differ by the
smallest margin, so that the capacity difference can be reported with a seed
interval instead of an n=3 point estimate. Nothing else is re-run; the registered
protocol (mean over seeds, seed interval, no hypothesis test) is unchanged.

Uses one_charge=False (same accounting mode as exp1_load.csv).
Writes code/results/exp12_power_check.csv (680 runs: 20 mix/rate points x 2 policies x 17 seeds).
Combine with seeds 0..2 of data/processed/exp1_load.csv (policy in {paks, preble})
for a 20-seed paired analysis.
"""
from __future__ import annotations

import csv
import os

from paks import A100, A10, Simulator, Worker, make_requests

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
RATES = {"chat": [20, 30, 40, 50, 60], "rag": [8, 12, 16, 20, 24],
         "longctx": [3, 5, 7, 9, 11], "batch": [10, 20, 30, 40, 50]}
POLS = ["paks", "preble"]
SEEDS = list(range(3, 20))          # exp1 already covers 0, 1, 2


def run(cfg):
    ws = [Worker(i, g) for i, g in enumerate([A100] * 4 + [A10] * 4)]
    n = 1400
    reqs = make_requests(n, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"],
                         zipf_a=1.1, prefix_scale=1.0)
    warm = reqs[min(n - 1, int(0.15 * n))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm,
                    band_rel=0.8, affinity_rel=0.5, affinity_abs=0.05, one_charge=False)
    out = dict(cfg)
    out["cluster"] = "hetero_4_4"
    out.update(sim.run())
    return out


def main():
    os.makedirs(RES, exist_ok=True)
    cfgs = [dict(mix=m, rate=r, policy=p, seed=s)
            for m in RATES for r in RATES[m] for p in POLS for s in SEEDS]
    rows = []
    for i, c in enumerate(cfgs, 1):
        rows.append(run(c))
        if i % 100 == 0:
            print(f"{i}/{len(cfgs)}", flush=True)
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(RES, "exp12_power_check.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    print(f"wrote exp12_power_check.csv ({len(rows)} runs)")


if __name__ == "__main__":
    main()
