# Expected Outputs (`output/tables/`)

This file is generated directly from `output/tables/*.csv` and `output/tables/verification_report.json` (produced by `python code/03_analysis.py`), together with a clean-clone end-to-end script check, so every number below matches the committed files verbatim.

## 1. Verification summary (`python code/03_analysis.py` or `run_all.sh --fast` / `run_all.ps1 -Fast`)

- Requires **Python standard library only** (no `pip install` needed). Runtime: **under 1 second**.
- Exit code `0` when all checks match (the expected result on a clean clone); exit code `1` if any table cell or inline check differs.
- **Tables**: 14 / 14 matched (13 quantitative, 1 qualitative).
- **Data cells**: **575 / 575 matched** (539 numeric + 36 qualitative text cells, 0 mismatches).
- **Key inline metric groups**: **7 / 7 matched**.
- `code/03_analysis.py` also recreates `output/tables/` from scratch if deleted.

| Table | LaTeX label | Source | Rows x data columns | Data cells matched | Notes |
|---|---|---|---:|---:|---|
| Table 1 | `tab:workloads` | `MIXES` in `code/paks/workload.py` | 4 x 6 | 24 / 24 | — |
| Table 2 | `tab:chunk` | `data/processed/chunk_sweep_seeds.csv` | 9 x 5 | 45 / 45 | — |
| Table 3 | `tab:mem` | `data/processed/exp1_mem.csv` | 9 x 4 | 36 / 36 | — |
| Table 4 | `tab:position` | qualitative matrix in `03_analysis.py` | 9 x 4 | 36 / 36 | Qualitative positioning matrix; cell texts verified verbatim after LaTeX command stripping. |
| Table 5 | `tab:calib` | `A100`, `A10` in `code/paks/sim.py` | 2 x 6 | 12 / 12 | — |
| Table 6 | `tab:capacity` | `data/processed/exp1_load.csv` | 4 x 7 | 28 / 28 | Capacities are linearly interpolated to 90% joint-SLO on the mean-of-3-seeds curve; PAKS vs. best uses unrounded capacities and strongest baseline, matching caption. |
| Table 7 | `tab:tail` | `data/processed/exp1_load.csv` | 8 x 6 | 48 / 48 | — |
| Table 8 | `tab:prefix` | `data/processed/exp3_prefix.csv` (`prefix_scale == 1.0`) | 12 x 4 | 48 / 48 | Hit rate uses cache_hit_pct; in these grids preemption does not fire so cache_hit_pct equals hit_requests_pct (fraction of admitted requests with a cached prefix). |
| Table 9 | `tab:ablation` | `data/processed/exp4_ablation.csv` | 3 x 6 | 18 / 18 | Delta cache (pp) is the difference of the two reported 1-decimal column means (w/o cache minus PAKS), matching the manuscript arithmetic. |
| Table 10 | `tab:factorial` | `data/processed/exp13_factorial.csv` | 8 x 5 | 40 / 40 | exp13_factorial.csv holds all 168 runs (14 (mix, rate, chunk) blocks); Table 10 reports the 8 blocks exported here. Interaction uses unrounded cell means. |
| Table 11 | `tab:band` | `data/processed/exp6_band_mem.csv` | 18 x 7 | 126 / 126 | Source: exp6_band_mem.csv (shared-cache accounting). Hit rate uses cache_hit_pct; in these grids preemption does not fire so cache_hit_pct equals hit_requests_pct (fraction of admitted requests with a cached prefix). |
| Table 12 | `tab:sens` | `data/processed/exp7_sens.csv` | 6 x 4 | 24 / 24 | — |
| Table 13 | `tab:trace` | `data/processed/exp8_trace.csv` | 9 x 6 | 54 / 54 | — |
| Table 14 | `tab:fair` | `data/processed/exp1_load.csv` | 6 x 6 | 36 / 36 | — |

## 2. Key inline checks (`computed` from `verification_report.json`)

All 7 inline check groups have `match: true`. Their source CSV paths and computed values are recorded in `output/tables/verification_report.json` under `inline_checks`.

```json
{
  "section5_conversational_inline": {
    "source": [
      "data/processed/exp1_load.csv"
    ],
    "computed": {
      "chat_30": {
        "paks": "96.8",
        "vllm": "88.7",
        "sarathi": "89.0"
      },
      "chat_40": {
        "paks": "79.5",
        "vllm": "51.9",
        "sarathi": "51.1"
      },
      "chat_50": {
        "paks": "41.1",
        "vllm": "15.3",
        "sarathi": "13.1"
      },
      "capacity_chat_paks": "33.9",
      "gain_over_vllm_pct": "+19.0%",
      "gain_over_best_baseline_pct": "+2.9%"
    },
    "match": true
  },
  "section5_band_inline": {
    "source": [
      "data/processed/exp6_band_mem.csv"
    ],
    "computed": {
      "rag20_beta30_vs_betaInf": "29.7 vs. 34.4",
      "chat40_beta80_vs_beta30": "79.5 vs. 78.8",
      "chat50_beta80_vs_beta30": "41.1 vs. 40.2",
      "chat40_beta80_vs_beta0_diff": "13.1",
      "chat50_beta80_vs_beta0_diff": "18.3"
    },
    "match": true
  },
  "table9_caption_tier_and_jain": {
    "source": [
      "data/processed/exp4_ablation.csv"
    ],
    "computed": {
      "strictest_tier_min": "-1.2",
      "strictest_tier_max": "+0.3",
      "jain_max_abs": "0.02"
    },
    "match": true
  },
  "section5_bursts_and_abstract_inline": {
    "source": [
      "data/processed/exp5_burst.csv"
    ],
    "computed": {
      "PAKS": [
        "81.0",
        "57.9",
        "91.1"
      ],
      "vLLM": [
        "64.2",
        "49.8",
        "86.7"
      ],
      "Sarathi": [
        "62.9",
        "46.6",
        "89.8"
      ],
      "Affinity": [
        "70.6",
        "50.8",
        "86.7"
      ],
      "chat_tpot_vllm_ms": "136.0",
      "chat_tpot_paks_ms": "75.3",
      "chat_gain_over_vllm_pp": "16.8"
    },
    "match": true
  },
  "section5_burst_chunk_probe_inline": {
    "source": [
      "data/processed/exp10_burst_chunk.csv"
    ],
    "computed": {
      "chat_20": "+0.7 ± 1.0",
      "rag_12": "-1.2 ± 2.0",
      "longctx_5": "-0.2 ± 0.2"
    },
    "match": true
  },
  "section5_batch_cap_scale_inline": {
    "source": [
      "data/processed/exp11_param_sens.csv"
    ],
    "computed": "79.5 to 79.7",
    "match": true
  },
  "abstract_longctx_capacity_inline": {
    "source": [
      "data/processed/exp1_load.csv"
    ],
    "computed": "-3.8%",
    "match": true
  }
}
```

## 3. End-to-end script checks

The following commands were run in an isolated clean-clone copy on Windows with Python 3.13:

| Command / check | Exit code | Expected exit code | Wall time (s) | Result |
|---|---:|---:|---:|---|
| `run_all.sh LF-only line endings` | — | — | — | PASS |
| `stdlib 03_analysis.py (empty PYTHONPATH, output/tables deleted)` | 0 | 0 | 0.14 | PASS |
| `verification_report summary 575/575 + inline` | — | — | — | PASS |
| `exported 14 CSVs byte-identical to committed CSVs` | — | — | — | PASS |
| `run_all.ps1 -Fast` | 0 | 0 | 0.72 | PASS |
| `04_band_sweep.py (exp6_band + exp6_band_mem)` | 0 | 0 | 45.18 | PASS |
| `04_cost_perturb.py (exp7_sens)` | 0 | 0 | 9.49 | PASS |
| `04_burst_chunk.py (exp10_burst_chunk)` | 0 | 0 | 4.46 | PASS |
| `04_tiers.py (exp4_ablation_tiers)` | 0 | 0 | 11.41 | PASS |
| `04_sensitivity.py (exp11_param_sens)` | 0 | 0 | 21.49 | PASS |
| `04_trace_replay.py (with PAKS_TRACES_DIR)` | 0 | 0 | 36.72 | PASS |
| `04_trace_replay.py (missing traces -> skip cleanly)` | 0 | 0 | 0.3 | PASS |
| `04_chunk_sweep.py (fresh makedirs)` | 0 | 0 | 4.96 | PASS |
| `05_bench_placement.py (default n=3000, fresh makedirs)` | 0 | 0 | 0.3 | PASS |
| `bench_placement.json placements==3000` | — | — | — | PASS |
| `01_run_grid_alt.py all --blocks exp5_burst` | 0 | 0 | 6.63 | PASS |
| `01_run_grid_alt.py probe` | 0 | 0 | 8.08 | PASS |
| `05_trace_debug.py (default)` | 0 | 0 | 0.36 | PASS |
| `05_trace_debug.py (--policy vllm --rid 50)` | 0 | 0 | 0.31 | PASS |
| `05_trace_inspect.py (missing traces -> clean rc=2)` | 2 | 2 | 0.18 | PASS |
| `05_trace_inspect.py (with traces)` | 0 | 0 | 4.98 | PASS |
| `04_power_check.py (680 runs)` | 0 | 0 | 137.26 | PASS |
| `04_power_check regenerated values vs archived exp12_power_check.csv` | — | — | — | PASS |
| `run_all.ps1 -SkipGrid (final agg + tables + figures in fresh clone)` | 0 | 0 | 4.7 | PASS |
| `data/processed files byte-identical after running all scripts` | — | — | — | PASS |
| `zero __pycache__ generated (with -B / PYTHONDONTWRITEBYTECODE)` | — | — | — | PASS |
| `sh run_all.sh --fast (Git Bash PATH with usr/bin)` | 0 | 0 | 0.29 | PASS |
| `sh run_all.sh --help (Git Bash PATH with usr/bin)` | 0 | 0 | 0.08 | PASS |
| `sh run_all.sh --bogus (Git Bash PATH with usr/bin, expect rc=2)` | 2 | 2 | 0.08 | PASS |
| `sh run_all.sh --skip-grid (Git Bash PATH with usr/bin)` | 0 | 0 | 3.99 | PASS |

- All commands exited with code `0`.
- `data/processed` changed after running the scripts: `[]` (all committed `data/processed/` result files remained unchanged).

## 4. Inventory and SHA-256 checksums of `data/processed/`

SHA-256 of the committed files in `data/processed/` (CSV row counts exclude the header row):

| File | Rows | SHA-256 |
|---|---:|---|
| `bench_placement.json` | JSON | `ebab3175b07ea21a102db9f7e3ef0a431c55b7a915de8c30450bb3fd1db3de01` |
| `chunk_sweep.csv` | 15 | `59d53a600f1514f8c53a6d97091a1f53747a1dc94f900e889ba7d62934f84193` |
| `chunk_sweep_seeds.csv` | 45 | `f7cc90390797d3b8371fe179c0660ff5595a7c57fc201df6a3c62bbd4426a2db` |
| `exp10_burst_chunk.csv` | 36 | `a257d06b20737eff9848c219e6f89ee7db37ab23a8de50d5989bc5c54fed3f19` |
| `exp11_param_sens.csv` | 126 | `289170d05a038764bbe3df248621a7d41c91f8692c4e1fb1f3a226d495d1d5c0` |
| `exp12_power_check.csv` | 680 | `600e6149f83b179ae05c3614f08a0e79794584a3b16a46728e4c05f5ad56d700` |
| `exp13_factorial.csv` | 168 | `dea0f0712dad85ee1cb1bcc217a1a36b6ff8afe92d0a9c8c9fcd18c2e9c74bb4` |
| `exp1_load.csv` | 360 | `f10473f538fed3bf8a65ea009f5ce8af01a3e268adc4dc85da77e27bf7a9f0c0` |
| `exp1_mem.csv` | 360 | `6ca66372e93e091e2a42960040036fa70da8071810aec8da33ded14c31c2e05e` |
| `exp2_hetero.csv` | 288 | `a907286f24a1d7a790e5b9e9cabe0f9751b6b946f5ab0ee7cda07781ab49911e` |
| `exp3_prefix.csv` | 288 | `1cd1c0da6fc5ee46ff475bada4a253d5c8902f7f84c701b42c68a7cc56664c60` |
| `exp4_ablation.csv` | 90 | `8411e74d7182ccb28f980ab095882470ebf367ec7f3b8bd1369ab69949c8ef10` |
| `exp4_ablation_tiers.csv` | 90 | `8411e74d7182ccb28f980ab095882470ebf367ec7f3b8bd1369ab69949c8ef10` |
| `exp5_burst.csv` | 54 | `f1d4cbb4e49a95647f53cbc13f7c4e22a1b8b778e513bcaeb82b24f3156df943` |
| `exp6_band.csv` | 189 | `074cf946ca3d16e6272c62c8ac605b029b81590b1453f104488ac1416327da31` |
| `exp6_band_mem.csv` | 189 | `46a713ab904bf45f8a4894911cf593570c7a07ab0288ca26034e7bd15ff461b6` |
| `exp7_sens.csv` | 72 | `2c22c082cc25299ea3fb1581a77967922af11806b682202101a0f40687f7d686` |
| `exp8_trace.csv` | 162 | `852360385d2b6bcc95dd682bc3d6feac441259ce84e214179c100fa7fd2aafac` |
| `hwval.csv` | 18 | `bebe1e5ef976b6a009b492a5ec7b4c306ea9d36bf5d240e64b50186ee70046d5` |
| `hwval_summary.json` | JSON | `3a80d6922b116a8204f28f9e822927360c441eeec77616c5e2206e8c6ad25581` |

## 5. Manuscript tables (`output/tables/*.csv`)

### Table 1 (`tab:workloads` — Workload families)

Source CSV: `output/tables/table01_workloads.csv` — 24 / 24 data cells matched.

| family | uniq_mu | uniq_sigma | gen_mu | gen_sigma | ttft_slo_ms | tpot_slo_ms |
|---|---|---|---|---|---|---|
| chat | 5.0 | 0.75 | 4.4 | 0.85 | 1000 | 50 |
| rag | 6.9 | 0.60 | 4.6 | 0.70 | 2500 | 80 |
| longctx | 8.0 | 0.55 | 4.2 | 0.65 | 4000 | 100 |
| batch | 6.2 | 0.55 | 6.4 | 0.50 | 3000 | 60 |

### Table 2 (`tab:chunk` — Static prefill chunk size effect (Sarathi scheduler))

Source CSV: `output/tables/table02_chunk.csv` — 45 / 45 data cells matched.

| family | metric | c=128 | c=256 | c=512 | c=1024 | c=2048 |
|---|---|---|---|---|---|---|
| chat | Joint-SLO (%) | 85.9 | 86.6 | 89.0 | 88.5 | 89.3 |
| chat | p99 TTFT (ms) | 971 | 707 | 605 | 608 | 576 |
| chat | p99 TPOT (ms) | 67.3 | 71.8 | 63.3 | 67.8 | 62.6 |
| rag | Joint-SLO (%) | 8.8 | 76.5 | 81.2 | 82.4 | 83.0 |
| rag | p99 TTFT (ms) | 10015 | 2395 | 1646 | 1549 | 1479 |
| rag | p99 TPOT (ms) | 82.0 | 124.9 | 131.9 | 138.4 | 131.1 |
| longctx | Joint-SLO (%) | 6.0 | 84.6 | 87.4 | 85.9 | 85.2 |
| longctx | p99 TTFT (ms) | 19104 | 4904 | 3698 | 3410 | 3379 |
| longctx | p99 TPOT (ms) | 75.7 | 126.1 | 190.4 | 198.8 | 216.7 |

### Table 3 (`tab:mem` — KV-cache pressure (shared-cache accounting))

Source CSV: `output/tables/table03_mem.csv` — 36 / 36 data cells matched.

| workload | policy | Mean KV occupancy (%) | Peak KV occupancy (%) | Preemptions | Joint-SLO (%) |
|---|---|---|---|---|---|
| chat, 50 req/s | vLLM-style | 2.34 | 74.9 | 0.0 | 15.3 |
| chat, 50 req/s | Affinity | 1.41 | 49.9 | 0.0 | 44.2 |
| chat, 50 req/s | PAKS | 1.37 | 32.7 | 0.0 | 41.1 |
| rag, 20 req/s | vLLM-style | 3.07 | 97.5 | 23.3 | 16.4 |
| rag, 20 req/s | Affinity | 2.28 | 92.4 | 0.0 | 37.7 |
| rag, 20 req/s | PAKS | 2.12 | 81.9 | 0.0 | 31.2 |
| batch, 20 req/s | vLLM-style | 3.55 | 103.3 | 0.0 | 13.2 |
| batch, 20 req/s | Affinity | 2.82 | 97.8 | 0.0 | 14.2 |
| batch, 20 req/s | PAKS | 2.81 | 94.3 | 0.0 | 12.9 |

### Table 4 (`tab:position` — Qualitative positioning comparison)

Source CSV: `output/tables/table04_position.csv` — 36 / 36 data cells matched.

| system | Cache-aware routing | KV-aware admission | Adaptive chunk | Hetero |
|---|---|---|---|---|
| vLLM | no | preempt only | no | no |
| Sarathi-Serve | no | preempt only | static | no |
| SGLang | local only | preempt only | no | no |
| Preble | yes | no | no | no |
| Llumnix | migrate | no | no | no |
| DistServe | no | no | static | no |
| DualMap | yes | no | no | no |
| PEEK | queue-local | thrash-aware | no | no |
| PAKS (this work) | yes, gated | yes, with eviction | yes | yes |

### Table 5 (`tab:calib` — Per-device cost model calibration)

Source CSV: `output/tables/table05_calib.csv` — 12 / 12 data cells matched.

| device | r^p (tok/s) | delta (s) | alpha (s) | beta (s/seq) | K (slots) | b_max |
|---|---|---|---|---|---|---|
| A100-class | 7000 | 0.0020 | 0.0075 | 0.00042 | 480000 | 64 |
| A10-class | 2600 | 0.0035 | 0.0160 | 0.00095 | 80000 | 48 |

### Table 6 (`tab:capacity` — Capacity at 90% joint-SLO attainment)

Source CSV: `output/tables/table06_capacity.csv` — 28 / 28 data cells matched.

| family | PAKS | vLLM | SJF | Sarathi | SLA-sched | Affinity | PAKS vs. best (%) |
|---|---|---|---|---|---|---|---|
| chat | 33.9 | 28.5 | 27.7 | 28.8 | 28.0 | 32.9 | +2.9 |
| rag | 15.7 | 14.3 | 14.3 | 13.9 | 14.0 | 15.4 | +1.8 |
| longctx | 6.2 | 6.1 | 6.1 | 6.5 | 6.4 | 6.2 | -3.8 |
| batch | 10.8 | 10.6 | 10.8 | 10.6 | 10.5 | 10.7 | -0.2 |

### Table 7 (`tab:tail` — Tail latency at comparable operating points)

Source CSV: `output/tables/table07_tail.csv` — 48 / 48 data cells matched.

| workload | metric | PAKS | vLLM | SJF | Sarathi | SLA-sched | Affinity |
|---|---|---|---|---|---|---|---|
| chat, 30 req/s | p99 TTFT (ms) | 397.2 | 583.9 | 588.5 | 604.8 | 619.2 | 585.6 |
| chat, 30 req/s | p99 TPOT (ms) | 43.3 | 63.8 | 65.6 | 63.3 | 69.1 | 58.5 |
| chat, 40 req/s | p99 TTFT (ms) | 547.2 | 763.6 | 748.3 | 838.2 | 955.2 | 673.7 |
| chat, 40 req/s | p99 TPOT (ms) | 65.4 | 125.1 | 108.4 | 126.6 | 119.8 | 78.0 |
| rag, 16 req/s | p99 TTFT (ms) | 1447.4 | 1670.5 | 1709.5 | 1645.8 | 1609.7 | 1889.0 |
| rag, 16 req/s | p99 TPOT (ms) | 87.9 | 130.7 | 121.7 | 131.9 | 122.8 | 117.8 |
| longctx, 7 req/s | p99 TTFT (ms) | 3399.5 | 3848.0 | 3748.1 | 3698.5 | 3663.3 | 3726.5 |
| longctx, 7 req/s | p99 TPOT (ms) | 122.4 | 241.3 | 225.0 | 190.4 | 185.9 | 209.1 |

### Table 8 (`tab:prefix` — Prefix popularity and cache hit rate / p99 TTFT)

Source CSV: `output/tables/table08_prefix.csv` — 48 / 48 data cells matched.

| workload | metric | 0.0 | 0.8 | 1.1 | 1.4 |
|---|---|---|---|---|---|
| chat, 30 req/s | PAKS hit (%) | 27.7 | 49.1 | 69.0 | 84.2 |
| chat, 30 req/s | Affinity hit (%) | 27.0 | 47.2 | 66.6 | 82.2 |
| chat, 30 req/s | vLLM hit (%) | 5.2 | 23.5 | 49.7 | 71.4 |
| chat, 30 req/s | PAKS p99 TTFT (ms) | 582 | 437 | 397 | 392 |
| chat, 30 req/s | Affinity p99 TTFT (ms) | 691 | 653 | 586 | 577 |
| chat, 30 req/s | vLLM p99 TTFT (ms) | 821 | 738 | 584 | 539 |
| rag, 16 req/s | PAKS hit (%) | 27.2 | 48.1 | 67.6 | 83.5 |
| rag, 16 req/s | Affinity hit (%) | 20.8 | 38.3 | 57.8 | 75.9 |
| rag, 16 req/s | vLLM hit (%) | 5.1 | 22.6 | 49.1 | 71.5 |
| rag, 16 req/s | PAKS p99 TTFT (ms) | 2053 | 1608 | 1447 | 1223 |
| rag, 16 req/s | Affinity p99 TTFT (ms) | 1953 | 1913 | 1889 | 1943 |
| rag, 16 req/s | vLLM p99 TTFT (ms) | 1943 | 1904 | 1670 | 1587 |

### Table 9 (`tab:ablation` — Component ablation)

Source CSV: `output/tables/table09_ablation.csv` — 18 / 18 data cells matched.

| family | PAKS | w/o affinity | w/o cache | w/o adaptive chunk | w/o laxity | Delta cache (pp) |
|---|---|---|---|---|---|---|
| chat | 68.9 | 49.6 | 15.7 | 68.2 | 68.8 | -53.2 |
| rag | 65.2 | 55.7 | 48.1 | 64.6 | 65.9 | -17.1 |
| longctx | 59.4 | 57.2 | 49.7 | 59.4 | 60.0 | -9.7 |

### Table 10 (`tab:factorial` — 2x2 factorial over routing and memory policy)

Source CSV: `output/tables/table10_factorial.csv` — 40 / 40 data cells matched.

| workload | prefill_chunk | Gate evict | Gate preempt | Least evict | Least preempt | Interaction |
|---|---|---|---|---|---|---|
| chat, 30 req/s | inf | 96.78 | 96.78 | 88.68 | 88.68 | 0.00 |
| chat, 40 req/s | inf | 79.33 | 79.33 | 51.90 | 51.90 | 0.00 |
| chat, 50 req/s | inf | 44.17 | 44.17 | 15.29 | 15.29 | 0.00 |
| rag, 16 req/s | inf | 90.59 | 90.59 | 84.37 | 84.37 | 0.00 |
| rag, 20 req/s | inf | 39.13 | 39.13 | 19.41 | 16.41 | -3.00 |
| longctx, 9 req/s | inf | 21.04 | 20.70 | 19.75 | 1.37 | -18.04 |
| longctx, 9 req/s | 512 | 22.38 | 22.38 | 17.56 | 17.56 | 0.00 |
| batch, 20 req/s | inf | 13.61 | 13.61 | 13.25 | 13.25 | 0.00 |

### Table 11 (`tab:band` — Routing band width sweep)

Source CSV: `output/tables/table11_band.csv` — 126 / 126 data cells matched.

| workload | metric | beta=0 | beta=2 | beta=5 | beta=10 | beta=30 | beta=80 | beta=inf |
|---|---|---|---|---|---|---|---|---|
| chat, 30 req/s | Joint-SLO | 95.0 | 94.6 | 95.2 | 95.4 | 96.2 | 96.8 | 95.9 |
| chat, 30 req/s | Hit rate | 60.1 | 61.5 | 62.7 | 64.5 | 67.1 | 69.0 | 69.9 |
| chat, 40 req/s | Joint-SLO | 66.4 | 72.3 | 74.2 | 77.2 | 78.8 | 79.5 | 78.5 |
| chat, 40 req/s | Hit rate | 58.8 | 61.6 | 63.9 | 65.7 | 68.6 | 69.4 | 69.9 |
| chat, 50 req/s | Joint-SLO | 22.8 | 28.2 | 32.8 | 36.9 | 40.2 | 41.1 | 40.1 |
| chat, 50 req/s | Hit rate | 57.3 | 61.1 | 64.4 | 66.5 | 68.9 | 69.4 | 69.6 |
| rag, 12 req/s | Joint-SLO | 98.7 | 98.9 | 98.9 | 99.1 | 99.3 | 99.3 | 98.4 |
| rag, 12 req/s | Hit rate | 57.4 | 58.0 | 58.8 | 60.2 | 63.8 | 66.9 | 69.9 |
| rag, 16 req/s | Joint-SLO | 84.1 | 84.2 | 85.0 | 85.5 | 88.4 | 89.2 | 81.6 |
| rag, 16 req/s | Hit rate | 55.5 | 56.8 | 58.5 | 60.5 | 64.5 | 67.6 | 69.7 |
| rag, 20 req/s | Joint-SLO | 17.5 | 19.1 | 21.5 | 25.1 | 29.7 | 31.2 | 34.4 |
| rag, 20 req/s | Hit rate | 53.2 | 56.6 | 60.0 | 63.5 | 67.4 | 68.7 | 69.4 |
| longctx, 5 req/s | Joint-SLO | 96.9 | 97.0 | 97.1 | 96.8 | 97.3 | 96.6 | 93.4 |
| longctx, 5 req/s | Hit rate | 56.5 | 57.5 | 58.3 | 58.5 | 61.7 | 65.1 | 69.9 |
| longctx, 7 req/s | Joint-SLO | 84.3 | 83.9 | 84.0 | 84.7 | 85.1 | 85.8 | 78.1 |
| longctx, 7 req/s | Hit rate | 53.0 | 53.7 | 54.6 | 56.1 | 60.0 | 64.9 | 69.8 |
| longctx, 9 req/s | Joint-SLO | 11.8 | 12.7 | 14.0 | 16.3 | 20.7 | 22.4 | 26.8 |
| longctx, 9 req/s | Hit rate | 49.8 | 53.1 | 55.9 | 59.5 | 64.6 | 67.3 | 69.2 |

### Table 12 (`tab:sens` — Cost-model perturbation sensitivity (+/-20%))

Source CSV: `output/tables/table12_sens.csv` — 24 / 24 data cells matched.

| workload | model | PAKS | vLLM | Sarathi | Affinity |
|---|---|---|---|---|---|
| chat, 40 req/s | slow | 31.3 | 8.0 | 7.2 | 33.4 |
| chat, 40 req/s | fast | 98.3 | 91.5 | 90.0 | 95.9 |
| rag, 20 req/s | slow | 1.1 | 0.1 | 0.4 | 0.3 |
| rag, 20 req/s | fast | 92.7 | 86.8 | 85.0 | 91.1 |
| longctx, 7 req/s | slow | 19.8 | 3.6 | 16.8 | 5.2 |
| longctx, 7 req/s | fast | 95.8 | 96.4 | 96.7 | 96.1 |

### Table 13 (`tab:trace` — Trace-driven replay joint-SLO attainment)

Source CSV: `output/tables/table13_trace.csv` — 54 / 54 data cells matched.

| trace | rate_req_s | PAKS | vLLM | SJF | Sarathi | SLA-sched | Affinity |
|---|---|---|---|---|---|---|---|
| Azure conversation | 2 | 93.3 | 90.4 | 90.4 | 89.3 | 89.3 | 87.7 |
| Azure conversation | 4 | 93.0 | 89.8 | 89.8 | 89.9 | 89.9 | 85.5 |
| Azure conversation | 6 | 92.4 | 88.6 | 88.6 | 88.4 | 88.4 | 83.6 |
| Azure code | 1 | 83.4 | 87.1 | 87.1 | 87.2 | 87.2 | 81.6 |
| Azure code | 1.5 | 79.1 | 80.6 | 80.6 | 81.6 | 81.8 | 76.3 |
| Azure code | 2 | 74.7 | 74.3 | 74.2 | 76.7 | 77.1 | 70.4 |
| BurstGPT | 7 | 81.3 | 78.4 | 78.5 | 78.6 | 78.8 | 71.0 |
| BurstGPT | 10 | 76.9 | 80.6 | 79.7 | 79.8 | 79.1 | 67.9 |
| BurstGPT | 13 | 73.3 | 77.6 | 76.7 | 77.9 | 77.8 | 66.2 |

### Table 14 (`tab:fair` — Strictest-tier attainment and Jain fairness)

Source CSV: `output/tables/table14_fair.csv` — 36 / 36 data cells matched.

| workload | Tier 0 PAKS (%) | Tier 0 vLLM (%) | Tier 0 Sarathi (%) | Jain PAKS | Jain vLLM | Jain Sarathi |
|---|---|---|---|---|---|---|
| chat, 30 req/s | 87.7 | 65.5 | 65.1 | 0.86 | 0.83 | 0.83 |
| chat, 40 req/s | 32.5 | 11.7 | 11.1 | 0.73 | 0.72 | 0.70 |
| chat, 50 req/s | 5.6 | 1.5 | 0.6 | 0.69 | 0.46 | 0.40 |
| rag, 16 req/s | 62.9 | 56.2 | 49.3 | 0.81 | 0.81 | 0.80 |
| batch, 10 req/s | 85.9 | 79.7 | 78.2 | 0.86 | 0.84 | 0.84 |
| longctx, 7 req/s | 48.0 | 67.0 | 65.4 | 0.77 | 0.85 | 0.83 |
