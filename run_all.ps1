# run_all.ps1 — one-command reproduction (Windows)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    Write-Host "[1/4] raw -> processed (experiment grid, ~11 min, 1,800 runs)"
    python code/01_clean.py
    Write-Host "[2/4] processed -> per-key aggregates"
    python code/02_features.py
    Write-Host "[3/4] analysis: paper tables -> output/tables"
    python code/03_analysis.py
    Write-Host "[4/4] figures -> output/figures"
    python code/03_figures.py
    Write-Host "done. diff data/processed against code/results, and output/tables against output/EXPECTED.md"
} finally { Pop-Location }
