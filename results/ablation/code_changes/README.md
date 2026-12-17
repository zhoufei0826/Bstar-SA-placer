# Component ablation: code changes

Added `--post-components` (default `full`), a bitmask over post-annealing moves:

- `1` = swap (systematic all-pairs, strictly improving)
- `2` = insert (systematic best-insertion)
- `4` = rotate (orientation; integrated into insertion, or a standalone pass when insert is disabled)

Accepted values: `full`, `none`, `swap-only`, `insert-only`, `rotate-only`,
or a comma-separated list such as `insert,rotate`.

Default behaviour is unchanged: `make test` passes 95/95 (69 original + 10
SOTA-baseline assertions + 16 modern-data assertions) and the historical `static_swap` result
(n100 seed 1, cost 0.710976) is reproduced exactly.

Files:
- `floorplan.h.diff`, `main.cpp.diff`, `sa.cpp.diff`: changes relative to the
  original repository revision.
- The experiment driver and analysis now live at `scripts/run_ablation.py` and
  `scripts/analyze_ablation.py` (moved during the 2026-12-17 repository
  refactor; raw per-run CSVs are written to `results/ablation/raw/`).
