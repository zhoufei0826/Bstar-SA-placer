# B*-Tree Macro Floorplanning: Static-Tuned SA, Adaptive Operator Selection, and Systematic Post-Annealing Compaction

**English** | [简体中文](README.zh-CN.md)

C++17 implementation and experimental study of simulated-annealing (SA) based VLSI macro
floorplanning on B*-trees. The repository contains the solver, two external-style baselines,
benchmark data, and the full experiment/analysis pipeline used to compare operator-selection
rules, post-annealing compaction strategies, and fixed-outline / multi-objective settings.

---

## 1. Overview

**Problem.** Given a set of rotatable hard rectangular macro blocks, a netlist, and (optionally)
fixed terminal coordinates, construct a legal floorplan that minimizes a normalized weighted cost

```
cost = alpha * (A / A0) + (1 - alpha) * (HPWL / HPWL0)
```

where `A` is the bounding-box area, `HPWL` is half-perimeter wirelength over module centers,
`A0` is the sum of module areas, and `HPWL0` is the HPWL of the canonical seed-0 initial
placement. For fixed-outline runs the cost is
`HPWL / HPWL0 + 10 * (overflow_x + overflow_y)` with a square outline of side
`sqrt((1 + util) * A0)`.

**Scope of the repository.**

- B*-tree representation with an O(n) contour/skyline decoder and exact apply/undo operators.
- Four canonical SA groups: `baseline`, `static` (tuned fixed operator probabilities),
  `adaptive` (sliding-window operator selection with an exploration floor), and `eps0`
  (ablation with `eps = 0`).
- Post-annealing compaction: systematic all-pairs swap, best-insertion, and orientation passes,
  selectable through a component bitmask.
- Adaptive extensions: `best2` reward, prior-guided late adaptation with a probability band,
  composite perturbation, and stagnation restart.
- Two additional baselines: a Parquet-style fast-SA schedule and a Sequence-Pair SA solver.
- Benchmarks: MCNC 5 (`apte`, `xerox`, `hp`, `ami33`, `ami49`) + GSRC 6
  (`n10`, `n30`, `n50`, `n100`, `n200`, `n300`) + modern 4 (`ariane`, `blackparrot`,
  `mempool`, `nvdla`). The main 11-instance table uses MCNC+GSRC; the modern group is
  converted from open-source NanGate45 designs and evaluated separately.
- Evaluation: 30-seed main table, fixed-outline utilizations 0.10–0.8, `alpha` sweep and Pareto
  fronts, component ablation, compaction-budget sensitivity, anytime convergence traces, and
  paired Wilcoxon/Holm + Friedman/Nemenyi statistics.

**Main empirical findings (11 instances, 30 seeds).**

| Configuration | Mean cost | Relative to `static_ref` |
|---|---:|---:|
| `static_swap` (static SA + full compaction) | **0.7693** | −0.00439 (11/11 Holm significant) |
| `hybrid_swap` (prior+band adaptive + full compaction) | 0.7700 | −0.00370 |
| `adaptive_swap` (best2 adaptive + full compaction) | 0.7706 | −0.00311 |
| `static_post` (static SA + insertion compaction) | 0.7715 | −0.00220 |
| `static_ref` (static SA, no compaction) | 0.7737 | 0 |
| `baseline` (uniform 1/3 operator probabilities) | 0.7752 | +0.00148 |
| `sp` (Sequence-Pair SA baseline) | 0.7762 | +0.00251 |
| `adaptive_official` (sliding-window adaptive) | 0.7779 | +0.00424 |
| `parquet` (Parquet-style fast-SA baseline) | 0.7827 | +0.00897 |
| `eps0` (adaptive without exploration floor) | 0.7827 | +0.00902 |

`static_swap` and `hybrid_swap` are statistically tied (paired difference +0.00069,
Wilcoxon p = 0.413); `static_swap` is the best overall configuration. Systematic post-annealing
compaction is the main quality lever, while adaptive operator selection reaches static-level
performance when it is anchored by a good prior and a probability band.

---

## 2. Algorithms

### 2.1 Representation and decoder

A B*-tree stores one node per module (`moduleOf[node]`) and a per-module orientation bit.
The contour (skyline) decoder places nodes in depth-first order:

- root at `x = 0`, `y = 0`;
- left child at `x_parent + w_parent`, right child at `x_parent`;
- `y = max contour height` over the module's horizontal span;
- the skyline is updated with breakpoints, keeping a breakpoint at `hi` so the right
  neighbor does not inherit the module height.

The decoder is linear in the number of nodes for a fixed tree and always produces a
non-overlapping placement inside its bounding box. Operators are applied and undone in O(1)
(tree pointers) and the tree is re-decoded for each evaluation.

### 2.2 Cost function and normalization

`computeMetrics()` evaluates bounding-box area, dead space (`1 - A0/A`), HPWL, and the
normalized cost. HPWL uses module geometric centers; terminals are rescaled linearly to the
current bounding box (`term_mode = scale`) or kept fixed (`fixed`). `A0` and `HPWL0` are
computed once per instance from the canonical seed-0 initial placement and shared by every
algorithm.

### 2.3 Simulated annealing schedule and budget

- Evaluation budget: `E = 100000 + 2000 * n` (identical for all algorithms).
- Temperature: 100 geometric levels, `T_end = 1e-4 * T0`, `lambda = (1e-4)^(1/99)`.
- Initial temperature: 300 probe moves; `T0 = mean positive delta / ln(1/0.90)`.
- Move selection: uniform for `baseline`, fixed probabilities for `static`, adaptive for
  `adaptive` / `eps0`; SA acceptance is the standard Metropolis rule.
- Best-so-far is tracked over every evaluated candidate and snapshotted together with the tree
  root.

### 2.4 Base operators

| Index | Operator | Description |
|---:|---|---|
| 0 | rotate | Toggle the orientation of one module |
| 1 | swap | Swap the modules assigned to two tree nodes |
| 2 | delete-insert | Remove a node with at most one child, promote its child, re-insert the node at a random `(node, side)` slot |
| 3 | composite | Delete-insert followed by a rotation (opt-in via `--n-ops 4` or `--composite 1/2/3`) |

`--composite 1` rotates the moved module; `--composite 2` rotates a random module;
`--composite 3` performs swap + rotate. `--n-ops 4` adds the composite operator as a fourth arm.

### 2.5 Canonical SA groups

| `--algo` | Operator selection |
|---|---|
| `baseline` | Uniform random over the three base operators |
| `static` | Fixed probabilities `0.20 / 0.60 / 0.20` (rotate / swap / delete-insert), tuned on `apte`, `xerox`, `hp`, `n100` |
| `adaptive` | Sliding-window reward per operator; probabilities updated every `K = 100` evaluations with exploration floor `eps = 0.05` |
| `eps0` | Same as `adaptive` with `eps` forced to 0 (ablation of the exploration floor) |

Adaptive details: the sliding window is measured in **evaluations** (`W = 5000` in
`config/default.conf`), not operator calls. The default reward is the relative improvement of
an accepted move; `--reward best|best2|Tabs|Trel` selects alternatives (improvement of the
global best, squared best improvement, temperature-weighted variants). The probability mapping
is `p_i = eps + (1 - 3*eps) * w_i / sum(w)`, falling back to uniform when all rewards are zero.

### 2.6 Hybrid adaptive selection

`--prior a,b,c --adapt-start F --band B` implements a prior-guided adaptive policy:

- start from the tuned static prior `(0.20, 0.60, 0.20)`;
- keep the prior for the first `F` fraction of the budget (`--adapt-start 0.4`);
- afterwards update probabilities as usual, but clamp each probability to
  `[prior_i - B, prior_i + B]` before renormalizing (`--band 0.10`).

This keeps the low variance of the tuned static mix early in the run while allowing limited
late adaptation.

### 2.7 Post-annealing compaction

After the SA loop, the best tree is restored and a deterministic hill-climbing phase spends an
extra budget (`--post-frac 0.4`, i.e. `0.4E` evaluations). Only strictly improving moves are
accepted, so the final cost never exceeds the SA best. Components are selected by
`--post-components`:

- `1` — **swap**: systematic all-pairs swap of module assignments (`a < b`), repeat passes
  until no improvement or the swap budget is exhausted;
- `2` — **insert**: for each node in random order, try rotation in place and every
  `(node, side)` insertion slot in both orientations, keep the best improving move;
- `4` — **rotate**: orientation pass (integrated into insertion when both are enabled, or a
  standalone pass when insertion is disabled);
- `full` = `7` (default), `none` = `0`, `swap-only` = `1`, `insert-only` = `2`,
  `rotate-only` = `4`, or a comma list such as `insert,rotate`.

`--post-swap-frac` controls how much of the post budget is allocated to the swap phase before
insertion; `--post-mode 0` uses random greedy moves instead of the systematic passes.

### 2.8 Additional variants

| Option | Variant | Finding |
|---|---|---|
| `--composite 1/2/3` | Delete-insert + rotation, or swap + rotation | No gain: the extra rotation dilutes the tuned swap share and overlaps with compaction's orientation search |
| `--restart-frac F --reheat-frac R --kick N [--restart-mode hard]` | Stagnation soft/hard restart: restore best, kick, reheat and re-plan remaining cooling | Neutral: repeatedly discarding the current exploration state offsets the diversity gain |
| `--trace-frac F` + `scripts/analyze_anytime.py` | Anytime convergence metrics (AUC, win rate, time-to-target) | Adaptive and static curves are statistically indistinguishable (AUC +0.05%); adaptive reaches static's final cost at about 87% of the budget |

### 2.9 External-style baselines

| `--algo` | Implementation |
|---|---|
| `parquet` | Parquet-style fast SA on B*-trees: 12 temperature stages with target worsening-move acceptance rates `0.90 -> 0.001`; each stage calibrates `T` by log-space bisection with 300 probe moves; move probabilities `0.25 / 0.50 / 0.25` |
| `sp` | Sequence-Pair SA: `(Gamma+, Gamma-)` representation with longest-path decoding (O(n^2)); moves rotate, swap in `Gamma+`, swap in `Gamma-`, swap in both sequences; 100-level geometric cooling; move probabilities `0.20 / 0.30 / 0.30 / 0.20` |

Both baselines use the same instance loader, cost function, evaluation budget, `T0`
calibration, and `--check` legality test as the B*-tree solver.

---

## 3. Results

All new P0 experiments were run with the same binary (`MSYS2 UCRT64 g++ 16.2.0`) and
`config/default.conf`; every run uses `--check`. Raw per-run CSVs are under `results/p0/`
and `results/ablation/raw/`; the consolidated report is
`results/p0/summary/P0_REPORT.md`.

### 3.1 30-seed main table (11 instances, 16 methods)

| Method | Mean cost | Dead space | Delta vs `static_ref` | Delta vs `static_swap` |
|---|---:|---:|---:|---:|
| `static_swap` | **0.7693** | 7.04% | −0.00439 | 0 |
| `hybrid_swap` | 0.7700 | 7.23% | −0.00370 | +0.00069 |
| `adaptive_swap` | 0.7706 | 7.41% | −0.00311 | +0.00128 |
| `static_post` | 0.7715 | 7.16% | −0.00220 | +0.00220 |
| `hybrid_post` | 0.7720 | 7.34% | −0.00170 | +0.00269 |
| `adaptive_post` | 0.7731 | 7.55% | −0.00058 | +0.00381 |
| `adaptive_restart` | 0.7736 | 7.53% | −0.00008 | +0.00432 |
| `static_ref` | 0.7737 | 7.27% | 0 | +0.00439 |
| `hybrid` | 0.7745 | 7.42% | +0.00083 | +0.00522 |
| `baseline` | 0.7752 | 7.30% | +0.00148 | +0.00587 |
| `adaptive_best2` | 0.7757 | 7.66% | +0.00198 | +0.00637 |
| `sp` (Sequence-Pair SA) | 0.7762 | 7.28% | +0.00251 | +0.00690 |
| `adaptive_composite` | 0.7773 | 7.67% | +0.00359 | +0.00798 |
| `adaptive_official` | 0.7779 | 7.50% | +0.00424 | +0.00863 |
| `parquet` (Parquet-style fast-SA) | 0.7827 | 8.43% | +0.00897 | +0.01336 |
| `eps0` | 0.7827 | 7.95% | +0.00902 | +0.01341 |

Key paired tests (Wilcoxon + Holm, 330 pairs per comparison):

- `static_swap` vs `static_ref`: −0.00439, 215/0 wins, p = 5.0e-37, 11/11 instances significant;
- `hybrid_swap` vs `static_ref`: −0.00370, 197/129, p = 2.8e-5, 2/11 significant;
- `hybrid_swap` vs `static_swap`: +0.00069, 155/163, p = 0.413, 0/11 significant (tie);
- `adaptive_official` vs `static_ref`: +0.00424, p = 2.4e-7, 3/11 significant;
- `eps0` vs `static_ref`: +0.00902, p = 5.3e-16, 6/11 significant;
- `sp` vs `static_ref`: +0.00251, p = 0.221;
- `parquet` vs `static_ref`: +0.00897, p = 2.9e-14, 4/11 significant.

Friedman / Nemenyi (16 methods, N = 11): chi2 = 69.19, p = 6.2e-9, CD = 6.96.
Mean ranks: `static_swap` 3.68, `hybrid_swap` 4.55, `static_post` 5.05,
`adaptive_swap` 5.55, `hybrid_post` 5.64, ..., `adaptive_official` 12.0, `eps0` 13.09.

### 3.2 Fixed-outline results (GSRC 6 instances, 30 seeds)

| util | baseline cost / feasible | static cost / feasible | adaptive cost / feasible | eps0 cost / feasible |
|---|---:|---:|---:|---:|
| 0.10 | 0.7633 / 61.7% | **0.7217** / 60.0% | 0.7453 / **63.3%** | 0.7667 / 59.2% |
| 0.25 | 0.4335 / 95.0% | **0.4260** / **99.2%** | 0.4357 / 95.8% | 0.4365 / 97.5% |
| 0.50 | 0.4423 / 99.1% | **0.4382** / 99.4% | 0.4440 / 99.4% | 0.4434 / 99.4% |
| 0.60 | 0.4363 / 98.8% | **0.4347** / 99.1% | 0.4409 / 99.1% | 0.4434 / 99.7% |
| 0.70 | 0.4364 / 100% | **0.4332** / 100% | 0.4392 / 100% | 0.4417 / 100% |
| 0.80 | 0.4341 / 100% | **0.4316** / 100% | 0.4381 / 100% | 0.4391 / 100% |

Static SA has the lowest cost at every utilization. Adaptive has the highest feasibility at the
tightest outline (util 0.10: 63.3% vs 60.0%), but is significantly worse than static on cost at
util 0.5–0.8.

### 3.3 Alpha sweep and Pareto fronts (20 seeds)

| alpha | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00 (HPWL only) | 0.4078 | 0.4066 | **0.4037** | 0.4038 |
| 0.25 | 0.6039 | 0.6044 | 0.6000 | **0.5987** |
| 0.50 | 0.7747 | 0.7737 | 0.7695 | **0.7693** |
| 0.75 | 0.9286 | 0.9263 | 0.9217 | **0.9212** |
| 1.00 (area only) | 1.0626 | 1.0590 | 1.0581 | **1.0573** |

`static_swap` and `hybrid_swap` lead at every `alpha` and dominate the per-instance
(area, HPWL) Pareto fronts (35 non-dominated points each, vs 20 for baseline and 4 for
`static_ref`).

### 3.4 Component ablation and compaction sensitivity

Static SA + 0.4E compaction budget, 11 instances, 30 seeds:

| Level | Mean cost | Dead space | Mean post_gain | Mean post_evals |
|---|---:|---:|---:|---:|
| No compaction | 0.7737 | 7.27% | 0 | 0 |
| Swap only | 0.7705 | 7.09% | 0.00320 | 38459 |
| Insertion only | 0.7713 | 7.12% | 0.00245 | 49219 |
| Orientation only | 0.7737 | 7.26% | 0.00003 | 131 |
| Insertion + orientation | 0.7709 | 7.12% | 0.00282 | 55533 |
| **Full (swap + insert + orient.)** | **0.7693** | **7.04%** | **0.00439** | 56265 |

Friedman chi2 = 49.25, p = 2.0e-9, CD = 2.27; full vs none: 143/0 wins, 11/11 significant
(p = 2.3e-24); full vs swap-only: 9/11 significant. Compaction budget sensitivity (20 seeds):
post-frac 0.1 → 0.6 improves cost 0.7705 → 0.7691 (diminishing returns; 0.4 captures about
93% of the gain), and swap-frac 0 → 0.75 improves 0.7711 → 0.7694 (saturates around 0.5).
The systematic pass reaches the same cost as random greedy with about 56k vs 98k evaluations.

### 3.5 Hybrid component ablation (30 seeds)

| Config | Mean cost | Delta vs `static_ref` | Delta vs `adaptive_best2` |
|---|---:|---:|---:|
| `static_ref` | **0.7737** | 0 | −0.00198 (p = 0.010) |
| `hybrid` (prior + band + late) | 0.7745 | +0.00083 | **−0.00115 (p = 0.087)** |
| `prior_band` | 0.7747 | +0.00099 | −0.00099 (p = 0.088) |
| `late` | 0.7753 | +0.00157 | −0.00041 |
| `late_prior` | 0.7753 | +0.00162 | −0.00036 |
| `prior` | 0.7755 | +0.00183 | −0.00015 |
| `adaptive_best2` | 0.7757 | +0.00198 | 0 |

Friedman p = 0.25. The prior and band account for most of the improvement over `best2`, but the
hybrid policy remains slightly behind using the tuned static probabilities directly.

### 3.6 Modern-design benchmark group (Ariane, BlackParrot, MemPool, NVDLA; 20 seeds)

The modern group is converted from the open-source NanGate45 MacroPlacement netlists
(`data/modern/`); each instance has 128–324 hard macros and 578–15116 nets. Ten methods are
compared with the same budget and `--check`:

| Method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hybrid_swap` | 0.6015 | 0.5934 | 0.5985 | 0.5892 | **0.5956** | 4.87 | 81.8 |
| `static_swap` | 0.6074 | 0.5927 | 0.5997 | 0.5902 | 0.5975 | 5.07 | 85.7 |
| `static_post` | 0.6084 | 0.5968 | 0.6062 | 0.5912 | 0.6007 | 5.21 | 71.9 |
| `adaptive_best2` | 0.6082 | 0.5996 | 0.6070 | 0.5922 | 0.6018 | 5.17 | 62.6 |
| `static_ref` | 0.6092 | 0.5987 | 0.6078 | 0.5917 | 0.6018 | 5.22 | 63.3 |
| `adaptive_official` | 0.6061 | 0.6053 | 0.6084 | 0.5951 | 0.6037 | 5.34 | 54.4 |
| `baseline` | 0.6104 | 0.6060 | 0.6115 | 0.5922 | 0.6050 | 5.30 | 63.8 |
| `eps0` | 0.6093 | 0.6051 | 0.6103 | 0.6036 | 0.6071 | 5.64 | 64.3 |
| `parquet` | 0.6228 | 0.6110 | 0.6221 | 0.5961 | 0.6130 | 6.87 | 67.5 |
| `sp` | 0.6279 | 0.6082 | 0.6164 | 0.6195 | 0.6180 | 7.06 | 76.8 |

Paired tests (Wilcoxon + Holm, 80 pairs per comparison):

- `hybrid_swap` vs `static_ref`: −0.00620, 60/20 wins, p = 2.9e-7, 3/4 instances significant;
- `static_swap` vs `static_ref`: −0.00437, 80/0 wins, p = 7.8e-15, 4/4 significant;
- `hybrid_swap` vs `static_swap`: −0.00184, 43/37 wins, p = 0.136, 0/4 significant;
- `static_post` vs `static_ref`: −0.00119, 80/0 wins, p = 7.8e-15, 4/4 significant;
- `adaptive_best2` vs `static_ref`: −0.00008, p = 0.98 (tie);
- `adaptive_official` vs `static_ref`: +0.00189, p = 0.057;
- `baseline` vs `static_ref`: +0.00317, p = 0.013;
- `eps0` vs `static_ref`: +0.00523, p = 2.4e-4;
- `parquet` vs `static_ref`: +0.01117, p = 1.4e-11;
- `sp` vs `static_ref`: +0.01614, p = 3.0e-14.

Friedman / Nemenyi (10 methods, N = 4): chi2 = 31.26, p = 2.7e-4, CD = 6.77.
Mean ranks: `hybrid_swap` 1.25, `static_swap` 2.00, `static_post` 3.50, `static_ref` 4.75,
`adaptive_best2` 4.75, `adaptive_official` 5.50, `baseline` 7.25, `eps0` 7.25,
`parquet` 9.25, `sp` 9.50.

On the modern designs `hybrid_swap` is the best overall configuration (it is also the only
method below 0.596); `static_swap` is second. The two are statistically tied on the paired
test, while both significantly beat `static_ref`, `baseline`, `eps0`, `parquet`, and `sp`.
The modern group favors `hybrid_swap` slightly, whereas the 11-instance MCNC+GSRC table has
`static_swap` ahead by 0.0007 (also not significant).

---

## 4. Repository layout

```
.
├─ data/
│   ├─ mcnc/                   apte, xerox, hp, ami33, ami49 (*.block + *.nets)
│   ├─ gsrc/                   n10, n30, n50, n100, n200, n300 (*.hardblocks + *.nets + *.pl)
│   └─ modern/                 ariane, blackparrot, mempool, nvdla (converted NanGate45 designs)
├─ include/floorplan.h         core data structures and interfaces
├─ src/
│   ├─ instance.cpp            MCNC / GSRC benchmark readers
│   ├─ btree.cpp               B*-tree, contour decoder, operators (apply/undo)
│   ├─ cost.cpp                legality check, HPWL, area/dead-space/cost
│   ├─ sa.cpp                  SA driver: canonical groups, adaptive/hybrid, compaction
│   ├─ parquet_sa.cpp          Parquet-style fast-SA baseline
│   ├─ sp_sa.cpp               Sequence-Pair SA baseline
│   └─ main.cpp                single-run command-line driver
├─ tests/test_floorplan.cpp    95 assertions: decoder, operators, cost, parsers, SA/baselines, modern data
├─ config/
│   ├─ default.conf            shared experiment configuration
│   └─ static_probs.conf       tuned static probabilities (0.20, 0.60, 0.20)
├─ scripts/
│   ├─ tune_static.py          grid search of static probabilities on the tuning set
│   ├─ run_experiments.py      canonical four-group batch driver
│   ├─ run_variant.py          arbitrary variant / seed-range driver (supports traces)
│   ├─ run_ablation.py         component-ablation runner (writes raw CSVs)
│   ├─ analyze_ablation.py     component-ablation statistics and CD plot
│   ├─ analyze_anytime.py      anytime convergence analysis
│   ├─ run_p0_all.py           one-click driver for the P0 experiment suite
│   ├─ analyze_p0.py           P0 aggregation, paired tests, Friedman/Nemenyi, figures
│   ├─ run_modern_all.py       modern-design benchmark suite driver
│   ├─ analyze_modern.py       modern-design aggregation, paired tests, figures
│   ├─ convert_macroplacement.py  MacroPlacement netlist -> repository format converter
│   └─ convert_gsrc.py         UCSC/GSRC -> repository format converter (with selftest)
├─ results/
│   ├─ main11/                 11-instance main table (20 seeds) + variants
│   ├─ fixed_outline/          fixed-outline util 0.10/0.25 (960 runs)
│   ├─ ablation/               component ablation summary + raw/ (30 seeds)
│   ├─ p0/                     P0 suite: sota, fixed_outline 0.5-0.8, alpha, hybrid_ablation,
│   │                          compaction_sensitivity, main30, summary/P0_REPORT.md
│   ├─ modern/                 modern-design benchmark results + summary/
│   ├─ raw/                    early 10-instance and screening results
│   └─ summary/                aggregate tables, figures
├─ docs/
│   └─ PLAN.md                 research roadmap and P0/P1 experiment plan
├─ Makefile / build.sh / build.bat
└─ README.md
```

## 5. Build and test

Requires a C++17 compiler (developed with MSYS2 UCRT64 g++ 16.2.0).

```bash
# Windows
build.bat
# Git Bash / MSYS2
./build.sh
# or
make
```

Products: `bin/floorplan.exe` and `bin/test_floorplan.exe`.

> The build links the C++ runtime statically (`-static-libgcc -static-libstdc++`). This avoids
> loading a mismatched `libstdc++-6.dll` from another MinGW installation on `PATH`.

Run the test suite:

```bash
./bin/test_floorplan.exe data
```

The 95 assertions cover hand-checked decoder coordinates, right-child placement, rotation,
500 random trees, exact operator apply/undo, cost hand calculations, MCNC/GSRC parsers,
adaptive probability constraints, SA invariants, determinism, and the two extra baselines.

## 6. Data

| Family | Instances | Format |
|---|---|---|
| MCNC | apte(9), xerox(10), hp(11), ami33(33), ami49(49) | `*.block` (outline, module sizes, terminal coordinates) + `*.nets` |
| GSRC | n10(10), n30(30), n50(50), n100(100), n200(200), n300(300) | `*.hardblocks` (hardrectilinear rectangles) + `*.nets` + `*.pl` (terminal coordinates) |
| Modern | ariane(133), blackparrot(220), mempool(324), nvdla(128) | `*.hardblocks` + `*.nets` + `*.pl`, converted from MacroPlacement NanGate45 netlists |

- MCNC data follows the classic `*.block` / `*.nets` layout; GSRC and modern data follow the
  UCSC bookshelf layout (`NumHardRectilinearBlocks`, `hardrectilinear`, `NetDegree`, `.pl`).
- GSRC `n10` is converted from the official GSRC files with `scripts/convert_gsrc.py`
  (`python scripts/convert_gsrc.py --selftest` runs a synthetic conversion and an n10
  round-trip check).
- GSRC `n30` / `n50` were cross-checked against a second independent source (module dimensions
  and total area agree: 208591 / 198579).
- The modern group is converted from the open-source
  [TILOS-AI-Institute/MacroPlacement](https://github.com/TILOS-AI-Institute/MacroPlacement)
  NanGate45 netlists with `scripts/convert_macroplacement.py`: hard macros become movable
  modules; standard-cell clusters (soft macros) become fixed terminals at their initial
  coordinates; nets are connected components of pin links projected onto hard macros and soft
  terminals; global nets with degree > 100 and nets without hard macros are dropped. See
  `data/modern/README.md` for the per-instance statistics and conversion rules.
- All algorithms read the same files; `A0` and `HPWL0` are computed once per instance and shared.

## 7. Usage

Single run:

```bash
./bin/floorplan.exe --instance data/gsrc/n100.hardblocks --name n100 \
    --algo static --seed 1 --config config/default.conf --check
```

`--algo` accepts `baseline`, `static`, `adaptive`, `eps0`, `parquet`, `sp`.

Common options:

| Option | Meaning |
|---|---|
| `--seed N` | random seed |
| `--evals N` | override the evaluation budget (default `100000 + 2000*n`) |
| `--alpha F` | cost weight (default 0.5) |
| `--outline-util U` / `--outline-pen P` | fixed-outline utilization and overflow penalty |
| `--probs a,b,c[,d]` | static / SP move probabilities |
| `--K N`, `--window N`, `--window-frac F`, `--eps F` | adaptive update period, sliding window, exploration floor |
| `--reward call\|best\|best2\|Tabs\|Trel` | adaptive reward definition |
| `--prior a,b,c`, `--adapt-start F`, `--band F` | prior-guided late adaptation and probability band |
| `--n-ops 3\|4`, `--composite 1\|2\|3` | operator-set extensions |
| `--restart-frac F`, `--reheat-frac F`, `--kick N`, `--restart-mode soft\|hard` | stagnation restart |
| `--post-frac F`, `--post-mode 0\|1`, `--post-swap-frac F`, `--post-components MASK` | post-annealing compaction |
| `--term-mode scale\|fixed` | terminal handling in HPWL |
| `--trace F`, `--trace-stride N`, `--trace-frac F` | convergence/operator traces |
| `--placement F` | write the best placement (module w h x y rot) |
| `--out-csv F` | append one result row |
| `--check`, `--quiet` | legality check and silent mode |

Batch examples:

```bash
# canonical four groups (20 seeds, 11 instances)
python scripts/run_experiments.py --seeds 20 --workers 14

# one variant over a seed range
python scripts/run_variant.py --name hybrid_swap --algo adaptive \
  --extra "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10 \
           --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full" \
  --seeds 1-30 --out results/p0/main30/hybrid_swap.csv --workers 14

# full P0 suite (main30, SOTA, fixed-outline 0.5-0.8, alpha, hybrid ablation, compaction, ablation raw)
python scripts/run_p0_all.py --stage all --workers 14

# modern-design benchmark group (Ariane, BlackParrot, MemPool, NVDLA; 10 methods, 20 seeds)
python scripts/run_modern_all.py --seeds 1-20 --workers 14
python scripts/analyze_modern.py

# aggregation and statistics
python scripts/analyze_p0.py
python scripts/analyze_ablation.py
```

## 8. Parameters

| Parameter | Value |
|---|---|
| Cost | `alpha * A/A0 + (1 - alpha) * HPWL/HPWL0`, `alpha = 0.5` |
| Normalization | `A0 = sum(module area)`, `HPWL0 = HPWL` of the seed-0 initial placement |
| Initial temperature | 300 probe moves; `T0 = mean positive delta / ln(1/0.90)` |
| Temperature schedule | 100 levels, `lambda = (1e-4)^(1/99)`, `T_end = 1e-4 * T0` |
| Budget | `100000 + 2000*n` evaluations |
| Adaptive update period | `K = 100` evaluations |
| Adaptive window | `W = 5000` evaluations (`config/default.conf`) |
| Exploration floor | `eps = 0.05` (`eps0` forces 0) |
| Static probabilities | `0.20 / 0.60 / 0.20` (`config/static_probs.conf`) |
| Tuning / test split | apte, xerox, hp, n100 / ami33, ami49, n10, n30, n50, n200, n300 |
| Seeds | 20 for `results/main11` and `results/modern`; 30 for P0 main/SOTA/fixed-outline/hybrid/ablation; 20 for alpha/compaction |

## 9. Environment

| Purpose | Tool |
|---|---|
| Core solver | C++17, g++ 16.2.0 (MSYS2 UCRT64), `-O2`, static C++ runtime |
| Build | Makefile / build.sh / build.bat |
| Experiments and analysis | Python 3.13.9 (Anaconda), pandas 2.3.3, NumPy 2.3.5, Matplotlib 3.10.6, SciPy 1.16.3 |
