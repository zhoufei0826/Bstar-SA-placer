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
- Learned compaction (Route B): an offline gradient-boosted candidate ranker (41 features,
  37 local/pair features, exported to a compact C++ tree model) that prioritizes swap,
  insert, and swap+rotate candidates when the compaction budget is saturated; includes
  random, hand-guided, and online logistic-SGD ablations.
- Two additional baselines: a Parquet-style fast-SA schedule and a Sequence-Pair SA solver.
- Benchmarks: MCNC 5 (`apte`, `xerox`, `hp`, `ami33`, `ami49`) + GSRC 6
  (`n10`, `n30`, `n50`, `n100`, `n200`, `n300`) + modern 4 (`ariane`, `blackparrot`,
  `mempool`, `nvdla`) + synthetic large stress instances (`n500`, `n1000`).
  The main 11-instance table uses MCNC+GSRC; the modern group is converted from open-source
  NanGate45 designs and evaluated separately.
- Evaluation: 30-seed main table, fixed-outline utilizations 0.10–0.8, `alpha` sweep and Pareto
  fronts, component ablation, compaction-budget sensitivity, anytime convergence traces, and
  paired Wilcoxon/Holm + Friedman/Nemenyi statistics.

**Main empirical findings (11 instances, 30 seeds).**

| Configuration | Mean cost | Relative to `static_ref` |
|---|---:|---:|
| `static_swap` (static SA + full compaction) | **0.7511** | −0.00344 (11/11 Holm significant) |
| `hybrid_swap` (prior+band adaptive + full compaction) | 0.7517 | −0.00281 |
| `adaptive_swap` (best2 adaptive + full compaction) | 0.7524 | −0.00211 |
| `static_post` (static SA + insertion compaction) | 0.7529 | −0.00168 |
| `static_ref` (static SA, no compaction) | 0.7545 | 0 |
| `sp` (Sequence-Pair SA baseline) | 0.7555 | +0.00093 |
| `baseline` (uniform 1/3 operator probabilities) | 0.7557 | +0.00113 |
| `adaptive_official` (sliding-window adaptive) | 0.7576 | +0.00311 |
| `eps0` (adaptive without exploration floor) | 0.7618 | +0.00729 |
| `parquet` (Parquet-style fast-SA baseline) | 0.7627 | +0.00814 |

`static_swap` and `hybrid_swap` are statistically tied (paired difference +0.00063,
Wilcoxon p = 0.53); `static_swap` is the best overall configuration. Systematic post-annealing
compaction is the main quality lever, while adaptive operator selection reaches static-level
performance when it is anchored by a good prior and a probability band.

**Learned compaction (Route B).** All numbers in this README were re-run after the GSRC loader
fix of 2026-12-26 (Section 3.7). On the free-outline 11 instances × 30 seeds under clean 2-fold
seed cross-fitting (fold models trained on seeds 1–15 / 16–30 of the 9 training instances and
evaluated on the other 15 seeds; n200/n300 are unseen instances), `learn_insert` is **neutral**:
0.750948 vs 0.751098 (`static_swap`), −0.000150, 67/55 wins, Wilcoxon p = 0.13, and
indistinguishable from random insertion (−0.000055, p = 0.36); at 50 seeds the picture is the
same (−0.000147, p = 0.049; vs random −0.000054, p = 0.54). The ranker pays off where the
systematic passes cannot finish or the design is unseen: on the modern designs (zero-shot,
30 seeds) `learn_insert` reaches 0.5989 vs 0.6000 (`static_swap`; −0.001105, 81/30 wins,
p = 1.6e-8) and beats `random_insert` (−0.000228, p = 0.017), with the margin growing under
reduced budgets (0.5E/0.25E: −0.0017/−0.0016, p ≤ 1e-8); under a saturated 200k stress budget
on synthetic n500/n1000 `learn_swap_only` wins 8/8 seeds (−0.00495, p = 0.0078), and on the real
532-macro `ariane_x4` at 0.25E `learn_swap` wins 10/10 (−0.0047, p = 0.002). At the full budget
on n200/n300 no ranked variant beats the systematic passes, and under fixed outlines
(util 0.5–0.8, same full-compaction baseline) `learn_insert` is neutral (p ≥ 0.17). The earlier
`main12`/`main24` tables were evaluated with a model trained on seeds 1–20 and are kept only as
archived in-sample results; details are in Section 3.7 and `results/route_b/REPORT.md`.

**P0 method-line gaps (2026-12-20).** Follow-up experiments close the remaining method-line
gaps (details in Section 3.7 and `results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`):
(i) Route B on `hybrid_swap` gives no significant gain (`hybrid_learn_insert` 0.751571 vs
`hybrid_swap` 0.751731: −0.000161, p = 0.23), and `hybrid_random_insert` gives the same
(−0.000201, p = 0.049); the static line (`static_swap` 0.751098, `learn_insert` 0.750948)
remains ahead of both.
(ii) Budget/scale-adaptive candidate-family selection (`--ranker-families auto`) chooses insertion
when the systematic swap fallback can cover all `n(n-1)/2` pairs and swap otherwise; it exactly
reproduces `learn_insert` on the modern designs at 1.0E/0.5E/0.25E (80/80 ties per budget) and
`learn_swap_only` on synthetic n500/n1000, and on the real 532-macro `ariane_x4` it selects
insert at full budget (0.596696 vs 0.597046 static, p = 0.23) and swap at 0.25E (0.612058 vs
0.616766 static, −0.004708, 10/0, p = 0.002), avoiding the degraded insert-first result at
0.25E (0.617973, +0.001207).
(iii) Fixed-outline Route B (util 0.5–0.8, same full-compaction baseline) is neutral — paired
delta −0.000119 (p = 0.71), −0.000291 (p = 0.17), −0.000053 (p = 0.43), −0.000882 (p = 0.78) —
and leaves feasibility unchanged (99.1%/100% for both methods).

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
| `--trace-frac F` + `scripts/analyze_anytime.py` | Anytime convergence metrics (AUC, win rate, time-to-target) | On the post-fix 11-instance seed-1 traces (`results/summary/anytime_main11_table.md`) the adaptive curve is on average 0.17% above static's (AUC of best cost over 1% checkpoints; win rate 52%) and ends +0.0066 worse; its mean time-to-target is 0.85 (static's final cost is reached after about 85% of the budget when it is reached at all) |

### 2.9 External-style baselines

| `--algo` | Implementation |
|---|---|
| `parquet` | Parquet-style fast SA on B*-trees: 12 temperature stages with target worsening-move acceptance rates `0.90 -> 0.001`; each stage calibrates `T` by log-space bisection with 300 probe moves; move probabilities `0.25 / 0.50 / 0.25` |
| `sp` | Sequence-Pair SA: `(Gamma+, Gamma-)` representation with longest-path decoding (O(n^2)); moves rotate, swap in `Gamma+`, swap in `Gamma-`, swap in both sequences; 100-level geometric cooling; move probabilities `0.20 / 0.30 / 0.30 / 0.20` |

Both baselines use the same instance loader, cost function, evaluation budget, `T0`
calibration, and `--check` legality test as the B*-tree solver.

### 2.10 Learned candidate ranking for compaction (Route B)

The systematic swap pass evaluates all `n(n-1)/2` pairs before the insertion pass runs. On
n200/n300 the 0.4E compaction budget is largely consumed by swaps; on larger instances a single
all-pairs scan cannot even finish. Route B trains an **offline candidate ranker** that orders
compaction moves so high-value candidates are evaluated first, then hands the remaining budget
to the existing systematic swap/insert passes (same total budget as `static_swap`).

- **Training data (clean protocol)**: 9 instances (MCNC 5 + GSRC n10/n30/n50/n100) × 30 seeds
  = 270 runs; 2,016,182 candidate evaluations, 1,007 positives (0.050%). The logger records the
  SA-best state and candidate labels via `--log-candidates`. Two models are trained by 2-fold
  seed cross-fitting: fold A on seeds 1–15 (1,009,370 rows / 504 positives; validation seeds
  16–30: AUC 0.936, AP 0.0111, top-5% recall 0.658) and fold B on seeds 16–30 (1,006,812 rows
  / 503 positives; validation seeds 1–15: AUC 0.927, AP 0.0094, top-5% recall 0.600).
- **Features**: 41 dimensions (module area/aspect, HPWL contribution, net degree, boundary/leaf
  flags, position, target distance, tree depth/subtree ratios, pair distances, shared-net ratio,
  candidate-type one-hot). The deployed model uses the 37 local/pair features (dropping
  whitespace, log n, layout aspect, and raw cost for cross-size transfer).
- **Model**: `HistGradientBoostingClassifier` (50 trees, depth ≤ 4, 15 leaves,
  `class_weight=balanced`), exported to compact text tree models
  `results/route_b/clean/ranker_seed1_15.txt` and `ranker_seed16_30.txt` and evaluated directly
  in C++ (`src/ranker.cpp`). The legacy `results/route_b/ranker_model_small.txt` was trained on
  seeds 1–20 of the 9 instances and is used only for the zero-shot modern-design and synthetic
  n500/n1000 stress tests (unseen instances; clean by instance split).
- **Candidate representation**: candidates use module ids (not tree-node ids) and maintain
  `nodeOf[module]`, so identities remain valid while earlier moves permute the tree.
- **Ranked compaction**: hash-skip best-first — sort candidates by model score, evaluate in
  order, memoize failed candidates by `(key, score)` and skip them while the score is unchanged,
  re-score after an improvement, stop the ranked phase when the budget fraction is spent or all
  candidates are skipped, then run the systematic swap/insert fallback.
- **Candidate families**: `1` swap, `2` insert (reinsert a module under a parent module, optional
  rotation), `4` swap + rotate. Which family is worth ranking depends on how saturated the
  compaction budget is: at the full budget on n200/n300 the systematic swap + insert passes
  already fit and no ranked variant gains (Section 3.7); swap ranking wins on n500/n1000 and
  on `ariane_x4` under a reduced budget, and insertion ranking wins on the unseen modern
  designs, while under fixed outlines and on the free-outline 11-instance benchmark it is neutral.
- **Ablations**: `--post-ranker random|guided|learn|online`; the online variant is a linear
  logistic-SGD policy updated from candidate rewards. Related options:
  `--ranker-families`, `--ranker-top-k`, `--ranker-top-frac`, `--ranker-rank-frac`,
  `--ranker-insert-top`, `--ranker-refresh-min`, `--ranker-model`, `--log-candidates`,
  `--log-max`, `--log-families`, `--post-trace`.

---

## 3. Results

All new P0 experiments were run with the same binary (`MSYS2 UCRT64 g++ 16.2.0`) and
`config/default.conf`; every run uses `--check`. Raw per-run CSVs are under `results/p0/`
and `results/ablation/raw/`; the consolidated report is
`results/p0/summary/P0_REPORT.md`.

### 3.1 30-seed main table (11 instances, 16 methods)

| Method | Mean cost | Dead space | Delta vs `static_ref` | Delta vs `static_swap` |
|---|---:|---:|---:|---:|
| `static_swap` | **0.7511** | 6.39% | −0.00344 | 0 |
| `hybrid_swap` | 0.7517 | 6.52% | −0.00281 | +0.00063 |
| `adaptive_swap` | 0.7524 | 6.73% | −0.00211 | +0.00133 |
| `static_post` | 0.7529 | 6.45% | −0.00168 | +0.00175 |
| `hybrid_post` | 0.7532 | 6.58% | −0.00133 | +0.00211 |
| `adaptive_post` | 0.7542 | 6.80% | −0.00038 | +0.00306 |
| `adaptive_restart` | 0.7542 | 6.79% | −0.00037 | +0.00307 |
| `static_ref` | 0.7545 | 6.53% | 0 | +0.00344 |
| `hybrid` | 0.7553 | 6.64% | +0.00073 | +0.00416 |
| `sp` (Sequence-Pair SA) | 0.7555 | 6.50% | +0.00093 | +0.00437 |
| `baseline` | 0.7557 | 6.44% | +0.00113 | +0.00457 |
| `adaptive_best2` | 0.7561 | 6.87% | +0.00161 | +0.00505 |
| `adaptive_composite` | 0.7572 | 6.85% | +0.00267 | +0.00611 |
| `adaptive_official` | 0.7576 | 6.64% | +0.00311 | +0.00655 |
| `eps0` | 0.7618 | 7.09% | +0.00729 | +0.01073 |
| `parquet` (Parquet-style fast-SA) | 0.7627 | 7.51% | +0.00814 | +0.01158 |

Key paired tests (Wilcoxon + Holm, 330 pairs per comparison):

- `static_swap` vs `static_ref`: −0.00344, 215/0 wins, p = 5.0e-37, 11/11 instances significant;
- `hybrid_swap` vs `static_ref`: −0.00281, 201/125, p = 4.5e-5, 2/11 significant;
- `hybrid_swap` vs `static_swap`: +0.00063, 156/162, p = 0.53, 0/11 significant (tie);
- `adaptive_official` vs `static_ref`: +0.00311, p = 1.2e-5, 2/11 significant;
- `eps0` vs `static_ref`: +0.00729, p = 2.7e-14, 6/11 significant;
- `sp` vs `static_ref`: +0.00093, p = 0.59;
- `parquet` vs `static_ref`: +0.00814, p = 2.8e-15, 5/11 significant.

Friedman / Nemenyi (16 methods, N = 11): chi2 = 71.8, p = 2.1e-9, CD = 6.96.
Mean ranks: `static_swap` 4.05, `hybrid_swap` 4.18, `hybrid_post` 5.36,
`static_post` 5.50, `adaptive_swap` 5.55, ..., `adaptive_official` 12.09, `eps0` 13.00,
`parquet` 13.91.

### 3.2 Fixed-outline results (GSRC 6 instances; util 0.10/0.25: 20 seeds, util 0.5–0.8: 30 seeds)

| util | baseline cost / feasible | static cost / feasible | adaptive cost / feasible | eps0 cost / feasible |
|---|---:|---:|---:|---:|
| 0.10 | 0.4608 / **69.2%** | **0.4445** / 63.3% | 0.4568 / 68.3% | 0.4837 / 63.3% |
| 0.25 | 0.3744 / **100%** | **0.3706** / 99.2% | 0.3785 / 99.2% | 0.3805 / **100%** |
| 0.50 | 0.4133 / 99.1% | **0.4100** / 99.4% | 0.4149 / 99.4% | 0.4138 / 99.4% |
| 0.60 | 0.4078 / 98.8% | **0.4067** / 99.1% | 0.4119 / 99.1% | 0.4139 / **99.7%** |
| 0.70 | 0.4080 / 100% | **0.4050** / 100% | 0.4103 / 100% | 0.4126 / 100% |
| 0.80 | 0.4056 / 100% | **0.4033** / 100% | 0.4096 / 100% | 0.4099 / 100% |

Static SA has the lowest mean cost at every utilization (paired vs `baseline`: −0.0033 / −0.0011
/ −0.0030 / −0.0023 at util 0.5–0.8, significant at 0.7 and 0.8, p = 0.012 / 1.8e-4, not at 0.5
and 0.6, p = 0.19 / 0.068). `adaptive` is significantly worse than static on cost at util 0.25–0.8
(+0.0049 to +0.0062 at util 0.5–0.8, p < 1e-7) and also worse than `baseline` there. At the
tightest outline (util 0.10) `baseline` has the highest feasibility (69.2%, vs 68.3% for
`adaptive` and 63.3% for `static`); the low static feasibility comes from n200/n300, which
barely fit at util 0.10 (5–20% feasible for every group).

### 3.3 Alpha sweep and Pareto fronts (20 seeds)

| alpha | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00 (HPWL only) | 0.3827 | 0.3820 | 0.3796 | **0.3793** |
| 0.25 | 0.5814 | 0.5823 | 0.5788 | **0.5769** |
| 0.50 | 0.7551 | 0.7545 | **0.7511** | **0.7511** |
| 0.75 | 0.9136 | 0.9114 | 0.9084 | **0.9083** |
| 1.00 (area only) | 1.0531 | 1.0509 | **1.0503** | 1.0505 |

`static_swap` and `hybrid_swap` lead at every `alpha` and dominate the per-instance
(area, HPWL) Pareto fronts (38 and 34 non-dominated points, vs 18 for baseline and 3 for
`static_ref`).

### 3.4 Component ablation and compaction sensitivity

Static SA + 0.4E compaction budget, 11 instances, 30 seeds:

| Level | Mean cost | Dead space | Mean post_gain | Mean post_evals |
|---|---:|---:|---:|---:|
| No compaction | 0.7545 | 6.53% | 0 | 0 |
| Swap only | 0.7522 | 6.43% | 0.00231 | 39193 |
| Insertion only | 0.7530 | 6.44% | 0.00152 | 48699 |
| Orientation only | 0.7545 | 6.53% | 0.00004 | 131 |
| Insertion + orientation | 0.7527 | 6.44% | 0.00187 | 55609 |
| **Full (swap + insert + orient.)** | **0.7511** | **6.39%** | **0.00344** | 56403 |

Friedman chi2 = 48.05, p = 3.5e-9, CD = 2.27; full vs none: 215/0 wins, 11/11 significant
(p = 4.5e-36); full vs swap-only: 9/11 significant. Compaction budget sensitivity (20 seeds):
post-frac 0.1 → 0.6 improves cost 0.7518 → 0.7510 (diminishing returns; 0.4 captures about
97% of the gain), and swap-frac 0 → 0.75 improves 0.7528 → 0.7512 (saturates around 0.5).
The systematic pass reaches a slightly lower cost than random greedy with about 56k vs 98k
evaluations.

### 3.5 Hybrid component ablation (30 seeds)

| Config | Mean cost | Delta vs `static_ref` | Delta vs `adaptive_best2` |
|---|---:|---:|---:|
| `static_ref` | **0.7545** | 0 | −0.00161 (p = 0.028) |
| `hybrid` (prior + band + late) | 0.7553 | +0.00073 | **−0.00089 (p = 0.083)** |
| `late` | 0.7556 | +0.00103 | −0.00058 |
| `prior` | 0.7559 | +0.00137 | −0.00024 |
| `late_prior` | 0.7561 | +0.00158 | −0.00003 |
| `adaptive_best2` | 0.7561 | +0.00161 | 0 |
| `prior_band` | 0.7562 | +0.00167 | +0.00006 |

Friedman p = 0.55. The full hybrid policy closes about half of the gap between `best2` and the
tuned static probabilities, but no single component (nor prior + band alone) differs
significantly from `best2`, and the hybrid policy remains slightly behind using the tuned
static probabilities directly.

### 3.6 Modern-design benchmark group (Ariane, BlackParrot, MemPool, NVDLA; 20 seeds)

The modern group is converted from the open-source NanGate45 MacroPlacement netlists
(`data/modern/`); each instance has 128–324 hard macros and 578–15116 nets. Ten methods are
compared with the same budget and `--check`:

| Method | ariane | blackparrot | mempool | nvdla | overall | ws (%) | time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `static_swap` | 0.6291 | 0.5805 | 0.5765 | 0.6160 | **0.6005** | 8.24 | 169.7 |
| `hybrid_swap` | 0.6262 | 0.5807 | 0.5780 | 0.6172 | **0.6005** | 8.20 | 164.7 |
| `static_post` | 0.6310 | 0.5832 | 0.5829 | 0.6173 | 0.6036 | 8.29 | 143.2 |
| `baseline` | 0.6273 | 0.5883 | 0.5844 | 0.6169 | 0.6042 | 7.72 | 117.5 |
| `static_ref` | 0.6327 | 0.5852 | 0.5851 | 0.6183 | 0.6053 | 8.35 | 110.0 |
| `adaptive_best2` | 0.6320 | 0.5883 | 0.5867 | 0.6226 | 0.6074 | 8.53 | 114.2 |
| `adaptive_official` | 0.6326 | 0.5908 | 0.5888 | 0.6184 | 0.6077 | 8.60 | 114.2 |
| `parquet` | 0.6366 | 0.5960 | 0.5876 | 0.6207 | 0.6102 | 9.16 | 121.9 |
| `eps0` | 0.6447 | 0.5911 | 0.5976 | 0.6280 | 0.6154 | 9.56 | 114.4 |
| `sp` | 0.6748 | 0.5919 | 0.6082 | 0.6590 | 0.6335 | 12.02 | 153.0 |

(The `time (s)` column is the wall-clock measured in the loader-fix re-run, with 14
concurrent workers on the 20-core laptop; it is not directly comparable with earlier,
less loaded timings.)

Paired tests (Wilcoxon + Holm, 80 pairs per comparison):

- `hybrid_swap` vs `static_ref`: −0.00478, 58/22 wins, p = 7.7e-5, 2/4 instances significant;
- `static_swap` vs `static_ref`: −0.00477, 80/0 wins, p = 7.8e-15, 4/4 significant;
- `hybrid_swap` vs `static_swap`: −0.00001, 42/38 wins, p = 0.86, 0/4 significant (tie);
- `static_post` vs `static_ref`: −0.00168, 80/0 wins, p = 7.8e-15, 4/4 significant;
- `adaptive_best2` vs `static_ref`: +0.00210, p = 0.35 (tie);
- `adaptive_official` vs `static_ref`: +0.00236, p = 0.047;
- `baseline` vs `static_ref`: −0.00108, p = 0.83 (tie);
- `eps0` vs `static_ref`: +0.01005, p = 7.8e-10;
- `parquet` vs `static_ref`: +0.00491, p = 7.5e-4;
- `sp` vs `static_ref`: +0.02818, p = 1.1e-14.

Friedman / Nemenyi (10 methods, N = 4): chi2 = 32.46, p = 1.7e-4, CD = 6.77.
Mean ranks: `static_swap` 1.50, `hybrid_swap` 2.00, `baseline` 3.25, `static_post` 3.50,
`static_ref` 5.25, `adaptive_best2` 6.25, `adaptive_official` 6.75, `parquet` 8.00,
`eps0` 8.75, `sp` 9.75.

On the modern designs `static_swap` and `hybrid_swap` are tied (both 0.6005; `static_swap`
is first by mean rank). Both are significantly better than `static_ref`, and `static_swap`
is significantly better than `baseline`, `adaptive_official`, `eps0`, `parquet` and `sp`.
Unlike on the 11-instance MCNC+GSRC table, `baseline` is statistically indistinguishable
from `static_ref` here.

### 3.7 Learned candidate ranking for compaction (Route B)

All Route B runs use the same budget and `--check` as `static_swap`; the ranked phase is
followed by the full systematic swap/insert fallback. Full details are in
`results/route_b/REPORT.md`.

**Clean 11-instance × 30-seed evaluation (2-fold seed cross-fitting).** `learn_insert`
(insertion candidates ranked by the offline model, `insertTop=100`, `rankFrac=0.25`,
`topFrac=0.05`, `refresh=1`, followed by the full systematic swap fallback). Fold A model is
trained on seeds 1–15 and evaluated on seeds 16–30; fold B model is trained on seeds 16–30 and
evaluated on seeds 1–15. Every (instance, seed) is therefore evaluated by a model that never saw
that seed; n200/n300 are unseen instances. All 330 `learn_insert` and 330 `random_insert` runs
are legal.

| Group | `static_swap` | `learn_insert` | Delta | Wins/losses | Wilcoxon p |
|---|---:|---:|---:|---:|---:|
| overall (330 pairs) | 0.751098 | 0.750948 | −0.000150 | 67/55 | 0.132 |
| n100+ (n100/n200/n300, 90 pairs) | — | — | −0.000055 | 41/44 | 0.79 |
| n200+n300 (60 pairs) | — | — | +0.000152 | 28/32 | 0.50 |
| small (other 8 instances, 240 pairs) | — | — | −0.000186 | 26/11 | 0.0021 |

`random_insert` vs `static_swap`: 0.751003, delta −0.000095, 68/54 wins, p = 0.105.
Direct paired test `learn_insert` vs `random_insert`: delta −0.000055, 40/55 wins,
**p = 0.357** (not significant; n100+ +0.000142, p = 0.46; n200+n300 +0.000104, p = 0.63).
Per-instance `learn_insert` vs `static_swap` deltas (30 seeds): apte −0.00007, xerox −0.00084,
hp −0.00001, ami33 −0.00041 (p = 0.017), ami49 −0.00012, n10 +0.00008, n30 −0.00006,
n50 −0.00005, n100 −0.00047, n200 −0.00007, n300 +0.00037 (p = 0.44); no instance remains
significant after Holm correction. Full table: `results/route_b/clean/CLEAN_ANALYSIS.md`.

On the free-outline 11-instance benchmark the learned ranker therefore gives **no significant
gain** over `static_swap`: the overall delta is −0.000150 (p = 0.13), the effect is confined to
the eight small instances (−0.000186, p = 0.002), and on n100/n200/n300 — where the systematic
swap + insert fallback already fits the 0.4E budget — the learned and the random insertion
order are both neutral. (Before the GSRC loader fix of 2026-12-26 inflated the n50–n300
modules, this comparison read −0.000565, p = 1.3e-5, with most of the gain on n200/n300; that
result was an artefact of the inflated instances and is superseded.) The learned ordering does
pay off where the swap pass itself is budget-saturated — synthetic n500/n1000 under a reduced
200k budget and `ariane_x4` at 0.25E — and on the unseen modern designs; under fixed outlines
(util 0.5–0.8, same full-compaction baseline) it is neutral. See the synthetic, modern,
`ariane_x4` and fixed-outline results below.

The earlier `main12` (11 instances × 12 seeds) and `main24` (n200/n300 seeds 13–24) tables used
`ranker_model_small.txt` trained on seeds 1–20 and are **archived in-sample results**; they are
not used in the paper's main table. The legacy n200/n300 results remain clean by instance
(unseen instances) but are superseded by the clean 30-seed table above.

**Large instances under a reduced budget (synthetic `n500`/`n1000`; 4 seeds, 200k evaluation
stress budget).** The synthetic instances are generated by `scripts/gen_synthetic_gsrc.py` from
the n300 module size/net-degree distributions. Both learned variants use `ranker_model_small.txt`
(trained on the 9 small instances; n500/n1000 are unseen).

| Instance | `static_swap` | `learn_swap_only` | Delta | Wins | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.621427 | 0.615559 | −0.005868 | 4/0 | 0.125 |
| n1000 | 0.640920 | 0.636884 | −0.004036 | 4/0 | 0.125 |
| combined (8 pairs) | — | — | **−0.004952** | **8/0** | **0.0078** |

On n1000 the static 80k post budget covers only ~84 nodes' pairs (<17% of swap pairs); the
ranker scores all 499,500 swap pairs and prioritizes high-value candidates (post_gain 0.0215 vs
0.0175 on n1000, 0.0233 vs 0.0175 on n500). `learn_insert` does not help on these large instances
(n500 +0.001853, n1000 +0.003214; 0/8 wins, p = 0.0078): when the swap pass is budget-saturated
the family to rank is swap, not insertion. `--ranker-families auto` selects swap here and
reproduces `learn_swap_only` exactly.

**Ablation (n200/n300, seeds 1–4, 8 pairs; `static_swap` = 0.664602).** All variants use
`ranker_model_small.txt` (n200/n300 unseen by instance); the table is produced by
`scripts/analyze_route_b_screen.py` (`results/route_b/SCREEN_ANALYSIS.md`).

| Variant | Delta vs `static_swap` | Wins | p |
|---|---:|---:|---:|
| learn insert top100 | +0.000805 | 1/8 | 0.148 |
| learn insert top30 (default) | +0.001761 | 1/8 | 0.039 |
| random insert top100 | +0.000701 | 2/8 | 0.383 |
| guided insert top100 | +0.000993 | 2/8 | 0.109 |
| online insert top100 (linear logistic SGD) | +0.001685 | 2/8 | 0.109 |
| learn f1 (swap only) | +0.001082 | 2/8 | 0.039 |
| learn f3 (swap + insert) | +0.000638 | 3/8 | 0.312 |
| learn f5 (swap + swap+rotate) | +0.000036 | 3/8 | 0.945 |
| learn f7 (swap + insert + swap+rotate) | +0.000985 | 3/8 | 0.25 |
| learn swap-only, rankFrac=0.25 | +0.001034 | 3/8 | 0.109 |
| learn insert top200 / top1000 (n200 only) | +0.000749 | 0/4 | 0.125 |

At the full budget on n200/n300 no ranked variant beats the systematic passes: static
compaction already keeps improving until nearly the end of its 0.4E budget (about 193–198k of
200k post evaluations on n200 and 276–280k of 280k on n300), so the quarter of the post budget
handed to the ranked phase is taken away from the systematic swap pass and costs
0.00004–0.0018 in cost. `rankFrac` 0.25 and 0.50 give identical results for insertion ranking
(8/8 runs): the ranked phase converges within a quarter of the budget either way.

**Eval-to-target (post-trace, n200/n300 seeds 1–4).** The learned run ends below the static
final cost in only 1/8 pairs — n200 seed 2: 0.673968 vs 0.678497, reaching the static final
cost after 86,096 instead of 198,375 post evaluations (2.30× fewer). In the other seven pairs
it finishes 0.0003–0.0050 above `static_swap` and never reaches the static final cost, and the
post-gain AUC is lower for the learned variant on average (n200 mean 1024 vs 1235; n300 mean
1381 vs 2042).

**Modern-design zero-shot results (Ariane, BlackParrot, MemPool, NVDLA; 30 seeds).**
The ranker (`ranker_model_small.txt`) is trained only on MCNC/GSRC; the modern designs are
unseen.

| Method | ariane | blackparrot | mempool | nvdla | overall | time (s) |
|---|---:|---:|---:|---:|---:|---:|
| `learn_insert` (Route B) | 0.6273 | 0.5785 | 0.5749 | 0.6150 | **0.5989** | 237.8 |
| `random_insert` | 0.6273 | 0.5789 | 0.5756 | 0.6147 | 0.5992 | 209.6 |
| `learn_swap` (Route B) | 0.6285 | 0.5793 | 0.5767 | 0.6150 | 0.5999 | 211.3 |
| `static_swap` | 0.6285 | 0.5798 | 0.5769 | 0.6150 | 0.6000 | 161.8 |
| `hybrid_swap` | 0.6271 | 0.5797 | 0.5775 | 0.6177 | 0.6005 | 160.9 |
| `static_ref` | 0.6323 | 0.5845 | 0.5850 | 0.6169 | 0.6047 | 110.2 |
| `parquet` | 0.6352 | 0.5953 | 0.5874 | 0.6210 | 0.6097 | 118.6 |
| `sp` | 0.6744 | 0.5916 | 0.6098 | 0.6587 | 0.6336 | 147.3 |

(The `time (s)` column was measured in the loader-fix re-run with 14 concurrent workers and is
not comparable with earlier, less loaded timings.)

Paired tests (30 seeds, 120 pairs):

- `learn_insert` vs `static_swap`: −0.001105, 95% CI [−0.001650, −0.000560], dz = −0.363,
  rank-biserial = −0.617, 81/30 wins, p = 1.6e-8, 2/4 instances Holm significant
  (blackparrot −0.00128, p = 1.2e-4; mempool −0.00196, p = 8.0e-6; ariane −0.00117, p = 0.14;
  nvdla −0.00001, p = 0.06);
- `random_insert` vs `static_swap`: −0.000877, 84/27 wins, p = 1.4e-9, 4/4 significant;
- `learn_insert` vs `random_insert`: −0.000228, 66/39 wins (15 ties), p = 0.017, dz = −0.101
  (blackparrot −0.00037, mempool −0.00074, ariane −0.00003, nvdla +0.00024);
- `learn_swap` vs `static_swap`: −0.000174, 65/42 wins, p = 0.014, 1/4 significant (blackparrot);
- `learn_insert` vs `learn_swap`: −0.000931, 77/38 wins, p = 8.3e-7;
- `learn_insert` vs `hybrid_swap`: −0.001576, 69/51 wins, p = 0.19 (not significant);
- `hybrid_swap` vs `static_swap`: +0.000471, 61/59 wins, p = 0.99 (tie);
- `learn_insert` vs `static_ref`: −0.005756, 120/0 wins, p = 2.0e-21, 4/4 significant;
- `parquet` vs `static_swap`: +0.00971, p = 4.8e-12, 4/4 significant;
- `sp` vs `static_swap`: +0.03359, p = 2.1e-21, 4/4 significant.

Friedman/Nemenyi (8 methods, 30 seeds): chi2 = 23.58, p = 1.3e-3, CD = 5.25; mean ranks:
`learn_insert` 1.75, `random_insert` 2.00, `learn_swap` 3.25, `hybrid_swap` 4.00,
`static_swap` 4.25, `static_ref` 5.75, `parquet` 7.25, `sp` 7.75.

**Budget saturation on modern designs (20 seeds).** Budget fractions are relative to the
per-instance auto budget `100000 + 2000*n`.

| Budget | `static_swap` | `learn_insert` | `random_insert` | `learn_swap` | `learn_insert` vs `static_swap` |
|---|---:|---:|---:|---:|---:|
| 1.00E | 0.6005 | 0.5992 | 0.5995 | 0.6003 | −0.00137 (53/21, p=6.6e-6) |
| 0.50E | 0.6098 | 0.6081 | 0.6090 | 0.6099 | −0.00171 (67/13, p=1.2e-9) |
| 0.25E | 0.6196 | 0.6179 | 0.6185 | 0.6193 | −0.00162 (65/15, p=8.9e-9) |

`learn_insert` is significantly better than `static_swap` at all three budgets (margin
−0.0014 / −0.0017 / −0.0016); `random_insert` also beats `static_swap` at every budget but by
less (−0.0010 / −0.0008 / −0.0011), so the learned order adds −0.0004 / −0.0009 / −0.0005 over
the random order (the 1.0E paired test alone is not significant, p = 0.077), and `learn_swap`
is neutral at 0.5E/0.25E. Mean runtime at 1.0E (measured with 14 concurrent workers):
`static_swap` 223.6s, `learn_insert` 271.2s (~1.21×), `random_insert` 239.2s, `learn_swap` 234.0s.

**Eval-to-target on modern designs (20 seeds, 80 pairs).**

| Variant | reached static final | mean speedup | AUC static | AUC learn |
|---|---:|---:|---:|---:|
| `learn_insert` | 74% | 3.08× | 933 | 1052 |
| `random_insert` | 79% | 2.17× | 935 | 926 |
| `learn_swap` | 64% | 3.62× | 929 | 1014 |

Per-instance `learn_insert`: ariane 55% reached / 4.89×; blackparrot 85% / 3.83×;
mempool 85% / 2.46×; nvdla 70% / 1.48×.

**Domain adaptation (exploratory; not used in the main results).** Leave-one-design-out
adaptation with only 3 candidate-log seeds per training design does not beat the zero-shot
model: adapted vs zero-shot −0.00078 on ariane (p = 0.95), +0.00049 on blackparrot (p = 0.32),
+0.00207 on mempool (p = 0.0098, significantly worse), −0.00014 on nvdla (p = 0.043). Zero-shot
transfer is already strong and is the only setting used in the main modern comparisons. The
exploratory artifacts are kept in `results/modern/route_b_da/DA_REPORT.md`; a proper DA study
would need ≥10 training seeds per design and more designs and is left as future work.

**P0 method-line gaps (`results/route_b/p0_gaps/`).**

*Route B × `hybrid_swap` (clean 2-fold seed cross-fitting, 11 instances × 30 seeds).*
`hybrid_learn_insert` 0.751571 vs `hybrid_swap` 0.751731: delta −0.000161, 75/50 wins (205
ties), p = 0.23 — not significant; `hybrid_random_insert` 0.751531 gives −0.000201 (p = 0.049),
and `hybrid_learn_insert` vs `hybrid_random_insert` is +0.000040 (p = 0.29). Compared with the
static line, `hybrid_learn_insert` is +0.000473 vs `static_swap` (p = 0.70) and +0.000624 vs the
clean static `learn_insert` (0.750948, p = 0.62); on n200/n300 it is −0.000322 / −0.001053 vs
static `learn_insert` (p = 0.81 / 0.32). Neither the learned order nor the hybrid adaptive
policy adds anything on the free-outline benchmark.

*Budget/scale-adaptive candidate-family selection.* `--ranker-families auto` chooses insertion
when the systematic swap fallback budget covers all `n(n-1)/2` pairs, otherwise swap;
`--ranker-refresh-min auto` uses refresh 1 for insert and 1000 for swap. On the modern designs
(20 seeds × 3 budgets) it selects insert at all three budgets and matches `learn_insert`
exactly (80/80 ties per budget; e.g. 1.0E 0.599166, 0.5E 0.608105, 0.25E 0.617940). On
synthetic n500/n1000 (200k stress budget) it selects swap and matches `learn_swap_only`
exactly (0.615559 / 0.636884). On the real 532-macro `ariane_x4` (10 seeds, zero-shot):
full budget `E = 1,164,000` selects insert and matches `learn_insert` (0.596696 vs static
0.597046, −0.000350, 7/3, p = 0.23; `learn_swap` 0.596710, −0.000336, 8/2, p = 0.014);
reduced budget `0.25E = 291,000` selects swap and matches `learn_swap` (0.612058 vs static
0.616766, **−0.004708**, 10/0, p = 0.002), whereas `learn_insert` degrades there (0.617973,
+0.001207, 1/9, p = 0.020).

*Fixed-outline Route B (util 0.5–0.8, 11 instances × 10 seeds, fold-B clean model).*
`learn_insert` vs `static_swap` paired delta (110 pairs per utilization; both methods use the
same full systematic swap + insert + orientation compaction): util 0.50 −0.000119 (33/28 wins,
p = 0.71); 0.60 −0.000291 (40/24, p = 0.17); 0.70 −0.000053 (29/34, p = 0.43); 0.80 −0.000882
(31/30, p = 0.78) — no utilization is significant. Feasibility is unchanged (99.1% at 0.50,
100% at 0.60–0.80) and overflow is ~0: the learned insertion order neither helps nor hurts
under the fixed-outline constraint, consistent with the free-outline result. Full table:
`results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`.

**P1 ranker ablations (`results/route_b/p1_gaps/ranker_ablation/`).** The candidate logs of the
9 training instances (2,016,182 rows for 30 seeds; seeds 1–15 train, 16–20 validation) plus
n200/n300 diagnostic logs (628,450 rows, seeds 1–4). Feature-group ablation (local 37 features
baseline, validation AUC 0.937 / top-5% recall 0.650; unseen n200/n300 AUC 0.879 / top-5%
recall 0.517):

| config | feats | val AUC | val rec@5% | diag AUC | diag rec@5% |
|---|---:|---:|---:|---:|---:|
| full_local_37 | 37 | 0.937 | 0.650 | 0.879 | 0.517 |
| drop_position | 29 | 0.808 | 0.306 | 0.757 | 0.148 |
| drop_area_aspect | 30 | 0.926 | 0.607 | 0.866 | 0.485 |
| drop_hpwl_net | 20 | 0.933 | 0.590 | 0.885 | 0.520 |
| drop_tree | 31 | 0.936 | 0.628 | 0.878 | 0.501 |
| drop_pair | 29 | 0.835 | 0.322 | 0.768 | 0.269 |
| drop_type | 32 | 0.916 | 0.475 | 0.862 | 0.452 |
| module_only | 13 | 0.911 | 0.574 | 0.864 | 0.471 |
| pair_type_only | 24 | 0.774 | 0.344 | 0.713 | 0.169 |

Position and pair features are the most important groups (dropping them costs 0.10–0.13
validation AUC and 0.11–0.12 AUC on the unseen n200/n300); area/aspect, HPWL/net and tree
features are largely redundant (dropping HPWL/net even leaves the unseen-instance AUC at 0.885);
removing the candidate-type one-hot still leaves AUC 0.916. Training-instance scaling (nested
3/6/9 instances, same 37 features) gives val AUC 0.779/0.878/0.937 and unseen n200/n300 AUC
0.765/0.809/0.879 (top-5% recall 0.165/0.331/0.517), i.e. the zero-shot transfer improves
monotonically with training-instance coverage; full per-config table and downstream n200/n300
compaction results are in `ranker_ablation/RANKER_ABLATION.md` and
`RANKER_ABLATION_DOWNSTREAM.md`. Downstream n200/n300 compaction (seeds 1–4; `static_swap`
0.664602): `full_local_37` 0.664695 (+0.000093 vs static — neutral, consistent with the
screening table above); every ablated model costs more than `static_swap` (`drop_pair` +0.001421,
`pair_type_only` +0.001686, `drop_area_aspect` +0.002392, `drop_position` +0.001224,
`inst3` +0.001293, `inst6` +0.000654, `drop_type` +0.001016, `module_only` +0.000949,
`drop_tree` +0.001279; `drop_hpwl_net` −0.000013). The offline ranking metrics order these
models consistently with their downstream cost, and the ablation shows that a weaker ranker turns
an already neutral variant into a harmful one at the full budget.

**P1 50-seed confirmation (`results/route_b/p1_gaps/s50_summary/S50_REPORT.md`).** Seeds 31–50
were added for `static_swap`, `hybrid_swap`, `learn_insert` and `random_insert` (11 instances and
the 4 modern designs; seeds 31–50 on the 11 instances use fold-A model `ranker_seed1_15.txt`,
which never saw those seeds). Paired results over 50 seeds:

| group | comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 11 inst | learn_insert vs static_swap | 550 | −0.000147 | [−0.000308, +0.000014] | 112/82/356 | 0.0486 | −0.076 | −0.163 |
| 11 inst | random_insert vs static_swap | 550 | −0.000093 | [−0.000283, +0.000097] | 109/83/358 | 0.081 | −0.041 | −0.145 |
| 11 inst | learn_insert vs random_insert | 550 | −0.000054 | [−0.000218, +0.000110] | 73/80/397 | 0.54 | −0.028 | +0.057 |
| 11 inst | hybrid_swap vs static_swap | 550 | −0.000047 | [−0.001308, +0.001215] | 264/264/22 | 0.91 | −0.003 | +0.006 |
| 11 inst | learn_insert vs hybrid_swap | 550 | −0.000100 | [−0.001361, +0.001160] | 262/269/19 | 0.78 | −0.007 | −0.014 |
| modern | learn_insert vs static_swap | 200 | −0.000973 | [−0.001327, −0.000619] | 135/54/11 | **4.3e-13** | −0.381 | −0.608 |
| modern | random_insert vs static_swap | 200 | −0.000734 | [−0.000981, −0.000488] | 136/52/12 | **2.3e-12** | −0.412 | −0.590 |
| modern | learn_insert vs random_insert | 200 | −0.000239 | [−0.000501, +0.000024] | 111/69/20 | **0.0020** | −0.126 | −0.265 |
| modern | hybrid_swap vs static_swap | 200 | +0.000507 | [−0.001054, +0.002068] | 93/107/0 | 0.61 | +0.045 | +0.042 |
| modern | learn_insert vs hybrid_swap | 200 | −0.001480 | [−0.003034, +0.000074] | 120/80/0 | 0.046 | −0.132 | −0.162 |

At 50 seeds the picture is unchanged. On the free-outline 11 instances `learn_insert` is only
at the edge of significance against `static_swap` (p = 0.049, dz = −0.08) and indistinguishable
from `random_insert` (p = 0.54, no instance Holm-significant); on the unseen modern designs it
is clearly better than both `static_swap` (p = 4.3e-13, 3/4 instances) and `random_insert`
(p = 0.0020, 1/4). `hybrid_swap` vs `static_swap` is a tie in both groups (p = 0.91 / 0.61);
`learn_insert` vs `hybrid_swap` is significant on the modern designs (p = 0.046) but not on the
11 instances (p = 0.78).

**P1 wall-clock, time-quality and refresh overhead (`results/route_b/p1_gaps/time_quality/`).**
Modern designs (20 seeds, 1.0E): `static_swap` 223.6s, `learn_insert` 271.2s (1.21×),
`learn_swap` 234.0s (1.05×), `random_insert` 239.2s (1.07×) — measured with 14 concurrent
workers in the loader-fix re-run, so only the ratios are meaningful. Post-compaction quality
curves (mean cost vs fraction of the 0.4E post budget) and eval-to-target traces are in
`TIME_QUALITY.md` / `time_quality_modern.png`; `learn_insert` reaches the static final cost in
74% of pairs with a mean 3.08× fewer post evaluations. Refresh-interval sensitivity
(`--ranker-refresh-min`):

| refresh_min | n200/n300 (4 seeds): cost | time (s) | modern (4 designs × 3 seeds): cost | time (s) |
|---:|---:|---:|---:|---:|
| 1 | 0.665407 | 97.4 | 0.599513 | 174.5 |
| 10 | 0.665407 | 97.8 | 0.599337 | 175.0 |
| 50 | 0.665407 | 96.8 | 0.599571 | 174.6 |
| 100 | 0.665434 | 91.7 | 0.599736 | 156.4 |
| 1000 | 0.666151 | 73.1 | 0.599988 | 139.7 |

On n200/n300, refresh=1000 saves 25% time but loses +0.00074 cost; on modern designs it saves
20% time with +0.00048 cost (times measured under the same concurrent load; only the ratios
are meaningful). `--ranker-refresh-min auto` therefore uses refresh=1 for insert-ranked
compaction (quality) and 1000 for swap-ranked compaction (budget-saturated large instances);
no separate feature cache was added.

**External SOTA: official-tool results (`results/external_sota_official/`) — measured
before the GSRC loader fix.** The three tools were built and run from their official sources
inside a user-space WSL2 environment (RTX 4060 Laptop 8 GB, CUDA 11.8, torch 2.0.1+cu118;
exact commits, every compatibility patch and the benchmark conversion are documented in
`results/external_sota_official/ENVIRONMENT.md`): official DREAMPlace (master `4adf954`),
RePlAce via OpenROAD `global_placement` (v2.0-17598) and via the legacy standalone binary
(`7c07cff`), and AutoDMP (NVlabs `866a1cb`, its vendored DREAMPlace fork plus the official
MOBOHB tuner). The 11 benchmarks were converted to LEF/DEF and bookshelf with
`scripts/official_sota/bench.py`, which reproduced the repository loader *as it was at the
time* — including the module-name-as-coordinate bug, so the tools saw the inflated
n50–n300 cells. **Their scores are therefore not comparable with the corrected results in
the rest of this README**, and the "ours" columns of that report were measured on the same
pre-fix instances (that report also labelled the no-compaction `static` group as
`static_swap`; `analyze_official.py` now keeps the two apart). The run record is kept
because it documents how each tool behaves on macro-only netlists; conversion correctness
was pinned by an exact wirelength cross-check (`--term-mode fixed`, zero difference on n100
for both input paths), and every layout was scored by `floorplan.exe --eval-placement`
under the identical cost/legality/feasibility standard (the tools optimise their own
objectives and get no share of our budget, so only the score under our standard is
compared and runtime is reported separately). Pre-fix fixed-outline 11-instance mean cost:

| util | DREAMPlace default | DREAMPlace bins512 | RePlAce (OpenROAD) | RePlAce (standalone) |
|---|---:|---:|---:|---:|
| 0.50 | 0.4919 | **0.4560** | 0.7079 | 0.5365 |
| 0.60 | 0.5321 | **0.4681** | 0.6587 | 0.5287 |
| 0.70 | 0.5120 | **0.4781** | 0.6030 | 0.5242 |
| 0.80 | 0.5358 | **0.4839** | 0.5792 | 0.4825 |

Tool behaviour (independent of the benchmark correction, as it concerns divergence rather
than ranking): (i) DREAMPlace's tool-default bin heuristic degenerates to 2×2 bins on
macro-only designs and its density-weight update diverges (58–82% legal); a 512×512 density
grid (the setting AutoDMP ships as its base configuration) stays legal in 97–100% of the
runs. (ii) RePlAce diverges outright on ami49 and n300 (`GPL-0305`) and the 2020 standalone
binary stalls on half the instances; its global placements are legalised with the same
skyline packer the analytical study used. (iii) the official AutoDMP fork (2023) diverges on
**all** 11 benchmarks under every configuration tested — its base configuration (132 runs),
the official tuner's own search on every design (single-objective BOHB, 5 iterations per
design, plus the README's 20-iteration budget on apte), and NVIDIA's transferred best
configuration — reporting `placement failed` with rsmt = inf; the tuner machinery itself
was validated (evaluations run and log correctly after the compatibility fixes recorded
in ENVIRONMENT.md). Runtime: external tools need 2 s–16 min per run (medians: DREAMPlace
~32 s, RePlAce ~3–92 s). For reference, on the *corrected* instances our fixed-outline
means are 0.4100/0.4067/0.4050/0.4033 (static SA, no compaction, 30 seeds) and
0.3929/0.3909/0.3912/0.3860 (`static_swap`, 10 seeds; Route B is neutral there) at util 0.5–0.8; a direct
comparison awaits a re-run of the three tools on the corrected benchmarks.

**External-SOTA-style analytical baselines (`results/external_sota/`) — superseded,
kept for reference.** Before the official-tool runs above were possible, reproducible
analytical reimplementations were built (`replace_style`, `dreamplace_style`,
`autodmp_style`, all with skyline legalization and the exact evaluator). Their fixed
outline means (0.50–0.80: replace_style 0.6053–0.6075, dreamplace_style 0.5460–0.5596,
autodmp_style 0.5158–0.5367) bracket the official results qualitatively but are *not*
official-tool numbers; details in `results/external_sota/REPORT.md`.

**Limitations.** On the free-outline MCNC/GSRC 11 instances the learned ranker gives no
significant gain over `static_swap` at 30 seeds (−0.000150, p = 0.13) and only a borderline one at
50 seeds (−0.000147, p = 0.049, dz = −0.08), and it is indistinguishable from random insertion
there (50-seed p = 0.54); the same holds under fixed outlines (util 0.5–0.8, p ≥ 0.17) and at the
full budget on n200/n300. Its significant gains are confined to the unseen modern designs (30
seeds −0.0011 vs `static_swap`, −0.0002 vs `random_insert`; confirmed at 50 seeds) and to
budget-saturated swap compaction (synthetic n500/n1000 under a reduced 200k budget, `ariane_x4`
at 0.25E); n500/n1000 are synthetic, so the latter is a stress test rather than a benchmark
result. The ranker adds wall-clock overhead (about 1.2× on the modern group with refresh 1; see
the refresh-interval and time-quality analysis in `p1_gaps/time_quality/`), and every timing of
the loader-fix re-run was measured with 14–24 concurrent workers on a shared laptop, so absolute
runtimes are not comparable with single-run measurements. The modern-design group is a
macro-only projection of NanGate45 netlists and is not directly comparable to full Circuit
Training proxy-cost results. Domain adaptation with 3 log seeds per design does not beat
zero-shot transfer and is not used in the main results.

---

## 4. Repository layout

```
.
├─ data/
│   ├─ mcnc/                   apte, xerox, hp, ami33, ami49 (*.block + *.nets)
│   ├─ gsrc/                   n10, n30, n50, n100, n200, n300 (*.hardblocks + *.nets + *.pl)
│   ├─ modern/                 ariane, blackparrot, mempool, nvdla (converted NanGate45 designs)
│   ├─ large/                  ariane_x4 (532 hard macros, converted ariane_X4_xflip_yflip)
│   └─ synthetic/              n500, n1000 (generated from n300 distributions, stress tests)
├─ include/
│   ├─ floorplan.h             core data structures and interfaces
│   └─ ranker.h                candidate features, offline tree model, online policy
├─ src/
│   ├─ instance.cpp            MCNC / GSRC / modern benchmark readers
│   ├─ btree.cpp               B*-tree, contour decoder, operators (apply/undo)
│   ├─ cost.cpp                legality check, HPWL, area/dead-space/cost
│   ├─ sa.cpp                  SA driver: canonical groups, adaptive/hybrid, compaction
│   ├─ ranker.cpp              learned candidate ranking for compaction (Route B)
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
│   ├─ convert_gsrc.py         UCSC/GSRC -> repository format converter (with selftest)
│   ├─ gen_synthetic_gsrc.py   synthetic n500/n1000 generator
│   ├─ collect_candidates.sh   candidate feature/label logging for ranker training
│   ├─ collect_diag.sh         held-out diagnostic logging
│   ├─ train_ranker.py         HistGradientBoosting training + text-tree export
│   ├─ eval_ranker.py          offline ranking metrics (AUC/AP/top-k)
│   ├─ run_route_b.py          Route B experiment runner (JSON specs)
│   ├─ analyze_route_b.py      Route B paired statistics
│   ├─ analyze_route_b_clean.py  clean 2-fold 30-seed Route B analysis
│   ├─ analyze_route_b_p0.py   P0 method-line gaps: hybrid x Route B, auto family, fixed-outline, large
│   ├─ ablate_ranker.py        ranker feature-group and training-size ablations
│   ├─ analyze_ranker_ablation_downstream.py  downstream compaction for ablation models
│   ├─ analyze_route_b_s50.py  50-seed key-pair confirmation (11 instances + modern)
│   ├─ analyze_time_quality.py time-quality curves and refresh-interval overhead
│   ├─ external_sota.py        RePlAce/DREAMPlace/AutoDMP-style analytical placers + skyline legalizer
│   ├─ run_external_sota.py    parallel external baseline runner (exact C++ --eval-placement)
│   ├─ analyze_external_sota.py external vs our solver unified comparison
│   ├─ analyze_route_b_trace.py  Route B eval-to-target / post-trace analysis
│   ├─ analyze_route_b_screen.py  n200/n300 Route B screening table (baseline from the main table)
│   ├─ run_modern_route_b.py   Route B on modern designs: full/reduced budgets + traces
│   ├─ analyze_modern_route_b.py  modern Route B stats, budget saturation, eval-to-target
│   ├─ run_modern_domain_adapt.py  leave-one-design-out modern ranker adaptation
│   ├─ analyze_fixed_outline.py  fixed-outline util 0.10/0.25 summary
│   ├─ summary_main11.py       30-seed main-table tables (REPORT_TABLES.md, main11/README.md)
│   ├─ rerun_main11_seed1.py   re-collect the seed-1 traces / placements of the main table
│   ├─ rerun_a0fix*.py, run_a0fix_batch*.sh   loader-fix re-run of every affected result set
│   │                          (December 2026; stages into results/a0fix/, original specs verbatim)
│   └─ merge_a0fix*.py         merge the staged loader-fix rows back into the original trees
├─ results/
│   ├─ main11/                 11-instance main table (20 seeds) + variants, seed-1 traces/placements
│   ├─ fixed_outline/          fixed-outline util 0.10/0.25 (960 runs)
│   ├─ ablation/               component ablation summary + raw/ (30 seeds)
│   ├─ p0/                     P0 suite: sota, fixed_outline 0.5-0.8, alpha, hybrid_ablation,
│   │                          compaction_sensitivity, main30, summary/P0_REPORT.md
│   ├─ modern/                 modern-design results: base 20-seed CSVs, route_b/ (Route B
│   │                          full/reduced + traces), route_b_s30/, s30/, route_b_da/,
│   │                          summary/ (tables, figures, eval-to-target, budget saturation)
│   ├─ route_b/                Route B learned compaction: REPORT.md, clean/ (clean 30-seed
│   │                          main result), main12/main24 (archived in-sample), large/,
│   │                          p0_gaps/ (hybrid x Route B, auto family, fixed-outline,
│   │                          ariane_x4 large-design tests), p1_gaps/ (ranker ablations,
│   │                          50-seed confirmation, time-quality/refresh), SCREEN_ANALYSIS.md,
│   │                          model files, pre-fix exploratory screening sets (historical)
│   ├─ external_sota_official/ official DREAMPlace/RePlAce/AutoDMP runs (pre-fix, see its README)
│   ├─ raw/, summary/          early 10-instance results and screening runs — measured before
│   │                          the loader fix, kept as historical data (not cited)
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
| Large | ariane_x4(532) | `*.hardblocks` + `*.nets` + `*.pl`, converted from MacroPlacement `ariane_X4_xflip_yflip` |
| Synthetic | n500(500), n1000(1000) | `*.hardblocks` + `*.nets` + `*.pl`, generated from n300 size/net-degree distributions |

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
- The synthetic `n500` / `n1000` instances are generated by `scripts/gen_synthetic_gsrc.py`
  by resampling module sizes and net degrees from n300; they are used as budget-saturation
  stress tests in Route B (200k evaluation budget) and are not part of the main 11-instance table.
- `data/large/ariane_x4` is converted with the same MacroPlacement converter from
  `CodeElements/SimulatedAnnealingGWTW/test/ariane_X4_xflip_yflip` (532 hard macros, 2081 nets,
  387 terminals); see `data/large/README.md`. It is used as a real large-design zero-shot test
  at full budget (`E = 1,164,000`) and reduced budget (`0.25E = 291,000`).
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
| `--post-ranker random\|guided\|learn\|online`, `--ranker-families MASK\|auto`, `--ranker-top-frac F`, `--ranker-top-k N`, `--ranker-rank-frac F`, `--ranker-insert-top N`, `--ranker-refresh-min N\|auto`, `--ranker-model FILE` | learned candidate ranking for compaction (Route B); `auto` selects swap/insert from `post_budget` vs `n(n-1)/2` coverage |
| `--log-candidates FILE`, `--log-max N`, `--log-families MASK`, `--post-trace FILE` | candidate logging for training and post-compaction trace |
| `--term-mode scale\|fixed` | terminal handling in HPWL |
| `--trace F`, `--trace-stride N`, `--trace-frac F` | convergence/operator traces |
| `--placement F` | write the best placement (module w h x y rot) |
| `--eval-placement F`, `--eval-algo NAME`, `--eval-seed N` | evaluate an external placement with the exact cost/legality checker |
| `--print-normalizer` | print `name,n,area0,hpwl0,refW,refH,totalArea` and exit |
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

# Route B learned candidate ranking for compaction (single run, clean fold model)
./bin/floorplan.exe --instance data/gsrc/n100.hardblocks --name n100 \
  --algo static --seed 1 --config config/default.conf --probs 0.20,0.60,0.20 \
  --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full \
  --post-ranker learn --ranker-model results/route_b/clean/ranker_seed16_30.txt \
  --ranker-families 2 --ranker-top-frac 0.05 --ranker-refresh-min 1 \
  --ranker-rank-frac 0.25 --ranker-insert-top 100 --check

# Route B clean batch spec and 2-fold ranker training
python3 scripts/run_route_b.py --spec results/route_b/clean/spec_clean.json
python scripts/train_ranker.py --logs-dir results/route_b/logs \
  --out-model results/route_b/clean/ranker_seed1_15.txt \
  --train-seeds 1-15 --val-seeds 16-30 \
  --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
python scripts/train_ranker.py --logs-dir results/route_b/logs \
  --out-model results/route_b/clean/ranker_seed16_30.txt \
  --train-seeds 16-30 --val-seeds 1-15 \
  --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
python scripts/analyze_route_b_clean.py

# P0 method-line gaps: hybrid x Route B, budget/scale-adaptive family selection,
# fixed-outline Route B, and the real large ariane_x4 zero-shot test
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_hybrid.json
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_auto_large.json
python scripts/run_modern_route_b.py --variants learn_auto --budgets 1.0,0.5,0.25 \
  --seeds 1-20 --workers 15 --out-dir results/route_b/p0_gaps/modern_auto
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_fixed_outline.json
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_large_real.json
python scripts/analyze_route_b_p0.py

# P1 ranker ablations, 50-seed confirmation and time-quality / refresh overhead
bash scripts/collect_candidates.sh results/route_b/p1_gaps/logs $(seq 1 20)
bash scripts/collect_diag.sh results/route_b/p1_gaps/logs_test \
  "n200:data/gsrc/n200.hardblocks n300:data/gsrc/n300.hardblocks" "1 2 3 4"
python scripts/ablate_ranker.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/ranker_ablation/spec_downstream.json
python scripts/analyze_ranker_ablation_downstream.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_s50_main.json
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_s50_modern.json
python scripts/analyze_route_b_s50.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_refresh_small.json
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_refresh_modern.json
python scripts/analyze_time_quality.py

# External-SOTA-style analytical baselines under the unified cost/legality standard
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances main11 --utils 0.5,0.6,0.7,0.8 --seeds 1-3 --workers 8 \
  --out-dir results/external_sota
python scripts/analyze_external_sota.py
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances modern --utils 0.5 --seeds 1-2 --workers 8 --out-dir results/external_sota_modern

# Route B on modern designs: zero-shot full/reduced budgets, 30-seed extension, domain adaptation
python scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 1.0 --seeds 1-20 --workers 14 --traces --out-dir results/modern/route_b
python scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 0.5,0.25 --seeds 1-20 --workers 14 --out-dir results/modern/route_b
python scripts/analyze_modern_route_b.py
python scripts/run_modern_domain_adapt.py --collect-seeds 1-3 --eval-seeds 1-10 --workers 14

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
| Seeds | 20 for `results/main11` and the base `results/modern` table; 30 for Route B clean 11-instance evaluation (`results/route_b/clean/`, 2-fold seed cross-fitting), modern Route B (`s30`/`route_b_s30`), and P0 main/SOTA/fixed-outline/hybrid/ablation; 20 for alpha/compaction; 30 for hybrid × Route B (`p0_gaps/hybrid`, clean 2-fold); 20 for modern `learn_auto` (3 budgets); 10 for fixed-outline Route B (`p0_gaps/fixed_outline`, clean fold-B) and `ariane_x4` (`p0_gaps/large_real`) |

## 9. Environment

| Purpose | Tool |
|---|---|
| Core solver | C++17, g++ 16.2.0 (MSYS2 UCRT64), `-O2`, static C++ runtime |
| Build | Makefile / build.sh / build.bat |
| Experiments and analysis | Python 3.13.9 (Anaconda), pandas 2.3.3, NumPy 2.3.5, Matplotlib 3.10.6, SciPy 1.16.3 |
| Ranker training | scikit-learn 1.7.2 (`HistGradientBoostingClassifier`); exported tree model is evaluated in C++ without runtime dependency |
