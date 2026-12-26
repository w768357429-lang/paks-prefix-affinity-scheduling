"""Exploratory rate-bracket probe on the public traces (PAKS vs. vLLM).

Not tied to a numbered manuscript table; used to locate the arrival-rate knee of
each public trace before choosing the Table 13 operating points. Writes no CSV
files, only stdout.

Trace directory resolution: PAKS_TRACES_DIR -> data/raw/traces -> data/traces
(expects AzureLLMInferenceTrace_conv.csv, AzureLLMInferenceTrace_code.csv and
BurstGPT_1.csv; see data/raw/README.md for download links).

Usage:
  python code/05_trace_inspect.py
"""
from __future__ import annotations

import collections
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(HERE, ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from paks import A100, A10, Simulator, Worker  # noqa: E402
from paks.workload import make_requests_from_trace  # noqa: E402

TRACE_FILES = ("AzureLLMInferenceTrace_conv.csv", "AzureLLMInferenceTrace_code.csv", "BurstGPT_1.csv")


def trace_dir() -> str:
    if os.environ.get("PAKS_TRACES_DIR"):
        return os.path.abspath(os.environ["PAKS_TRACES_DIR"])
    for cand in (os.path.join(REPO_ROOT, "data", "raw", "traces"),
                 os.path.join(REPO_ROOT, "data", "traces")):
        if os.path.isdir(cand):
            return cand
    return os.path.join(REPO_ROOT, "data", "raw", "traces")


def run(cfg):
    tdir = trace_dir()
    ws = [Worker(i, g) for i, g in enumerate([A100] * 4 + [A10] * 4)]
    reqs = make_requests_from_trace(tdir, cfg["trace"], n=1400,
                                    rate=cfg["rate"], start=500, seed=cfg["seed"])
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy=cfg["policy"], seed=cfg["seed"], warmup=warm)
    m = sim.run()
    return cfg["trace"], cfg["rate"], cfg["policy"], m["joint_slo_pct"]


def main() -> int:
    tdir = trace_dir()
    missing = [f for f in TRACE_FILES if not os.path.exists(os.path.join(tdir, f))]
    if missing:
        print(f"Public trace files not found in {tdir}: {missing}. "
              "Download them per data/raw/README.md or set PAKS_TRACES_DIR.", file=sys.stderr)
        return 2

    grid = {"azure_conv": [2, 3, 4, 5, 6, 8, 10],
            "azure_code": [1.5, 2, 2.5, 3, 4, 5],
            "burstgpt": [10, 15, 20, 25, 30, 35]}
    cfgs = [dict(trace=t, rate=r, policy=p, seed=s)
            for t, rates in grid.items() for r in rates
            for p in ["paks", "vllm"] for s in range(3)]
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        rows = pool.map(run, cfgs)
    agg = collections.defaultdict(list)
    for t, r, p, j in rows:
        agg[(t, r, p)].append(j)
    for t in grid:
        for r in grid[t]:
            line = f"{t:11s} rate={r:5.1f} "
            for p in ["paks", "vllm"]:
                v = agg[(t, r, p)]
                line += f"{p}={sum(v)/len(v):5.1f}  "
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
