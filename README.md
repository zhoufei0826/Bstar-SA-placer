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

**Learned compaction (Route B).** On 11 instances × 30 seeds under clean 2-fold seed
cross-fitting (fold models trained on seeds 1–15 / 16–30 of the 9 training instances and
evaluated on the other 15 seeds; n200/n300 are unseen instances), `learn_insert` improves the
mean cost from 0.769315 (`static_swap`) to 0.768749 (−0.000565, 84/43 wins, Wilcoxon
p = 1.29e-5; n100+ −0.001564, p = 6.24e-4; n200+n300 −0.001762, p = 8.59e-3).
Extended to **50 seeds** (seeds 31–50 added with the clean fold-A model), `learn_insert`
reaches 0.769140 vs 0.769717 for `static_swap` (−0.000577, 142/62 wins, p = 1.35e-8),
and beats `random_insert` by −0.000251 (91/64, p = 0.0304); on the modern designs × 50 seeds
`learn_insert` 0.595604 vs `static_swap` 0.596158 (−0.000554, p = 1.28e-7) and vs
`random_insert` −0.000208 (p = 0.00163). On synthetic n1000 under a reduced 200k-evaluation
stress budget `learn_swap_only` wins 4/4 seeds (−0.0141) and reaches the static final cost
with about 1.9× fewer post-processing evaluations on n200/n300. The earlier `main12`/`main24`
tables were evaluated with a model trained on seeds 1–20 and are kept only as archived
in-sample results; details are in Section 3.7 and `results/route_b/REPORT.md`.

**P0 method-line gaps (2026-12-20).** Follow-up experiments close the remaining
method-line gaps (details in Section 3.7 and `results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`):
(i) Route B on `hybrid_swap` improves over `hybrid_swap` by −0.000478 (82/40 wins, p = 2.6e-4),
but `hybrid_random_insert` gives the same gain (−0.000498, p = 9.1e-5) and
`hybrid_learn_insert` vs `hybrid_random_insert` is +0.000020 (p = 0.935); static
`learn_insert` remains the best overall (0.768749 vs 0.769531).
(ii) Budget/scale-adaptive candidate-family selection (`--ranker-families auto`) chooses insertion
when the systematic swap fallback can cover all `n(n-1)/2` pairs and swap otherwise; it exactly
reproduces `learn_insert` on the modern designs at 1.0E/0.5E/0.25E (80/80 ties) and
`learn_swap_only` on synthetic n500/n1000, and on the real 532-macro `ariane_x4` it selects
insert at full budget (0.699315 vs 0.701020 static, p = 0.027) and swap at 0.25E (0.823352 vs
0.828452 static, p = 0.049), avoiding the degraded insert-first result at 0.25E (0.828959).
(iii) Fixed-outline Route B (util 0.5–0.8) keeps the learned-compaction gain without hurting
feasibility: paired delta −0.000786 (p = 0.0030) at util 0.50, +0.000038 (p = 0.541) at 0.60,
−0.000551 (p = 0.415) at 0.70, and −0.001060 (p = 0.0056) at 0.80; feasibility is 99.1%/100%
for both methods.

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

### 2.10 Learned candidate ranking for compaction (Route B)

The systematic swap pass evaluates all `n(n-1)/2` pairs before the insertion pass runs. On
n200/n300 the 0.4E compaction budget is largely consumed by swaps; on larger instances a single
all-pairs scan cannot even finish. Route B trains an **offline candidate ranker** that orders
compaction moves so high-value candidates are evaluated first, then hands the remaining budget
to the existing systematic swap/insert passes (same total budget as `static_swap`).

- **Training data (clean protocol)**: 9 instances (MCNC 5 + GSRC n10/n30/n50/n100) × 30 seeds
  = 270 runs; 2,028,518 candidate evaluations, 882 positives (0.043%). The logger records the
  SA-best state and candidate labels via `--log-candidates`. Two models are trained by 2-fold
  seed cross-fitting: fold A on seeds 1–15 (1,016,743 rows / 449 positives; validation seeds
  16–30: AUC 0.932, AP 0.0101, top-5% recall 0.624) and fold B on seeds 16–30 (1,011,775 rows
  / 433 positives; validation seeds 1–15: AUC 0.925, AP 0.0087, top-5% recall 0.575).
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
  rotation), `4` swap + rotate. The best family depends on scale: insertion ranking wins on
  n200/n300 (where swaps are already fully covered), while swap ranking wins on n500/n1000
  (where swaps are budget-saturated).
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
| overall (330 pairs) | 0.769315 | **0.768749** | **−0.000565** | 84/43 | **1.29e-5** |
| n100+ (n100/n200/n300, 90 pairs) | — | — | −0.001564 | 53/33 | 6.24e-4 |
| n200+n300 (60 pairs) | — | — | −0.001762 | 34/26 | 8.59e-3 |
| small (other 8 instances, 240 pairs) | — | — | −0.000191 | 31/10 | 9.74e-4 |

`random_insert` vs `static_swap`: 0.768966, delta −0.000349, 83/41 wins, p = 2.5e-4.
Direct paired test `learn_insert` vs `random_insert`: delta −0.000217, 52/41 wins,
**p = 0.355** (not significant; n100+ −0.000412, p = 0.376; n200+n300 −0.000552, p = 0.389).
Per-instance `learn_insert` vs `static_swap` deltas (30 seeds): apte −0.00007, xerox −0.00084,
hp +0.00002, ami33 −0.00042 (p=0.012), ami49 −0.00016, n10 +0.00008, n30 −0.00006,
n50 −0.00007 (p=0.018), n100 **−0.00117** (p=0.0022, Holm 0.024), n200 **−0.00210** (p=0.020,
Holm 0.162), n300 −0.00143 (p=0.191). Full table: `results/route_b/clean/CLEAN_ANALYSIS.md`.

The earlier `main12` (11 instances × 12 seeds) and `main24` (n200/n300 seeds 13–24) tables used
`ranker_model_small.txt` trained on seeds 1–20 and are **archived in-sample results**; they are
not used in the paper's main table. The legacy n200/n300 results remain clean by instance
(unseen instances) but are superseded by the clean 30-seed table above.

**Synthetic large instances (`n500`/`n1000`, 4 seeds, 200k evaluation stress budget).**
The synthetic instances are generated by `scripts/gen_synthetic_gsrc.py` from the n300 module
size/net-degree distributions.

| Instance | `static_swap` | `learn_swap_only` | Delta | Wins | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.800412 | 0.798905 | −0.001507 | 2/4 | 0.875 |
| n1000 | 1.110783 | 1.096649 | **−0.014133** | **4/4** | 0.125 |
| combined | — | — | −0.007820 | 6/8 | 0.078 |

On n1000 the static 80k post budget covers only ~84 nodes' pairs (<17% of swap pairs); the
ranker scores all 499,500 swap pairs and prioritizes high-value candidates (post_gain 0.0981 vs
0.0839). `learn_insert` does not dominate on these large instances (n500 +0.0017, n1000 −0.0060):
the best candidate family depends on how budget-saturated the swap pass is.

**Ablation (n200/n300, seeds 1–4, 8 pairs; `static_swap` = 0.762957).**

| Variant | Delta vs `static_swap` | Wins | p |
|---|---:|---:|---:|
| learn insert top100 | **−0.003720** | 6/8 | 0.0547 |
| random insert top100 | −0.003270 | 7/8 | 0.0547 |
| guided insert top100 | −0.002418 | 6/8 | 0.25 |
| online insert top100 (linear logistic SGD) | −0.001071 | 5/8 | 0.25 |
| learn f1 (swap only) | −0.001134 | 4/8 | 0.547 |
| learn f3 (swap + insert) | −0.002126 | 5/8 | 0.312 |
| learn f5 (swap + swap+rotate) | +0.000884 | 2/8 | 0.312 |
| learn f7 (swap + insert + swap+rotate) | −0.000635 | 5/8 | 0.383 |
| learn insert top30 | −0.002586 | 4/8 | 0.461 |
| learn insert top200 (n200 only) | −0.003603 | 4/4 | 0.125 |
| learn swap-only, rankFrac=0.25 | −0.000246 | 4/8 | 0.844 |

**Eval-to-target speed (post-trace, n200/n300 seeds 1–4).** In the 6/8 pairs where the learned
run reaches or beats the static final cost, it needs 1/1.43–1/2.37 of the static post evaluations
(mean ~1.9× fewer); e.g., n200 seed 1: 81,036 vs 161,648 (1.99×), n300 seed 3: 117,553 vs
278,556 (2.37×). The post-gain AUC is higher for the learned variant in most pairs
(n200 mean 1972 vs 1588; n300 mean 3350 vs 2968).

**Modern-design zero-shot results (Ariane, BlackParrot, MemPool, NVDLA; 30 seeds).**
The ranker is trained only on MCNC/GSRC; the modern designs are unseen.

| Method | ariane | blackparrot | mempool | nvdla | overall | time (s) |
|---|---:|---:|---:|---:|---:|---:|
| `learn_insert` (Route B) | 0.6043 | 0.5920 | 0.5986 | 0.5889 | **0.5960** | 80.7 |
| `hybrid_swap` | 0.6033 | 0.5934 | 0.5983 | 0.5899 | 0.5962 | 79.8 |
| `random_insert` | 0.6046 | 0.5925 | 0.5990 | 0.5889 | 0.5963 | 78.2 |
| `static_swap` | 0.6045 | 0.5929 | 0.5997 | 0.5890 | 0.5965 | 82.1 |
| `learn_swap` (Route B) | 0.6045 | 0.5929 | 0.6002 | 0.5890 | 0.5966 | 81.7 |
| `static_ref` | 0.6063 | 0.5987 | 0.6081 | 0.5905 | 0.6009 | 60.2 |
| `parquet` | 0.6188 | 0.6135 | 0.6211 | 0.5958 | 0.6123 | 64.5 |
| `sp` | 0.6293 | 0.6080 | 0.6163 | 0.6189 | 0.6181 | 72.4 |

Paired tests (30 seeds, 120 pairs):

- `learn_insert` vs `static_swap`: −0.000573, 95% CI [−0.000788, −0.000359], dz = −0.479,
  rank-biserial = −0.494, 72/38 wins, p = 6.9e-6, 2/4 instances Holm significant
  (blackparrot −0.00094, p = 8e-4; mempool −0.00115, p = 9e-5; ariane −0.00014, p = 0.61;
  nvdla −0.00007, p = 0.61);
- `learn_insert` vs `random_insert`: −0.00030, 61/36 wins, p = 0.0033, dz = −0.254;
- `learn_insert` vs `hybrid_swap`: −0.00027, 64/56 wins, p = 0.755 (tie);
- `hybrid_swap` vs `static_swap`: −0.00030, 58/62 wins, p = 0.626 (tie);
- `random_insert` vs `static_swap`: −0.000273, p = 0.0035, 1/4 instances Holm significant;
- `learn_swap` vs `static_swap`: +0.000108, p = 0.053 (neutral);
- `parquet` vs `static_swap`: +0.01576, p = 4.7e-19, 4/4 significant;
- `sp` vs `static_swap`: +0.02161, p = 2e-21, 4/4 significant.

Friedman/Nemenyi (8 methods, 30 seeds): chi2 = 22.92, p = 1.8e-3, CD = 5.25; mean ranks:
`learn_insert` 1.75, `random_insert` 2.75, `hybrid_swap` 3.00, `static_swap` 3.50,
`learn_swap` 4.00, `static_ref` 6.00, `parquet` 7.50, `sp` 7.50.

**Budget saturation on modern designs (20 seeds).** Budget fractions are relative to the
per-instance auto budget `100000 + 2000*n`.

| Budget | `static_swap` | `learn_insert` | `random_insert` | `learn_swap` | `learn_insert` vs `static_swap` |
|---|---:|---:|---:|---:|---:|
| 1.00E | 0.5975 | 0.5968 | 0.5972 | 0.5976 | −0.00066 (47/25, p=2.1e-4) |
| 0.50E | 0.6054 | 0.6044 | 0.6049 | 0.6054 | −0.00098 (60/18, p=2.0e-7) |
| 0.25E | 0.6189 | 0.6183 | 0.6189 | 0.6190 | −0.00056 (53/27, p=0.0103) |

`learn_insert` is the only method that stays significantly better than `static_swap` at all
three budgets; `random_insert` loses its gain at 0.25E (p=0.939). Mean runtime at 1.0E:
`static_swap` 69.3s, `learn_insert` 80.2s (~1.16×), `random_insert` 79.0s, `learn_swap` 82.0s.

**Eval-to-target on modern designs (20 seeds, 80 pairs).**

| Variant | reached static final | mean speedup | AUC static | AUC learn |
|---|---:|---:|---:|---:|
| `learn_insert` | 69% | 2.16× | 843 | 827 |
| `random_insert` | 64% | 1.57× | 844 | 716 |
| `learn_swap` | 51% | 6.26× | 838 | 863 |

Per-instance `learn_insert`: ariane 60% reached / 3.18×; blackparrot 75% / 2.39×;
mempool 75% / 1.79×; nvdla 65% / 1.38×.

**Domain adaptation (exploratory; not used in the main results).** Leave-one-design-out
adaptation with only 3 candidate-log seeds per training design was unstable (worse on
ariane/blackparrot, better on mempool, tie on nvdla); zero-shot transfer is already strong and
is the only setting used in the main modern comparisons. The exploratory artifacts are kept in
`results/modern/route_b_da/DA_REPORT.md`; a proper DA study would need ≥10 training seeds per
design and more designs and is left as future work.

**P0 method-line gaps (`results/route_b/p0_gaps/`).**

*Route B × `hybrid_swap` (clean 2-fold seed cross-fitting, 11 instances × 30 seeds).*
`hybrid_learn_insert` 0.769531 vs `hybrid_swap` 0.770009: delta −0.000478, 82/40 wins,
p = 2.6e-4; but `hybrid_random_insert` 0.769511 gives essentially the same delta −0.000498
(p = 9.1e-5), and `hybrid_learn_insert` vs `hybrid_random_insert` is +0.000020 (p = 0.935).
`hybrid_learn_insert` vs `static_swap` is +0.000216 (p = 0.911) and vs static
`learn_insert` is +0.000782 (p = 0.476): the hybrid gain is again the insert-first effect,
and static Route B remains best overall. On n200/n300 `hybrid_learn_insert` is slightly lower
than static `learn_insert` (n200 −0.000754, p = 0.556; n300 −0.001636, p = 0.360), not
significant.

*Budget/scale-adaptive candidate-family selection.* `--ranker-families auto` chooses insertion
when the systematic swap fallback budget covers all `n(n-1)/2` pairs, otherwise swap;
`--ranker-refresh-min auto` uses refresh 1 for insert and 1000 for swap. On the modern designs
(20 seeds × 3 budgets) it selects insert at all three budgets and matches `learn_insert`
exactly (0/0/80 ties per budget; e.g. 1.0E 0.596816, 0.5E 0.604442, 0.25E 0.618346). On
synthetic n500/n1000 (200k stress budget) it selects swap and matches `learn_swap_only`
exactly (0.798905 / 1.096649). On the real 532-macro `ariane_x4` (10 seeds, zero-shot):
full budget `E = 1,164,000` selects insert and matches `learn_insert` (0.699315 vs static
0.701020, −0.001706, 8/2, p = 0.027; `learn_swap` 0.699032, p = 0.131); reduced budget
`0.25E = 291,000` selects swap and matches `learn_swap` (0.823352 vs static 0.828452,
−0.005100, 8/2, p = 0.049), whereas `learn_insert` degrades (0.828959, +0.000507, p = 1.0).

*Fixed-outline Route B (util 0.5–0.8, 11 instances × 10 seeds, fold-B clean model).*
`learn_insert` vs `static_swap` paired delta: util 0.50 −0.000786 (42/20 wins, p = 0.0030);
0.60 +0.000038 (38/26, p = 0.541); 0.70 −0.000551 (29/32, p = 0.415); 0.80 −0.001060
(44/17, p = 0.0056). Feasibility is unchanged (99.1% at 0.50, 100% at 0.60–0.80) and overflow
is ~0; the learned compaction gain therefore survives the fixed-outline constraint without
hurting feasibility. Full table: `results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`.

**P1 ranker ablations (`results/route_b/p1_gaps/ranker_ablation/`).** Candidate logs were
collected for 9 training instances × 20 seeds (1,356,428 rows; seeds 1–15 train, 16–20
validation) plus n200/n300 diagnostic logs (629,696 rows, seeds 1–4). Feature-group ablation
(local 37 features baseline, validation AUC 0.933 / top-5% recall 0.635; unseen n200/n300 AUC
0.868 / top-5% recall 0.461):

| config | feats | val AUC | val rec@5% | diag AUC | diag rec@5% |
|---|---:|---:|---:|---:|---:|
| full_local_37 | 37 | 0.933 | 0.635 | 0.868 | 0.461 |
| drop_position | 29 | 0.799 | 0.299 | 0.754 | 0.205 |
| drop_area_aspect | 30 | 0.929 | 0.701 | 0.841 | 0.425 |
| drop_hpwl_net | 20 | 0.930 | 0.613 | 0.852 | 0.426 |
| drop_tree | 31 | 0.932 | 0.591 | 0.848 | 0.441 |
| drop_pair | 29 | 0.821 | 0.336 | 0.762 | 0.213 |
| drop_type | 32 | 0.911 | 0.489 | 0.851 | 0.378 |
| module_only | 13 | 0.912 | 0.577 | 0.809 | 0.378 |
| pair_type_only | 24 | 0.768 | 0.248 | 0.717 | 0.192 |

Position and pair features are the most important groups (dropping them costs ~0.13–0.15 AUC);
area/aspect, HPWL/net and tree features are largely redundant; removing the candidate-type
one-hot still leaves AUC 0.911. Training-instance scaling (nested 3/6/9 instances, same 37
features) gives val AUC 0.775/0.899/0.933 and unseen n200/n300 AUC 0.683/0.821/0.868
(top-5% recall 0.126/0.335/0.461), i.e. the zero-shot transfer improves monotonically with
training-instance coverage; full per-config table and downstream n200/n300 compaction results
are in `ranker_ablation/RANKER_ABLATION.md` and `RANKER_ABLATION_DOWNSTREAM.md`.
Downstream n200/n300 compaction (seeds 1–4; `static_swap` 0.762957): `full_local_37` 0.759059
(−0.003898); `drop_position` 0.761273, `drop_pair` 0.761792, `drop_area_aspect` 0.761137,
`drop_hpwl_net` 0.761558, `drop_tree` 0.761391 (all +0.0021–0.0027 worse than full37);
`inst3` 0.761417, `inst6` 0.759099, `inst9` 0.759059 (3→6 instances improves clearly,
6→9 is flat); `drop_type` 0.757835 is better on 8 runs but has lower offline AUC (0.911) and
should be treated as noise, not a reason to drop type features.

**P1 50-seed confirmation (`results/route_b/p1_gaps/s50_summary/S50_REPORT.md`).** Seeds 31–50
were added for `static_swap`, `hybrid_swap`, `learn_insert` and `random_insert` (11 instances and
the 4 modern designs; seeds 31–50 on the 11 instances use fold-A model `ranker_seed1_15.txt`,
which never saw those seeds). Paired results over 50 seeds:

| group | comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 11 inst | learn_insert vs static_swap | 550 | −0.000577 | [−0.000796, −0.000358] | 142/62/346 | 1.35e-8 | −0.220 | −0.459 |
| 11 inst | random_insert vs static_swap | 550 | −0.000326 | [−0.000556, −0.000097] | 130/67/353 | 1.22e-5 | −0.119 | −0.359 |
| 11 inst | learn_insert vs random_insert | 550 | −0.000251 | [−0.000444, −0.000057] | 91/64/395 | **0.0304** | −0.108 | −0.200 |
| 11 inst | learn_insert vs hybrid_swap | 550 | −0.000400 | [−0.001688, +0.000888] | 269/262/19 | 0.341 | −0.026 | −0.048 |
| modern | learn_insert vs static_swap | 200 | −0.000554 | [−0.000725, −0.000382] | 116/68/16 | 1.28e-7 | −0.447 | −0.449 |
| modern | random_insert vs static_swap | 200 | −0.000346 | [−0.000518, −0.000174] | 104/76/20 | 2.53e-4 | −0.279 | −0.314 |
| modern | learn_insert vs random_insert | 200 | −0.000208 | [−0.000379, −0.000036] | 101/64/35 | **0.00163** | −0.168 | −0.283 |
| modern | learn_insert vs hybrid_swap | 200 | −0.001096 | [−0.002449, +0.000256] | 112/88/0 | 0.097 | −0.112 | −0.135 |

At 50 seeds `learn_insert` is significantly better than `static_swap` and `random_insert` in both
groups; `hybrid_swap` vs `static_swap` remains a tie (11-instance p=0.921, modern p=0.515), and
`learn_insert` vs `hybrid_swap` is not significant at 0.05 (11-instance p=0.341, modern p=0.097).

**P1 wall-clock, time-quality and refresh overhead (`results/route_b/p1_gaps/time_quality/`).**
Modern designs (20 seeds, 1.0E): `static_swap` 69.3s, `learn_insert` 80.2s (1.16×),
`learn_swap` 82.0s (1.18×), `random_insert` 79.0s (1.14×). Post-compaction quality curves
(mean cost vs fraction of the 0.4E post budget) and eval-to-target traces are in
`TIME_QUALITY.md` / `time_quality_modern.png`; `learn_insert` reaches the static final cost in
69% of pairs with a mean 2.16× fewer post evaluations. Refresh-interval sensitivity
(`--ranker-refresh-min`):

| refresh_min | n200/n300 (4 seeds): cost | time (s) | modern (4 designs × 3 seeds): cost | time (s) |
|---:|---:|---:|---:|---:|
| 1 | 0.759236 | 38.5 | 0.597219 | 68.9 |
| 10 | 0.759236 | 38.3 | 0.597219 | 68.0 |
| 50 | 0.759496 | 37.4 | 0.596994 | 68.0 |
| 100 | 0.759731 | 36.6 | 0.597312 | 63.4 |
| 1000 | 0.760667 | 28.1 | 0.597390 | 56.1 |

On n200/n300, refresh=1000 saves 27% time but loses +0.00143 cost; on modern designs it saves
19% time with only +0.00017 cost. `--ranker-refresh-min auto` therefore uses refresh=1 for
insert-ranked compaction (quality) and 1000 for swap-ranked compaction (budget-saturated large
instances); no separate feature cache was added.

**External SOTA: official-tool results (`results/external_sota_official/`).** The three
tools were built and run from their official sources inside a user-space WSL2 environment
(RTX 4060 Laptop 8 GB, CUDA 11.8, torch 2.0.1+cu118; exact commits, every compatibility
patch and the benchmark conversion are documented in `results/external_sota_official/ENVIRONMENT.md`):
official DREAMPlace (master `4adf954`), RePlAce via OpenROAD `global_placement`
(v2.0-17598) and via the legacy standalone binary (`7c07cff`), and AutoDMP (NVlabs
`866a1cb`, its vendored DREAMPlace fork plus the official MOBOHB tuner). The 11
benchmarks were converted to LEF/DEF and bookshelf with `scripts/official_sota/bench.py`,
which reproduces the repository loader exactly (including its module-name-as-coordinate
quirk, so the external tools see the same cells our scorer sees); conversion correctness
is pinned by an exact wirelength cross-check (`--term-mode fixed`, zero difference on
n100 for both input paths). Every layout is scored by `floorplan.exe --eval-placement`
under the identical cost/legality/feasibility standard; tools optimise their own
objectives and get no share of our budget, so only the score under our standard is
compared and runtime is reported separately. Fixed-outline 11-instance mean cost:

| util | DREAMPlace default | DREAMPlace bins512 | RePlAce (OpenROAD) | RePlAce (standalone) | our static_swap | our learn_insert |
|---|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.4919 | **0.4560** | 0.7079 | 0.5365 | **0.4382** | **0.4178** |
| 0.60 | 0.5321 | **0.4681** | 0.6587 | 0.5287 | **0.4347** | **0.4160** |
| 0.70 | 0.5120 | **0.4781** | 0.6030 | 0.5242 | **0.4332** | **0.4171** |
| 0.80 | 0.5358 | **0.4839** | 0.5792 | 0.4825 | **0.4316** | **0.4110** |

Key readings: (i) current DREAMPlace with a 512×512 density grid (the setting AutoDMP
ships as its base configuration) is a genuinely strong baseline — it beats our
`static_swap` on the three largest GSRC instances (n100/n200/n300) while staying legal in
97–100% of the runs; the tool-default bin heuristic instead degenerates to 2×2 bins on
macro-only designs and its density-weight update diverges (58–82% legal). (ii) RePlAce
diverges outright on ami49 and n300 (`GPL-0305`) and the 2020 standalone binary stalls on
half the instances; its global placements are legalised with the same skyline packer the
analytical study used. (iii) the official AutoDMP fork (2023) diverges on **all** 11
benchmarks under every configuration tested — its base configuration (132 runs), the
official tuner's own search on every design (single-objective BOHB, 5 iterations per
design, plus the README's 20-iteration budget on apte), and NVIDIA's transferred best
configuration — reporting `placement failed` with rsmt = inf; the tuner machinery itself
was validated (evaluations run and log correctly after the compatibility fixes recorded
in ENVIRONMENT.md). Free-outline cost of the same external layouts (alpha = 0.5) is
0.89–1.02 vs 0.7687–0.7700 for our solver. Runtime: external tools need 2 s–16 min per
run (medians: DREAMPlace ~32 s, RePlAce ~3–92 s) vs 4.3 s for `static_swap`.

**External-SOTA-style analytical baselines (`results/external_sota/`) — superseded,
kept for reference.** Before the official-tool runs above were possible, reproducible
analytical reimplementations were built (`replace_style`, `dreamplace_style`,
`autodmp_style`, all with skyline legalization and the exact evaluator). Their fixed
outline means (0.50–0.80: replace_style 0.6053–0.6075, dreamplace_style 0.5460–0.5596,
autodmp_style 0.5158–0.5367) bracket the official results qualitatively but are *not*
official-tool numbers; details in `results/external_sota/REPORT.md`.

**Limitations.** On MCNC/GSRC 11 instances × 50 seeds, `learn_insert` beats `static_swap`
(−0.000577, p = 1.35e-8) and `random_insert` (−0.000251, p = 0.0304); the learned-order gain
over random insert is therefore small but statistically significant at 50 seeds (not at 30
seeds, p = 0.355), and most of the gain still comes from the insert-first + fallback effect.
`learn_insert` vs `hybrid_swap` is not significant at 0.05 (11-instance p = 0.341, modern
p = 0.097). n500/n1000 are synthetic and use a reduced 200k budget as a saturation stress test;
the learned ranker adds wall-clock overhead (roughly 1.3–1.5× on n300, ~1.16× on the modern
group; see the refresh-interval and time-quality analysis in `p1_gaps/time_quality/`); the
modern-design group is a macro-only projection of NanGate45 netlists and is not directly
comparable to full Circuit Training proxy-cost results. Domain adaptation is exploratory only
and is not used in the main results.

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
│   ├─ run_modern_route_b.py   Route B on modern designs: full/reduced budgets + traces
│   ├─ analyze_modern_route_b.py  modern Route B stats, budget saturation, eval-to-target
│   └─ run_modern_domain_adapt.py  leave-one-design-out modern ranker adaptation
├─ results/
│   ├─ main11/                 11-instance main table (20 seeds) + variants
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
│   │                          ariane_x4 large-design tests), logs/, ablations, model files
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
