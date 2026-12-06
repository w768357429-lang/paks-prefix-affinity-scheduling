"""Trace a single request's state transitions."""
import heapq
from paks import A100, A10, Worker, make_requests
import paks.sim as S

CLUSTER = [A100, A100, A100, A100, A10, A10, A10, A10]

ws = [Worker(i, g) for i, g in enumerate(CLUSTER)]
reqs = make_requests(60, mix="chat", rate=4.0, seed=0)

sim = S.Simulator(ws, reqs, policy="vllm")
target = reqs[0]
orig_complete = sim.completed.append


def log(msg):
    print(msg)


# replicate run() with prints (kept in sync with sim.py)
sim.completed = []
arrivals = sorted(reqs, key=lambda r: (r.arrival, r.rid))
idx, n = 0, len(arrivals)
heap = [(w.clock, w.wid) for w in sim.workers]
heapq.heapify(heap)
step = 0

while heap and step < 3000:
    step += 1
    now, wid = heapq.heappop(heap)
    w = sim.workers[wid]
    w.clock = now
    while idx < n and arrivals[idx].arrival <= now:
        r = arrivals[idx]
        idx += 1
        wsel = sim.workers[sim._route(r)]
        wsel.waiting.append(r)
        if r is target:
            log(f"t={now:.2f} ARRIVE -> worker {wsel.wid} waiting={len(wsel.waiting)}")
    if not w.running and not w.waiting:
        if idx >= n:
            if not any(x.running or x.waiting for x in sim.workers):
                break
            continue
        heapq.heappush(heap, (max(now + 0.01, arrivals[idx].arrival), wid))
        continue

    if target in w.waiting or target in w.running:
        log(f"t={now:.2f} w={wid} run={len(w.running)} wait={len(w.waiting)} "
            f"pre={target.prefill_done} gen={target.gen_done} mem={w.mem_used}")

    if w.waiting and len(w.running) < w.gpu.max_batch:
        w.waiting.sort(key=lambda r: sim._order_key(r, w, now))
        for cand in w.waiting:
            if cand.prompt_len + 128 <= w.free_mem():
                w.waiting.remove(cand)
                w.running.append(cand)
                if cand is target:
                    log(f"   ADMIT at t={now:.2f}")
                break

    batch = w.running[: w.gpu.max_batch]
    decoding = [r for r in batch if r.prefill_done >= r.prompt_len]
    prefilling = [r for r in batch if r.prefill_done < r.prompt_len]
    prefill_tokens = 0
    if prefilling:
        prefill_tokens = min(sim._chunk(w), prefilling[0].prompt_len - prefilling[0].prefill_done)
    t_pre = prefill_tokens / w.gpu.prefill_rate + w.gpu.prefill_overhead if prefill_tokens else 0.0
    t_dec = (w.gpu.dec_base + w.gpu.dec_per_seq * len(decoding)) if decoding else 0.0
    it = t_pre + t_dec or 0.2

    for r in decoding:
        r.gen_done += 1
        r.mem_held += 1
        w.mem_used += 1
        if r.gen_done >= r.gen_len:
            r.finish = now + it
            w.running.remove(r)
            w.mem_used -= r.mem_held
            r.mem_held = 0
            if r is target:
                log(f"   DONE at t={now+it:.2f} first={r.first_token:.2f}")

    if prefill_tokens:
        p = prefilling[0]
        p.prefill_done += prefill_tokens
        p.mem_held += prefill_tokens
        w.mem_used += prefill_tokens
        if p.prefill_done >= p.prompt_len:
            p.first_token = now + it
            if p is target:
                log(f"   PREFILLED at t={now+it:.2f} prompt={p.prompt_len}")

    heapq.heappush(heap, (now + it, wid))

print("final:", [(r.rid, round(r.arrival, 1), round(r.first_token, 1), round(r.finish, 1))
                 for r in reqs[:6]], "steps", step)
