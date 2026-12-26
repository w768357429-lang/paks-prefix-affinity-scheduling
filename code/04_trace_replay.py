"""Public-trace replay for Table 13 (Azure LLM inference traces and BurstGPT).

Delegates to the canonical exp8_trace block in code/01_run_grid.py:
  * traces and rates: azure_conv [2, 4, 6], azure_code [1, 1.5, 2],
    burstgpt [7, 10, 13] req/s;
  * policies: vllm, sjf, sarathi, slasched, preble, paks (6 policies);
  * seeds 0, 1, 2 -> 3 traces x 3 rates x 6 policies x 3 seeds = 162 runs;
  * accounting mode one_charge=False.

Trace directory resolution (first match wins):
  1. environment variable PAKS_TRACES_DIR (if set);
  2. data/raw/traces/ (if the directory exists);
  3. data/traces/ (if the directory exists);
  4. data/raw/traces/ (default path reported in the skip message).

Expected exact file names in that directory (see data/raw/README.md):
  AzureLLMInferenceTrace_conv.csv, AzureLLMInferenceTrace_code.csv, BurstGPT_1.csv.
If any of these files is absent, the block prints a skip message and leaves the
committed data/processed/exp8_trace.csv untouched, so Table 13 verification
still succeeds from archived data.

Usage:
  python code/04_trace_replay.py

"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description="Run the public-trace replay block (Table 13).")
    parser.add_argument("--blocks", default="exp8_trace",
                        help="Comma-separated canonical block names to run (default: %(default)s).")
    args = parser.parse_args()
    cmd = [sys.executable, os.path.join(HERE, "01_clean.py"), "--blocks", args.blocks]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
