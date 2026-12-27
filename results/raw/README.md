# Early results (historical, measured before the GSRC loader fix)

`results/raw/` holds the first-round experiments (10 instances, screening runs, seed-1 traces,
`runs.csv`, the early variant CSVs). They were produced before the `loadGsrs` fix of
2026-12-26 (`src/instance.cpp`), which inflated the bounding boxes of GSRC n50–n300, so every
number that involves those instances describes a different, incorrectly loaded problem.

These files are kept for provenance only. The current results live in `results/main11/`
(main table), `results/p0/` (P0 suite), `results/fixed_outline/`, `results/ablation/`,
`results/modern/` and `results/route_b/`; none of the README conclusions is taken from this
directory. The aggregate tables and figures derived from it are in `results/summary/` and carry
the same caveat (`anytime_main11_*` excepted, which are computed from the post-fix seed-1 traces
in `results/main11/raw/traces/`).
