# External-SOTA-style analytical placement comparison

> **SUPERSEDED (2026-12-23).**  The official DREAMPlace / RePlAce / AutoDMP tools have
> since been built and run; the authoritative external comparison now lives in
> `../external_sota_official/` (see its `OFFICIAL_REPORT.md` and `ENVIRONMENT.md`).
> This directory documents the earlier *analytical reimplementations*, which are kept
> for reference only -- they are not official-tool results.
>
> **Also pre-fix (2026-12-27).** These runs were made before the GSRC loader fix of
> 2026-12-26, with the inflated n50–n300 instances and the pre-fix `--eval-placement`;
> their scores are not comparable with the corrected results elsewhere in `results/`
> (see `../external_sota_official/README.md`).

## Environment limitation (important)

The official binaries of DREAMPlace / RePlAce / AutoDMP could not be built or run in
this workspace:

- **DREAMPlace** requires CMake + Boost + Bison + GCC and a PyTorch C++ extension built
  against the same compiler/ABI.  The workspace has MSYS2 g++ 16.2.0 + Anaconda PyTorch
  2.15 CPU (MSVC ABI), no CMake/Boost/Bison, and no CUDA GPU.
- **RePlAce** requires CMake + Boost + Lemon + OpenMP; the WSL Ubuntu image has no
  g++/cmake/pip and no passwordless sudo; Docker Desktop daemon is not running.
- **AutoDMP** is built on DREAMPlace + ABCDPlace and expects the full
  MacroPlacement RTL/PDK physical-design flow; it is not a drop-in placer for the
  macro-only `.hardblocks/.nets/.pl` instances used here.

To still provide a reproducible, unified-standard comparison, this directory contains
faithful **analytical-placement reimplementations** of the three flows:

| method | analytical core | optimizer | legalization | tuning |
|---|---|---|---|---|
| `replace_style` | weighted-average wirelength + smooth Gaussian bin-density penalty | Nesterov SGD | skyline packing (best of 3 orders) | fixed |
| `dreamplace_style` | weighted-average wirelength + smooth Gaussian bin-density penalty | Adam | skyline packing (best of 3 orders) | fixed |
| `autodmp_style` | same as DREAMPlace-style | Adam/Nesterov | skyline packing (best of 3 orders) | per-design best of 8 configs (density weight / lr / rotation / order) |

Every produced placement is written to `placements/` and evaluated by
`floorplan.exe --eval-placement`, which uses the repository's exact cost function
(`0.5*A/A0 + 0.5*HPWL/HPWL0` for free outline; `HPWL/HPWL0 + 10*overflow` for fixed
outline) and exact `checkLegal`.  Thus the **evaluation standard** is identical to our
solver; the **placement generators** are independent analytical placers, not official
tool binaries.

If official DREAMPlace/RePlAce/AutoDMP binaries become available, export their placement
to the `name w h x y rot` format and evaluate with:

```bash
./bin/floorplan.exe --instance data/gsrc/n100.hardblocks --name n100 \
  --eval-placement <placement.txt> --eval-algo dreamplace --eval-seed 1 \
  --config config/default.conf --outline-util 0.5 --out-csv out.csv
```

## Reproduce

```bash
# 11 main instances x util 0.5-0.8 x 3 seeds x 3 methods
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances main11 --utils 0.5,0.6,0.7,0.8 --seeds 1-3 --workers 8 \
  --out-dir results/external_sota
python scripts/analyze_external_sota.py

# modern designs (4 x util 0.5 x 2 seeds)
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances modern --utils 0.5 --seeds 1-2 --workers 8 \
  --out-dir results/external_sota_modern
```

## Files

- `scripts/external_sota.py` — analytical placers + skyline legalizer + Python evaluator
- `scripts/run_external_sota.py` — parallel runner; calls exact C++ `--eval-placement`
- `scripts/analyze_external_sota.py` — comparison against our fixed/free-outline results
- `results/external_sota/REPORT.md` — main 11-instance comparison
- `results/external_sota_modern/` — modern-design comparison
- `placements/` — external placement files (format `name w h x y rot`)
- `runs.csv` / `timings.csv` — exact C++ evaluation rows and generation times
