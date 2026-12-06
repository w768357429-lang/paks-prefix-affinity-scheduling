"""Microbenchmark: prefill chunk size versus latency and throughput."""
import csv
import os

from paks import A100, A10, Simulator, Worker, make_requests

CLUSTER = [A100] * 4 + [A10] * 4
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "chunk_sweep.csv")


def run(chunk, mix, rate, seed=0):
    ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
    reqs = make_requests(1400, mix=mix, rate=rate, seed=seed)
    warm = reqs[int(0.15 * len(reqs))].arrival
    sim = Simulator(ws, reqs, policy="sarathi", chunk=chunk, warmup=warm)
    return sim.run()


if __name__ == "__main__":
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
                  f"thr={row['throughput_tps']:6.0f}")
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT)
