# P0 实验结果汇总（2026-12-17）

> 环境：Windows 10 x64，16 逻辑核，MSYS2 UCRT64 g++ 16.2.0，Anaconda Python 3.13.9。
> 所有新实验均使用同一二进制 `bin/floorplan.exe`、`config/default.conf`、11 实例、`--check`；
> 原始逐运行 CSV 在 `results/p0/` 与 `results/ablation/raw/`，全部 `legal`。

## 0. 规模

| 实验 | 运行数 | 说明 |
|---|---:|---|
| 30 种子主表（seeds 21–30 新跑 + 1–20 复用 main11） | 1540 新跑 | 14 方法 × 11 实例 × 10 种子 |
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
| 1 | **static_swap** | **0.7693** | 7.04% | −0.00439 | 0 |
| 2 | hybrid_swap | 0.7700 | 7.23% | −0.00370 | +0.00069 |
| 3 | adaptive_swap | 0.7706 | 7.41% | −0.00311 | +0.00128 |
| 4 | static_post | 0.7715 | 7.16% | −0.00220 | +0.00220 |
| 5 | hybrid_post | 0.7720 | 7.34% | −0.00170 | +0.00269 |
| 6 | adaptive_post | 0.7731 | 7.55% | −0.00058 | +0.00381 |
| 7 | adaptive_restart | 0.7736 | 7.53% | −0.00008 | +0.00432 |
| 8 | static_ref | 0.7737 | 7.27% | 0 | +0.00439 |
| 9 | hybrid | 0.7745 | 7.42% | +0.00083 | +0.00522 |
| 10 | baseline | 0.7752 | 7.30% | +0.00148 | +0.00587 |
| 11 | adaptive_best2 | 0.7757 | 7.66% | +0.00198 | +0.00637 |
| 12 | **Sequence-Pair SA** | 0.7762 | 7.28% | +0.00251 | +0.00690 |
| 13 | adaptive_composite | 0.7773 | 7.67% | +0.00359 | +0.00798 |
| 14 | adaptive_official | 0.7779 | 7.50% | +0.00424 | +0.00863 |
| 15 | **Parquet-style fast-SA** | 0.7827 | 8.43% | +0.00897 | +0.01336 |
| 16 | eps0 | 0.7827 | 7.95% | +0.00902 | +0.01341 |

关键配对（Wilcoxon + Holm，330 对）：
- `static_swap` vs `static_ref`：−0.004391，胜 215/0，全局 p=5.0e-37，11/11 实例 Holm 显著；
- `hybrid_swap` vs `static_ref`：−0.003697，胜 197/129，p=2.8e-5，2/11 显著；
- `hybrid_swap` vs `static_swap`：+0.000695，胜 155/163，p=0.413，0/11 显著 → 打平（static_swap 略优）；
- `adaptive_swap` vs `static_swap`：+0.001282，p=0.093，0/11 显著；
- `SP-SA` vs `static_ref`：+0.002505，p=0.221；vs `static_swap`：+0.006897，p=2.8e-6；
- `Parquet-style` vs `static_ref`：+0.008973，p=2.9e-14，4/11 显著；
- `adaptive_official` vs `static_ref`：+0.004243，p=2.4e-7，3/11 显著；
- `eps0` vs `static_ref`：+0.009019，p=5.3e-16，6/11 显著；
- `static_post` vs `static_ref`：−0.002196，211/0，p=2.3e-36，11/11 显著。

Friedman/Nemenyi（16 方法，N=11）：chi2=69.19，p=6.2e-9，CD=6.96；
平均秩前五：static_swap 3.68、hybrid_swap 4.55、static_post 5.05、adaptive_swap 5.55、
hybrid_post 5.64；adaptive_official 12.0、eps0 13.09、parquet 13.82。

**结论**：30 种子下 `static_swap` 是第一，`hybrid_swap` 第二（差 0.0007，统计打平）；
两个 SOTA 基线（SP-SA 0.7762、Parquet-style 0.7827）均未超过 `static_swap`/`hybrid_swap`。
自适应官方版仍显著差于静态；压缩是最稳健的增益来源。

## 2. 固定轮廓（util 0.10–0.8，GSRC 6 实例，30 种子）

| util | baseline cost/可行率 | static cost/可行率 | adaptive cost/可行率 | eps0 cost/可行率 |
|---|---|---|---|---|
| 0.10 | 0.7633 / 61.7% | **0.7217** / 60.0% | 0.7453 / **63.3%** | 0.7667 / 59.2% |
| 0.25 | 0.4335 / 95.0% | **0.4260** / **99.2%** | 0.4357 / 95.8% | 0.4365 / 97.5% |
| 0.50 | 0.4423 / 99.1% | **0.4382** / 99.4% | 0.4440 / 99.4% | 0.4434 / 99.4% |
| 0.60 | 0.4363 / 98.8% | **0.4347** / 99.1% | 0.4409 / 99.1% | 0.4434 / 99.7% |
| 0.70 | 0.4364 / 100% | **0.4332** / 100% | 0.4392 / 100% | 0.4417 / 100% |
| 0.80 | 0.4341 / 100% | **0.4316** / 100% | 0.4381 / 100% | 0.4391 / 100% |

- util 0.5–0.8：四组可行率均 98.8–100%；static 在每个 util 的 cost 最低，
  且显著优于 baseline（util 0.5 −0.0041、0.6 −0.0016、0.7 −0.0031、0.8 −0.0024，p<0.05）。
- adaptive 在 util 0.5–0.8 显著差于 static（+0.0058 ~ +0.0065，p<1e-8），
  且略差于 baseline（+0.0017 ~ +0.0046）；eps0 最差。
- 紧轮廓 util 0.10：adaptive 可行率 63.3% 仍最高（static 60.0%）；util 0.25：static 99.2% 最高。
- 结论：固定轮廓下 static 是明显赢家；adaptive 仅在 util=0.10 可行率上有局部亮点。

## 3. α 扫描 / Pareto（20 种子，11 实例）

| α | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00（纯 HPWL） | 0.4078 | 0.4066 | **0.4037** | 0.4038 |
| 0.25 | 0.6039 | 0.6044 | 0.6000 | **0.5987** |
| 0.50 | 0.7747 | 0.7737 | 0.7695 | **0.7693** |
| 0.75 | 0.9286 | 0.9263 | 0.9217 | **0.9212** |
| 1.00（纯面积） | 1.0626 | 1.0590 | 1.0581 | **1.0573** |

Pareto 前沿成员数（11 实例 × 5 α 的 (area, HPWL) 非支配点）：
hybrid_swap 35、static_swap 35、baseline 20、static_ref 4。
结论：`static_swap` 与 `hybrid_swap` 在所有 α 下都领先，且主导 Pareto 前沿；
ranking 不依赖 0.5/0.5 权重。图见 `alpha_pareto.png`。

## 4. hybrid 组件消融（30 种子，11 实例）

| 配置 | 平均 cost | Δ vs static_ref | Δ vs adaptive_best2 |
|---|---:|---:|---:|
| static_ref | **0.7737** | 0 | −0.00198（p=0.010） |
| hybrid（prior+band+late） | 0.7745 | +0.00083 | **−0.00115（p=0.087）** |
| prior_band | 0.7747 | +0.00099 | −0.00099（p=0.088） |
| late | 0.7753 | +0.00157 | −0.00041 |
| late_prior | 0.7753 | +0.00162 | −0.00036 |
| prior | 0.7755 | +0.00183 | −0.00015 |
| adaptive_best2 | 0.7757 | +0.00198 | 0 |

- Friedman：chi2=7.83，p=0.25（7 配置差异不显著）；平均秩 static_ref 2.64、
  prior_band 3.45、hybrid 3.91、…、adaptive_best2 4.82。
- 结论：prior/band/late 组合把自适应 best2 拉近了约 0.0012（接近显著，p≈0.09），
  但仍略逊于直接使用静态调优概率（static_ref）；收益主要来自 prior+band，
  单独 late 或单独 prior 作用有限。

## 5. 压缩敏感性（20 种子，static SA，11 实例）

| 配置 | post_frac | swap_frac | 模式 | 平均 cost | Δ vs none | 平均 post_evals |
|---|---:|---:|---|---:|---:|---:|
| none | — | — | — | 0.7737 | 0 | 0 |
| pf10 | 0.1 | 1.0 | systematic | 0.7705 | −0.00321 | 17351 |
| pf20 | 0.2 | 1.0 | systematic | 0.7700 | −0.00380 | 31126 |
| pf30 | 0.3 | 1.0 | systematic | 0.7696 | −0.00413 | 44270 |
| pf40 | 0.4 | 1.0 | systematic | 0.7695 | −0.00429 | 56394 |
| pf60 | 0.6 | 1.0 | systematic | 0.7691 | −0.00460 | 78933 |
| sf00 | 0.4 | 0.0 | systematic | 0.7711 | −0.00269 | 55243 |
| sf25 | 0.4 | 0.25 | systematic | 0.7698 | −0.00400 | 56394 |
| sf50 | 0.4 | 0.50 | systematic | 0.7695 | −0.00422 | 56394 |
| sf75 | 0.4 | 0.75 | systematic | 0.7694 | −0.00430 | 56394 |
| rg40 | 0.4 | — | random-greedy | 0.7695 | −0.00429 | 98327 |

- post-frac 从 0.1 到 0.6 边际递减：0.0032 → 0.0046；0.4 已拿到约 93% 的收益。
- swap-frac 从 0 到 0.75：0.0027 → 0.0043；0.5 后基本饱和。
- 相同代价下，systematic 只需 56k evals，random-greedy 需 98k evals（systematic 更高效）。

## 6. 组件消融原始数据（30 种子，1980 行）

`results/ablation/raw/*.csv` 已补齐；`scripts/analyze_ablation.py` 重新生成
`results/p0/ablation/ABLATION.md`：

| 层级 | 平均 cost | 空白率 | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|
| No compaction | 0.7737 | 7.27% | 0 | 0 |
| Swap only | 0.7705 | 7.09% | 0.00320 | 38459 |
| Insertion only | 0.7713 | 7.12% | 0.00245 | 49219 |
| Orientation only | 0.7737 | 7.26% | 0.00003 | 131 |
| Insertion + orientation | 0.7709 | 7.12% | 0.00282 | 55533 |
| **Full** | **0.7693** | **7.04%** | **0.00439** | 56265 |

Friedman chi2=49.25，p=2.0e-9，CD=2.27；full 平均秩 1.14，第一；
full vs none 143/0（11/11 显著，p=2.3e-24）；full vs swap-only 9/11 显著（swap-only 0/162 胜）。

## 7. n10 转换脚本

`scripts/convert_gsrc.py`：支持 UCSC `.blocks/.nets/.pl` → 仓库 `.hardblocks/.nets/.pl`；
`--selftest` 通过（合成样例 + n10 往返比对）。

## 8. 对论文的含义

- **强基线确认**：`static_swap` 是 30 种子主表、固定轮廓、α 扫描、Pareto 上的共同赢家；
  论文应把它作为主方法/主基线，而不是继续强调“自适应在线学习更强”。
- **自适应的定位**：`hybrid_swap` 与 `static_swap` 统计打平（0.7700 vs 0.7693），
  可作为“先验引导的自适应在正确先验下达到静态水平、在先验错配时更鲁棒”的补充贡献；
  hybrid 消融表明收益主要来自 prior+band，而非后期学习。
- **SOTA 对比**：SP-SA 0.7762、Parquet-style 0.7827，均未超过 static_swap；
  但 Parquet-style 偏弱，P1 阶段建议再调其 schedule/move set，避免被审稿人视为 straw man。
- **固定轮廓**：static 在 util 0.5–0.8 全面领先；adaptive 仅 util 0.10 可行率 63.3% 是局部亮点，
  P1 若走路线 C（可行性优先），需新方法才能形成卖点。
- **压缩**：post-frac 0.4 是性价比拐点；swap-frac 0.5–0.75 足够；
  这些敏感性结果可直接放进论文的“参数选择”小节。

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
