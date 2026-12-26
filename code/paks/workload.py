"""Synthetic workloads parameterised by public LLM-serving trace statistics.

Prompt/output length distributions follow the log-normal fits reported for the
Azure LLM inference traces and ShareGPT-style conversations; prefix groups model
shared system prompts / few-shot blocks, sampled with a Zipf popularity law.
"""
from __future__ import annotations

import numpy as np

from .sim import Request

MIXES = {
    # chat: short prompts, medium outputs
    "chat": dict(uniq_mu=5.0, uniq_sigma=0.75, gen_mu=4.4, gen_sigma=0.85,
                 ttft_slo=1.0, tpot_slo=0.050),
    # retrieval-augmented: long prompts, short outputs
    "rag": dict(uniq_mu=6.9, uniq_sigma=0.60, gen_mu=4.6, gen_sigma=0.70,
                ttft_slo=2.5, tpot_slo=0.080),
    # long-context document QA: very long prompts, short answers
    "longctx": dict(uniq_mu=8.0, uniq_sigma=0.55, gen_mu=4.2, gen_sigma=0.65,
                    ttft_slo=4.0, tpot_slo=0.100),
    # batch summarisation: medium prompts, long outputs (decode-dominated)
    "batch": dict(uniq_mu=6.2, uniq_sigma=0.55, gen_mu=6.4, gen_sigma=0.50,
                  ttft_slo=3.0, tpot_slo=0.060),
}

PREFIX_CHOICES = np.array([128, 256, 512, 1024])


def make_requests(n: int, mix: str = "chat", rate: float = 8.0,
                  n_groups: int = 2000, zipf_a: float = 1.1,
                  seed: int = 0, prefix_scale: float = 1.0,
                  slo_jitter: bool = True) -> list[Request]:
    rng = np.random.default_rng(seed)
    cfg = MIXES[mix]
    # group popularity
    w = 1.0 / np.arange(1, n_groups + 1) ** zipf_a
    w = w / w.sum()
    groups = rng.choice(n_groups, size=n, p=w)
    plens = PREFIX_CHOICES[rng.integers(0, len(PREFIX_CHOICES), size=n_groups)]
    uniq = np.clip(rng.lognormal(cfg["uniq_mu"], cfg["uniq_sigma"], size=n), 16, 8192).astype(int)
    gen = np.clip(rng.lognormal(cfg["gen_mu"], cfg["gen_sigma"], size=n), 8, 1024).astype(int)
    gaps = rng.exponential(1.0 / rate, size=n)
    arrivals = np.cumsum(gaps)
    # tenants buy different service tiers: {0.6, 1.0, 1.6} x the reference SLO
    tiers = np.array([0.6, 1.0, 1.6])
    tid = rng.choice(3, size=n, p=[0.25, 0.5, 0.25]) if slo_jitter else np.ones(n, dtype=int)
    mult = tiers[tid]

    reqs = []
    for i in range(n):
        g = int(groups[i])
        reqs.append(Request(
            rid=i, group=g,
            prefix_len=int(plens[g] * prefix_scale),
            uniq_len=int(uniq[i]), gen_len=int(gen[i]),
            arrival=float(arrivals[i]),
            ttft_slo=cfg["ttft_slo"] * float(mult[i]),
            tpot_slo=cfg["tpot_slo"] * float(mult[i]),
            tier=int(tid[i])))
    return reqs


def bursty_arrivals(n: int, rate: float, seed: int = 0,
                    mean_burst: float = 0.2, spike: float = 4.0):
    """Markov-modulated Poisson process: background rate with periodic spikes."""
    rng = np.random.default_rng(seed + 7919)
    times, t = [], 0.0
    seg_end = mean_burst
    cur = rate
    while len(times) < n:
        t += rng.exponential(1.0 / cur)
        if t > seg_end:
            seg_end = t + mean_burst
            cur = rate * (spike if rng.random() < 0.5 else 0.25)
        times.append(t)
    return np.array(times)


TRACE_SPECS = {
    # public traces: Azure LLM inference traces (2023) and BurstGPT (2024)
    "azure_conv": dict(file="AzureLLMInferenceTrace_conv.csv", ts="TIMESTAMP",
                       ctx="ContextTokens", gen="GeneratedTokens",
                       ttft_slo=1.0, tpot_slo=0.050),
    "azure_code": dict(file="AzureLLMInferenceTrace_code.csv", ts="TIMESTAMP",
                       ctx="ContextTokens", gen="GeneratedTokens",
                       ttft_slo=2.5, tpot_slo=0.080),
    "burstgpt": dict(file="BurstGPT_1.csv", ts="Timestamp",
                     ctx="Request tokens", gen="Response tokens",
                     ttft_slo=1.0, tpot_slo=0.050),
}


def make_requests_from_trace(trace_dir: str, name: str, n: int = 1400,
                             rate: float = 30.0, start: int = 0, seed: int = 0,
                             n_groups: int = 2000, zipf_a: float = 1.1):
    """Replay a window of a public trace: empirical arrivals and lengths.

    Arrival shape and length distributions are taken verbatim from the measured
    trace (a contiguous window, so burstiness is preserved); the inter-arrival
    times of the window are rescaled so that the mean rate equals `rate`.
    Prefix groups are not observable in these traces, so group popularity and
    prefix lengths are drawn as in the synthetic generator, capped at half the
    prompt length.
    """
    import os

    import pandas as pd

    spec = TRACE_SPECS[name]
    df = pd.read_csv(os.path.join(trace_dir, spec["file"]), usecols=[spec["ts"], spec["ctx"], spec["gen"]])
    df = df.dropna().iloc[start:start + n].reset_index(drop=True)
    if pd.api.types.is_numeric_dtype(df[spec["ts"]]):
        arr = df[spec["ts"]].to_numpy(dtype=float)
        arr = arr - arr[0]
    else:
        t = pd.to_datetime(df[spec["ts"]])
        arr = (t - t.iloc[0]).dt.total_seconds().to_numpy(dtype=float)
    span = max(arr[-1], 1e-6)
    # rescale the window onto [0, n/rate] so that the mean offered rate is `rate`
    arr = arr * (n / rate) / span

    rng = np.random.default_rng(seed)
    w = 1.0 / np.arange(1, n_groups + 1) ** zipf_a
    w = w / w.sum()
    groups = rng.choice(n_groups, size=n, p=w)
    plens = PREFIX_CHOICES[rng.integers(0, len(PREFIX_CHOICES), size=n_groups)]

    ctx = np.clip(df[spec["ctx"]].to_numpy(dtype=int), 16, 16384)
    gen = np.clip(df[spec["gen"]].to_numpy(dtype=int), 4, 1024)
    tiers = np.array([0.6, 1.0, 1.6])
    tid = rng.choice(3, size=n, p=[0.25, 0.5, 0.25])

    reqs = []
    for i in range(n):
        g = int(groups[i])
        pl = int(min(plens[g], 0.5 * ctx[i]))
        reqs.append(Request(
            rid=i, group=g, prefix_len=pl,
            uniq_len=int(ctx[i] - pl), gen_len=int(gen[i]),
            arrival=float(arr[i]),
            ttft_slo=spec["ttft_slo"] * float(tiers[tid[i]]),
            tpot_slo=spec["tpot_slo"] * float(tiers[tid[i]]),
            tier=int(tid[i])))
    return reqs
