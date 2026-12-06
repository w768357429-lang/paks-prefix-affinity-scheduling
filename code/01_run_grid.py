"""Full re-run with the retuned gate (band_rel = 0.8 by default) and a sixth
policy: `preble`, a cache-affinity router on a vLLM-style engine (no band gate,
no KV-aware admission, single-pass prefill, arrival order).

One serial driver, because the sandbox blocks the named pipes multiprocessing
needs on Windows. Grids mirror the original scripts exactly (same seeds, rates,
clusters, Zipf and prefix-scale sets) so that every table in the paper maps 1:1
onto the regenerated CSVs.

Writes to results/ under the original file names:
  exp1_load, exp2_hetero, exp3_prefix, exp4_ablation, exp5_burst,
  exp6_band, exp7_sens, exp8_trace, exp4_ablation_tiers, exp10_burst_chunk,
  chunk_sweep_seeds, exp11_param_sens
"""
from __future__ import annotations

import csv
import os

from paks import A100, A10, Simulator, Worker, make_requests
from paks.workload import make_requests_from_trace

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
_TRACE_CANDIDATES = [os.path.join(ROOT, "..", "data", "raw", "traces"),
                     os.path.join(ROOT, "..", "data", "traces")]
TRACES = next((p for p in _TRACE_CANDIDATES if os.path.isdir(p)), _TRACE_CANDIDATES[-1])
HAVE_TRACES = all(os.path.exists(os.path.join(TRACES, f)) for f in
                  ("AzureLLMInferenceTrace_conv.csv", "AzureLLMInferenceTrace_code.csv"))

SEEDS = [0, 1, 2]
CLUSTERS = {
    "hetero_4_4": [A100] * 4 + [A10] * 4,
    "homog_a100": [A100] * 8,
    "homog_a10": [A10] * 8,
    "hetero_6_2": [A100] * 6 + [A10] * 2,
}
POLICIES = ["vllm", "sjf", "sarathi", "slasched", "preble", "paks"]
ABLATIONS = ["paks", "paks_noprefix", "paks_nocache", "paks_nochunk", "paks_nolaxity"]
PREBLE_REL, PREBLE_ABS = 0.5, 0.05  # threshold on the load penalty for a hit

RATES = {"chat": [20, 30, 40, 50, 60], "rag": [8, 12, 16, 20, 24],
         "longctx": [3, 5, 7, 9, 11], "batch": [10, 20, 30, 40, 50]}
CLUSTER_SCALE = {"hetero_4_4": 1.0, "homog_a100": 1.7, "hetero_6_2": 1.35, "homog_a10": 0.5}


def run_one(cfg):
    gpus = CLUSTERS[cfg["cluster"]] if "cluster" in cfg else [A100] * 4 + [A10] * 4
    if cfg.get("pert"):
        from paks import GPUProfile
        pert = {"fast": dict(rp=1.20, dec=0.80), "slow": dict(rp=0.80, dec=1.20)}[cfg["pert"]]
        def sc(g):
            return GPUProfile(g.name, g.prefill_rate * pert["rp"], g.prefill_overhead,
                              g.dec_base * pert["dec"], g.dec_per_seq * pert["dec"],
                              g.kv_capacity, g.max_batch)
        gpus = [sc(g) for g in gpus]
    if cfg.get("bmax_scale") and float(cfg["bmax_scale"]) != 1.0:
        from dataclasses import replace
        sc = float(cfg["bmax_scale"])
        gpus = [replace(g, max_batch=max(1, int(round(g.max_batch * sc)))) for g in gpus]
    ws = [Worker(i, g) for i, g in enumerate(gpus)]
    n = 1400
    if cfg.get("trace"):
        reqs = make_requests_from_trace(TRACES, cfg["trace"], n=n, rate=cfg["rate"],
                                        start=500, seed=cfg["seed"])
    else:
        reqs = make_requests(n, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"],
                             zipf_a=cfg.get("zipf", 1.1),
                             prefix_scale=cfg.get("prefix_scale", 1.0))
    warm = reqs[min(n - 1, int(0.15 * n))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm,
                    chunk=int(cfg.get("chunk", 512)),
                    band_rel=cfg.get("band_rel", 0.8), band_abs=cfg.get("band_abs", 0.005),
                    affinity_rel=PREBLE_REL, affinity_abs=PREBLE_ABS)
    out = dict(cfg)
    out.update(sim.run())
    # only the cluster-shape block keeps its cluster label; the other blocks
    # are all on the reference 4+4 pool, which keeps their CSV schema stable
    if not cfg.get("keep_cluster"):
        out.pop("cluster", None)
    return out


def write(name, cfgs, keep_cluster=False):
    for c in cfgs:
        c["keep_cluster"] = keep_cluster
    rows = [run_one(c) for c in cfgs]
    keys = sorted({k for r in rows for k in r})
    with open(os.path.join(RES, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    print(f"{name}: {len(rows)} runs", flush=True)


def main():
    os.makedirs(RES, exist_ok=True)
    # 1) primary: load grid
    write("exp1_load.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s)
                            for m in RATES for r in RATES[m] for p in POLICIES for s in SEEDS])
    # 2) primary: cluster shapes
    base = {"chat": 30, "rag": 16, "longctx": 7, "batch": 25}
    write("exp2_hetero.csv", [dict(cluster=c, mix=m, rate=round(base[m] * CLUSTER_SCALE[c]),
                                   policy=p, seed=s)
                              for m in base for c in CLUSTERS for p in POLICIES for s in SEEDS],
          keep_cluster=True)
    # 3) primary: prefix popularity
    write("exp3_prefix.csv", [dict(cluster="hetero_4_4", mix=m, rate=rate, policy=p, seed=s,
                                   zipf=z, prefix_scale=ps)
                              for m, rate in (("chat", 30), ("rag", 16))
                              for z in (0.0, 0.8, 1.1, 1.4) for ps in (0.5, 1.0, 2.0)
                              for p in ("vllm", "slasched", "preble", "paks") for s in SEEDS])
    # 4) primary: ablation (two operating points per family)
    write("exp4_ablation.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s)
                                for m in ("chat", "rag", "longctx")
                                for r in (RATES[m][1], RATES[m][3])
                                for p in ABLATIONS for s in SEEDS])
    # 5) primary: bursty arrivals
    write("exp5_burst.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s,
                                  burst=4.0)
                             for m, r in (("chat", 20), ("rag", 12), ("longctx", 5))
                             for p in POLICIES for s in SEEDS])
    # 6) band sweep (now includes the new default)
    bands = [("b0", 0.0, 0.0), ("b02", 0.02, 0.005), ("b05", 0.05, 0.005),
             ("b10", 0.10, 0.005), ("b30", 0.30, 0.005), ("b80", 0.80, 0.005),
             ("binf", 1e9, 0.0)]
    points = [("chat", 30), ("chat", 40), ("chat", 50), ("rag", 12), ("rag", 16),
              ("rag", 20), ("longctx", 5), ("longctx", 7), ("longctx", 9)]
    write("exp6_band.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy="paks", seed=s,
                                 band=b, band_rel=rel, band_abs=ab)
                            for b, rel, ab in bands for m, r in points for s in SEEDS])
    # 7) cost-model perturbation
    write("exp7_sens.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s, pert=k)
                            for k in ("fast", "slow")
                            for m, r in (("chat", 40), ("rag", 20), ("longctx", 7))
                            for p in ("paks", "vllm", "sarathi", "preble") for s in SEEDS])
    # 8) trace replay
    tr = {"azure_conv": [2, 4, 6], "azure_code": [1, 1.5, 2], "burstgpt": [7, 10, 13]}
    if HAVE_TRACES:
        write("exp8_trace.csv", [dict(cluster="hetero_4_4", trace=t, rate=r, policy=p, seed=s)
                                 for t, rates in tr.items() for r in rates
                                 for p in POLICIES for s in SEEDS])
    else:
        print("skip exp8_trace: public traces not found. See data/raw/README.md, "
              "put them in data/raw/traces/ and re-run. (162 runs skipped)")
    # 9) per-tier repeat
    write("exp4_ablation_tiers.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s)
                                      for m in ("chat", "rag", "longctx")
                                      for r in (RATES[m][1], RATES[m][3])
                                      for p in ABLATIONS for s in SEEDS])
    # 10) bursty chunk probe
    write("exp10_burst_chunk.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, policy=p, seed=s,
                                         burst=4.0)
                                    for m, r in (("chat", 20), ("rag", 12), ("longctx", 5))
                                    for p in ("paks", "paks_nochunk", "sarathi", "vllm")
                                    for s in SEEDS])
    # 11) chunk-size sweep
    write("chunk_sweep_seeds.csv", [dict(cluster="hetero_4_4", mix=m, rate=r, chunk=c, seed=s,
                                         policy="sarathi")
                                    for m, r in (("chat", 30), ("rag", 16), ("longctx", 7))
                                    for c in (128, 256, 512, 1024, 2048) for s in SEEDS])
    # 12) policy-parameter sweep (band + batch cap)
    band_cfgs = [dict(block="band", cluster="hetero_4_4", mix=m, rate=r, policy="paks", seed=s,
                      band_rel=b, bmax_scale=1.0, band_abs=0.005)
                 for m, r in (("chat", 40), ("rag", 20), ("longctx", 7), ("batch", 30))
                 for b in (0.02, 0.05, 0.1, 0.3, 0.8, float("inf")) for s in SEEDS]
    cap_cfgs = [dict(block="bmax", cluster="hetero_4_4", mix="chat", rate=40, policy=p, seed=s,
                     band_rel=0.8, bmax_scale=sc, band_abs=0.005)
                for sc in (0.75, 1.0, 1.25) for p in POLICIES for s in SEEDS]
    write("exp11_param_sens.csv", band_cfgs + cap_cfgs)


if __name__ == "__main__":
    main()
