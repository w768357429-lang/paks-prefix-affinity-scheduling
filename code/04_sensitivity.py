"""Parameter-sensitivity probes added after the red-team review (exp11).

Two blocks, both at the headline operating point of the conversational family:

  A. Band gate: the only free constant of the PAKS router (band_rel), swept
     0.02 / 0.05 / 0.10 with band_abs fixed at 0.005. PAKS only; vLLM is run at
     the same rate as the reference.
  B. Device batch cap: max_batch of both device profiles scaled by
     0.75 / 1.00 / 1.25. Affects every policy, so all five are run at each cap.

Profiles are rebuilt inside each job from the scale factor, so the grid is
safe under Windows spawn-based multiprocessing.

Writes results/exp11_param_sens.csv (one row per run).
"""
from __future__ import annotations

import csv
import os
from dataclasses import replace

from paks import A100, A10, Simulator, Worker, make_requests

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")

BASE = {"chat": 40, "rag": 20, "longctx": 7, "batch": 30}
SEEDS = [0, 1, 2]
POLICIES = ["vllm", "sjf", "sarathi", "slasched", "paks"]
METRICS = ("joint_slo_pct", "goodput_rps", "ttft_p99_ms", "tpot_p99_ms",
           "mem_util_pct", "preemptions", "cache_hit_pct")


def _profile(gpu, scale):
    return replace(gpu, max_batch=max(1, int(round(gpu.max_batch * scale))))


def build(cfg):
    a100 = _profile(A100, cfg["bmax_scale"])
    a10 = _profile(A10, cfg["bmax_scale"])
    ws = [Worker(i, g) for i, g in enumerate([a100] * 4 + [a10] * 4)]
    n = 1400
    reqs = make_requests(n, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"],
                         zipf_a=1.1, prefix_scale=1.0)
    warm = reqs[min(len(reqs) - 1, int(0.15 * n))].arrival
    return Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"],
                     warmup=warm, band_rel=cfg["band_rel"], band_abs=0.005)


def job(cfg):
    m = build(cfg).run()
    row = dict(cfg)
    row.update({k: m[k] for k in METRICS})
    return row


BANDS = (0.02, 0.05, 0.10, float("inf"))  # inf = affinity without the gate


def grid_band():
    """Band gate across all four families, including an ungated router.

    The ungated column is the point of the sweep: it shows what the gate buys on
    the prefill-bound families, where a wider band is not better.
    """
    cfgs = []
    for mix, rate in BASE.items():
        for b in BANDS:
            for s in SEEDS:
                cfgs.append(dict(block="band", mix=mix, rate=rate, policy="paks",
                                 seed=s, band_rel=b, bmax_scale=1.0))
        for s in SEEDS:
            cfgs.append(dict(block="band", mix=mix, rate=rate, policy="vllm",
                             seed=s, band_rel=0.05, bmax_scale=1.0))
    return cfgs


def grid_bmax():
    cfgs = []
    for scale in (0.75, 1.0, 1.25):
        for p in POLICIES:
            for s in SEEDS:
                cfgs.append(dict(block="bmax", mix="chat", rate=BASE["chat"], policy=p,
                                 seed=s, band_rel=0.05, bmax_scale=scale))
    return cfgs


def main():
    cfgs = grid_band() + grid_bmax()
    os.makedirs(RES, exist_ok=True)
    # Serial on purpose: the sandbox blocks the named pipes that Pool needs on
    # Windows, and the whole grid runs in well under a minute anyway.
    rows = [job(c) for c in cfgs]

    path = os.path.join(RES, "exp11_param_sens.csv")
    keys = sorted({k for r in rows for k in r})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    print(f"wrote {path} ({len(rows)} runs)")


if __name__ == "__main__":
    main()
