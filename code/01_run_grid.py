"""Run the synthetic and trace experiment grids behind the manuscript results.

Writes one per-run CSV per experiment block to code/results/ (intermediate output;
code/01_clean.py mirrors them into data/processed/). Each run simulates 1,400 requests
on the specified 8-GPU pool with fixed seeds.

KV-cache accounting:
  * `one_charge=False` (per-request reservation): main load (`exp1_load`), cluster
    heterogeneity (`exp2_hetero`), prefix popularity (`exp3_prefix`), component
    ablation (`exp4_ablation`, `exp4_ablation_tiers`), static chunk sweep
    (`chunk_sweep_seeds`), Figure 7 routing band sweep (`exp6_band`),
    parameter sweep (`exp11_param_sens`) and trace replay
    (`exp8_trace`, when public traces are available).
  * `one_charge=True` (shared-cache borrowing, cached blocks charged once per
    worker, see the Table 3 caption): memory-occupancy load grid (`exp1_mem`),
    Table 11 routing band sweep (`exp6_band_mem`), cost-model perturbation (`exp7_sens`),
    bursty-arrival grids (`exp5_burst`, `exp10_burst_chunk`, which call
    `bursty_arrivals(..., spike=4.0)` for an MMPP arrival process) and the
    2x2x2 router x admission x chunk factorial (`exp13_factorial`).

Usage:
    python code/01_run_grid.py                     # run all blocks
    python code/01_run_grid.py --blocks exp5_burst,exp1_mem

Public traces are optional and never redistributed here. Put the three files listed
in data/raw/README.md into data/raw/traces/ (or set PAKS_TRACES_DIR to their directory).
When traces are absent, exp8_trace is skipped and an existing archived
data/processed/exp8_trace.csv is left untouched.
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from dataclasses import replace

from paks import A100, A10, GPUProfile, Simulator, Worker, make_requests
from paks.workload import bursty_arrivals, make_requests_from_trace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(HERE, ".."))
RES = os.path.join(HERE, "results")

_TRACE_CANDIDATES = [
    os.path.join(REPO_ROOT, "data", "raw", "traces"),
    os.path.join(REPO_ROOT, "data", "traces"),
]
if os.environ.get("PAKS_TRACES_DIR"):
    TRACES = os.path.abspath(os.environ["PAKS_TRACES_DIR"])
else:
    TRACES = next((p for p in _TRACE_CANDIDATES if os.path.isdir(p)), _TRACE_CANDIDATES[0])

TRACE_FILES = (
    "AzureLLMInferenceTrace_conv.csv",
    "AzureLLMInferenceTrace_code.csv",
    "BurstGPT_1.csv",
)

SEEDS = [0, 1, 2]
NREQ = 1400
POLICIES = ["vllm", "sjf", "sarathi", "slasched", "preble", "paks"]
ABLATIONS = ["paks", "paks_noprefix", "paks_nocache", "paks_nochunk", "paks_nolaxity"]
PREBLE_REL, PREBLE_ABS = 0.5, 0.05  # latency threshold on prefix-affinity routing
BURST_SPIKE = 4.0

RATES = {
    "chat": [20, 30, 40, 50, 60],
    "rag": [8, 12, 16, 20, 24],
    "longctx": [3, 5, 7, 9, 11],
    "batch": [10, 20, 30, 40, 50],
}
CLUSTERS = {
    "hetero_4_4": [A100] * 4 + [A10] * 4,
    "homog_a100": [A100] * 8,
    "homog_a10": [A10] * 8,
    "hetero_6_2": [A100] * 6 + [A10] * 2,
}
CLUSTER_SCALE = {"hetero_4_4": 1.0, "homog_a100": 1.7, "hetero_6_2": 1.35, "homog_a10": 0.5}

BANDS = [
    ("b0", 0.0, 0.0), ("b02", 0.02, 0.005), ("b05", 0.05, 0.005),
    ("b10", 0.10, 0.005), ("b30", 0.30, 0.005), ("b80", 0.80, 0.005),
    ("binf", 1e9, 0.0),
]
BAND_POINTS = [
    ("chat", 30), ("chat", 40), ("chat", 50),
    ("rag", 12), ("rag", 16), ("rag", 20),
    ("longctx", 5), ("longctx", 7), ("longctx", 9),
]
BURST_POINTS = [("chat", 20), ("rag", 12), ("longctx", 5)]

FACTORIAL_POINTS = [("chat", 30), ("chat", 40), ("chat", 50), ("rag", 16), ("rag", 20),
                    ("longctx", 9), ("batch", 20)]
FACTORIAL_CHUNKS = {"512": 512, "inf": 10 ** 9}
FACTORIAL_ROUTERS = ["band", "least"]
FACTORIAL_ADMITS = ["evict", "preempt"]


def scaled_profile(g: GPUProfile, rp: float, dec: float) -> GPUProfile:
    return GPUProfile(g.name, g.prefill_rate * rp, g.prefill_overhead,
                      g.dec_base * dec, g.dec_per_seq * dec, g.kv_capacity, g.max_batch)


def run_one(cfg, one_charge=False, burst=False, use_default_affinity=False,
            cluster="hetero_4_4", keep_cluster=False):
    gpus = CLUSTERS[cfg.get("cluster", cluster)]
    if cfg.get("pert"):
        pert = {"fast": dict(rp=1.20, dec=0.80), "slow": dict(rp=0.80, dec=1.20)}[cfg["pert"]]
        gpus = [scaled_profile(g, pert["rp"], pert["dec"]) for g in gpus]
    if cfg.get("bmax_scale") and float(cfg["bmax_scale"]) != 1.0:
        sc = float(cfg["bmax_scale"])
        gpus = [replace(g, max_batch=max(1, int(round(g.max_batch * sc)))) for g in gpus]
    ws = [Worker(i, g) for i, g in enumerate(gpus)]
    n = NREQ
    if cfg.get("trace"):
        reqs = make_requests_from_trace(TRACES, cfg["trace"], n=n, rate=cfg["rate"],
                                        start=500, seed=cfg["seed"])
    else:
        reqs = make_requests(n, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"],
                             zipf_a=cfg.get("zipf", 1.1),
                             prefix_scale=cfg.get("prefix_scale", 1.0))
    if burst:
        times = bursty_arrivals(n, cfg["rate"], seed=cfg["seed"], spike=BURST_SPIKE)
        for r, t in zip(reqs, times):
            r.arrival = float(t)
    warm = reqs[min(n - 1, int(0.15 * n))].arrival

    cval = cfg.get("chunk", 512)
    chunk_tokens = 10 ** 9 if cval in ("inf", float("inf")) else int(cval)
    sim_kw = dict(
        policy=cfg.get("policy", "paks"), seed=cfg["seed"], warmup=warm,
        chunk=chunk_tokens, band_rel=cfg.get("band_rel", 0.8),
        band_abs=cfg.get("band_abs", 0.005),
        router=cfg.get("router"), admit=cfg.get("admit"), one_charge=one_charge,
    )
    if not use_default_affinity:
        sim_kw["affinity_rel"] = cfg.get("affinity_rel", PREBLE_REL)
        sim_kw["affinity_abs"] = cfg.get("affinity_abs", PREBLE_ABS)
    sim = Simulator(ws, reqs, **sim_kw)
    m = dict(sim.run())
    out = dict(m)
    for k, v in cfg.items():
        if k == "cluster" and not keep_cluster:
            continue
        out[k] = v
    if keep_cluster and "cluster" not in out:
        out["cluster"] = cluster
    return out


def write_block(name, cfgs, one_charge=False, burst=False, use_default_affinity=False,
                cluster="hetero_4_4", keep_cluster=False):
    t0 = time.time()
    rows = [
        run_one(c, one_charge=one_charge, burst=burst,
                use_default_affinity=use_default_affinity,
                cluster=cluster, keep_cluster=keep_cluster)
        for c in cfgs
    ]
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(RES, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    dt = time.time() - t0
    print(f"wrote {name}: {len(rows)} runs ({dt:.1f} s, one_charge={one_charge})", flush=True)


def run_blocks(selected=None):
    """Run blocks whose CSV file name (or stem) is in `selected` (None = all)."""
    sel = None if selected is None else {s.strip() for s in selected if s.strip()}

    def wanted(name):
        return sel is None or name in sel or name[:-4] in sel

    t_start = time.time()
    os.makedirs(RES, exist_ok=True)

    if wanted("exp1_load.csv"):
        write_block("exp1_load.csv", [
            dict(mix=m, rate=r, policy=p, seed=s)
            for m in RATES for r in RATES[m] for p in POLICIES for s in SEEDS
        ], one_charge=False, keep_cluster=True)

    if wanted("exp1_mem.csv"):
        write_block("exp1_mem.csv", [
            dict(mix=m, rate=r, policy=p, seed=s)
            for m in RATES for r in RATES[m] for p in POLICIES for s in SEEDS
        ], one_charge=True)

    if wanted("exp2_hetero.csv"):
        base = {"chat": 30, "rag": 16, "longctx": 7, "batch": 25}
        write_block("exp2_hetero.csv", [
            dict(cluster=c, mix=m, rate=round(base[m] * CLUSTER_SCALE[c]), policy=p, seed=s)
            for m in base for c in CLUSTERS for p in POLICIES for s in SEEDS
        ], one_charge=False, keep_cluster=True)

    if wanted("exp3_prefix.csv"):
        write_block("exp3_prefix.csv", [
            dict(mix=m, rate=rate, policy=p, seed=s, zipf=z, prefix_scale=ps)
            for m, rate in (("chat", 30), ("rag", 16))
            for z in (0.0, 0.8, 1.1, 1.4) for ps in (0.5, 1.0, 2.0)
            for p in ("vllm", "slasched", "preble", "paks") for s in SEEDS
        ], one_charge=False)

    if wanted("exp4_ablation.csv") or wanted("exp4_ablation_tiers.csv"):
        abl_cfgs = [
            dict(mix=m, rate=r, policy=p, seed=s)
            for m in ("chat", "rag", "longctx")
            for r in (RATES[m][1], RATES[m][3])
            for p in ABLATIONS for s in SEEDS
        ]
        if wanted("exp4_ablation.csv"):
            write_block("exp4_ablation.csv", abl_cfgs, one_charge=False)
        if wanted("exp4_ablation_tiers.csv"):
            write_block("exp4_ablation_tiers.csv", abl_cfgs, one_charge=False)

    if wanted("exp5_burst.csv"):
        write_block("exp5_burst.csv", [
            dict(mix=m, rate=r, policy=p, seed=s)
            for m, r in BURST_POINTS for p in POLICIES for s in SEEDS
        ], one_charge=True, burst=True, use_default_affinity=True)

    if wanted("exp6_band.csv"):
        write_block("exp6_band.csv", [
            dict(mix=m, rate=r, policy="paks", seed=s, band=b, band_rel=rel, band_abs=ab)
            for b, rel, ab in BANDS for m, r in BAND_POINTS for s in SEEDS
        ], one_charge=False)

    if wanted("exp6_band_mem.csv"):
        write_block("exp6_band_mem.csv", [
            dict(mix=m, rate=r, policy="paks", seed=s, band=b, band_rel=rel, band_abs=ab)
            for b, rel, ab in BANDS for m, r in BAND_POINTS for s in SEEDS
        ], one_charge=True)

    if wanted("exp7_sens.csv"):
        write_block("exp7_sens.csv", [
            dict(mix=m, rate=r, policy=p, seed=s, pert=k)
            for k in ("fast", "slow")
            for m, r in (("chat", 40), ("rag", 20), ("longctx", 7))
            for p in ("paks", "vllm", "sarathi", "preble") for s in SEEDS
        ], one_charge=True)

    if wanted("exp8_trace.csv"):
        have_traces = all(os.path.exists(os.path.join(TRACES, f)) for f in TRACE_FILES)
        if have_traces:
            tr = {"azure_conv": [2, 4, 6], "azure_code": [1, 1.5, 2], "burstgpt": [7, 10, 13]}
            write_block("exp8_trace.csv", [
                dict(trace=t, rate=r, policy=p, seed=s)
                for t, rates in tr.items() for r in rates
                for p in POLICIES for s in SEEDS
            ], one_charge=False)
        else:
            missing = [f for f in TRACE_FILES if not os.path.exists(os.path.join(TRACES, f))]
            print("skip exp8_trace.csv: missing trace files %s in %s. "
                  "See data/raw/README.md; existing data/processed/exp8_trace.csv is kept as archived."
                  % (missing, TRACES), flush=True)

    if wanted("exp10_burst_chunk.csv"):
        write_block("exp10_burst_chunk.csv", [
            dict(mix=m, rate=r, policy=p, seed=s)
            for m, r in BURST_POINTS
            for p in ("paks", "paks_nochunk", "sarathi", "vllm") for s in SEEDS
        ], one_charge=True, burst=True, use_default_affinity=True)

    if wanted("chunk_sweep_seeds.csv"):
        write_block("chunk_sweep_seeds.csv", [
            dict(mix=m, rate=r, chunk=c, seed=s, policy="sarathi")
            for m, r in (("chat", 30), ("rag", 16), ("longctx", 7))
            for c in (128, 256, 512, 1024, 2048) for s in SEEDS
        ], one_charge=False, keep_cluster=True)

    if wanted("exp11_param_sens.csv"):
        band_cfgs = [
            dict(block="band", mix=m, rate=r, policy="paks", seed=s,
                 band_rel=b, bmax_scale=1.0, band_abs=0.005)
            for m, r in (("chat", 40), ("rag", 20), ("longctx", 7), ("batch", 30))
            for b in (0.02, 0.05, 0.1, 0.3, 0.8, float("inf")) for s in SEEDS
        ]
        cap_cfgs = [
            dict(block="bmax", mix="chat", rate=40, policy=p, seed=s,
                 band_rel=0.8, bmax_scale=sc, band_abs=0.005)
            for sc in (0.75, 1.0, 1.25) for p in POLICIES for s in SEEDS
        ]
        write_block("exp11_param_sens.csv", band_cfgs + cap_cfgs, one_charge=False)

    if wanted("exp13_factorial.csv"):
        write_block("exp13_factorial.csv", [
            dict(mix=m, rate=r, chunk=cname, router=router, admit=admit,
                 cell=f"{router}+{admit}", policy="paks", seed=s)
            for m, r in FACTORIAL_POINTS
            for cname in FACTORIAL_CHUNKS
            for router in FACTORIAL_ROUTERS
            for admit in FACTORIAL_ADMITS
            for s in SEEDS
        ], one_charge=True)

    print(f"Grid finished in {time.time() - t_start:.1f} s.", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Run PAKS experiment grids into code/results/.")
    parser.add_argument("--blocks", default=None,
                        help="Comma-separated CSV names (or stems) to run, e.g. exp5_burst,exp1_mem. Default: all blocks.")
    args = parser.parse_args()
    run_blocks(args.blocks.split(",") if args.blocks else None)


if __name__ == "__main__":
    main()
