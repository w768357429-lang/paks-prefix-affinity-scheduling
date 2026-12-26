"""Export the manuscript tables (Tables 1-14) from data/processed/ and verify them.

This script uses only the Python standard library and runs in a couple of seconds
against the committed CSVs in data/processed/ (no trace download or simulation run
needed). It writes:
  * output/tables/<table>.csv for every manuscript table (Tables 1-14; Table 4 is
    the qualitative positioning matrix and Tables 1-3, 5-14 are numeric), and
  * output/tables/verification_report.json comparing every exported data cell and
    the checked inline text metrics against the manuscript reference values in
    code/manuscript_reference.py.

To regenerate data/processed/ from scratch, install requirements.txt and run
code/01_clean.py first. Note that Tables 6-9 and 14 and Figures 2-5, 6(a) and 8 use
the main load/ablation grids (one_charge=False) while Tables 3, 10, 11, 12 and the
burst results use the shared-cache borrowing grids (one_charge=True); see README.md.

Usage:
    python code/03_analysis.py
"""
from __future__ import annotations

import ast
import csv
import importlib.util
import json
import math
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(HERE, ".."))
PROC = os.path.join(REPO_ROOT, "data", "processed")
OUT = os.path.join(REPO_ROOT, "output", "tables")

sys.path.insert(0, HERE)
from manuscript_reference import TABLES  # noqa: E402

POL6 = ["paks", "vllm", "sjf", "sarathi", "slasched", "preble"]
POL6_HDR = ["PAKS", "vLLM", "SJF", "Sarathi", "SLA-sched", "Affinity"]

BANDS = [
    ("b0", 0.0, 0.0), ("b02", 0.02, 0.005), ("b05", 0.05, 0.005),
    ("b10", 0.10, 0.005), ("b30", 0.30, 0.005), ("b80", 0.80, 0.005),
    ("binf", 1e9, 0.0),
]


# ---------------- helpers ----------------

def norm_num(v) -> str:
    s = str(v).strip()
    s = re.sub(r"\\textbf\{([^}]*)\}", r"\1", s)
    s = s.replace("$", "").replace(r"\%", "%").replace("%", "")
    s = s.replace("{,}", "").replace(",", "").replace("{", "").replace("}", "")
    s = s.replace("−", "-").replace("∞", "inf")
    s = re.sub(r"\s+", "", s)
    return s


def norm_text(v) -> str:
    s = str(v).strip()
    s = re.sub(r"\\textbf\{([^}]*)\}", r"\1", s)
    s = s.replace("$", "").replace("``", '"').replace("''", '"')
    return re.sub(r"\s+", " ", s).strip()


def load_csv(name: str):
    p = os.path.join(PROC, name)
    if not os.path.exists(p):
        raise FileNotFoundError(
            f"Required source CSV not found: {p}. Run python code/01_clean.py (or restore the committed data/processed CSVs)."
        )
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean_of(rows, key: str, context: str = "") -> float:
    if not rows:
        raise ValueError(f"No rows selected for {key} ({context})")
    return st.mean(float(r[key]) for r in rows)


def fnum(a, b) -> bool:
    try:
        fa, fb = float(a), float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)
    if math.isinf(fa) or math.isinf(fb):
        return fa == fb or (fa > 0 and fb > 1e8) or (fb > 0 and fa > 1e8)
    return abs(fa - fb) < 1e-9


def pick(rows, context="", **kw):
    out = []
    for r in rows:
        ok = True
        for k, v in kw.items():
            if k in ("rate", "zipf", "prefix_scale", "chunk", "band_rel", "band_abs"):
                if not fnum(r.get(k), v):
                    ok = False
                    break
            elif str(r.get(k)) != str(v):
                ok = False
                break
        if ok:
            out.append(r)
    return out


def parse_wl(wl: str):
    parts = wl.split(",")
    mix = parts[0].strip()
    rate = float(parts[1].strip().split()[0])
    return mix, rate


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


def _ast_val(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _ast_val(node.operand)
        return -v if isinstance(node.op, ast.USub) else +v
    if isinstance(node, (ast.Tuple, ast.List)):
        return tuple(_ast_val(e) for e in node.elts)
    if isinstance(node, ast.Dict):
        return {_ast_val(k): _ast_val(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict" and not node.args:
        return {kw.arg: _ast_val(kw.value) for kw in node.keywords}
    raise ValueError(f"Unsupported constant expression in MIXES: {node!r}")


def load_mixes_ast():
    src = open(os.path.join(HERE, "paks", "workload.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "MIXES":
                    return _ast_val(node.value)
    raise RuntimeError("MIXES literal not found in code/paks/workload.py")


def load_gpu_profiles():
    spec = importlib.util.spec_from_file_location("paks_sim_for_calib", os.path.join(HERE, "paks", "sim.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["paks_sim_for_calib"] = mod
    spec.loader.exec_module(mod)
    return mod.A100, mod.A10


# ---------------- table builders ----------------

def build_tables():
    computed = {}

    # T1 workloads from code constants
    mixes = load_mixes_ast()
    t1 = {}
    for f in ("chat", "rag", "longctx", "batch"):
        m = mixes[f]
        t1[f] = {
            "mu_u": f"{m['uniq_mu']:.1f}",
            "sigma_u": f"{m['uniq_sigma']:.2f}",
            "mu_g": f"{m['gen_mu']:.1f}",
            "sigma_g": f"{m['gen_sigma']:.2f}",
            "ttft_slo_ms": str(int(round(m["ttft_slo"] * 1000))),
            "tpot_slo_ms": str(int(round(m["tpot_slo"] * 1000))),
        }
    computed[1] = t1

    # T2 chunk sweep (Sarathi)
    ch = load_csv("chunk_sweep_seeds.csv")
    mspec = [("Joint-SLO (%)", "joint_slo_pct", ".1f"), ("p99 TTFT (ms)", "ttft_p99_ms", ".0f"),
             ("p99 TPOT (ms)", "tpot_p99_ms", ".1f")]
    cspec = [("c128", 128), ("c256", 256), ("c512", 512), ("c1024", 1024), ("c2048", 2048)]
    t2 = {}
    for mix in ("chat", "rag", "longctx"):
        for met, col, fmt in mspec:
            rk = f"{mix} | {met}"
            sub = pick(ch, mix=mix, policy="sarathi")
            t2[rk] = {ck: format(mean_of(pick(sub, chunk=cv), col, rk), fmt) for ck, cv in cspec}
    computed[2] = t2

    # T3 KV-cache pressure (one_charge=True load grid)
    mem = load_csv("exp1_mem.csv")
    t3 = {}
    pmap3 = [("vllm", "vLLM-style"), ("preble", "Affinity"), ("paks", "PAKS")]
    for mix, rate, wl in (("chat", 50, "chat, 50 req/s"), ("rag", 20, "rag, 20 req/s"), ("batch", 20, "batch, 20 req/s")):
        for pk, pl in pmap3:
            sub = pick(mem, mix=mix, rate=rate, policy=pk)
            rk = f"{wl} | {pl}"
            t3[rk] = {
                "mean_kv_pct": format(mean_of(sub, "mem_util_pct", rk), ".2f"),
                "peak_kv_pct": format(mean_of(sub, "mem_peak_pct", rk), ".1f"),
                "preemptions": format(mean_of(sub, "preemptions", rk), ".1f"),
                "joint_slo_pct": format(mean_of(sub, "joint_slo_pct", rk), ".1f"),
            }
    computed[3] = t3

    # T4 qualitative positioning matrix (qualitative statement from Section 3 / Table 4)
    t4 = {
        "vLLM": ["no", "preempt only", "no", "no"],
        "Sarathi-Serve": ["no", "preempt only", "static", "no"],
        "SGLang": ["local only", "preempt only", "no", "no"],
        "Preble": ["yes", "no", "no", "no"],
        "Llumnix": ["migrate", "no", "no", "no"],
        "DistServe": ["no", "no", "static", "no"],
        "DualMap": ["yes", "no", "no", "no"],
        "PEEK": ["queue-local", "thrash-aware", "no", "no"],
        "PAKS (this work)": ["yes, gated", "yes, with eviction", "yes", "yes"],
    }
    ck4 = [c[0] for c in TABLES[4]["columns"]]
    computed[4] = {k: dict(zip(ck4, vals)) for k, vals in t4.items()}

    # T5 calibration from GPUProfile constants
    a100, a10 = load_gpu_profiles()
    t5 = {}
    for label, g in (("A100-class", a100), ("A10-class", a10)):
        t5[label] = {
            "prefill_rate_tok_s": f"{g.prefill_rate:.0f}",
            "prefill_overhead_s": f"{g.prefill_overhead:.4f}",
            "dec_base_s": f"{g.dec_base:.4f}",
            "dec_per_seq_s": f"{g.dec_per_seq:.5f}",
            "kv_capacity_slots": str(int(g.kv_capacity)),
            "max_batch": str(int(g.max_batch)),
        }
    computed[5] = t5

    # T6 capacity at 90% joint SLO from exp1_load
    load_rows = load_csv("exp1_load.csv")
    t6 = {}
    for f in ("chat", "rag", "longctx", "batch"):
        caps = {p: capacity(load_rows, f, p) for p in POL6}
        best_base = max(caps[p] for p in POL6 if p != "paks")
        rel = 100.0 * (caps["paks"] / best_base - 1.0)
        row = {p: format(caps[p], ".1f") for p in POL6}
        row["paks_vs_best_pct"] = f"{rel:+.1f}"
        t6[f] = row
    computed[6] = t6

    # T7 tail latency from exp1_load
    t7 = {}
    for mix, rate in (("chat", 30), ("chat", 40), ("rag", 16), ("longctx", 7)):
        wl = f"{mix}, {rate} req/s"
        for met, col in (("p99 TTFT (ms)", "ttft_p99_ms"), ("p99 TPOT (ms)", "tpot_p99_ms")):
            rk = f"{wl} | {met}"
            t7[rk] = {p: format(mean_of(pick(load_rows, mix=mix, rate=rate, policy=p), col, rk), ".1f") for p in POL6}
    computed[7] = t7

    # T8 prefix hit rate and p99 TTFT from exp3_prefix at prefix_scale=1.0
    pref = pick(load_csv("exp3_prefix.csv"), prefix_scale=1.0)
    t8 = {}
    m8 = [
        ("PAKS hit (%)", "paks", "cache_hit_pct", ".1f"),
        ("Affinity hit (%)", "preble", "cache_hit_pct", ".1f"),
        ("vLLM hit (%)", "vllm", "cache_hit_pct", ".1f"),
        ("PAKS p99 TTFT (ms)", "paks", "ttft_p99_ms", ".0f"),
        ("Affinity p99 TTFT (ms)", "preble", "ttft_p99_ms", ".0f"),
        ("vLLM p99 TTFT (ms)", "vllm", "ttft_p99_ms", ".0f"),
    ]
    zspec = [("zipf_0_0", 0.0), ("zipf_0_8", 0.8), ("zipf_1_1", 1.1), ("zipf_1_4", 1.4)]
    for mix, rate in (("chat", 30), ("rag", 16)):
        wl = f"{mix}, {rate} req/s"
        for met, p, col, fmt in m8:
            rk = f"{wl} | {met}"
            sub = pick(pref, mix=mix, rate=rate, policy=p)
            t8[rk] = {zk: format(mean_of(pick(sub, zipf=zv), col, rk), fmt) for zk, zv in zspec}
    computed[8] = t8

    # T9 ablation from exp4_ablation (mean over the two rates and three seeds)
    abl = load_csv("exp4_ablation.csv")
    t9 = {}
    a9 = [("paks", "paks"), ("wo_affinity", "paks_noprefix"), ("wo_cache", "paks_nocache"),
          ("wo_chunk", "paks_nochunk"), ("wo_laxity", "paks_nolaxity")]
    for mix, rates in (("chat", (30, 50)), ("rag", (12, 20)), ("longctx", (5, 9))):
        row = {}
        means = {}
        for ck, p in a9:
            sub = [r for r in abl if r["mix"] == mix and p_policy(r, p) and any(fnum(r["rate"], rr) for rr in rates)]
            means[ck] = mean_of(sub, "joint_slo_pct", f"{mix}/{p}")
            row[ck] = format(means[ck], ".1f")
        row["delta_cache_pp"] = format(round(means["wo_cache"], 1) - round(means["paks"], 1), ".1f")
        t9[mix] = row
    computed[9] = t9

    # T10 factorial from exp13_factorial
    fac = load_csv("exp13_factorial.csv")
    t10 = {}
    for rk, labels in TABLES[10]["rows"]:
        wl, ptxt = labels
        mix, rate = parse_wl(wl)
        vals = {}
        for ck, cell in (("gate_evict", "band+evict"), ("gate_preempt", "band+preempt"),
                         ("least_evict", "least+evict"), ("least_preempt", "least+preempt")):
            sub = [r for r in fac if r["mix"] == mix and fnum(r["rate"], rate) and str(r["chunk"]) == ptxt and r["cell"] == cell]
            vals[ck] = mean_of(sub, "joint_slo_pct", f"{rk}/{ck}")
        row = {ck: format(v, ".2f") for ck, v in vals.items()}
        ia = (vals["gate_evict"] - vals["gate_preempt"]) - (vals["least_evict"] - vals["least_preempt"])
        row["interaction"] = format(ia, ".2f")
        t10[rk] = row
    computed[10] = t10

    # T11 band sweep from exp6_band
    band_rows = load_csv("exp6_band_mem.csv")
    t11 = {}
    for rk, labels in TABLES[11]["rows"]:
        wl, met = labels
        mix, rate = parse_wl(wl)
        col = "joint_slo_pct" if met == "Joint-SLO" else "cache_hit_pct"
        row = {}
        for bkey, brel, babs in BANDS:
            sub = [r for r in band_rows if r["mix"] == mix and fnum(r["rate"], rate)
                   and fnum(r["band_rel"], brel) and fnum(r["band_abs"], babs)]
            row[bkey] = format(mean_of(sub, col, f"{rk}/{bkey}"), ".1f")
        t11[rk] = row
    computed[11] = t11

    # T12 cost-model perturbation from exp7_sens
    sens = load_csv("exp7_sens.csv")
    t12 = {}
    for rk, labels in TABLES[12]["rows"]:
        wl, pert = labels
        mix, rate = parse_wl(wl)
        t12[rk] = {p: format(mean_of(pick(sens, mix=mix, rate=rate, pert=pert, policy=p), "joint_slo_pct", rk), ".1f")
                   for p in ("paks", "vllm", "sarathi", "preble")}
    computed[12] = t12

    # T13 trace replay from exp8_trace
    tr_rows = load_csv("exp8_trace.csv")
    t13 = {}
    trkey_map = {"Azure conversation": "azure_conv", "Azure code": "azure_code", "BurstGPT": "burstgpt"}
    for rk, labels in TABLES[13]["rows"]:
        trname, rate_s = labels
        tk = trkey_map[trname]
        t13[rk] = {p: format(mean_of(pick(tr_rows, trace=tk, rate=float(rate_s), policy=p), "joint_slo_pct", rk), ".1f")
                   for p in POL6}
    computed[13] = t13

    # T14 strictest tier and Jain fairness from exp1_load
    t14 = {}
    for rk, labels in TABLES[14]["rows"]:
        mix, rate = parse_wl(labels[0])
        row = {}
        for p in ("paks", "vllm", "sarathi"):
            sub = pick(load_rows, mix=mix, rate=rate, policy=p)
            row[f"tier0_{p}"] = format(mean_of(sub, "tier0_slo_pct", rk), ".1f")
            row[f"jain_{p}"] = format(mean_of(sub, "fair_jain", rk), ".2f")
        t14[rk] = row
    computed[14] = t14

    return computed


def p_policy(r, p):
    return r["policy"] == p


# ---------------- inline text checks ----------------

def build_inline_checks():
    load_rows = load_csv("exp1_load.csv")
    band_rows = load_csv("exp6_band_mem.csv")
    burst_rows = load_csv("exp5_burst.csv")
    burst_chunk_rows = load_csv("exp10_burst_chunk.csv")
    abl_rows = load_csv("exp4_ablation.csv")

    checks = []

    # 1. Section 5 conversational paragraph + capacity + gains
    conv = {}
    for r_ in (30, 40, 50):
        conv[f"chat_{r_}"] = {p: format(mean_of(pick(load_rows, mix="chat", rate=r_, policy=p), "joint_slo_pct"), ".1f")
                              for p in ("paks", "vllm", "sarathi")}
    cp = capacity(load_rows, "chat", "paks")
    cv = capacity(load_rows, "chat", "vllm")
    cbest = max(capacity(load_rows, "chat", p) for p in POL6 if p != "paks")
    conv["capacity_chat_paks"] = format(cp, ".1f")
    conv["gain_over_vllm_pct"] = f"{100.0 * (cp / cv - 1.0):+.1f}%"
    conv["gain_over_best_baseline_pct"] = f"{100.0 * (cp / cbest - 1.0):+.1f}%"
    ref_conv = {
        "chat_30": {"paks": "96.8", "vllm": "88.7", "sarathi": "89.0"},
        "chat_40": {"paks": "79.5", "vllm": "51.9", "sarathi": "51.1"},
        "chat_50": {"paks": "41.1", "vllm": "15.3", "sarathi": "13.1"},
        "capacity_chat_paks": "33.9",
        "gain_over_vllm_pct": "+19.0%",
        "gain_over_best_baseline_pct": "+2.9%",
    }
    checks.append({
        "id": "section5_conversational_inline",
        "description": "Section 5 conversational attainment at 30/40/50 req/s and chat capacity gain vs. vLLM and strongest baseline",
        "source": ["data/processed/exp1_load.csv"],
        "computed": conv, "manuscript": ref_conv, "match": conv == ref_conv,
    })

    # 2. Band sweep inline statements
    def bmean(mix, rate, rel, ab, col="joint_slo_pct"):
        sub = [r for r in band_rows if r["mix"] == mix and fnum(r["rate"], rate)
               and fnum(r["band_rel"], rel) and fnum(r["band_abs"], ab)]
        return mean_of(sub, col)

    b_inline = {
        "rag20_beta30_vs_betaInf": f"{bmean('rag', 20, 0.30, 0.005):.1f} vs. {bmean('rag', 20, 1e9, 0.0):.1f}",
        "chat40_beta80_vs_beta30": f"{bmean('chat', 40, 0.80, 0.005):.1f} vs. {bmean('chat', 40, 0.30, 0.005):.1f}",
        "chat50_beta80_vs_beta30": f"{bmean('chat', 50, 0.80, 0.005):.1f} vs. {bmean('chat', 50, 0.30, 0.005):.1f}",
        "chat40_beta80_vs_beta0_diff": format(bmean("chat", 40, 0.80, 0.005) - bmean("chat", 40, 0.0, 0.0), ".1f"),
        "chat50_beta80_vs_beta0_diff": format(bmean("chat", 50, 0.80, 0.005) - bmean("chat", 50, 0.0, 0.0), ".1f"),
    }
    ref_b = {
        "rag20_beta30_vs_betaInf": "29.7 vs. 34.4",
        "chat40_beta80_vs_beta30": "79.5 vs. 78.8",
        "chat50_beta80_vs_beta30": "41.1 vs. 40.2",
        "chat40_beta80_vs_beta0_diff": "13.1",
        "chat50_beta80_vs_beta0_diff": "18.3",
    }
    checks.append({
        "id": "section5_band_inline",
        "description": "Band sweep inline comparisons (29.7 vs. 34.4; 79.5/78.8; 41.1/40.2; beta=0 gaps 13.1 and 18.3 points)",
        "source": ["data/processed/exp6_band_mem.csv"],
        "computed": b_inline, "manuscript": ref_b, "match": b_inline == ref_b,
    })

    # 3. Table 9 caption tier-0 and Jain changes
    t0_diffs = []
    jain_diffs = []
    for mix, rs in (("chat", (30, 50)), ("rag", (12, 20)), ("longctx", (5, 9))):
        for r_ in rs:
            b = pick(abl_rows, mix=mix, rate=r_, policy="paks")
            n = pick(abl_rows, mix=mix, rate=r_, policy="paks_nochunk")
            t0_diffs.append(mean_of(n, "tier0_slo_pct") - mean_of(b, "tier0_slo_pct"))
            jain_diffs.append(abs(mean_of(n, "fair_jain") - mean_of(b, "fair_jain")))
    cap9 = {
        "strictest_tier_min": format(min(t0_diffs), ".1f"),
        "strictest_tier_max": f"{max(t0_diffs):+.1f}",
        "jain_max_abs": format(max(jain_diffs), ".2f"),
    }
    ref_cap9 = {"strictest_tier_min": "-1.2", "strictest_tier_max": "+0.3", "jain_max_abs": "0.02"}
    checks.append({
        "id": "table9_caption_tier_and_jain",
        "description": "Table 9 caption: removing adaptive chunk moves strictest-tier attainment by -1.2 to +0.3 points and Jain index by at most 0.02 (point-mean over seeds)",
        "source": ["data/processed/exp4_ablation.csv"],
        "computed": cap9, "manuscript": ref_cap9, "match": cap9 == ref_cap9,
    })

    # 4. Bursts paragraph + abstract 16.8 points
    b_att = {}
    for p, lab in (("paks", "PAKS"), ("vllm", "vLLM"), ("sarathi", "Sarathi"), ("preble", "Affinity")):
        b_att[lab] = [format(mean_of(pick(burst_rows, mix=m, rate=r_, policy=p), "joint_slo_pct"), ".1f")
                      for m, r_ in (("chat", 20), ("rag", 12), ("longctx", 5))]
    tp_v = mean_of(pick(burst_rows, mix="chat", rate=20, policy="vllm"), "tpot_p99_ms")
    tp_p = mean_of(pick(burst_rows, mix="chat", rate=20, policy="paks"), "tpot_p99_ms")
    gain16 = mean_of(pick(burst_rows, mix="chat", rate=20, policy="paks"), "joint_slo_pct") - \
        mean_of(pick(burst_rows, mix="chat", rate=20, policy="vllm"), "joint_slo_pct")
    b_att["chat_tpot_vllm_ms"] = format(tp_v, ".1f")
    b_att["chat_tpot_paks_ms"] = format(tp_p, ".1f")
    b_att["chat_gain_over_vllm_pp"] = format(gain16, ".1f")
    ref_ba = {
        "PAKS": ["81.0", "57.9", "91.1"],
        "vLLM": ["64.2", "49.8", "86.7"],
        "Sarathi": ["62.9", "46.6", "89.8"],
        "Affinity": ["70.6", "50.8", "86.7"],
        "chat_tpot_vllm_ms": "136.0",
        "chat_tpot_paks_ms": "75.3",
        "chat_gain_over_vllm_pp": "16.8",
    }
    checks.append({
        "id": "section5_bursts_and_abstract_inline",
        "description": "Abstract and Section 5 burst attainment (81.0/57.9/91.1 etc.), chat p99 TPOT 136.0 -> 75.3 ms, and 16.8-point burst gain over vLLM",
        "source": ["data/processed/exp5_burst.csv"],
        "computed": b_att, "manuscript": ref_ba, "match": b_att == ref_ba,
    })

    # 5. Burst chunk-probe inline (+0.7 +- 1.0, -1.2 +- 2.0, -0.2 +- 0.2)
    probe_c = {}
    for mix, r_, key in (("chat", 20, "chat_20"), ("rag", 12, "rag_12"), ("longctx", 5, "longctx_5")):
        diffs = []
        for s in (0, 1, 2):
            vp = pick(burst_chunk_rows, mix=mix, rate=r_, policy="paks", seed=s)
            nc = pick(burst_chunk_rows, mix=mix, rate=r_, policy="paks_nochunk", seed=s)
            diffs.append(float(nc[0]["joint_slo_pct"]) - float(vp[0]["joint_slo_pct"]))
        probe_c[key] = f"{st.mean(diffs):+.1f} ± {st.stdev(diffs):.1f}"
    ref_probe = {"chat_20": "+0.7 ± 1.0", "rag_12": "-1.2 ± 2.0", "longctx_5": "-0.2 ± 0.2"}
    checks.append({
        "id": "section5_burst_chunk_probe_inline",
        "description": "Section 5 burst-chunk probe: attainment change when removing adaptive chunk (mean ± sample stdev over three seeds, paks_nochunk minus paks)",
        "source": ["data/processed/exp10_burst_chunk.csv"],
        "computed": probe_c, "manuscript": ref_probe, "match": probe_c == ref_probe,
    })

    # 6b. Batch-cap scaling inline (79.5 to 79.7% on chat 40 req/s)
    exp11 = load_csv("exp11_param_sens.csv")
    bvals = [mean_of(pick(exp11, block="bmax", mix="chat", rate=40, policy="paks", bmax_scale=sc), "joint_slo_pct")
             for sc in (0.75, 1.0, 1.25)]
    b_range = f"{min(bvals):.1f} to {max(bvals):.1f}"
    checks.append({
        "id": "section5_batch_cap_scale_inline",
        "description": "Section 5 parameter-sensitivity note: scaling max_batch by 0.75 and 1.25 moves chat PAKS attainment between 79.5% and 79.7%",
        "source": ["data/processed/exp11_param_sens.csv"],
        "computed": b_range, "manuscript": "79.5 to 79.7", "match": b_range == "79.5 to 79.7",
    })

    # 6. Abstract long-context capacity 3.8% below fixed-512 baseline (Sarathi)
    lc_p = capacity(load_rows, "longctx", "paks")
    lc_s = capacity(load_rows, "longctx", "sarathi")
    lc_rel = f"{100.0 * (lc_p / lc_s - 1.0):.1f}%"
    checks.append({
        "id": "abstract_longctx_capacity_inline",
        "description": "Abstract and Section 1: long-context capacity relative to fixed-512 chunked baseline (Sarathi)",
        "source": ["data/processed/exp1_load.csv"],
        "computed": lc_rel, "manuscript": "-3.8%", "match": lc_rel == "-3.8%",
    })

    return checks


# ---------------- main ----------------

def main():
    os.makedirs(OUT, exist_ok=True)
    computed = build_tables()
    report_tables = []
    total_checked = total_matched = total_num = total_txt = 0

    for tnum in range(1, 15):
        meta = TABLES[tnum]
        comp = computed[tnum]
        ref = meta["ref"]
        qualitative = bool(meta.get("qualitative"))
        col_keys = [c[0] for c in meta["columns"]]
        csv_headers = [c[1] for c in meta["columns"]]
        label_headers = meta["label_headers"]

        csv_path = os.path.join(OUT, meta["stem"] + ".csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(label_headers + csv_headers)
            for rk, labels in meta["rows"]:
                row_cells = comp.get(rk, {})
                w.writerow(list(labels) + [row_cells.get(ck, "") for ck in col_keys])

        norm = norm_text if qualitative else norm_num
        mismatches = []
        n_checked = n_matched = 0
        all_keys = list(dict.fromkeys(list(ref.keys()) + list(comp.keys())))
        for rk in all_keys:
            rref = ref.get(rk)
            rcomp = comp.get(rk)
            if rref is None or rcomp is None:
                n_checked += len(col_keys)
                for ck in col_keys:
                    mismatches.append({
                        "row": rk, "column": ck,
                        "computed": (rcomp or {}).get(ck),
                        "manuscript": (rref or {}).get(ck),
                        "explanation": "Row key missing from computed CSV export" if rcomp is None else "Unexpected extra row key in computed CSV export",
                    })
                continue
            for ck in col_keys:
                n_checked += 1
                cv = rcomp.get(ck)
                mv = rref.get(ck)
                if cv is not None and mv is not None and norm(cv) == norm(mv):
                    n_matched += 1
                else:
                    mismatches.append({
                        "row": rk, "column": ck,
                        "computed": cv, "manuscript": mv,
                        "explanation": "Computed value differs from manuscript value (see README notes on rounding or data source)",
                    })
        n_mismatched = len(mismatches)
        total_checked += n_checked
        total_matched += n_matched
        if qualitative:
            total_txt += n_checked
        else:
            total_num += n_checked
        notes = []
        if tnum == 6:
            notes.append("Capacities are linearly interpolated to 90% joint-SLO on the mean-of-3-seeds curve; PAKS vs. best uses unrounded capacities and strongest baseline, matching caption.")
        if tnum == 9:
            notes.append("Delta cache (pp) is the difference of the two reported 1-decimal column means (w/o cache minus PAKS), matching the manuscript arithmetic.")
        if tnum == 11:
            notes.append("Source: exp6_band_mem.csv (shared-cache accounting).")
        if tnum == 10:
            notes.append("exp13_factorial.csv holds all 168 runs (14 (mix, rate, chunk) blocks); Table 10 reports the 8 blocks exported here. Interaction uses unrounded cell means.")
        if tnum in (8, 11):
            notes.append("Hit rate uses cache_hit_pct; in these grids preemption does not fire so cache_hit_pct equals hit_requests_pct (fraction of admitted requests with a cached prefix).")
        if qualitative:
            notes.append("Qualitative positioning matrix; cell texts verified verbatim after LaTeX command stripping.")

        report_tables.append({
            "table": tnum,
            "label": meta["latex_label"],
            "title": meta["title"],
            "kind": "qualitative" if qualitative else "numeric",
            "csv_file": f"output/tables/{meta['stem']}.csv",
            "n_rows": len(meta["rows"]),
            "n_columns": len(col_keys),
            "n_cells_checked": n_checked,
            "n_cells_matched": n_matched,
            "n_cells_mismatched": n_mismatched,
            "mismatches": mismatches,
            "notes": notes,
        })
        print(f"Table {tnum:2d} ({meta['latex_label']:13s}): {n_matched}/{n_checked} cells matched -> {meta['stem']}.csv", flush=True)

    inline_checks = build_inline_checks()
    inline_matched = sum(1 for c in inline_checks if c["match"])
    for c in inline_checks:
        if not c["match"]:
            c["explanation"] = "Inline text value differs from recomputed value; inspect computed vs. manuscript fields."

    summary = {
        "tables_total": 14,
        "quantitative_tables": 13,
        "qualitative_tables": 1,
        "cells_checked_total": total_checked,
        "numeric_cells_checked": total_num,
        "text_cells_checked": total_txt,
        "cells_matched": total_matched,
        "cells_mismatched": total_checked - total_matched,
        "tables_all_matched": sum(1 for t in report_tables if t["n_cells_mismatched"] == 0),
        "inline_checks_total": len(inline_checks),
        "inline_checks_matched": inline_matched,
    }
    report = {
        "generated_by": "code/03_analysis.py",
        "reference_source": "Submitted manuscript to The Journal of Supercomputing (LaTeX table environments tab:workloads .. tab:fair)",
        "verification_method": "Cell values are formatted from data/processed CSVs / package constants at manuscript precision and compared against manuscript_reference.py after LaTeX markup and thousands-separator normalization. Boldface highlighting and table caption LaTeX math are not compared.",
        "summary": summary,
        "tables": report_tables,
        "inline_checks": inline_checks,
    }
    rep_path = os.path.join(OUT, "verification_report.json")
    with open(rep_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"\nSummary: {total_matched}/{total_checked} data cells matched across 14 tables "
          f"({summary['cells_mismatched']} mismatches); "
          f"{inline_matched}/{len(inline_checks)} inline checks matched.")
    print(f"Report written to {os.path.relpath(rep_path, REPO_ROOT)}")
    if summary["cells_mismatched"] or inline_matched != len(inline_checks):
        sys.exit(1)


if __name__ == "__main__":
    main()
