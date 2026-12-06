"""Experiment driver for the PAKS evaluation.

Usage:
  python run_experiments.py probe     # capacity probe for each mix
  python run_experiments.py all       # full experiment set -> results/*.csv
"""
from __future__ import annotations

import csv
import itertools
import os
import sys
from multiprocessing import Pool

from paks import A100, A10, Simulator, Worker, bursty_arrivals, make_requests
from paks.sim import Request

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")

CLUSTERS = {
    "hetero_4_4": [A100] * 4 + [A10] * 4,
    "homog_a100": [A100] * 8,
    "homog_a10": [A10] * 8,
    "hetero_6_2": [A100] * 6 + [A10] * 2,
}


def build(cfg):
    ws = [Worker(i, g) for i, g in enumerate(CLUSTERS[cfg["cluster"]])]
    n = cfg.get("n", 1400)
    reqs = make_requests(n, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"],
                         zipf_a=cfg.get("zipf", 1.1),
                         prefix_scale=cfg.get("prefix_scale", 1.0))
    if cfg.get("burst"):
        times = bursty_arrivals(n, cfg["rate"], seed=cfg["seed"], spike=cfg["burst"])
        for r, t in zip(reqs, times):
            r.arrival = float(t)
    warm = reqs[min(len(reqs) - 1, int(0.15 * n))].arrival
    return Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm)


def job(cfg):
    m = build(cfg).run()
    row = dict(cfg)
    row.update(m)
    return row


def run_grid(cfgs, out_name, workers=10):
    os.makedirs(RES, exist_ok=True)
    with Pool(workers) as p:
        rows = p.map(job, cfgs, chunksize=2)
    path = os.path.join(RES, out_name)
    keys = sorted({k for r in rows for k in r})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    print(f"wrote {path} ({len(rows)} runs)")
    return rows


POLICIES = ["vllm", "sjf", "sarathi", "slasched", "paks"]
ABLATIONS = ["paks", "paks_noprefix", "paks_nocache", "paks_nochunk", "paks_nolaxity"]
SEEDS = [0, 1, 2]

RATES = {"chat": [20, 30, 40, 50, 60], "rag": [8, 12, 16, 20, 24],
         "longctx": [3, 5, 7, 9, 11], "batch": [10, 20, 30, 40, 50]}

# offered load is scaled to each cluster's compute so that every cluster is
# evaluated at a comparable utilisation (reference: 4xA100 + 4xA10)
CLUSTER_SCALE = {"hetero_4_4": 1.0, "homog_a100": 1.7, "hetero_6_2": 1.35,
                 "homog_a10": 0.5}


def exp_load():
    cfgs = [dict(mix=m, rate=r, policy=p, seed=s, cluster="hetero_4_4")
            for m in RATES for r in RATES[m] for p in POLICIES for s in SEEDS]
    return run_grid(cfgs, "exp1_load.csv")


def exp_hetero():
    base = {"chat": 30, "rag": 16, "longctx": 7, "batch": 25}
    cfgs = [dict(mix=m, rate=round(base[m] * CLUSTER_SCALE[c]), policy=p, seed=s, cluster=c)
            for m in base for c in CLUSTERS for p in POLICIES for s in SEEDS]
    return run_grid(cfgs, "exp2_hetero.csv")


def exp_prefix():
    cfgs = [dict(mix=m, rate=rate, policy=p, seed=s, cluster="hetero_4_4",
                 zipf=z, prefix_scale=ps)
            for m, rate in [("chat", 30), ("rag", 16)]
            for z in [0.0, 0.8, 1.1, 1.4]
            for ps in [0.5, 1.0, 2.0]
            for p in ["vllm", "slasched", "paks"] for s in SEEDS]
    return run_grid(cfgs, "exp3_prefix.csv")


def exp_ablation():
    cfgs = [dict(mix=m, rate=rate, policy=p, seed=s, cluster="hetero_4_4")
            for m in ["chat", "rag", "longctx"] for rate in [RATES[m][1], RATES[m][3]]
            for p in ABLATIONS for s in SEEDS]
    return run_grid(cfgs, "exp4_ablation.csv")


def exp_burst():
    cfgs = [dict(mix=m, rate=rate, policy=p, seed=s, cluster="hetero_4_4", burst=4.0)
            for m, rate in [("chat", 20), ("rag", 12), ("longctx", 5)]
            for p in POLICIES for s in SEEDS]
    return run_grid(cfgs, "exp5_burst.csv")


def exp_probe():
    for mix, rates in RATES.items():
        for r in rates:
            for p in ["vllm", "paks"]:
                m = job(dict(mix=mix, rate=r, policy=p, seed=0, cluster="hetero_4_4"))
                print(f"{mix:8s} r={r:3d} {p:6s} joint={m['joint_slo_pct']:5.1f}% "
                      f"ttft99={m['ttft_p99_ms']:7.0f} tpot99={m['tpot_p99_ms']:6.1f} "
                      f"mem={m['mem_util_pct']:5.1f}% preempt={m['preemptions']:5.0f} "
                      f"cache={m['cache_hit_pct']:5.1f}%")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "probe":
        exp_probe()
    else:
        exp_load()
        exp_hetero()
        exp_prefix()
        exp_ablation()
        exp_burst()
