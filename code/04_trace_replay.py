"""Trace-driven replay: Azure LLM inference traces (conv, code) and BurstGPT."""
import csv
import os
from multiprocessing import Pool

from paks import A100, A10, Simulator, Worker
from paks.workload import make_requests_from_trace

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
TRACES = os.path.join(ROOT, "..", "data", "traces")
CLUSTER = [A100] * 4 + [A10] * 4

RATES = {"azure_conv": [2, 4, 6], "azure_code": [1, 1.5, 2],
         "burstgpt": [7, 10, 13]}


def run(cfg):
    ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
    reqs = make_requests_from_trace(TRACES, cfg["trace"], n=1400,
                                    rate=cfg["rate"], start=500, seed=cfg["seed"])
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm)
    m = sim.run()
    out = dict(cfg)
    out.update(m)
    return out


if __name__ == "__main__":
    cfgs = [dict(trace=t, rate=r, policy=p, seed=s)
            for t, rates in RATES.items() for r in rates
            for p in ["vllm", "sjf", "sarathi", "slasched", "paks"] for s in range(3)]
    with Pool(10) as pool:
        rows = pool.map(run, cfgs)
    path = os.path.join(RES, "exp8_trace.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote exp8_trace.csv ({len(rows)} runs)")
