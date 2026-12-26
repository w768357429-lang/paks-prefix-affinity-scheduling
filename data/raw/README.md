# data/raw - Raw and Third-Party Inputs

This repository **does not redistribute third-party traces**. The synthetic workloads do not require any raw files: they are generated directly by `code/paks/workload.py` from the parameters reported in the paper (Table 1 log-normal prompt/output fits, Zipf prefix popularity with exponent 1.1 over 2,000 groups, and three SLO tiers scaled by 0.6x / 1.0x / 1.6x with probabilities 0.25 / 0.50 / 0.25; fixed random seeds). The generator code is the "raw data" for the synthetic experiments.

## Public traces (download on demand for Table 13 and trace replay)

| Dataset | Expected file name(s) under `data/raw/traces/` | Used in | Source | License |
|---|---|---|---|---|
| Azure LLM inference trace (conversation and code) | `AzureLLMInferenceTrace_conv.csv`, `AzureLLMInferenceTrace_code.csv` | `exp8_trace.csv` / Table 13 (`azure_conv` at 2/4/6 req/s, `azure_code` at 1/1.5/2 req/s); `code/04_trace_replay.py` | https://github.com/Azure/AzurePublicDataset (LLM inference trace folder) | Published by Microsoft under the terms stated in that repository; retain attribution when using |
| BurstGPT | `BurstGPT_1.csv` | `exp8_trace.csv` / Table 13 (`burstgpt` at 7/10/13 req/s); `code/04_trace_replay.py` | https://github.com/HPMLL/BurstGPT | Published by the original authors under the terms stated in that repository |

`code/paks/workload.py` (`TRACE_SPECS`) opens these **exact three filenames**:
- `AzureLLMInferenceTrace_conv.csv` and `AzureLLMInferenceTrace_code.csv` must contain the columns `TIMESTAMP`, `ContextTokens`, `GeneratedTokens`.
- `BurstGPT_1.csv` must contain the columns `Timestamp`, `Request tokens`, `Response tokens`. If the downloaded BurstGPT release uses a different file name (for example a dated suffix before `.csv`), save a copy named `BurstGPT_1.csv`.

## Running with traces

1. Place the three CSV files above in `data/raw/traces/` (this directory is listed in `.gitignore`). You can alternatively set the environment variable `PAKS_TRACES_DIR` to an existing directory containing the three files.
2. Run `python code/01_clean.py` (or `python code/01_clean.py --blocks exp8_trace` to run only the trace block). The trace block adds 162 runs (3 traces x 3 rates x 6 policies x 3 seeds).
3. **When any of the three trace files is absent**, `01_run_grid.py` prints a skip message listing the missing files and leaves the archived `data/processed/exp8_trace.csv` untouched, so `03_analysis.py` can still verify Table 13 from the committed data.
4. `01_run_grid.py` also looks for a `data/traces/` directory if `data/raw/traces/` is not present (unless `PAKS_TRACES_DIR` is set).

The scripts only read arrival times and length distributions from the trace files and never modify them. Prefix groups attached to trace requests are synthetic (`make_requests_from_trace` in `code/paks/workload.py`), as stated in the Table 13 caption.

## Why traces are not included here

Both datasets are large third-party releases with their own distribution terms. Linking to the original repositories ensures anyone can obtain the same files under the original licenses and attribution requirements.

## No sensitive data

This study uses no human-subject data, personal information, or confidential data, so no de-identification procedure is needed (see `docs/ETHICS.md`).
