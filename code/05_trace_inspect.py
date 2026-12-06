"""Bracket the knee of each public trace before running the full policy grid."""
import os
from multiprocessing import Pool

from paks import A100, A10, Simulator, Worker
from paks.workload import make_requests_from_trace

ROOT = os.path.dirname(os.path.abspath(__file__))
TRACES = os.path.join(ROOT, "..", "data", "traces")
CLUSTER = [A100] * 4 + [A10] * 4


def run(cfg):
    ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
    reqs = make_requests_from_trace(TRACES, cfg["trace"], n=1400,
                                    rate=cfg["rate"], start=500, seed=cfg["seed"])
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm)
    m = sim.run()
    return cfg["trace"], cfg["rate"], cfg["policy"], m["joint_slo_pct"]


if __name__ == "__main__":
    grid = {"azure_conv": [2, 3, 4, 5, 6, 8, 10],
            "azure_code": [1.5, 2, 2.5, 3, 4, 5],
            "burstgpt": [10, 15, 20, 25, 30, 35]}
    cfgs = [dict(trace=t, rate=r, policy=p, seed=s)
            for t, rates in grid.items() for r in rates
            for p in ["paks", "vllm"] for s in range(3)]
    with Pool(10) as pool:
        rows = pool.map(run, cfgs)
    import collections
    agg = collections.defaultdict(list)
    for t, r, p, j in rows:
        agg[(t, r, p)].append(j)
    for t in grid:
        for r in grid[t]:
            line = f"{t:11s} rate={r:5.1f} "
            for p in ["paks", "vllm"]:
                v = agg[(t, r, p)]
                line += f"{p}={sum(v)/len(v):5.1f}  "
            print(line)
