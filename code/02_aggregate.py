"""Aggregate raw simulation output into the tables used in the paper."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get("PAKS_INPUT", os.path.join(ROOT, "results"))
OUT = os.path.join(ROOT, "agg")
os.makedirs(OUT, exist_ok=True)

POLICY_LABEL = {
    "vllm": "vLLM-style (FCFS, full prefill)",
    "sjf": "SJF",
    "sarathi": "Sarathi-style (FCFS, 512-chunk)",
    "slasched": "SLA-sched (LLF, 512-chunk)",
    "preble": "Affinity router (no gate, no KV admission)",
    "paks": "PAKS",
    "paks_noprefix": "PAKS w/o prefix affinity",
    "paks_nocache": "PAKS w/o prefix cache",
    "paks_nochunk": "PAKS w/o adaptive chunk",
    "paks_nolaxity": "PAKS w/o laxity ordering",
}

METRICS = ["joint_slo_pct", "ttft_slo_pct", "tpot_slo_pct", "goodput_rps",
           "throughput_tps", "ttft_p99_ms", "tpot_p99_ms", "cache_hit_pct",
           "preemptions", "mem_util_pct"]


def agg(path, keys):
    df = pd.read_csv(os.path.join(RES, path))
    g = df.groupby(keys)[METRICS].agg(["mean", "std"]).reset_index()
    g.columns = ["_".join([c for c in col if c]).strip("_") for col in g.columns]
    g.to_csv(os.path.join(OUT, path), index=False)
    return df, g


def capacity_at(df, policy, mix, target=90.0):
    """Arrival rate at which joint SLO attainment crosses `target`."""
    sub = (df[(df.policy == policy) & (df.mix == mix)]
           .groupby("rate")["joint_slo_pct"].mean().sort_index())
    if sub.empty:
        return float("nan")
    xs, ys = sub.index.values, sub.values
    if ys[0] < target:
        return 0.0
    for i in range(1, len(xs)):
        if ys[i] < target:
            x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
            return float(x0 + (y0 - target) * (x1 - x0) / (y0 - y1))
    return float(xs[-1])


if __name__ == "__main__":
    df1, g1 = agg("exp1_load.csv", ["mix", "rate", "policy"])
    df2, g2 = agg("exp2_hetero.csv", ["mix", "cluster", "policy"])
    df3, g3 = agg("exp3_prefix.csv", ["mix", "zipf", "prefix_scale", "policy"])
    df4, g4 = agg("exp4_ablation.csv", ["mix", "rate", "policy"])
    df5, g5 = agg("exp5_burst.csv", ["mix", "policy"])

    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", 400)

    print("\n=== capacity at 90% joint SLO (req/s) ===")
    rows = []
    for mix in df1["mix"].unique():
        for p in ["vllm", "sjf", "sarathi", "slasched", "preble", "paks"]:
            rows.append({"mix": mix, "policy": p,
                         "cap90": round(capacity_at(df1, p, mix), 2)})
    cap = pd.DataFrame(rows).pivot(index="mix", columns="policy", values="cap90")
    cap["paks_vs_vllm_%"] = 100 * (cap["paks"] / cap["vllm"] - 1)
    cap["paks_vs_preble_%"] = 100 * (cap["paks"] / cap["preble"] - 1)
    cap["paks_vs_best_baseline_%"] = 100 * (
        cap["paks"] / cap[["vllm", "sjf", "sarathi", "slasched", "preble"]].max(axis=1) - 1)
    print(cap.round(1).to_string())
    cap.to_csv(os.path.join(OUT, "capacity90.csv"))

    print("\n=== load sweep: joint SLO (%) ===")
    t = g1.pivot_table(index=["mix", "rate"], columns="policy",
                       values="joint_slo_pct_mean")
    print(t.round(1).to_string())

    print("\n=== load sweep: goodput (req/s) ===")
    t = g1.pivot_table(index=["mix", "rate"], columns="policy",
                       values="goodput_rps_mean")
    print(t.round(2).to_string())

    print("\n=== heterogeneity: joint SLO (%) ===")
    t = g2.pivot_table(index=["mix", "cluster"], columns="policy",
                       values="joint_slo_pct_mean")
    print(t.round(1).to_string())

    print("\n=== heterogeneity: goodput ===")
    t = g2.pivot_table(index=["mix", "cluster"], columns="policy",
                       values="goodput_rps_mean")
    print(t.round(2).to_string())

    print("\n=== prefix cache hit (%) vs skew ===")
    t = g3.pivot_table(index=["mix", "zipf", "prefix_scale"], columns="policy",
                       values="cache_hit_pct_mean")
    print(t.round(1).to_string())

    print("\n=== prefix: p99 TTFT (ms) ===")
    t = g3.pivot_table(index=["mix", "zipf", "prefix_scale"], columns="policy",
                       values="ttft_p99_ms_mean")
    print(t.round(0).to_string())

    print("\n=== ablation ===")
    t = g4.pivot_table(index=["mix", "rate"], columns="policy",
                       values="joint_slo_pct_mean")
    print(t.round(1).to_string())

    print("\n=== bursty ===")
    t = g5.pivot_table(index="mix", columns="policy", values="joint_slo_pct_mean")
    print(t.round(1).to_string())
    t2 = g5.pivot_table(index="mix", columns="policy", values="ttft_p99_ms_mean")
    print(t2.round(0).to_string())

