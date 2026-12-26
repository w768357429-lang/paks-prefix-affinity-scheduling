# Changelog

## v1.1.0 - 2026-12-26
- Add supplementary processed result CSVs and unified `Simulator` accounting options for the memory-pressure, factorial and burst grids, plus the standard-library table exporter (`code/03_analysis.py` -> `output/tables/`).
- Consolidate standalone experiment scripts onto the canonical grid driver (`code/01_clean.py`) and update `code/03_figures.py` to read from `data/processed/`.
- Refresh documentation and metadata (`README.md`, `data/DATA_DICTIONARY.md`, `CITATION.cff`, `VERSION`) and add `.gitignore` and `.gitattributes` for v1.1.0.

## v1.0.0 - 2026-12-06
- First release, matching version v1.0.0 of the manuscript submitted to *The Journal of Supercomputing*.
- Simulator (`code/paks`): placement, cache, admission, chunking and workload generation.
- The grid behind the result tables and the scripts that rebuild Figures 1-8.
- Constants match the paper: routing band beta = 0.8, `h_w = min(p_i, 1024)`, admission test `(L - h) + rho <= K - used`.
