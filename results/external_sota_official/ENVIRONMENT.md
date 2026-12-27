# Official external-SOTA environment, versions and methodology

This directory contains the **official-tool** results, i.e. every layout was
produced by the tool binaries built from the upstream repositories, then
exported and scored by this repository's own evaluator.  The earlier
`results/external_sota/` numbers are *analytical reimplementations* of the
three tools and are kept for reference only.

> **Measured before the GSRC loader fix (2026-12-26).** The benchmark
> conversion (`scripts/official_sota/bench.py`, `sizes="cpp"`) was a port of
> the pre-fix `src/instance.cpp` loader, so the tools saw the inflated
> n50/n100/n200/n300 cells and were scored by the pre-fix evaluator; see the
> note in `README.md` of this directory. Versions, patches and failure modes
> below are unaffected by that correction; the scores are not comparable with
> the post-fix results.

## Hardware / software stack

| item | value |
|---|---|
| host | Windows 11 laptop, 20 cores, 15 GB RAM usable by WSL2 |
| GPU | NVIDIA GeForce RTX 4060 Laptop, 8 GB, driver 617.42 |
| Linux | WSL2, Ubuntu 24.04 (user space, no root; everything under `~/eda_official`) |
| CUDA toolkit | 11.8 (user-space, `~/eda_official/cuda118`) |
| host compiler for nvcc | gcc/g++ 11.5.0 (user-space, `~/eda_official/gxx11`) |
| system gcc | 13.3 (used only where CUDA is not involved) |
| Python | 3.9 venv with torch 2.0.1+cu118 (DREAMPlace / AutoDMP runtime) |
| cmake | 3.26.4 (pip wheel inside the venv) |

Everything was built from source or official release binaries inside this
user-space prefix; no Docker image of the tools was used.

## Tool versions

| tool | source | commit | notes |
|---|---|---|---|
| DREAMPlace | `limbo018/DREAMPlace` (master) | `4adf954dfce83712c4cbee541b5208ca315fda11` (2026-11-10) | built with the tool's default CMake options (`ALGORITHMS`/`SOLVERS` on, no Gurobi/CPLEX/lpSolve found); 34 compiled op modules, install 192 MB |
| RePlAce (integrated) | OpenROAD binary | `v2.0-17598-ga008522d8` (Precision-Innovations release 2024-12-14, ubuntu-22.04 .deb) | `global_placement` is the route the RePlAce README names as supported after the tool was merged into OpenROAD |
| RePlAce (standalone) | `The-OpenROAD-Project/RePlAce` | `7c07cffdf419c4dbd315c73c235ec5d670fb0240` (2020-05-21, master tip) | the last standalone state of the original tool; Tcl-driven, global placement only |
| AutoDMP | `NVlabs/AutoDMP` | `866a1cb286a0c037ddf27feeeea1e12b68c9161c` (2023-07-12) | vendored DREAMPlace fork + hpbandster BOHB/MOBOHB tuner, built from source |

## Compatibility patches applied to the AutoDMP fork

AutoDMP (2023) vendors a DREAMPlace snapshot that predates several fixes; to
build and run it against torch 2.0.1+cu118 the following minimal, documented
patches were applied automatically by `env/build_autodmp.sh` (the original
files are kept next to them with a `.fork-orig` suffix; upstream master
contains the same fixes):

* `ops/utility/src/torch.h` replaced with DREAMPlace master's version -- the
  fork tests torch version macros under their pre-1.0 names
  (`TORCH_MAJOR_VERSION`, undefined in torch 2.x), so every branch fell
  through to the torch<=0.4 code and nothing compiled.  A
  `#include <torch/version.h>` is inserted so the macros are defined even when
  torch.h is an op's first torch header.
* `ops/utility/src/utils_cub.cuh`: added `CUB_NS_QUALIFIER`
  (CUDA 11.8's bundled CUB requires it when CUB_NS_PREFIX/POSTFIX are
  defined).
* `ops/independent_set_matching/CMakeLists.txt`: link `${CUDA_curand_LIBRARY}`
  (master does; with torch 2.x the symbol is no longer pulled in indirectly).
* `NonLinearPlace.py`: `foreach=False` on the torch.optim.Adam/SGD
  constructions (torch 2.0.1's multi-tensor Adam hits a known bug with
  multiple param groups -- `_foreach_addcdiv_` rejects a python list of
  scalars; the fork creates per-fence-region groups).
* `NonLinearPlace.py`: the plot calls at the end of the flow and in the
  divergence branch are gated with `if params.plot_flag:` again (the fork had
  commented the gate out); the plotting op is built without DRAWPLACE
  support and its fallback terminates the process silently, which would
  discard a finished (or failed) placement.
* Runtime: the fork's `Placer.py` main never calls `logging.basicConfig`
  (master does), so the runner wraps it with a logging-configured driver --
  without this every Python log line, including "placement failed" and the
  whole GP trace, is silently dropped.
* **Tuner stack** (`tuner/`, vendored `hpbandster/`): ConfigSpace is pinned to
  **0.6.1** -- the 2023 tuner code predates ConfigSpace 1.x, whose
  numpy-typed values break the vendored hpbandster's json result logger and
  the Pyro4/serpent transport in both directions.  On top of that:
  - `hpbandster/core/result.py`: the result logger's `json.dumps` calls get a
    numpy-aware `default=`;
  - `hpbandster/core/base_iteration.py` / `tuner/tuner_worker.py`: configs and
    engine results are normalised to native Python scalars (`.item()`) before
    they cross the Pyro4 boundary;
  - `hpbandster/core/dispatcher.py`: the job dispatch serialises every
    `job.kwargs` value through a `_nat_serialise` helper with a `repr`
    last-resort (the vendored file mixes tabs and spaces; patches respect the
    original indentation);
  - `tuner/tuner_worker.py::update_cfg`: values arriving as strings are
    coerced through `float` before an `int` field (the official-era
    np.float64 path truncated implicitly).
* Build: `pip install torchvision==0.15.1+cu118` is required (`rudy_macros.py`
  imports torchvision unconditionally); torch stays at 2.0.1+cu118
  (`--no-deps`).

## Conversion of the 11 benchmarks (`scripts/official_sota/bench.py`)

The MCNC/GSRC benchmarks are macro + fixed-terminal floorplacement instances;
the tools expect LEF/DEF (DREAMPlace, OpenROAD) or bookshelf (AutoDMP).  The
converter reproduces the repository loader **exactly**, including its module
widths (see the loader-bug note in the main README: GSRC/modern module names
are parsed as numbers, inflating some A0 values).  This is deliberate: the
official tools must see the same cells the evaluator scores.

Assumptions and construction rules:

* **Die / canvas.**  Fixed outline: die side `sqrt((1+util)*A0)` with the
  repository's A0, floored to the site grid: `die_w = floor(side*1000)` DBU,
  row height `k*1000` DBU with `k = max(1, die_w/1000/256)`,
  `die_h = (die_w/row_h)*row_h`, site width 1000 DBU.  Free outline: no
  `--outline-util`, the same die construction at util 0.
* **Terminals.**  Fixed at the `.pl` coordinates rescaled to the current die
  side (`terminal_at`), exactly like `termMode==0` in the evaluator; a
  validation copy keeps the raw `.pl` coordinates.  In LEF/DEF every
  (terminal, net) pair becomes one DEF `PIN` (`FIXED`); in bookshelf terminals
  are zero-area `/FIXED` nodes.
* **Module pins.**  The evaluator uses module *centres* as pin positions.  A
  benchmark module has one pin per net it participates in, so each module
  becomes a LEF macro with one centred pin per net (`P<j>`), and DEF/NETS
  reference exactly that pin.  Pin offsets in bookshelf are `0 0` relative to
  the node centre.
* **Ports of entry.**  DREAMPlace/OpenROAD read the LEF/DEF pair; AutoDMP
  reads bookshelf written in the layout of the official
  `scripts/generate_bookshelf.tcl` (`.aux/.nodes/.nets/.wts/.pl/.scl`), plus
  `<design>.ref.def` + `<design>.macros` (halo 0) for its post-tuning
  `dp_to_def` step.  `.route_info` is intentionally absent: there are no
  routing layers for these benchmarks, so AutoDMP falls back to its built-in
  routing-capacity model (its `set_routing_info` default).
* **Units.**  DEF in DBU (1000 per benchmark unit); LEF geometry in microns
  (`SIZE w BY h`, `DATABASE MICRONS 1000`).

## Conversion validation

The tool's own wirelength for a layout whose terminals keep the raw benchmark
coordinates is compared with `floorplan.exe --eval-placement --term-mode fixed`
on the same layout exported from the tool's DEF.  n100 matches exactly
(DREAMPlace: tool 232461.0 vs evaluator 232461.0, rel.diff 0; OpenROAD GP:
200384.02 vs 200384.020000), which pins down nets, centre pins, terminal
positions and orientation handling.  (apte/ami49 differ because the official
DREAMPlace *default* configuration diverges on them -- see below; n100 with
identical inputs validates the conversion itself.)

Two unit conventions matter when reading the tools' logs: DREAMPlace rescales
the design to microns (`scale_factor = 1/site_width`), so its reported HPWL is
already in benchmark units; OpenROAD reports DBU (divide by 1000).

## How the tools were run

* **DREAMPlace** (`run_dreamplace.py`): `dreamplace/Placer.py` with the tool's
  default `params.json`; only `lef_input`, `def_input`, `gpu`, `random_seed`,
  `result_dir` set.  Variant `default` = tool defaults
  (`macro_place_flag`/`use_bb` = auto, `detailed_place_flag` = 0, i.e. global
  placement + internal legalization is the tool's default output state,
  `target_density` 0.8, `stop_overflow` 0.1, density-weight update on).
  Variant `bins512` = same plus `num_bins_x = num_bins_y = 512`, the bin grid
  AutoDMP uses as its base configuration -- the tool's internal bin heuristic
  degenerates to 2x2 bins on macro-only designs, after which the
  density-weight update diverges (see "Observed official-tool failures").
  Seeds 1-3 set `random_seed` (with `random_center_init_flag = 1` the initial
  placement is the random-centre one, so seeds produce different layouts).
* **RePlAce** (`run_replace.py`): engine `openroad` runs OpenROAD's
  `global_placement` (deterministic, no seed switch; seeds vary the initial
  coordinates through the runner's `--init random`), engine `standalone` runs
  the legacy binary through its Tcl interface.  Neither engine legalizes
  multi-row macros, so the global-placement result is legalized explicitly
  with the same skyline packer the analytical reimplementations used
  (`skyline_best3`: three module orders, keep the lowest exact fixed-outline
  cost).  The raw overlapping GP result is scored as well.
* **AutoDMP** (`run_autodmp.py`): variant `default` runs the vendored
  DREAMPlace `PlacementEngine` with the AutoDMP base configuration
  (`tuner/tuner_configs.py`), `random_seed` per seed.  Variant `tuned` runs
  the official tuner exactly as the README example
  (`run_tuner.sh` argument shape: MOBOHB, 20 iterations, 2 workers, density/
  congestion ratios 0, `min_points_in_model` 10, the repo's own
  `tuner/configspace.json` search space), one tuning per instance at
  util 0.6 with that instance's default-configuration run as the `base_ppa`
  normalisation reference; the candidate with the lowest tool RSMT is selected
  and its `parameters.json` is reused at every util/seed through a plain
  `PlacementEngine` run (the tuner's own `reuse_params` mechanism).  The tuner
  sampling is not seeded by the official script; the placements themselves are
  deterministic (`deterministic_flag = 1`).

* **LEF layer names.**  The standalone RePlAce derives each module's bounding
  box from the OBS geometry on the *first routing layer* and expects it to be
  named `metal1`; the converter therefore names the routing layers
  `metal1`/`metal2` and covers each macro fully with an OBS rectangle on
  `metal1` (the other tools ignore both names and the OBS).

## Observed official-tool failure modes (reported, not hidden)

* **DREAMPlace default diverges on small macro-only designs.**  On apte (and
  ami33/ami49/xerox/hp depending on seed) the GP objective becomes `Obj NAN`
  after the density weight grows for ~1000 iterations; legalization then
  reports `failed to find legal position for macro ...` and the exported
  layout overlaps.  The run logs record `num_bins_x (2) < max_num_bins (3)`:
  the internal bin heuristic builds 2x2 bins when cells are huge, and the
  density model degenerates.  The same happens with `gpu=0`, so it is not a
  GPU artefact.  The `bins512` variant removes it (512x512 bins, the setting
  AutoDMP ships as its base configuration).  Rows keep the `dp_nan` flag.
* **AutoDMP base configuration diverges on the same designs.**  The vendored
  DREAMPlace fork runs its own density-weight update, which explodes the same
  way (`Obj INF`, `DensityWeight` 1e32) on several of the 11 benchmarks; the
  fork then deliberately *skips legalization* ("overflow is significant ...
  skip legalization and detail placement steps") and reports
  `placement failed` with rsmt=inf.  Such runs are recorded as scored=no with
  the tool log kept.  This is exactly the situation AutoDMP's tuner is
  designed to search out of: the tuned variant rejects such configurations
  (`bad_run` = 10x the reference PPA) and keeps sampling.
* **OpenROAD RePlAce divergence.**  `global_placement` reports
  `GPL-0305 RePlAce diverged at newStepLength` on ami49 and n300 (all utils);
  the runs CSV records `rc` and the missing-layout error.
* **Standalone RePlAce stalls.**  On xerox (and others) the Nesterov loop
  freezes (overflow constant for hundreds of iterations at ~2 s/iteration);
  the runner caps every run at 900 s and records the timed-out runs as
  `rc=-1` -- a genuine tool behaviour on these inputs, bounded only for
  wall-time reasons.

## Runtime caveat

`tool_wall_s` columns are wall-clock times measured by the runner on a laptop
that concurrently built the other tools during parts of the matrix; treat them
as indicative (the report separates them from the cost comparison).
