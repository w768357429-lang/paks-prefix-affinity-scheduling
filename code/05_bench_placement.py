"""Control-plane cost of one Paks placement decision.

The paper claims (Sec. 4.9) that a placement costs tens to hundreds of
microseconds with eight workers and that this is negligible against a decode
step. That claim needs a number that can be regenerated, so this script times
`Simulator._route` directly on a populated cluster view.

The queue state is synthetic but representative: 8 workers, each with 40 queued
and 60 resident sequences, 20 cached prefix groups, and per-worker aggregates
recomputed per call exactly as the simulator does it (no incremental
maintenance). Requests routed are drawn from the same generator, so the cache
lookup succeeds roughly half the time.

Usage:
    python code/05_bench_placement.py                 # 3,000 placements, 8 workers (default)
    python code/05_bench_placement.py --n 5000        # more samples
    python code/05_bench_placement.py --workers 8 --all-a100
"""
import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

sys.path.insert(0, str(HERE / "paks"))
# import the simulator module directly: the package __init__ pulls in the
# workload generator, which needs numpy, and this benchmark does not
from sim import A10, A100, Request, Simulator, Worker  # noqa: E402


def build_cluster(n_workers: int, all_a100: bool, seed: int):
    rng = random.Random(seed)
    workers = []
    for wid in range(n_workers):
        gpu = A100 if (all_a100 or wid % 2 == 0) else A10
        w = Worker(wid, gpu)
        for g in range(60):
            base = rng.choice([512, 1024, 2048, 4096])
            req = Request(
                rid=g, group=wid * 1000 + g, prefix_len=base,
                uniq_len=rng.randint(64, 256), gen_len=rng.choice([128, 256, 512]),
                arrival=0.0, ttft_slo=1.0, tpot_slo=0.08,
                prefill_done=base + 64, gen_done=rng.randint(0, 60),
            )
            req.mem_held = req.prompt_len
            if g % 2 == 0:
                w.running.append(req)
            else:
                w.waiting.append(req)
        for g in range(20):
            w.touch_cache(g, rng.choice([512, 1024, 2048]), 0.0)
        workers.append(w)
    return workers


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--all-a100", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    workers = build_cluster(args.workers, args.all_a100, args.seed)
    sim = Simulator(workers, [], policy="paks", seed=args.seed)
    rng = random.Random(args.seed + 1)

    probes = []
    for i in range(args.n):
        group = rng.choice([w.wid * 1000 + g for w in workers for g in range(40)])
        probes.append(Request(
            rid=10**6 + i, group=group, prefix_len=2048,
            uniq_len=rng.randint(64, 256), gen_len=256,
            arrival=float(i), ttft_slo=1.0, tpot_slo=0.08,
        ))

    for p in probes[:100]:          # warm up branch predictors / caches
        sim._route(p)

    samples = []
    for p in probes:
        t0 = time.perf_counter_ns()
        sim._route(p)
        samples.append((time.perf_counter_ns() - t0) / 1000.0)

    samples.sort()
    out = {
        "placements": len(samples),
        "workers": args.workers,
        "profile": "all-A100" if args.all_a100 else "4xA100+4xA10",
        "mean_us": round(statistics.mean(samples), 1),
        "p50_us": round(samples[len(samples) // 2], 1),
        "p99_us": round(samples[int(len(samples) * 0.99)], 1),
        "max_us": round(samples[-1], 1),
        "python": sys.version.split()[0],
    }
    print(json.dumps(out, ensure_ascii=False))
    (HERE / "results").mkdir(parents=True, exist_ok=True)
    (HERE / "results" / "bench_placement.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
