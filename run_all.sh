#!/usr/bin/env bash
# run_all.sh — one-command reproduction
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/4] raw -> processed (experiment grid, ~11 min, 1800 runs)"; python code/01_clean.py
echo "[2/4] processed -> per-key aggregates";                       python code/02_features.py
echo "[3/4] analysis: paper tables -> output/tables";               python code/03_analysis.py
echo "[4/4] figures -> output/figures";                              python code/03_figures.py
echo "done. diff data/processed against code/results, and output/tables against output/EXPECTED.md"
