"""Static chunk-size summary over three seeds (auxiliary summary, 15 rows).

Evaluates the chunked-prefill baseline (policy="sarathi") at chat 30, rag 16 and
longctx 7 req/s for chunk sizes 128 / 256 / 512 / 1024 / 2048 tokens and three
seeds (0, 1, 2), averaging each metric over the three seeds (one_charge=False).

Writes 15 rows to code/results/chunk_sweep.csv. Per-seed rows for the same sweep
are also produced by the canonical chunk_sweep_seeds block (chunk_sweep_seeds.csv)
which is the source CSV used for Table 2 by code/03_analysis.py. The numeric means
in chunk_sweep.csv agree with Table 2 after rounding.

Usage:
  python code/04_chunk_sweep.py
"""
import csv
import os

from paks import A100, A10, Simulator, Worker, make_requests

CLUSTER = [A100] * 4 + [A10] * 4
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "chunk_sweep.csv")


def run(chunk, mix, rate, seed=0):
    ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
    reqs = make_requests(1400, mix=mix, rate=rate, seed=seed)
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy="sarathi", chunk=chunk, warmup=warm, one_charge=False)
    return sim.run()


def main():
    rows = []
    for mix, rate in [("chat", 30), ("rag", 16), ("longctx", 7)]:
        for chunk in [128, 256, 512, 1024, 2048]:
            acc = []
            for seed in range(3):
                acc.append(run(chunk, mix, rate, seed))
            row = {"mix": mix, "rate": rate, "chunk": chunk}
            for k in acc[0]:
                row[k] = sum(a[k] for a in acc) / len(acc)
            rows.append(row)
            print(f"{mix:8s} chunk={chunk:5d} joint={row['joint_slo_pct']:5.1f} "
                  f"ttft99={row['ttft_p99_ms']:7.0f} tpot99={row['tpot_p99_ms']:6.1f} "
                  f"thr={row['throughput_tps']:6.0f}", flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
