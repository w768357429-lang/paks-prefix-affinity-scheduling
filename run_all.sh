#!/usr/bin/env bash
# run_all.sh - one-command reproduction for PAKS (Linux / macOS)
# Usage:
#   ./run_all.sh                # full grid re-simulation + tables + figures
#   ./run_all.sh --fast         # verify committed data/processed and export 14 tables (~2 s, stdlib only)
#   ./run_all.sh --skip-grid    # keep existing data/processed; rebuild aggregates, tables and figures
set -euo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON:-python}"
FAST=0
SKIP_GRID=0
for arg in "$@"; do
  case "$arg" in
    --fast) FAST=1 ;;
    --skip-grid) SKIP_GRID=1 ;;
    -h|--help)
      echo "Usage: $0 [--fast | --skip-grid]"
      exit 0
      ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

if [ "$FAST" -eq 1 ]; then
  echo "[1/1] Verifying committed data/processed and exporting manuscript tables"
  "$PYTHON_BIN" code/03_analysis.py
  echo "Done. See output/tables/verification_report.json and output/EXPECTED.md."
  exit 0
fi

if [ "$SKIP_GRID" -eq 0 ]; then
  echo "[1/4] Running experiment grids -> data/processed (approx. 7 min on one CPU core; public traces optional)"
  "$PYTHON_BIN" code/01_clean.py
else
  echo "[1/4] Skipping grid re-simulation (using existing data/processed)"
fi

echo "[2/4] Aggregating per-key means/stds -> code/agg"
"$PYTHON_BIN" code/02_features.py

echo "[3/4] Exporting and verifying manuscript tables -> output/tables"
"$PYTHON_BIN" code/03_analysis.py

echo "[4/4] Rendering Figures 1-8 (vector PDF) -> output/figures"
"$PYTHON_BIN" code/03_figures.py

echo "Done. Inspect output/tables/verification_report.json and compare output/tables/*.csv with output/EXPECTED.md."
