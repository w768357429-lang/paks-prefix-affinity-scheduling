# PAKS

Replication package for the manuscript *PAKS: Prefix-Affinity and KV-Cache-Aware Scheduling for SLO-Constrained LLM Serving on Heterogeneous GPU Clusters*, submitted to *The Journal of Supercomputing*. Current package version: **v1.1.0** (2026-12-26; see [CHANGELOG.md](CHANGELOG.md)).

The repository contains the discrete-event serving simulator (`code/paks/sim.py`), canonical experiment grids (`code/01_run_grid.py`), raw per-run CSVs (`data/processed/`), a dependency-free table/inline verification script (`code/03_analysis.py`), figure scripts (`code/02_features.py`, `code/03_figures.py`) and exported manuscript tables (`output/tables/`).

## Quick start

### Option A: Verify all 14 tables and key inline numbers in ~2 seconds (standard library only)

All per-run results used in the manuscript are committed in `data/processed/`, so no simulation and **no third-party Python packages** (`numpy` / `pandas` / `matplotlib`) are needed for verification:

```bash
python code/03_analysis.py
```

or use the fast wrapper:

- Linux / macOS / Git Bash: `./run_all.sh --fast`
- Windows PowerShell: `pwsh -File ./run_all.ps1 -Fast`

This writes (or overwrites) the 14 table CSVs in `output/tables/` and `output/tables/verification_report.json`. It exits with code `0` only if every numeric/text cell and all inline checks match; otherwise it exits with code `1`.

**Verified result on v1.1.0** (`data/processed/` shipped in this repo):

- **14 / 14 tables match the manuscript**: **575 / 575 data cells** match (539 numeric cells after LaTeX/markup normalization and 36 qualitative cells in Table 4; 0 mismatches). The only non-data row in these exports is the header row, which uses short column identifiers rather than verbatim LaTeX headers.
- **7 / 7 key inline metric groups match** (see [Inline checks](#inline-checks) below).

### Option B: Re-run the simulations from scratch (~7 minutes on one CPU core)

Requires Python 3.10+ (`sim.py` itself uses only the Python standard library; the full pipeline uses `numpy`, `pandas` and `matplotlib` — see `requirements.txt`; tested with Python 3.13, numpy 2.5.5, pandas 3.1.2 and matplotlib 3.11.2):

```bash
pip install -r requirements.txt

# Full grid + derived aggregates + 14-table export + 8 figures
./run_all.sh                    # Linux / macOS / Git Bash
pwsh -File ./run_all.ps1        # Windows PowerShell

# Recompute only aggregates, 14 tables and figures from committed data/processed/ (~15-20 s):
./run_all.sh --skip-grid
pwsh -File ./run_all.ps1 -SkipGrid
```

Useful environment variable: set `PYTHON` (or `$env:PYTHON` on PowerShell) to choose the Python interpreter, e.g. `PYTHON=.venv/bin/python ./run_all.sh`.

Manual step-by-step equivalent:

```bash
python code/01_clean.py          # runs all canonical grid blocks into code/results/ and mirrors to data/processed/
python code/02_features.py       # aggregates data/processed/ -> code/agg/ (used by 03_figures.py)
python code/03_analysis.py       # exports 14 tables to output/tables/ and verifies against manuscript_reference
python code/03_figures.py        # renders all 8 vector PDFs to output/figures/
```

Measured scale of the canonical grid:

- **15 canonical CSV blocks**, **2,301 runs** with the three public trace files present (**2,139 runs** without them).
- The 14 non-trace blocks take **about 6.7 minutes on one CPU core** on a desktop machine; `exp8_trace` (162 runs) is skipped automatically when public trace files are absent and the committed `data/processed/exp8_trace.csv` is preserved.
- `code/results/` and `code/agg/` are **gitignored intermediate directories** and need not exist beforehand; scripts create them automatically.
- `code/01_clean.py --blocks <name1>,<name2>` (or `python code/01_run_grid.py --blocks ...` without mirroring) runs only selected blocks and mirrors **only the blocks generated in that run** to `data/processed/`, so skipped blocks never overwrite committed CSVs.

Valid canonical block names for `--blocks`:

`exp1_load`, `exp1_mem`, `exp2_hetero`, `exp3_prefix`, `exp4_ablation`, `exp4_ablation_tiers`, `exp5_burst`, `exp6_band`, `exp6_band_mem`, `exp7_sens`, `exp8_trace`, `exp10_burst_chunk`, `exp11_param_sens`, `exp13_factorial`, `chunk_sweep_seeds`.

## Verification results and exported files

`code/03_analysis.py` compares computed tables and inline values against `code/manuscript_reference.py` (extracted from the submitted manuscript's LaTeX source) and writes:

- `output/tables/table01_workloads.csv` … `output/tables/table14_fair.csv`: 14 CSVs (one per manuscript table; column headers are readable flattened column labels (such as `workload`, `policy`, `Mean KV occupancy (%)`), not multi-line LaTeX headers). All files are also committed in git so readers can inspect them directly on GitHub without running anything.
- `output/tables/verification_report.json`: formatted multi-line JSON (`indent=2`) containing `summary`, `tables` (per-table row labels, expected vs. computed cells, `match` flags and any `explanation` notes), `inline_checks`, and `notes`.
- `output/EXPECTED.md`: human-readable expected values for all 14 tables, inline checks and figure verification results.
- `data/DATA_DICTIONARY.md`: full column definitions, file inventory, units, accounting modes and LaTeX label mappings.

### Inline checks

All 7 groups of inline claims checked by `code/03_analysis.py` match the manuscript (`match: true` on every group). Every string below is reproduced verbatim from `computed` in `output/tables/verification_report.json`:

1. **Conversational load inline** (`section5_conversational_inline`, `exp1_load.csv`, `one_charge=False`):
   - `chat, 30 req/s` joint attainment: PAKS `96.8`, vLLM `88.7`, Sarathi `89.0`.
   - `chat, 40 req/s` joint attainment: PAKS `79.5`, vLLM `51.9`, Sarathi `51.1`.
   - `chat, 50 req/s` joint attainment: PAKS `41.1`, vLLM `15.3`, Sarathi `13.1`.
   - PAKS capacity at 90% chat SLO: `33.9` req/s; gain over vLLM `+19.0%` and over the strongest baseline `+2.9%` (Table 6 displays PAKS `33.9`, vLLM `28.5` and Affinity `32.9` req/s after 1-decimal rounding; percentages are computed from unrounded interpolated capacities).
2. **Routing band inline** (`section5_band_inline`, `exp6_band_mem.csv`, `one_charge=True`):
   - `rag 20, beta=0.3 vs beta=inf` (`rag20_beta30_vs_betaInf`): `29.7 vs. 34.4`.
   - `chat 40, beta=0.8 vs beta=0.3` (`chat40_beta80_vs_beta30`): `79.5 vs. 78.8`.
   - `chat 50, beta=0.8 vs beta=0.3` (`chat50_beta80_vs_beta30`): `41.1 vs. 40.2`.
   - `chat 40, beta=0.8 minus beta=0` (`chat40_beta80_vs_beta0_diff`): `13.1` points.
   - `chat 50, beta=0.8 minus beta=0` (`chat50_beta80_vs_beta0_diff`): `18.3` points.
3. **Table 9 caption tier-0 and Jain changes** (`table9_caption_tier_and_jain`, `exp4_ablation.csv`, `one_charge=False`):
   - Removing adaptive chunk moves strictest-tier (`tier0_slo_pct`, point-mean over seeds) attainment across the 6 `(mix, rate)` cells by a minimum of `-1.2` to a maximum of `+0.3` percentage points, and changes the Jain index (`fair_jain`) by at most `0.02`.
4. **Bursts and abstract inline** (`section5_bursts_and_abstract_inline`, `exp5_burst.csv`, `one_charge=True`, MMPP bursts at `chat 20`, `rag 12`, `longctx 5` req/s):
   - Joint SLO attainment (`[chat, rag, longctx]`): PAKS `['81.0', '57.9', '91.1']`, vLLM `['64.2', '49.8', '86.7']`, Sarathi `['62.9', '46.6', '89.8']`, Affinity (`preble`) `['70.6', '50.8', '86.7']`.
   - Chat burst mean of `tpot_p99_ms` (p99 TPOT): vLLM `136.0` ms vs PAKS `75.3` ms.
   - Chat burst PAKS gain over vLLM (`chat_gain_over_vllm_pp`): `16.8` percentage points (computed from unrounded means, then rounded to 1 decimal).
5. **Burst-chunk probe inline** (`section5_burst_chunk_probe_inline`, `exp10_burst_chunk.csv`, `one_charge=True`):
   - Attainment change when removing adaptive chunk (`paks_nochunk - paks`, mean ± sample standard deviation over 3 seeds) at chat 20 / rag 12 / longctx 5 req/s: `+0.7 ± 1.0`, `-1.2 ± 2.0`, `-0.2 ± 0.2` percentage points.
6. **Batch-cap scale inline** (`section5_batch_cap_scale_inline`, `exp11_param_sens.csv` `block == "bmax"`):
   - Scaling `max_batch` by `0.75` and `1.25` moves PAKS chat 40 mean attainment across `79.5 to 79.7`%.
7. **Long-context capacity inline** (`abstract_longctx_capacity_inline`, `exp1_load.csv`):
   - PAKS long-context capacity relative to the strongest baseline (Sarathi): `-3.8%` (Table 6 `longctx` row displays PAKS `6.2` and Sarathi `6.5` after 1-decimal rounding; `-3.8%` is computed from unrounded interpolated capacities, matching Table 6 caption).

For exact expected-vs-computed pairs and `source` CSV paths of every item above, see `inline_checks` in `output/tables/verification_report.json`.

## Figures

All eight vector PDFs in `output/figures/` are byte-identical to the figures used in the manuscript. To regenerate figures from `data/processed/` (after building the aggregated tables in `code/agg/` with `python code/02_features.py`), run `python code/03_figures.py` (or use `run_all.ps1 -SkipGrid` / `./run_all.sh --skip-grid` to run both steps).



## Table, figure and script reference

| Artifact | Source CSV(s) in `data/processed/` | Canonical block(s) in `01_clean.py` |
|---|---|---|
| Table 1 (`tab:workloads`) | constants `MIXES` in `code/paks/workload.py` | — (code constants) |
| Table 2 (`tab:chunk`) | `chunk_sweep_seeds.csv` | `chunk_sweep_seeds` |
| Table 3 (`tab:mem`) | `exp1_mem.csv` | `exp1_mem` |
| Table 4 (`tab:position`) | qualitative matrix in `03_analysis.py` | — (qualitative table) |
| Table 5 (`tab:calib`) | `A100`, `A10` in `code/paks/sim.py` | — (code constants) |
| Table 6 (`tab:capacity`) | `exp1_load.csv` | `exp1_load` |
| Table 7 (`tab:tail`) | `exp1_load.csv` | `exp1_load` |
| Table 8 (`tab:prefix`) | `exp3_prefix.csv` (`prefix_scale == 1.0`) | `exp3_prefix` |
| Table 9 (`tab:ablation`) | `exp4_ablation.csv` | `exp4_ablation` |
| Table 10 (`tab:factorial`) | `exp13_factorial.csv` (14 cells in CSV; 8 shown in paper) | `exp13_factorial` |
| Table 11 (`tab:band`) | `exp6_band_mem.csv` | `exp6_band_mem` |
| Table 12 (`tab:sens`) | `exp7_sens.csv` | `exp7_sens` |
| Table 13 (`tab:trace`) | `exp8_trace.csv` | `exp8_trace` (skipped if traces missing) |
| Table 14 (`tab:fair`) | `exp1_load.csv` | `exp1_load` |
| Figure 1 | schematic (drawn in `03_figures.py`) | — |
| Figure 2 / Figure 3 | `exp1_load.csv` via `code/agg/exp1_load.csv` | `exp1_load` |
| Figure 4 | `exp2_hetero.csv` via `code/agg/exp2_hetero.csv` | `exp2_hetero` |
| Figure 5 | `exp3_prefix.csv` via `code/agg/exp3_prefix.csv` | `exp3_prefix` |
| Figure 6 (a / b) | `exp4_ablation.csv` / `exp5_burst.csv` via `code/agg/` | `exp4_ablation`, `exp5_burst` |
| Figure 7 | `exp6_band.csv` (read directly from `data/processed/`) | `exp6_band` |
| Figure 8 | `exp1_load.csv` (read directly from `data/processed/`) | `exp1_load` |

### Helper and legacy entry-point scripts in `code/`

All helper scripts below run on a fresh clone without pre-existing `code/results/` and delegate to canonical definitions so they do not overwrite tracked CSVs with stale schemas. The `04_*` wrappers accept `--blocks` where documented in `--help`.

- `python code/04_band_sweep.py` — runs canonical `exp6_band` and `exp6_band_mem` (Figure 7 and Table 11 grids).
- `python code/04_cost_perturb.py` — runs canonical `exp7_sens` (Table 12 grid, 72 runs including `preble`).
- `python code/04_burst_chunk.py` — runs canonical `exp10_burst_chunk` (36-run burst-chunk probe, `one_charge=True`).
- `python code/04_tiers.py` — runs canonical `exp4_ablation_tiers` (90-run per-tier ablation grid).
- `python code/04_sensitivity.py` — runs canonical `exp11_param_sens` (126-run band and batch-cap sensitivity grid).
- `python code/04_trace_replay.py` — runs canonical `exp8_trace` (Table 13, 6 policies × 9 trace-rate points × 3 seeds = 162 runs; skips cleanly and preserves the archived CSV if public traces are missing).
- `python code/01_run_grid_alt.py` — compatibility wrapper (`all` mode runs `exp1_load,exp2_hetero,exp3_prefix,exp4_ablation,exp5_burst` via `01_clean.py`; `probe` mode runs a quick 40-run `vllm` vs `paks` console probe without writing CSVs).
- `python code/04_chunk_sweep.py` — auxiliary 15-row 3-seed mean summary for `sarathi` at chunk sizes 128–2048; writes `code/results/chunk_sweep.csv` (Table 2 is produced by `03_analysis.py` from `chunk_sweep_seeds.csv`).
- `python code/04_power_check.py` — auxiliary power-check runs: `policy` in `{paks, preble}` on all 20 `(mix, rate)` points with seeds 3–19 (680 runs, `one_charge=False`) into `code/results/exp12_power_check.csv`; can be combined with seeds 0–2 of `exp1_load.csv` for a 20-seed analysis. Takes ~2 minutes on one core.
- `python code/05_bench_placement.py` — control-plane placement overhead microbenchmark (`--n 3000` default, `--workers 8` default); writes `code/results/bench_placement.json` and prints JSON. The archived `data/processed/bench_placement.json` (`mean_us` 82.2 µs, `p99_us` 188.0 µs on the measurement host) corresponds to the Section 4.9 inline values (`82 µs` mean, `188 µs` p99). Absolute timings depend on your CPU and machine load.

## Simulator API summary (`code/paks`)

```python
from paks import A100, A10, Simulator, Worker, make_requests

workers = [Worker(i, gpu) for i, gpu in enumerate([A100] * 4 + [A10] * 4)]
reqs = make_requests(1400, mix="chat", rate=40, seed=0)
warmup = reqs[int(0.15 * len(reqs))].arrival
metrics = Simulator(
    workers, reqs, policy="paks",
    chunk=512, seed=0, warmup=warmup,
    band_rel=0.8, band_abs=0.005,
    affinity_rel=0.05, affinity_abs=0.005,
    one_charge=False,
).run()
```

`Simulator.__init__` signature: `Simulator(workers, requests, policy="paks", chunk=512, seed=0, warmup=0.0, band_rel=0.8, band_abs=0.005, affinity_rel=0.05, affinity_abs=0.005, router=None, admit=None, one_charge=False)`.

`one_charge=False` (default) uses per-request KV reservation; `one_charge=True` enables shared-cache borrowing (a cache hit borrows cached blocks charged once per worker).

- `policy`: one of `vllm`, `sjf`, `sarathi`, `slasched`, `preble`, `paks`, or ablations `paks_noprefix`, `paks_nocache`, `paks_nochunk`, `paks_nolaxity`.
- `chunk`: token budget cap used in static-chunk mode (`paks_nochunk` / `sarathi` style) and initial budget scale (`chunk=512` default in PAKS adaptive chunking); `10**9` disables chunking (used for the `"inf"` chunk level in `exp13_factorial`).
- `band_rel` / `band_abs`: relative and absolute routing-band gate parameters (`beta = 0.8`, `gamma = 0.005` s default).
- `affinity_rel` / `affinity_abs`: relative/absolute preference threshold for prefix affinity in the router (`0.05` / `0.005` by `Simulator` default; `0.5` / `0.05` in the main non-burst grids — pass explicitly to match `01_run_grid.py`).
- `router` / `admit`: optional overrides used by `exp13_factorial` (`router` in `{"band", "least"}` or `None`; `admit` in `{"evict", "preempt"}` or `None`).
- Workload generators in `code/paks/workload.py`: `make_requests(n, mix=..., rate=..., seed=...)` for Poisson arrivals and `bursty_arrivals(n, rate=..., seed=..., spike=4.0)` for the two-phase MMPP burst process; per-request TTFT/TPOT SLOs come from Table 1 reference SLOs times tier multipliers (`0.6×` / `1.0×` / `1.6×`).

`05_bench_placement.py` and `05_trace_debug.py` (prints run-level metrics and per-request arrival/first-token/finish timing fields for any `--policy`, `--mix`, `--rate` and `--seed`) are useful starting points for interactive inspection. `05_trace_inspect.py` is an exploratory rate-bracket scanner for the public traces (requires public trace files, writes no CSVs, and exits with a clear error message if traces are missing).

## Public traces (Table 13)

Table 13 replays three public LLM serving traces. Because of their license and redistribution terms, the trace files themselves are **not** committed to this repository; a precomputed `data/processed/exp8_trace.csv` is included so Table 13 verification works without downloading anything.

To recompute `exp8_trace.csv` yourself, download the following exact filenames and place them in `data/raw/traces/` (or in `data/traces/`, or point `PAKS_TRACES_DIR` at their directory — lookup priority: `PAKS_TRACES_DIR` → `data/raw/traces` → `data/traces`):

1. `AzureLLMInferenceTrace_conv.csv` — columns `TIMESTAMP, ContextTokens, GeneratedTokens` (Azure LLM inference trace, conversation subset; Microsoft Azure public trace release).
2. `AzureLLMInferenceTrace_code.csv` — columns `TIMESTAMP, ContextTokens, GeneratedTokens` (same dataset, coding subset).
3. `BurstGPT_1.csv` — columns `Timestamp, Request tokens, Response tokens` (BurstGPT public trace release).

Download URLs, license notes and expected column names are also documented in `data/raw/README.md`. The replay samples `N = 1400` requests starting from index `start = 500` (`make_requests_from_trace`) and replays 9 `(trace, rate)` points (`azure_conv` at 2/4/6 req/s, `azure_code` at 1/1.5/2 req/s, `burstgpt` at 7/10/13 req/s) × 6 policies × 3 seeds (`one_charge=False`).

Trace-specific reference SLOs (`TRACE_SPECS` in `code/paks/workload.py`, scaled by each request's tier multiplier): `azure_conv` TTFT SLO 1.0 s / TPOT SLO 0.050 s, `azure_code` 2.5 s / 0.080 s, `burstgpt` 1.0 s / 0.050 s. Prefix groups attached to trace requests are synthetic (`n_groups=2000`, `zipf_a=1.1` by default), as stated in the Table 13 caption.

## Repository layout

```
code/
  paks/                 Simulator, workload models and policies (pure Python stdlib)
    __init__.py
    sim.py              Event-driven simulator with one_charge False/True support
    workload.py         Table 1 log-normal fits (MIXES), Poisson and MMPP generators, trace loader
  manuscript_reference.py  Manuscript reference cells for all 14 tables and 7 inline groups
  01_run_grid.py        Canonical grid block definitions (15 blocks, --blocks support)
  01_clean.py           Runs selected grid blocks and mirrors them to data/processed/
  02_aggregate.py       Group-by mean/std aggregation into code/agg/ (reads PAKS_INPUT)
  02_features.py        Wrapper running 02_aggregate.py with PAKS_INPUT=data/processed
  03_analysis.py        Stdlib-only 14-table exporter and verifier (writes output/tables/)
  03_figures.py         Matplotlib figure generator for Figures 1-8 -> output/figures/
  04_*.py               Helper/compatibility wrappers and auxiliary microbenchmarks (see above)
  05_*.py               Placement timing benchmark and trace debug/inspection tools
data/
  processed/            Per-run simulation CSVs and archived calibration/placement records (CC BY 4.0)
  raw/README.md         Public trace download links and file naming instructions
docs/
  ETHICS.md             Ethics and data-use statement
output/
  figures/              Vector PDF figures (byte-identical to submitted manuscript figures)
  tables/               Exported CSVs for Tables 1-14 and verification_report.json
  EXPECTED.md           Human-readable expected tables, inline checks and figure notes
run_all.sh              Linux/macOS/Git-Bash driver (--fast, --skip-grid; LF line endings)
run_all.ps1             Windows PowerShell driver (-Fast, -SkipGrid)
requirements.txt        Python package pins for full pipeline (not needed for --fast / 03_analysis.py)
```

## Versioning, licenses and citation

- **Version**: `v1.1.0` (`VERSION`, `CITATION.cff`, `CHANGELOG.md`). `data/processed/` holds 20 tracked result files (18 CSVs and 2 JSONs) covering all canonical experiment grids.
- **Licenses**: simulator code is released under the **MIT License** (`LICENSE`); tabulated simulation result data in `data/processed/*.csv` and `output/` is released under **CC BY 4.0** (`LICENSE-DATA`). Third-party public traces remain subject to their original licenses; note that `data/processed/exp8_trace.csv` is derived from those public traces.

```bibtex
@misc{paks2026code,
  author       = {Wu, Junyi and Li, Wenhao and Chen, Jiayang and He, Lei and Hu, Bingli},
  title        = {PAKS: Prefix-Affinity and KV-Cache-Aware Scheduling for SLO-Constrained LLM Serving on Heterogeneous GPU Clusters (Replication Package)},
  year         = {2026},
  version      = {1.1.0},
  howpublished = {\url{https://github.com/w768357429-lang/paks-prefix-affinity-scheduling}},
}
```
