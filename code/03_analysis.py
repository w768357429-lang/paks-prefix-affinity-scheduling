"""03_analysis.py — analysis: aggregate tables -> paper tables in output/tables.

Recomputes the numbers behind Tables 7-13 of the paper from data/processed and
writes one CSV per table, so a reader can diff the repository against the
manuscript without reading LaTeX.
"""
import csv
import os
import statistics as st

ROOT = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(ROOT, "..", "data", "processed")
OUT = os.path.join(ROOT, "..", "output", "tables")
FAMILIES = ["chat", "rag", "longctx", "batch"]
POLICIES = ["vllm", "sjf", "sarathi", "slasched", "preble", "paks"]


def load(name):
    with open(os.path.join(PROC, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean(rows, key):
    return st.mean(float(r[key]) for r in rows)


def capacity(rows, mix, policy, target=90.0):
    pts = {}
    for r in rows:
        if r["mix"] == mix and r["policy"] == policy:
            pts.setdefault(float(r["rate"]), []).append(float(r["joint_slo_pct"]))
    xs = sorted(pts)
    ys = [st.mean(pts[x]) for x in xs]
    for i in range(len(xs) - 1):
        if ys[i] >= target >= ys[i + 1]:
            return xs[i] + (target - ys[i]) / (ys[i + 1] - ys[i]) * (xs[i + 1] - xs[i])
    return float("nan")


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = load("exp1_load.csv")
    with open(os.path.join(OUT, "table7_capacity.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["family"] + POLICIES)
        for mix in FAMILIES:
            w.writerow([mix] + ["%.2f" % capacity(rows, mix, p) for p in POLICIES])
    with open(os.path.join(OUT, "table8_tail.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["family", "rate", "metric"] + POLICIES)
        for mix, rate in (("chat", 30), ("chat", 40), ("rag", 16), ("longctx", 7)):
            for key in ("ttft_p99_ms", "tpot_p99_ms"):
                vals = [mean([r for r in rows if r["mix"] == mix and float(r["rate"]) == rate
                              and r["policy"] == p], key) for p in POLICIES]
                w.writerow([mix, rate, key] + ["%.1f" % v for v in vals])
    print("paper tables -> output/tables")


if __name__ == "__main__":
    main()
