"""PAKS simulator: iteration-level simulation of LLM serving on heterogeneous GPU clusters.

KV-cache accounting modes (`Simulator(..., one_charge=...)`):
  - `one_charge=False` (default): per-request reservation accounting (used by the main
    load, heterogeneity, prefix, ablation and chunk-sweep grids).
  - `one_charge=True`: shared-cache borrowing accounting, in which cached prefix blocks
    are counted once per worker and borrowed (not re-allocated) by a cache hit; borrowers
    pin those blocks against eviction. The router / admission overrides (`router=`, `admit=`)
    provide the controlled 2x2 factorial cells reported in Table 10.


Models continuous batching, chunked prefill, token-granular KV capacity, per-worker
prefix caches and pluggable routing/scheduling policies. Cost parameters follow
published 7B-class measurements on A100-80GB and A10-class GPUs (paper Sec. 5.1).
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class GPUProfile:
    name: str
    prefill_rate: float      # tokens per second
    prefill_overhead: float  # seconds per prefill chunk
    dec_base: float          # seconds per decode iteration (fixed)
    dec_per_seq: float       # seconds per decode iteration per sequence
    kv_capacity: int         # tokens
    max_batch: int


# 7B-class model, KV cost ~128 KB/token; weights ~14 GB in fp16, leaving
# ~66 GB (A100-80G) and ~10 GB (A10-24G) for KV blocks.
A100 = GPUProfile("A100-80G", 7_000.0, 0.002, 0.0075, 0.00042, 480_000, 64)
A10 = GPUProfile("A10-24G", 2_600.0, 0.0035, 0.016, 0.00095, 80_000, 48)


@dataclass
class Request:
    rid: int
    group: int
    prefix_len: int
    uniq_len: int
    gen_len: int
    arrival: float
    ttft_slo: float
    tpot_slo: float
    prefill_done: int = 0
    gen_done: int = 0
    mem_held: int = 0
    first_token: float = -1.0
    finish: float = -1.0
    worker: int = -1
    recompute: int = 0
    tier: int = 1

    @property
    def prompt_len(self) -> int:
        return self.prefix_len + self.uniq_len


class Worker:
    __slots__ = ("wid", "gpu", "clock", "running", "waiting", "cache", "cache_lru",
                 "mem_used", "busy_time", "preemptions", "cache_hits", "cache_lookups",
                 "served", "admitted_total", "borrow", "hit_tokens", "prompt_tokens")

    def __init__(self, wid: int, gpu: GPUProfile):
        self.wid = wid
        self.gpu = gpu
        self.clock = 0.0
        self.running: List[Request] = []
        self.waiting: List[Request] = []
        self.cache: Dict[int, int] = {}
        self.cache_lru: Dict[int, float] = {}
        self.mem_used = 0
        self.busy_time = 0.0
        self.preemptions = 0
        self.cache_hits = 0
        self.cache_lookups = 0
        self.served = 0
        self.admitted_total = 0
        self.hit_tokens = 0
        self.prompt_tokens = 0
        self.borrow = {}

    def free_mem(self) -> int:
        return self.gpu.kv_capacity - self.mem_used

    def cached_tokens(self, group: int) -> int:
        return self.cache.get(group, 0)

    def evict_until(self, need: int) -> None:
        """Evict LRU cached prefixes until `need` tokens are free (if possible)."""
        while need > self.free_mem() and self.cache_lru:
            avail = [k for k in self.cache_lru if self.borrow.get(k, 0) == 0]
            if not avail:
                break
            victim = min(avail, key=self.cache_lru.get)
            self.mem_used -= self.cache.pop(victim, 0)
            self.cache_lru.pop(victim, None)

    def touch_cache(self, group: int, tokens: int, now: float) -> None:
        if tokens <= 0:
            return
        if group in self.cache:
            self.cache_lru[group] = now
            return
        self.evict_until(tokens)
        if tokens <= self.free_mem():
            self.cache[group] = tokens
            self.cache_lru[group] = now
            self.mem_used += tokens


class Simulator:
    def __init__(self, workers: List[Worker], requests: List[Request],
                 policy: str = "paks", chunk: int = 512, seed: int = 0,
                 warmup: float = 0.0, band_rel: float = 0.8,
                 band_abs: float = 0.005,
                 affinity_rel: float = 0.05, affinity_abs: float = 0.005,
                 router=None, admit=None, one_charge: bool = False):
        self.workers = workers
        self.requests = requests
        self.policy = policy
        self.chunk = chunk
        self.seed = seed
        self.warmup = warmup
        self.band_rel = band_rel
        self.band_abs = band_abs
        self.affinity_rel = affinity_rel
        self.affinity_abs = affinity_abs
        self.one_charge = one_charge
        # optional explicit overrides for controlled factorial cells; None keeps policy-implied behaviour
        self.router = router
        self.admit = admit
        self.completed: List[Request] = []
        self.started_at: Dict[int, float] = {}
        self.stat = {"drain": 0, "iters": 0, "chunk_tokens": 0, "prefill_iters": 0,
                     "chunk_low": 0, "chunk_high": 0, "chunk_free": 0, "chunk_nobudget": 0}

    # ---------------- routing ----------------
    @staticmethod
    def _load(w: Worker) -> float:
        """Estimated seconds of committed work on a worker (prefill + decode)."""
        q = sum(r.prompt_len for r in w.waiting) / w.gpu.prefill_rate \
            + len(w.waiting) * w.gpu.prefill_overhead
        d = 0.0
        for r in w.running:
            d += max(0, r.gen_len - r.gen_done) * w.gpu.dec_per_seq
            d += max(0, r.prompt_len - r.prefill_done) / w.gpu.prefill_rate
        return q + d

    def _route(self, r: Request) -> int:
        if self.policy == "preble":
            # PROBE baseline: route to the worker holding the most of the
            # request's prefix, but only if its estimated latency stays inside a
            # relative+absolute threshold of the least-loaded worker; otherwise
            # fall back to least-loaded. Engine behaves like vLLM (no band gate,
            # no KV-aware admission, single-pass prefill).
            best = min(self.workers, key=lambda w: (self._load(w), w.wid))
            base = self._load(best)
            limit = base * (1.0 + self.affinity_rel) + self.affinity_abs
            cands = []
            for w in self.workers:
                hit = w.cached_tokens(r.group)
                if hit <= 0:
                    continue
                remaining = max(1, r.uniq_len)
                if w.free_mem() < remaining + 128:
                    continue
                est = self._load(w) + remaining / w.gpu.prefill_rate + w.gpu.prefill_overhead
                cands.append((hit, -est, w.wid, est))
            if cands:
                cands.sort(reverse=True)
                hit, neg, wid, est = cands[0]
                if est <= limit:
                    return wid
            return best.wid
        if self.router == "least":
            w = min(self.workers, key=lambda w: (self._load(w), w.wid))
            return w.wid
        if self.policy in ("vllm", "sjf", "sarathi", "slasched", "paks_noprefix",
                           "paks_nocache"):
            w = min(self.workers, key=lambda w: (self._load(w), w.wid))
            return w.wid
        best, best_score = 0, math.inf
        scored = []
        for w in self.workers:
            hit = w.cached_tokens(r.group)
            remaining = max(1, r.uniq_len) if hit else r.prompt_len
            est_prefill = remaining / w.gpu.prefill_rate + w.gpu.prefill_overhead
            score = self._load(w) + est_prefill
            if w.free_mem() < remaining + 128:
                score += 1e6
            scored.append((score, w.wid, hit))
            if score < best_score:
                best, best_score = w.wid, score
        # prefix affinity is taken only inside a narrow latency band, so that a
        # cache hit can never pull a request onto an already congested worker
        band = best_score * (1.0 + self.band_rel) + self.band_abs
        near = [s for s in scored if s[0] <= band]
        near.sort(key=lambda s: (-s[2], s[0]))
        return near[0][1] if near else best

    # ---------------- ordering ----------------
    def _order_key(self, r: Request, w: Worker, now: float):
        if self.router is not None or self.admit is not None:
            return (r.arrival, r.rid)   # controlled 2x2: FCFS
        if self.policy in ("vllm", "sarathi", "preble"):
            return (r.arrival, r.rid)
        if self.policy == "sjf":
            return (r.prompt_len, r.arrival)
        if self.policy == "paks_nolaxity":
            return (r.arrival, r.rid)
        if self.policy.startswith("paks"):
            # overloaded worker: deadline-aware ordering cannot help any more,
            # so fall back to shortest-job-first to maximise completions
            if w.waiting and self._load(w) > 1.5 * min(x.ttft_slo for x in w.waiting):
                return (r.prompt_len, r.arrival)
        hit = w.cached_tokens(r.group)
        est = (int(0.6 * r.uniq_len) if hit else r.prompt_len) / w.gpu.prefill_rate
        return ((r.arrival + r.ttft_slo) - now - est, r.rid)   # least laxity first

    # ---------------- chunk ----------------
    def _chunk(self, w: Worker) -> int:
        if self.router is not None or self.admit is not None:
            return self.chunk   # controlled 2x2: fixed chunk
        if self.policy in ("vllm", "sjf", "preble"):
            return 10 ** 9
        if self.policy in ("sarathi", "slasched", "paks_nochunk"):
            return self.chunk
        # PAKS: size the prefill chunk against the tightest per-token deadline
        # of the sequences already decoding on this worker.
        b = min(len(w.running), w.gpu.max_batch)
        dec = (w.gpu.dec_base + w.gpu.dec_per_seq * b) if b else 0.0
        # drain mode: when the queue is already far beyond its TTFT deadline,
        # prioritise throughput over per-token latency
        if w.waiting and self._load(w) > 0.5 * min(r.ttft_slo for r in w.waiting):
            self.stat["drain"] += 1
            return 1024
        slo = min((r.tpot_slo for r in w.running), default=0.05)
        budget = slo - dec
        if budget <= 0:
            self.stat["chunk_nobudget"] += 1
            return 512
        raw = budget * w.gpu.prefill_rate
        # 512 tokens is the smallest chunk that keeps prefill efficiency high
        if raw < 512:
            self.stat["chunk_low"] += 1
            return 512
        if raw > 1024:
            self.stat["chunk_high"] += 1
            return 1024
        self.stat["chunk_free"] += 1
        return int(raw)

    # ---------------- main ----------------
    def run(self) -> Dict[str, float]:
        arrivals = sorted(self.requests, key=lambda r: (r.arrival, r.rid))
        idx, n = 0, len(arrivals)
        heap = [(w.clock, w.wid) for w in self.workers]
        heapq.heapify(heap)
        cap = sum(w.gpu.kv_capacity for w in self.workers)
        mem_sum_samples = 0.0
        samples = 0
        mem_peak = 0.0
        progress = 0.0

        while heap:
            now, wid = heapq.heappop(heap)
            w = self.workers[wid]
            w.clock = now
            if now - progress > 600.0:      # no forward progress for 10 sim-minutes
                break

            while idx < n and arrivals[idx].arrival <= now:
                r = arrivals[idx]
                idx += 1
                self.workers[self._route(r)].waiting.append(r)

            if not w.running and not w.waiting:
                if idx >= n:
                    if not any(x.running or x.waiting for x in self.workers):
                        break
                    continue
                heapq.heappush(heap, (max(now + 0.01, arrivals[idx].arrival), wid))
                continue

            # admission: pick the head of the queue that fits
            if w.waiting and len(w.running) < w.gpu.max_batch:
                w.waiting.sort(key=lambda r: self._order_key(r, w, now))
                for cand in w.waiting:
                    w.evict_until(cand.prompt_len + 128)
                    hit = 0 if self.policy == "paks_nocache" else w.cached_tokens(cand.group)
                    w.cache_lookups += 1
                    need = cand.prompt_len - hit + 128
                    if need <= w.free_mem():
                        w.waiting.remove(cand)
                        if self.one_charge:
                            w.prompt_tokens += cand.prompt_len
                            w.hit_tokens += hit
                        if hit:
                            w.cache_hits += 1
                            cand.prefill_done = hit
                            cand.mem_held += hit
                            if self.one_charge:
                                cand.borrowed = getattr(cand, "borrowed", 0) + hit
                                w.borrow[cand.group] = w.borrow.get(cand.group, 0) + 1
                            else:
                                w.mem_used += hit
                        w.running.append(cand)
                        w.admitted_total += 1
                        self.started_at[cand.rid] = now
                        break
                    # baselines reclaim memory by recomputing the newest request
                    if (self.admit or ("preempt" if self.policy in ("vllm", "sjf", "sarathi", "preble") else "reserve")) == "preempt" and w.running:
                        victim = w.running.pop()
                        w.mem_used -= victim.mem_held
                        victim.mem_held = 0
                        victim.prefill_done = 0
                        victim.gen_done = 0
                        victim.first_token = -1.0
                        victim.recompute += 1
                        w.preemptions += 1
                        w.waiting.append(victim)
                        break

            batch = w.running[: w.gpu.max_batch]
            decoding = [r for r in batch if r.prefill_done >= r.prompt_len]
            prefilling = [r for r in batch if r.prefill_done < r.prompt_len]

            prefill_tokens = 0
            if prefilling:
                prefill_tokens = min(self._chunk(w), prefilling[0].prompt_len - prefilling[0].prefill_done)
                if prefill_tokens <= 0:
                    prefill_tokens = 0
            t_pre = 0.0
            if prefill_tokens:
                self.stat["prefill_iters"] += 1
                self.stat["chunk_tokens"] += prefill_tokens
                t_pre = prefill_tokens / w.gpu.prefill_rate + w.gpu.prefill_overhead
            t_dec = (w.gpu.dec_base + w.gpu.dec_per_seq * len(decoding)) if decoding else 0.0
            it = t_pre + t_dec
            if it <= 0:
                it = 0.2
            w.busy_time += it
            mem_sum_samples += w.mem_used
            samples += 1
            mem_peak = max(mem_peak, w.mem_used / w.gpu.kv_capacity)
            if decoding or prefill_tokens:
                progress = now + it

            for r in decoding:
                r.gen_done += 1
                r.mem_held += 1
                w.mem_used += 1
                if r.gen_done >= r.gen_len:
                    r.finish = now + it
                    w.running.remove(r)
                    if self.one_charge:
                        w.mem_used -= (r.mem_held - getattr(r, "borrowed", 0))
                    else:
                        w.mem_used -= r.mem_held
                    r.mem_held = 0
                    if self.one_charge and w.borrow.get(r.group, 0) > 0:
                        w.borrow[r.group] -= 1
                    w.served += 1
                    self.completed.append(r)

            if prefill_tokens:
                p = prefilling[0]
                p.prefill_done += prefill_tokens
                p.mem_held += prefill_tokens
                w.mem_used += prefill_tokens
                if p.prefill_done >= p.prompt_len:
                    p.first_token = now + it
                    if self.policy != "paks_nocache":
                        w.touch_cache(p.group, min(p.prefix_len, 1024), now)

            nxt = now + it
            heapq.heappush(heap, (nxt, wid))

        return self._metrics(cap, mem_sum_samples, samples, mem_peak)

    def _metrics(self, cap: int, mem_sum: float, samples: int,
                 mem_peak: float = 0.0) -> Dict[str, float]:
        done_all = [r for r in self.completed if r.first_token >= 0]
        done = [r for r in done_all if r.arrival >= self.warmup] or done_all
        n = max(1, len([r for r in self.requests if r.arrival >= self.warmup]))
        ttft_ok = tpot_ok = joint = 0
        ttfts, tpots = [], []
        for r in done:
            ttft = r.first_token - r.arrival
            tpot = (r.finish - r.first_token) / max(1, r.gen_len - 1)
            ttfts.append(ttft)
            tpots.append(tpot)
            a = ttft <= r.ttft_slo
            b = tpot <= r.tpot_slo
            ttft_ok += int(a)
            tpot_ok += int(b)
            joint += int(a and b)
        horizon = max((r.finish for r in done), default=1.0) - self.warmup
        horizon = max(horizon, 1e-3)
        # per-tenant-tier attainment, and Jain fairness over tier goodput
        tier_good = {0: 0, 1: 0, 2: 0}
        tier_n = {0: 0, 1: 0, 2: 0}
        for r in done:
            t = r.tier
            tier_n[t] = tier_n.get(t, 0) + 1
            ttft = r.first_token - r.arrival
            tpot = (r.finish - r.first_token) / max(1, r.gen_len - 1)
            if ttft <= r.ttft_slo and tpot <= r.tpot_slo:
                tier_good[t] = tier_good.get(t, 0) + 1
        xs = [tier_good[t] / horizon for t in (0, 1, 2)]
        s1, s2 = sum(xs), sum(x * x for x in xs)
        jain = (s1 * s1) / (3.0 * s2) if s2 > 0 else 0.0
        out = {
            "n_arrivals": n,
            "n_done": len(done),
            "ttft_slo_pct": 100.0 * ttft_ok / n,
            "tpot_slo_pct": 100.0 * tpot_ok / n,
            "joint_slo_pct": 100.0 * joint / n,
            "goodput_rps": joint / horizon,
            "throughput_tps": sum(r.gen_len for r in done) / horizon,
            "ttft_mean_ms": 1000 * sum(ttfts) / max(1, len(ttfts)),
            "ttft_p99_ms": 1000 * _pct(ttfts, 99),
            "tpot_mean_ms": 1000 * sum(tpots) / max(1, len(tpots)),
            "tpot_p99_ms": 1000 * _pct(tpots, 99),
            "preemptions": sum(w.preemptions for w in self.workers),
            "chunk_low": self.stat["chunk_low"],
            "chunk_high": self.stat["chunk_high"],
            "chunk_free": self.stat["chunk_free"],
            "chunk_nobudget": self.stat["chunk_nobudget"],
            "drain_steps": self.stat["drain"],
            "cache_hit_pct": 100.0 * sum(w.cache_hits for w in self.workers) / max(
                1, sum(w.cache_lookups for w in self.workers)),
            "mem_util_pct": 100.0 * mem_sum / max(1, samples) / cap,
            "mem_peak_pct": 100.0 * mem_peak,
            "fair_jain": jain,
            "sim_span_s": horizon,
        }
        for t in (0, 1, 2):
            out[f"tier{t}_slo_pct"] = 100.0 * tier_good[t] / max(1, tier_n[t])
        if self.one_charge:
            out["hit_tokens_pct"] = 100.0 * sum(w.hit_tokens for w in self.workers) / max(
                1, sum(w.prompt_tokens for w in self.workers))
            out["hit_requests_pct"] = 100.0 * sum(w.cache_hits for w in self.workers) / max(
                1, sum(w.admitted_total for w in self.workers))
        return out


def _pct(xs: List[float], p: float) -> float:
    if not xs:
        return 0.0
    ys = sorted(xs)
    k = min(len(ys) - 1, int(round((p / 100.0) * (len(ys) - 1))))
    return ys[k]
