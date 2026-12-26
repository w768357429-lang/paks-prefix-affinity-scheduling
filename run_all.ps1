# run_all.ps1 - one-command reproduction for PAKS (Windows PowerShell)
# Usage:
#   powershell -ExecutionPolicy Bypass -File run_all.ps1              # full grid + tables + figures
#   powershell -ExecutionPolicy Bypass -File run_all.ps1 -Fast        # verify committed CSVs (~2 s, stdlib only)
#   powershell -ExecutionPolicy Bypass -File run_all.ps1 -SkipGrid    # keep data/processed; rebuild agg/tables/figures
param(
    [switch]$Fast,
    [switch]$SkipGrid
)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $PythonBin = if ($env:PYTHON) { $env:PYTHON } else { "python" }

    if ($Fast) {
        Write-Host "[1/1] Verifying committed data/processed and exporting manuscript tables"
        & $PythonBin code/03_analysis.py
        if ($LASTEXITCODE -ne 0) { throw "03_analysis.py failed with exit code $LASTEXITCODE" }
        Write-Host "Done. See output/tables/verification_report.json and output/EXPECTED.md."
        return
    }

    if (-not $SkipGrid) {
        Write-Host "[1/4] Running experiment grids -> data/processed (approx. 7 min on one CPU core; public traces optional)"
        & $PythonBin code/01_clean.py
        if ($LASTEXITCODE -ne 0) { throw "01_clean.py failed with exit code $LASTEXITCODE" }
    } else {
        Write-Host "[1/4] Skipping grid re-simulation (using existing data/processed)"
    }

    Write-Host "[2/4] Aggregating per-key means/stds -> code/agg"
    & $PythonBin code/02_features.py
    if ($LASTEXITCODE -ne 0) { throw "02_features.py failed with exit code $LASTEXITCODE" }

    Write-Host "[3/4] Exporting and verifying manuscript tables -> output/tables"
    & $PythonBin code/03_analysis.py
    if ($LASTEXITCODE -ne 0) { throw "03_analysis.py failed with exit code $LASTEXITCODE" }

    Write-Host "[4/4] Rendering Figures 1-8 (vector PDF) -> output/figures"
    & $PythonBin code/03_figures.py
    if ($LASTEXITCODE -ne 0) { throw "03_figures.py failed with exit code $LASTEXITCODE" }

    Write-Host "Done. Inspect output/tables/verification_report.json and compare output/tables/*.csv with output/EXPECTED.md."
} finally {
    Pop-Location
}
