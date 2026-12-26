# Data Dictionary (`data/processed`)

This directory holds the per-run simulation results shipped with the repository, plus three hardware/placement calibration records.

- **One row = one run** for a specific workload/mix, arrival rate, policy (and `router`/`admit` or perturbation where applicable) and random `seed`. Values in `data/processed/` are **not** pre-averaged over seeds and are written at full float precision (paper rounding happens in `code/03_analysis.py`).
- **Pipeline layout**
  - `code/01_run_grid.py` runs the canonical blocks into `code/results/` (gitignored intermediate directory). `code/01_clean.py` runs `01_run_grid.py` and mirrors the blocks produced in that invocation into `data/processed/`. Blocks skipped in a given invocation (via `--blocks`, or `exp8_trace` when public trace files are absent) **do not overwrite** existing `data/processed/` CSVs.
  - `code/02_features.py` (thin wrapper around `code/02_aggregate.py` with `PAKS_INPUT=data/processed`) writes derived aggregates into `code/agg/` (gitignored): `exp1_load.csv` (by `mix, rate, policy`), `exp2_hetero.csv` (by `mix, cluster, policy`), `exp3_prefix.csv` (by `mix, zipf, prefix_scale, policy`), `exp4_ablation.csv` (by `mix, rate, policy`), `exp5_burst.csv` (by `mix, policy`) — each with `<metric>_mean` and `<metric>_std` columns for the 10 metrics in `02_aggregate.py` — plus `capacity90.csv` (auxiliary quick capacity summary). Read by `code/03_figures.py` for Figures 2–6 (`load()` reads `code/agg/`).
  - `code/03_analysis.py` (Python standard library only) reads `data/processed/` CSVs and package constants directly and exports all 14 manuscript tables to `output/tables/table01_*.csv` … `table14_*.csv` plus `output/tables/verification_report.json`. For manuscript-precision capacity ratios, use `output/tables/table06_capacity.csv` from `03_analysis.py` (unrounded interpolation).
  - `code/03_figures.py` renders Figures 1–8 to `output/figures/*.pdf` (vector). Figures 2–6(a,b) read `code/agg/` (so run `02_features.py` first); Figure 7 reads `data/processed/exp6_band.csv` and Figure 8 reads `data/processed/exp1_load.csv` directly from `data/processed/`.

## Two KV-cache accounting modes

`code/paks/sim.py` (`Simulator(..., one_charge=...)`) supports two KV-cache accounting modes via the `one_charge` flag:

- `one_charge=False` (default, per-request reservation): an admitted cache hit adds its prefix tokens to the worker's `mem_used` counter; cached blocks remain evictable.
- `one_charge=True` (shared-cache borrowing, as described in the Table 3 caption): a cache hit borrows resident prefix blocks so their KV tokens are charged once on the worker and pinned against eviction while borrowed; `hit_tokens_pct` and `hit_requests_pct` are also recorded.

## 1. File inventory in `data/processed/`

All 20 files below are tracked in git (**18 CSVs and 2 JSON files**: 14 unchanged from v1.0.0 byte-for-byte, 3 updated CSVs and 3 new CSVs). CSV headers produced by `01_run_grid.py` are alphabetically sorted column names.

| File | Rows | Generator | `one_charge` | Used in manuscript | Status / notes |
|---|---:|---|---|---|---|
| `exp1_load.csv` | 360 | `01_clean.py` (`exp1_load`) | `False` | Tables 6, 7, 14; Figures 2, 3, 8; Section 5 conversational/capacity inlines and Figure 6 caption cross-references | Main load grid: 4 families x 5 rates x 6 policies x 3 seeds on `hetero_4_4` (`affinity_rel=0.5, affinity_abs=0.05`). Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp1_mem.csv` | 360 | `01_clean.py` (`exp1_mem`) | `True` | Table 3 (`chat, 50`, `rag, 20`, `batch, 20` req/s x `vllm`, `preble`, `paks`); memory-pressure discussion | Same 360 configurations (all 6 `POLICIES`, 4 families x 5 rates x 3 seeds) as `exp1_load.csv` under `one_charge=True`; Table 3 displays the 3 policies `vllm`, `preble`, `paks` at 3 `(mix, rate)` points (9 rows). **New in v1.1.0.** |
| `exp2_hetero.csv` | 288 | `01_clean.py` (`exp2_hetero`) | `False` | Figure 4 | Clusters `hetero_4_4` (4xA100+4xA10), `homog_a100` (8xA100), `homog_a10` (8xA10), `hetero_6_2` (6xA100+2xA10) with compute-scaled rates (`CLUSTER_SCALE` 1.0 / 1.7 / 0.5 / 1.35). Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp3_prefix.csv` | 288 | `01_clean.py` (`exp3_prefix`) | `False` | Table 8 (`prefix_scale == 1.0` subset) and Figure 5 | Cartesian grid: 2 `(mix, rate)` points (`chat` 30, `rag` 16 req/s) x `zipf` in `{0.0, 0.8, 1.1, 1.4}` (4) x `prefix_scale` in `{0.5, 1.0, 2.0}` (3) x 4 policies (`vllm`, `slasched`, `preble`, `paks`) x 3 seeds = 288 rows (`affinity_rel=0.5, affinity_abs=0.05`, `hetero_4_4`). Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp4_ablation.csv` | 90 | `01_clean.py` (`exp4_ablation`) | `False` | Table 9, Figure 6(a), Table 9 caption tier/Jain changes, Section 5 chunk-clamp discussion | 3 families (`chat` 30/50, `rag` 12/20, `longctx` 5/9 req/s) x 5 variants (`paks` and 4 ablations) x 3 seeds. Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp4_ablation_tiers.csv` | 90 | `01_clean.py` (`exp4_ablation_tiers`) / `04_tiers.py` | `False` | Per-tier ablation companion metrics | Same 90 configurations as `exp4_ablation.csv` (identical values; kept for continuity with v1.0.0 filename). Unchanged in v1.1.0. |
| `exp5_burst.csv` | 54 | `01_clean.py` (`exp5_burst`) | `True` | Figure 6(b) and Section 5 *Bursts* paragraph (`81.0/57.9/91.1`, etc.) | MMPP bursty arrivals `bursty_arrivals(..., spike=4.0)` at `chat 20`, `rag 12`, `longctx 5` req/s x 6 policies x 3 seeds; uses Simulator default affinity threshold (`affinity_rel=0.05, affinity_abs=0.005`). Runs use MMPP arrivals with `spike=4.0` under shared-cache accounting. |
| `exp6_band.csv` | 189 | `01_clean.py` (`exp6_band`) / `04_band_sweep.py` | `False` | **Figure 7** | `policy=paks` over 9 `(mix, rate)` points x 7 band labels `b0..binf` x 3 seeds (`affinity_rel=0.5, affinity_abs=0.05` overridden by per-band `band_rel`/`band_abs`). Unchanged in v1.1.0 (regenerates byte-identical to v1.0.0). |
| `exp6_band_mem.csv` | 189 | `01_clean.py` (`exp6_band_mem`) / `04_band_sweep.py` | `True` | **Table 11** and band inline comparisons (`29.7 vs. 34.4`, `79.5/78.8`, `41.1/40.2`, gaps `13.1`/`18.3`) | Identical 189 configurations to `exp6_band.csv` run under `one_charge=True`. **New in v1.1.0.** |
| `exp7_sens.csv` | 72 | `01_clean.py` (`exp7_sens`) / `04_cost_perturb.py` | `True` | **Table 12** and Section 5 inline `33.4 against 31.3`, `96.7 against 95.8` | Perturbations `fast` (`prefill_rate` x1.20, decode times x0.80) and `slow` (x0.80, x1.20) on `chat 40`, `rag 20`, `longctx 7` req/s x 4 policies (`paks`, `vllm`, `sarathi`, `preble`) x 3 seeds (`affinity_rel=0.5, affinity_abs=0.05`). Runs use `one_charge=True` across all four policies. |
| `exp8_trace.csv` | 162 | `01_clean.py` (`exp8_trace`) / `04_trace_replay.py` (only when all 3 public trace CSVs exist; otherwise archived CSV kept) | `False` | Table 13 | Public trace replay (`azure_conv`, `azure_code`, `burstgpt`) with synthetic prefix groups. Unchanged in v1.1.0; regenerates byte-for-byte from the public traces. |
| `exp10_burst_chunk.csv` | 36 | `01_clean.py` (`exp10_burst_chunk`) / `04_burst_chunk.py` | `True` | Section 5 burst-chunk probe inline (`+0.7 ± 1.0`, `-1.2 ± 2.0`, `-0.2 ± 0.2` points) | Same MMPP burst arrivals and default affinity threshold as `exp5_burst.csv` with 4 policies `paks`, `paks_nochunk`, `sarathi`, `vllm` x 3 `(mix, rate)` points x 3 seeds. Runs use MMPP arrivals with `spike=4.0` under shared-cache accounting. |
| `chunk_sweep_seeds.csv` | 45 | `01_clean.py` (`chunk_sweep_seeds`) | `False` | **Table 2** | `policy=sarathi` at chat 30 / rag 16 / longctx 7 req/s x `chunk` in `{128, 256, 512, 1024, 2048}` x 3 seeds on `hetero_4_4` (`cluster` column present). Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp11_param_sens.csv` | 126 | `01_clean.py` (`exp11_param_sens`) / `04_sensitivity.py` | `False` | Section 5 parameter-sensitivity inline (`79.5 to 79.7%` on batch-cap scaling) | Two `block` types: `band` (72 rows: `band_rel` in `{0.02, 0.05, 0.1, 0.3, 0.8, inf}` with `band_abs=0.005`, `policy=paks`, on `chat 40, rag 20, longctx 7, batch 30`) and `bmax` (54 rows: `bmax_scale` in `{0.75, 1.0, 1.25}`, `band_rel=0.8`, `band_abs=0.005`, `chat 40` for all 6 `POLICIES`). Unchanged in v1.1.0; regenerates byte-for-byte. |
| `exp12_power_check.csv` | 680 | `code/04_power_check.py` (standalone; writes `code/results/exp12_power_check.csv`, not run by `01_clean.py`) | `False` | Auxiliary 20-seed power context (`exp1` seeds 0–2 plus these seeds 3–19) | Seeds 3..19 for `policy` in `{paks, preble}` over all 20 `(mix, rate)` points on `hetero_4_4` (`band_rel=0.8, affinity_rel=0.5, affinity_abs=0.05`). Unchanged in v1.1.0. |
| `chunk_sweep.csv` | 15 | `code/04_chunk_sweep.py` (standalone; writes `code/results/chunk_sweep.csv`) | `False` | Auxiliary static-chunk summary (Table 2 uses `chunk_sweep_seeds.csv`) | 3-seed mean over `chunk` in `{128, 256, 512, 1024, 2048}` for `sarathi` at chat 30 / rag 16 / longctx 7. The committed CSV stores the 18 core metric columns; re-running `04_chunk_sweep.py` into gitignored `code/results/chunk_sweep.csv` writes the current full metric set (values on shared columns agree exactly). Unchanged in v1.1.0. |
| `hwval.csv` | 18 | Archived GPU device microbenchmark measurements (calibration script `hwval.py` in the authors' calibration environment, not included in this simulation package) | N/A | Cost-model calibration context (Table 5 hardware profiles) | Columns `kind` (`prefill`, `decode`, `chunk`, `prefix_cached`, `prefix_nocache`), `x` (input size), `sec` (measured time), `per_tok_us` (microseconds per token). Unchanged. |
| `hwval_summary.json` | — | Same device calibration measurements (summary JSON) | N/A | Calibration provenance metadata | JSON object with keys `model`, `device`, `dtype`, `hardware`, `transformers`, `torch`, `params_m` and fitted `prefill`/`decode`/`chunk`/`prefix`/`kv`/`kv_ref` entries (contains the host `hardware` platform string). Unchanged. |
| `bench_placement.json` | — | `code/05_bench_placement.py` (`python code/05_bench_placement.py`, default `--n 3000`; writes `code/results/bench_placement.json`, archived copy committed here) | N/A | Section 4.9 control-plane placement cost (`82 µs` mean and `188 µs` p99) | JSON object (`placements: 3000`, `workers: 8`, `profile: "4xA100+4xA10"`, `mean_us: 82.2`, `p50_us: 76.7`, `p99_us: 188.0`, `max_us: 374.0`, `python: "3.13.18"`). Re-running measures wall-clock time on your host CPU, so absolute microsecond timings vary with machine/load; the archived JSON is not overwritten by the script. Unchanged in v1.1.0. |

## 2. Column definitions (simulation CSVs)

| Column | Meaning | Unit / values |
|---|---|---|
| `mix` | Synthetic workload family for simulation-run grids (present in every simulation CSV except `exp8_trace.csv`, which uses `trace` instead; calibration file `hwval.csv` has its own schema below) | `chat` / `rag` / `longctx` / `batch` (Table 1 log-normal fits in `code/paks/workload.py` `MIXES`) |
| `rate` | Target arrival rate | requests/s (float/int) |
| `policy` | Scheduler / placement policy (`exp13_factorial.csv` exception: `'paks'` in every row; factor levels are given by `router` and `admit` / `cell`, not `policy`) | `vllm` (vLLM-style: FCFS, full prefill, preemptive KV eviction), `sjf` (shortest-job-first by prompt), `sarathi` (Sarathi-style: FCFS, fixed 512-token chunked prefill), `slasched` (SLA-sched: least-laxity-first, fixed 512 chunk), `preble` (affinity router without latency band gate and without KV-aware admission), `paks` (full PAKS), and ablations `paks_noprefix` (w/o prefix affinity), `paks_nocache` (w/o prefix cache), `paks_nochunk` (w/o adaptive chunk), `paks_nolaxity` (w/o laxity ordering) |
| `seed` | Random seed | integer (`0`, `1`, `2` in main grids; `3`–`19` in `exp12_power_check.csv`) |
| `cluster` | Worker pool shape | `hetero_4_4` (4xA100 + 4xA10), `homog_a100` (8xA100), `homog_a10` (8xA10), `hetero_6_2` (6xA100 + 2xA10). Present in `exp1_load`, `exp2_hetero`, `chunk_sweep_seeds` and `exp12_power_check` (all `hetero_4_4`); other blocks run on `hetero_4_4` and omit this column. |
| `trace` | Public trace label (column in `exp8_trace.csv` that serves as the workload identifier in place of `mix`) | `azure_conv` / `azure_code` / `burstgpt` |
| `zipf` | Zipf exponent `alpha` of prefix-group popularity | float (`0.0`–`1.4`) |
| `prefix_scale` | Prefix length scale multiplier | float (`0.5`, `1.0`, `2.0`) |
| `chunk` | Prefill chunk setting in config | token count (int) in `chunk_sweep_seeds.csv`; in `exp13_factorial.csv` stored as string `"512"` or `"inf"` (`"inf"` passes `10^9` tokens to `Simulator`, i.e. single-pass prefill) |
| `band` | Routing band label | `b0`, `b02`, `b05`, `b10`, `b30`, `b80`, `binf` (`exp6_band.csv`, `exp6_band_mem.csv`) |
| `band_rel` | Relative routing band width `beta` | float (`0.8` is `Simulator` default); string `"inf"` for the ungated setting in `exp11_param_sens.csv`; `1e9` (`1000000000.0`) for `binf` in band CSVs |
| `band_abs` | Absolute routing band floor `gamma` | seconds (`0.005` = 5 ms, or `0.0` at extreme `b0`/`binf` points) |
| `pert` | Cost-model perturbation (`exp7_sens`) | `fast` (`prefill_rate` x1.2, `dec_base`/`dec_per_seq` x0.8) or `slow` (`prefill_rate` x0.8, decode times x1.2) |
| `block` | Parameter-sweep block (`exp11_param_sens`) | `band` (band width sweep) or `bmax` (batch-cap sweep) |
| `bmax_scale` | Batch-cap scale factor (`exp11_param_sens`) | float (`0.75`, `1.0`, `1.25`); scales `max_batch` of every GPU profile (`max(1, round(cap*scale))`) |
| `router` | Explicit routing override (`exp13_factorial`) | `band` (PAKS latency-banded prefix gate) or `least` (least-loaded worker); queue order fixed to FCFS and chunk fixed to `chunk` |
| `admit` | Explicit memory/admission override (`exp13_factorial`) | `evict` (PAKS-style LRU prefix eviction and queueing, no preemption) or `preempt` (recompute newest running request on memory pressure); `cell` combines `<router>+<admit>` |
| `cell` | Factorial cell label (`exp13_factorial`) | `band+evict`, `band+preempt`, `least+evict`, `least+preempt` |
| `n_arrivals` | Denominator `n` for SLO attainment percentages (`ttft_slo_pct`, `tpot_slo_pct`, `joint_slo_pct`) | number of requests with `arrival >= warmup` (`max(1, count)`); warmup requests are excluded |
| `n_done` | Number of measured completed requests over which mean/percentile latencies and throughput are computed | completed requests in the post-warmup measurement set with `first_token >= 0` (falls back to all completed requests if empty) |
| `ttft_slo_pct` | Percentage of `n_arrivals` meeting TTFT SLO | % (`0`–`100`) |
| `tpot_slo_pct` | Percentage of `n_arrivals` meeting TPOT SLO | % (`0`–`100`) |
| `joint_slo_pct` | Percentage of `n_arrivals` meeting both TTFT and TPOT SLOs simultaneously | % (`0`–`100`) — primary manuscript metric |
| `goodput_rps` | SLO-compliant goodput (count of joint-SLO-compliant measured completions / `sim_span_s`) | requests/s |
| `throughput_tps` | Generated-token throughput (`sum(gen_len)` over measured completions / `sim_span_s`) | tokens/s |
| `sim_span_s` | Measurement horizon (`horizon`) | seconds (`max(finish)` among measured completions minus `warmup`, floored at `1e-3` s) |
| `ttft_mean_ms` / `ttft_p99_ms` | Mean / p99 time-to-first-token over measured completions | milliseconds |
| `tpot_mean_ms` / `tpot_p99_ms` | Mean / p99 time-per-output-token over measured completions | milliseconds |
| `preemptions` | Preemption/recomputation events in the run | count (float-formatted; `0.0` is a genuine measured zero, not missing data) |
| `cache_hit_pct` | Cache lookup hit rate: `cache_hits / cache_lookups` over workers | % — **percentage of cache lookup events (admission attempts) that found a cached prefix**, not percentage of tokens. When preemption does not fire (as noted in the Table 8 caption), each admitted request triggers one lookup, so `cache_hit_pct` equals the fraction of admitted requests that hit. |
| `hit_tokens_pct` | Token-level prefix hit fraction (present when `one_charge=True`) | `100 * sum(w.hit_tokens) / max(1, sum(w.prompt_tokens))` over workers (`hit_tokens` sums `hit` at admission; `prompt_tokens` sums `cand.prompt_len` at admission) |
| `hit_requests_pct` | Admitted-request hit fraction (present when `one_charge=True`) | `100 * sum(w.cache_hits) / max(1, sum(w.admitted_total))` over workers |
| `mem_util_pct` | Mean KV occupancy ratio as computed in `sim.py` | `100 * (mean of active worker's mem_used sampled after each worker step event) / sum(w.gpu.kv_capacity for all workers)`. Denominator is the **cluster-wide** KV capacity, so values are single-digit percentages (e.g. `2.34` in Table 3). Table 3 reports this column as "Mean". |
| `mem_peak_pct` | Peak single-worker KV occupancy over all steps | `100 * max(w.mem_used / w.gpu.kv_capacity)`. Can exceed `100` (%) when decode KV growth pushes a worker past its nominal reservation (Table 3 "Peak" column, e.g. `103.3`). |
| `fair_jain` | Jain fairness index over the 3 tenant-tier goodput rates | `(sum(x))^2 / (3 * sum(x^2))` with `x[t] = tier_good[t] / horizon` for `t in {0,1,2}`; `1.0` is perfectly equal, `1/3` (`0.33`) is the minimum for 3 non-negative groups with nonzero sum (`0.0` if all three tier goodputs are zero) |
| `tier0_slo_pct` | SLO attainment of tier 0 (strictest tier, `0.6x` reference SLO) | % of post-warmup completed tier-0 requests meeting joint SLO (normalized by measured tier-0 count) |
| `tier1_slo_pct` | SLO attainment of tier 1 (`1.0x` reference SLO) | % (same within-tier normalization) |
| `tier2_slo_pct` | SLO attainment of tier 2 (`1.6x` reference SLO) | % (same within-tier normalization) |
| `chunk_low` | Prefill steps where raw budget chunk `< 512` was raised to lower clamp `512` | integer count of steps |
| `chunk_high` | Prefill steps where raw budget chunk `> 1024` was lowered to upper clamp `1024` | integer count of steps |
| `chunk_free` | Non-drain prefill steps whose budget chunk fell inside `[512, 1024]` without clamping | integer count of steps |
| `chunk_nobudget` | Prefill steps with non-positive TPOT budget (`budget <= 0`) falling back to `512` | integer count of steps |
| `drain_steps` | Drain-mode steps (queue load exceeds `0.5 * min` waiting TTFT SLO, forcing chunk `1024`) | integer count of steps |
| `kind`, `x`, `sec`, `per_tok_us` | Columns of `hwval.csv` | operator category, input size, measured seconds, microseconds per token (see file inventory above) |

Note: per-request SLO thresholds (`ttft_slo`, `tpot_slo` in seconds on `Request`) are computed at workload generation time as the Table 1 reference SLOs (`T^ttft`, `T^tpot`) multiplied by each request's tier multiplier (`0.6`, `1.0` or `1.6` for tiers 0/1/2 with probabilities `0.25/0.50/0.25`), and are not exported as CSV columns. `ttft_slo_pct`, `tpot_slo_pct` and `joint_slo_pct` are percentages, not SLO thresholds.

## 3. Missing values, encoding and special values

- Encoding: UTF-8 CSV, comma-delimited, standard Python `csv` module (CRLF written by Python `csv` on disk; exported `output/tables/*.csv` use LF). Numeric values in `data/processed/` are full-precision Python float/int representations, never rounded to paper precision.
- **No missing-value sentinels** (`NA`, placeholder `NaN` text, `-999`) are used in `data/processed/` simulation CSVs. Every run writes all metric columns of that block. Where a column is absent from a particular file (for example `hit_tokens_pct` only exists for `one_charge=True` blocks), the column is simply omitted from that file's header, never filled with fake placeholders.
- `inf` (string `"inf"` in `band_rel` of `exp11_param_sens.csv` and `"inf"` in `chunk` of `exp13_factorial.csv`) encodes a mathematically unbounded parameter setting (`float("inf")` band or `10^9`-token chunk), not missing data.
- Zero values (`preemptions = 0`, `chunk_high = 0`, `interaction = 0.00` in Table 10) are measured zeros. `mem_peak_pct > 100` reflects decode KV growth exceeding a single worker's nominal KV capacity (discussed in the Table 3 caption), not a measurement error.

## 4. Mapping between manuscript tables/figures and repository sources

Table and figure numbers below follow the manuscript numbering (Tables 1–14, Figures 1–8).

| Manuscript item | LaTeX label | Source in repository | Exported artifact |
|---|---|---|---|
| Table 1 (workloads) | `tab:workloads` | `MIXES` constants in `code/paks/workload.py` (read via AST in `03_analysis.py`) | `output/tables/table01_workloads.csv` |
| Table 2 (static chunk size) | `tab:chunk` | `data/processed/chunk_sweep_seeds.csv` | `output/tables/table02_chunk.csv` |
| Table 3 (KV memory pressure) | `tab:mem` | `data/processed/exp1_mem.csv` (`one_charge=True`) | `output/tables/table03_mem.csv` |
| Table 4 (qualitative positioning) | `tab:position` | Qualitative 9-system x 4-dimension matrix recorded in `code/03_analysis.py` | `output/tables/table04_position.csv` |
| Table 5 (cost model calibration) | `tab:calib` | `A100`, `A10` `GPUProfile` constants in `code/paks/sim.py` | `output/tables/table05_calib.csv` |
| Table 6 (capacity at 90%) | `tab:capacity` | `data/processed/exp1_load.csv` | `output/tables/table06_capacity.csv` |
| Table 7 (tail latency) | `tab:tail` | `data/processed/exp1_load.csv` | `output/tables/table07_tail.csv` |
| Table 8 (prefix skew and hit rate) | `tab:prefix` | `data/processed/exp3_prefix.csv` (`prefix_scale == 1.0`) | `output/tables/table08_prefix.csv` |
| Table 9 (component ablation) | `tab:ablation` | `data/processed/exp4_ablation.csv` | `output/tables/table09_ablation.csv` |
| Table 10 (2x2 factorial) | `tab:factorial` | `data/processed/exp13_factorial.csv` | `output/tables/table10_factorial.csv` |
| Table 11 (routing band sweep) | `tab:band` | `data/processed/exp6_band_mem.csv` (`one_charge=True`) | `output/tables/table11_band.csv` |
| Table 12 (cost-model perturbation) | `tab:sens` | `data/processed/exp7_sens.csv` (`one_charge=True`) | `output/tables/table12_sens.csv` |
| Table 13 (trace replay) | `tab:trace` | `data/processed/exp8_trace.csv` | `output/tables/table13_trace.csv` |
| Table 14 (tier-0 & Jain fairness) | `tab:fair` | `data/processed/exp1_load.csv` | `output/tables/table14_fair.csv` |
| Figure 1 | — | Schematic drawn directly in `code/03_figures.py` (`fig_overview`) | `output/figures/fig1_overview.pdf` |
| Figure 2 | — | `data/processed/exp1_load.csv` via `code/agg/exp1_load.csv` | `output/figures/fig2_load.pdf` |
| Figure 3 | — | `data/processed/exp1_load.csv` via `code/agg/exp1_load.csv` | `output/figures/fig3_tail.pdf` |
| Figure 4 | — | `data/processed/exp2_hetero.csv` via `code/agg/exp2_hetero.csv` | `output/figures/fig4_hetero.pdf` |
| Figure 5 | — | `data/processed/exp3_prefix.csv` via `code/agg/exp3_prefix.csv` | `output/figures/fig5_prefix.pdf` |
| Figure 6 (ablation + bursts) | — | Panel (a) `exp4_ablation.csv` and panel (b) `exp5_burst.csv` (via `code/agg/`). | `output/figures/fig6_ablation.pdf` |
| Figure 7 (routing band) | — | `data/processed/exp6_band.csv` (`one_charge=False`) | `output/figures/fig7_band.pdf` |
| Figure 8 (per-tier attainment) | — | `data/processed/exp1_load.csv` (`tier0_slo_pct`, `one_charge=False`) | `output/figures/fig8_tiers.pdf` |
