"""Inspect a single PAKS simulation run and per-request timing outcomes.

Runs the unmodified Simulator from code/paks/sim.py (no re-implemented loop) and
prints run-level metrics together with arrival, first-token and completion times
for the first --count requests (or a selected request via --rid).

Usage:
  python code/05_trace_debug.py
  python code/05_trace_debug.py --policy vllm --mix chat --rate 40
  python code/05_trace_debug.py --rid 120 --count 0
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from paks import A100, A10, Simulator, Worker, make_requests  # noqa: E402

CLUSTER = [A100] * 4 + [A10] * 4


def main() -> int:
    ap = argparse.ArgumentParser(description="Inspect simulator metrics and per-request timing fields.")
    ap.add_argument("--policy", default="paks",
                    choices=["vllm", "sjf", "sarathi", "slasched", "preble", "paks"],
                    help="Scheduling policy (default: paks).")
    ap.add_argument("--mix", default="chat", choices=["chat", "rag", "longctx", "batch"],
                    help="Workload family (default: chat).")
    ap.add_argument("--rate", type=float, default=30.0, help="Arrival rate in req/s (default: 30).")
    ap.add_argument("--seed", type=int, default=0, help="Random seed (default: 0).")
    ap.add_argument("--n", type=int, default=1400, help="Number of requests to generate (default: 1400).")
    ap.add_argument("--one-charge", action="store_true",
                    help="Use shared-cache borrowing (one_charge=True) instead of per-request reservation.")
    ap.add_argument("--count", type=int, default=8, help="Number of leading requests to list (default: 8).")
    ap.add_argument("--rid", type=int, default=None, help="Also print the request with this rid.")
    args = ap.parse_args()

    ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
    reqs = make_requests(args.n, mix=args.mix, rate=args.rate, seed=args.seed)
    warm = reqs[min(args.n - 1, int(0.15 * args.n))].arrival
    sim = Simulator(ws, reqs, policy=args.policy, seed=args.seed, warmup=warm,
                    one_charge=args.one_charge)
    metrics = sim.run()

    print(f"policy={args.policy} mix={args.mix} rate={args.rate} seed={args.seed} "
          f"one_charge={args.one_charge}")
    for k in ("joint_slo_pct", "ttft_slo_pct", "tpot_slo_pct", "ttft_p99_ms", "tpot_p99_ms",
              "preemptions", "cache_hit_pct", "mem_peak_pct", "fair_jain"):
        print(f"  {k:16s}: {metrics[k]:.4f}")

    by_rid = {r.rid: r for r in reqs}
    targets = sorted(reqs, key=lambda r: r.rid)[:max(0, args.count)]
    if args.rid is not None:
        if args.rid not in by_rid:
            print(f"rid {args.rid} not found (valid range 0..{len(reqs) - 1})")
            return 2
        targets.append(by_rid[args.rid])

    print("rid  group  arrival_s   prompt  gen   ttft_ms   tpot_ms   joint_slo_ok")
    for r in targets:
        ttft_ms = (r.first_token - r.arrival) * 1000.0 if r.first_token >= 0 else float("nan")
        tpot_ms = ((r.finish - r.first_token) * 1000.0 / max(1, r.gen_len - 1)) if (
            r.first_token >= 0 and r.finish > r.first_token
        ) else float("nan")
        ok = (ttft_ms <= r.ttft_slo * 1000.0) and (tpot_ms <= r.tpot_slo * 1000.0)
        print(f"{r.rid:<4d} {r.group:<6d} {r.arrival:10.4f} {r.prompt_len:7d} {r.gen_len:5d} "
              f"{ttft_ms:9.2f} {tpot_ms:9.3f}   {str(ok)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
