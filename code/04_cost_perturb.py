"""Calibration sensitivity: perturb the cost model by +-20% and re-rank policies.

The point is not to produce new absolute numbers but to check that the ordering
of policies does not depend on the exact constants of Table 4.
"""
import csv
import os
from multiprocessing import Pool

from paks import A100, A10, GPUProfile, Simulator, Worker, make_requests

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")

# "slow": slower prefill, costlier decode; "fast": the mirror image
PERTURB = {
    "fast": dict(rp=1.20, dec=0.80, kv=1.00),
    "slow": dict(rp=0.80, dec=1.20, kv=1.00),
}


def scale(g, p):
    return GPUProfile(g.name, g.prefill_rate * p["rp"], g.prefill_overhead,
                      g.dec_base * p["dec"], g.dec_per_seq * p["dec"],
                      int(g.kv_capacity * p["kv"]), g.max_batch)


def run(cfg):
    p = PERTURB[cfg["pert"]]
    cluster = [scale(A100, p)] * 4 + [scale(A10, p)] * 4
    ws = [Worker(i, g) for i, g in enumerate(cluster)]
    reqs = make_requests(1400, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"])
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm)
    m = sim.run()
    out = dict(cfg)
    out.update(m)
    return out


if __name__ == "__main__":
    points = [("chat", 40), ("rag", 20), ("longctx", 7)]
    cfgs = [dict(mix=m, rate=r, policy=pol, seed=s, pert=k)
            for k in PERTURB for m, r in points
            for pol in ["paks", "vllm", "sarathi"] for s in range(3)]
    with Pool(10) as pool:
        rows = pool.map(run, cfgs)
    path = os.path.join(RES, "exp7_sens.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote exp7_sens.csv ({len(rows)} runs)")
