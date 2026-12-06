"""Band-width sweep and calibration-sensitivity study for PAKS.

exp_band.py  -- varies the routing gate (relative band) from 0 to unbounded.
exp_sens.py  -- perturbs the cost-model constants by +-20% and re-ranks policies.
"""
import csv
import os
import sys
from multiprocessing import Pool

from paks import A100, A10, Simulator, Worker, make_requests

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
CLUSTER = [A100] * 4 + [A10] * 4


def run(cfg):
    ws = [Worker(i, g) for i, g in enumerate(cfg["cluster"])]
    reqs = make_requests(1400, mix=cfg["mix"], rate=cfg["rate"], seed=cfg["seed"])
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm,
                    band_rel=cfg.get("band_rel", 0.05),
                    band_abs=cfg.get("band_abs", 0.005))
    m = sim.run()
    out = dict(cfg)
    out.pop("cluster")
    out.update(m)
    return out


def grid(cfgs, name, workers=10):
    with Pool(workers) as p:
        rows = p.map(run, cfgs)
    path = os.path.join(RES, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {name} ({len(rows)} runs)")


BANDS = {"b0": (0.0, 0.0), "b02": (0.02, 0.005), "b05": (0.05, 0.005),
         "b10": (0.10, 0.005), "b30": (0.30, 0.005), "binf": (1e9, 0.0)}
POINTS = [("chat", 30), ("chat", 40), ("chat", 50), ("rag", 12), ("rag", 16),
          ("rag", 20), ("longctx", 5), ("longctx", 7), ("longctx", 9)]


def exp_band():
    cfgs = []
    for bname, (rel, ab) in BANDS.items():
        for mix, rate in POINTS:
            for s in range(3):
                cfgs.append(dict(mix=mix, rate=rate, policy="paks", seed=s,
                                 band_rel=rel, band_abs=ab, band=bname,
                                 cluster=CLUSTER))
    grid(cfgs, "exp6_band.csv")


if __name__ == "__main__":
    exp_band()
