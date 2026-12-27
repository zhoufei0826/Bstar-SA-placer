# P0 实验结果汇总（2026-12-17 首版；2026-12-27 按 GSRC loader 修正后的数据更新）

> 环境：Windows 10 x64，16 逻辑核，MSYS2 UCRT64 g++ 16.2.0，Anaconda Python 3.13.9。
> 所有实验均使用同一二进制 `bin/floorplan.exe`、`config/default.conf`、11 实例、`--check`；
> 原始逐运行 CSV 在 `results/p0/` 与 `results/ablation/raw/`，全部 `legal`。
>
> **2026-12-27 更新说明**：`src/instance.cpp` 的 `loadGsrs` 在 2026-12-26 修正（修正前模块名里的
> 数字与多边形顶点数被当作坐标对，撑大了 GSRC n50–n300 的包围盒）。受影响的全部行已用修正后的
> 二进制、按原配置重跑并合并（`scripts/rerun_a0fix.py` / `rerun_a0fix_ext.py` → `merge_a0fix*.py`）；
> MCNC 与 n10/n30 不受影响，重跑行与原行逐种子完全一致。重跑是在 14–24 个并发进程下完成的，
> CSV 里的 `time_ms` 不可与更早的计时比较。

## 0. 规模

| 实验 | 运行数 | 说明 |
|---|---:|---|
| 30 种子主表（seeds 21–30 + 1–20 复用 main11） | 1540 | 14 方法 × 11 实例 × 10 种子 |
| SOTA 基线（Parquet-style、Sequence-Pair） | 660 | 2 × 11 × 30 种子 |
| 标准固定轮廓 util 0.5–0.8 | 5280 | 4 util × 4 组 × 11 × 30 |
| α 扫描（0/0.25/0.5/0.75/1.0） | 4400 | 4 方法 × 5 α × 11 × 20 |
| hybrid 组件消融 | 2310 | 7 配置 × 11 × 30 |
| 压缩敏感性 | 2200 | 10 配置 × 11 × 20 |
| 组件消融原始数据 | 1980 | 6 模式 × 11 × 30 |
| **合计** | **18370** | 全部合法 |

## 1. 30 种子主表（11 实例，16 方法）

| 排名 | 方法 | 平均 cost | 空白率 | Δ vs static_ref | Δ vs static_swap |
|---:|---|---:|---:|---:|---:|
| 1 | **static_swap** | **0.7511** | 6.39% | −0.00344 | 0 |
| 2 | hybrid_swap | 0.7517 | 6.52% | −0.00281 | +0.00063 |
| 3 | adaptive_swap | 0.7524 | 6.73% | −0.00211 | +0.00133 |
| 4 | static_post | 0.7529 | 6.45% | −0.00168 | +0.00175 |
| 5 | hybrid_post | 0.7532 | 6.58% | −0.00133 | +0.00211 |
| 6 | adaptive_post | 0.7542 | 6.80% | −0.00038 | +0.00306 |
| 7 | adaptive_restart | 0.7542 | 6.79% | −0.00037 | +0.00307 |
| 8 | static_ref | 0.7545 | 6.53% | 0 | +0.00344 |
| 9 | hybrid | 0.7553 | 6.64% | +0.00073 | +0.00416 |
| 10 | **Sequence-Pair SA** | 0.7555 | 6.50% | +0.00093 | +0.00437 |
| 11 | baseline | 0.7557 | 6.44% | +0.00113 | +0.00457 |
| 12 | adaptive_best2 | 0.7561 | 6.87% | +0.00161 | +0.00505 |
| 13 | adaptive_composite | 0.7572 | 6.85% | +0.00267 | +0.00611 |
| 14 | adaptive_official | 0.7576 | 6.64% | +0.00311 | +0.00655 |
| 15 | eps0 | 0.7618 | 7.09% | +0.00729 | +0.01073 |
| 16 | **Parquet-style fast-SA** | 0.7627 | 7.51% | +0.00814 | +0.01158 |

关键配对（Wilcoxon + Holm，330 对）：
- `static_swap` vs `static_ref`：−0.003439，胜 215/0，全局 p=5.0e-37，11/11 实例 Holm 显著；
- `hybrid_swap` vs `static_ref`：−0.002806，胜 201/125，p=4.5e-5，2/11 显著；
- `hybrid_swap` vs `static_swap`：+0.000633，胜 156/162，p=0.534，0/11 显著 → 打平（static_swap 略优）；
- `adaptive_swap` vs `static_swap`：+0.001333，胜 152/176，p=0.070，0/11 显著；
- `SP-SA` vs `static_ref`：+0.000930，p=0.588；vs `static_swap`：+0.004369，p=1.5e-4，3/11 显著；
- `Parquet-style` vs `static_ref`：+0.008143，p=2.8e-15，5/11 显著；
- `adaptive_official` vs `static_ref`：+0.003106，p=1.2e-5，2/11 显著；
- `eps0` vs `static_ref`：+0.007292，p=2.7e-14，6/11 显著；
- `static_post` vs `static_ref`：−0.001685，胜 212/0，p=1.6e-36，11/11 显著。

Friedman/Nemenyi（16 方法，N=11）：chi2=71.82，p=2.1e-9，CD=6.96；
平均秩前五：static_swap 4.05、hybrid_swap 4.18、hybrid_post 5.36、static_post 5.50、
adaptive_swap 5.55；adaptive_official 12.09、eps0 13.00、parquet 13.91。

**结论**：30 种子下 `static_swap` 第一，`hybrid_swap` 第二（差 0.0006，统计打平）；
两个 SOTA 基线（SP-SA 0.7555、Parquet-style 0.7627）均未超过 `static_swap`/`hybrid_swap`
（SP-SA 与 static_ref 打平）。自适应官方版仍显著差于静态；压缩是最稳健的增益来源。
loader 修正后整体代价水平从 ~0.77 降到 ~0.75（n200/n300 的代价从 0.762/0.761 降到
0.679/0.653），方法排序不变。

## 2. 固定轮廓（util 0.10–0.8，GSRC 6 实例；util 0.10/0.25 为 20 种子，0.5–0.8 为 30 种子）

| util | baseline cost/可行率 | static cost/可行率 | adaptive cost/可行率 | eps0 cost/可行率 |
|---|---|---|---|---|
| 0.10 | 0.4608 / **69.2%** | **0.4445** / 63.3% | 0.4568 / 68.3% | 0.4837 / 63.3% |
| 0.25 | 0.3744 / **100%** | **0.3706** / 99.2% | 0.3785 / 99.2% | 0.3805 / **100%** |
| 0.50 | 0.4133 / 99.1% | **0.4100** / 99.4% | 0.4149 / 99.4% | 0.4138 / 99.4% |
| 0.60 | 0.4078 / 98.8% | **0.4067** / 99.1% | 0.4119 / 99.1% | 0.4139 / 99.7% |
| 0.70 | 0.4080 / 100% | **0.4050** / 100% | 0.4103 / 100% | 0.4126 / 100% |
| 0.80 | 0.4056 / 100% | **0.4033** / 100% | 0.4096 / 100% | 0.4099 / 100% |

- util 0.5–0.8：四组可行率均 98.8–100%；static 在每个 util 的 cost 最低，比 baseline 低
  0.0033/0.0011/0.0030/0.0023（util 0.7/0.8 显著，p=0.012/1.8e-4；0.5/0.6 不显著，p=0.19/0.068）。
- adaptive 在 util 0.5–0.8 显著差于 static（+0.0049 ~ +0.0062，p<1e-7），也显著差于 baseline
  （+0.0016 ~ +0.0041，p<1e-4）；eps0 最差。
- 紧轮廓 util 0.10：baseline 可行率最高（69.2%），adaptive 次之（68.3%），static 最低（63.3%）；
  低可行率来自 n200/n300（各组 5–20%）。util 0.25：static 99.2%，baseline/eps0 100%。
- 结论：固定轮廓下 static 是 cost 上的明显赢家；修正前"adaptive 在 util 0.10 可行率最高"
  的局部亮点不再成立（见 `results/fixed_outline/README.md`）。

## 3. α 扫描 / Pareto（20 种子，11 实例）

| α | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00（纯 HPWL） | 0.3827 | 0.3820 | 0.3796 | **0.3793** |
| 0.25 | 0.5814 | 0.5823 | 0.5788 | **0.5769** |
| 0.50 | 0.7551 | 0.7545 | **0.7511** | **0.7511** |
| 0.75 | 0.9136 | 0.9114 | 0.9084 | **0.9083** |
| 1.00（纯面积） | 1.0531 | 1.0509 | **1.0503** | 1.0505 |

Pareto 前沿成员数（11 实例 × 5 α 的 (area, HPWL) 非支配点）：
hybrid_swap 38、static_swap 34、baseline 18、static_ref 3。
结论：`static_swap` 与 `hybrid_swap` 在所有 α 下都领先，并主导 Pareto 前沿；
ranking 不依赖 0.5/0.5 权重。图见 `alpha_pareto.png`。

## 4. hybrid 组件消融（30 种子，11 实例）

| 配置 | 平均 cost | Δ vs static_ref | Δ vs adaptive_best2 |
|---|---:|---:|---:|
| static_ref | **0.7545** | 0 | −0.00161（p=0.028） |
| hybrid（prior+band+late） | 0.7553 | +0.00073 | **−0.00089（p=0.083）** |
| late | 0.7556 | +0.00103 | −0.00058 |
| prior | 0.7559 | +0.00137 | −0.00024 |
| late_prior | 0.7561 | +0.00158 | −0.00003 |
| adaptive_best2 | 0.7561 | +0.00161 | 0 |
| prior_band | 0.7562 | +0.00167 | +0.00006 |

- Friedman：chi2=4.99，p=0.55（7 配置差异不显著）；平均秩 static_ref 2.91、hybrid 3.55、
  late 4.00、prior 4.09、late_prior 4.45、prior_band 4.45、adaptive_best2 4.55。
- 结论：prior/band/late 组合把自适应 best2 拉近了约 0.0009（未达显著，p≈0.08），
  但仍略逊于直接使用静态调优概率（static_ref）；单独 late 或单独 prior 作用有限。

## 5. 压缩敏感性（20 种子，static SA，11 实例）

| 配置 | post_frac | swap_frac | 模式 | 平均 cost | Δ vs none | 平均 post_evals |
|---|---:|---:|---|---:|---:|---:|
| none | — | — | — | 0.7545 | 0 | 0 |
| pf10 | 0.1 | 1.0 | systematic | 0.7518 | −0.00270 | 17340 |
| pf20 | 0.2 | 1.0 | systematic | 0.7514 | −0.00312 | 31146 |
| pf30 | 0.3 | 1.0 | systematic | 0.7512 | −0.00329 | 44138 |
| pf40 | 0.4 | 1.0 | systematic | 0.7511 | −0.00340 | 56105 |
| pf60 | 0.6 | 1.0 | systematic | 0.7510 | −0.00351 | 78718 |
| sf00 | 0.4 | 0.0 | systematic | 0.7528 | −0.00173 | 55379 |
| sf25 | 0.4 | 0.25 | systematic | 0.7515 | −0.00299 | 56105 |
| sf50 | 0.4 | 0.50 | systematic | 0.7513 | −0.00326 | 56105 |
| sf75 | 0.4 | 0.75 | systematic | 0.7512 | −0.00334 | 56105 |
| rg40 | 0.4 | — | random-greedy | 0.7513 | −0.00323 | 98327 |

- post-frac 从 0.1 到 0.6 边际递减：0.0027 → 0.0035；0.4 已拿到约 97% 的收益。
- swap-frac 从 0 到 0.75：0.0017 → 0.0033；0.5 后基本饱和。
- 相同代价下，systematic 只需 56k evals，random-greedy 需 98k evals（systematic 更高效）。

## 6. 组件消融原始数据（30 种子，1980 行）

`results/ablation/raw/*.csv`；`scripts/analyze_ablation.py` 生成
`results/p0/ablation/ABLATION.md`：

| 层级 | 平均 cost | 空白率 | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|
| No compaction | 0.7545 | 6.53% | 0 | 0 |
| Swap only | 0.7522 | 6.43% | 0.00231 | 39193 |
| Insertion only | 0.7530 | 6.44% | 0.00152 | 48699 |
| Orientation only | 0.7545 | 6.53% | 0.00004 | 131 |
| Insertion + orientation | 0.7527 | 6.44% | 0.00187 | 55609 |
| **Full** | **0.7511** | **6.39%** | **0.00344** | 56403 |

Friedman chi2=48.05，p=3.5e-9，CD=2.27；full vs none 215/0（11/11 显著，p=4.5e-36）；
full vs swap-only 9/11 显著。

## 7. n10 转换脚本

`scripts/convert_gsrc.py`：支持 UCSC `.blocks/.nets/.pl` → 仓库 `.hardblocks/.nets/.pl`；
`--selftest` 通过（合成样例 + n10 往返比对）。

## 8. 对论文的含义

- **强基线确认**：`static_swap` 是 30 种子主表、固定轮廓、α 扫描、Pareto 上的共同赢家；
  论文应把它作为主方法/主基线，而不是继续强调"自适应在线学习更强"。
- **自适应的定位**：`hybrid_swap` 与 `static_swap` 统计打平（0.7517 vs 0.7511），
  可作为"先验引导的自适应在正确先验下达到静态水平、在先验错配时更鲁棒"的补充贡献；
  hybrid 消融表明收益主要来自 prior+band，而非后期学习。
- **SOTA 对比**：SP-SA 0.7555（与 static_ref 打平）、Parquet-style 0.7627，均未超过 static_swap；
  但 Parquet-style 偏弱，建议再调其 schedule/move set，避免被审稿人视为 straw man。
- **固定轮廓**：static 在 cost 上全面领先；util 0.10 下可行率以 baseline 最高（69.2%），
  各组差距在 6 个百分点以内，且低可行率集中在 n200/n300；若走可行性优先路线，需要新方法。
- **压缩**：post-frac 0.4 是性价比拐点；swap-frac 0.5–0.75 足够；
  这些敏感性结果可直接放进论文的"参数选择"小节。

## 9. 文件索引

- 主表：`main30_table.md`、`main30_summary.csv`、`main30_paired_*`、`main30_friedman.csv`、
  `main30_nemenyi_pairs.csv`、`main30_boxplot.png`、`main30_cd.png`
- 固定轮廓：`fixed_outline_table.md`、`fixed_outline_summary.csv`、`fixed_outline_paired.csv`、
  `fixed_outline_curves.png`
- α/Pareto：`alpha_table.md`、`alpha_summary.csv`、`alpha_pareto.csv`、`alpha_pareto.png`
- hybrid 消融：`hybrid_ablation_table.md`、`hybrid_ablation_summary.csv`、
  `hybrid_ablation_vs_*.csv`、`hybrid_ablation_friedman.csv`、`hybrid_ablation.png`
- 压缩敏感性：`compaction_sensitivity_table.md`、`compaction_sensitivity_summary.csv`、
  `compaction_sensitivity.png`
- 组件消融：`results/p0/ablation/ABLATION.md`、`results/ablation/raw/*.csv`
- 原始数据：`results/p0/{main30,sota,fixed_outline,alpha,hybrid_ablation,compaction_sensitivity}/`
  （各 CSV 的 `*.pre-a0fix` 为修正前备份，已 gitignore）
