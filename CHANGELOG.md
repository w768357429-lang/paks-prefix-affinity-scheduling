# Changelog

## v1.0.0 - 2026-12-06
- First release, matching version v1.0.0 of the manuscript submitted to *The Journal of Supercomputing*.
- Simulator (`code/paks`): placement, cache, admission, chunking and workload generation.
- The grid behind all 12 result tables (1,800 runs) and the scripts that rebuild Figures 1-8.
- Constants match the paper: routing band beta = 0.8, `h_w = min(p_i, 1024)`, admission test
  `(L - h) + rho <= K - used`.
