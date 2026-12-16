# 统计检验（11 实例主表，15 个方法）

- Friedman 检验：chi2 = 57.0416, p = 3.847e-07
- Nemenyi 临界差 CD = 6.4668（k=15, N=11, alpha=0.05, q=3.3912）

## Friedman 平均秩（越小越好）

| 排名 | 方法 | 平均秩 | 平均 cost |
|---:|---|---:|---:|
| 1 | Static + swap | 4.136 | 0.7695 |
| 2 | Hybrid + swap | 4.273 | 0.7693 |
| 3 | Hybrid + insertion | 5.545 | 0.7714 |
| 4 | Adaptive + swap | 5.955 | 0.7704 |
| 5 | Static + insertion | 6.045 | 0.7717 |
| 6 | Hybrid + composite + comp. | 6.091 | 0.7719 |
| 7 | Baseline SA | 7.273 | 0.7747 |
| 8 | Adaptive + insertion | 7.682 | 0.7730 |
| 9 | Static-tuned SA | 8.545 | 0.7737 |
| 10 | Hybrid adaptive | 8.818 | 0.7742 |
| 11 | Adaptive + restart | 9.273 | 0.7734 |
| 12 | Adaptive best2 | 10.727 | 0.7754 |
| 13 | Adaptive (official) | 11.273 | 0.7779 |
| 14 | Adaptive + composite | 11.545 | 0.7769 |
| 15 | Ablation (eps=0) | 12.818 | 0.7825 |

## 关键配对：Wilcoxon + Holm

| 配对（A vs B，负值=A 更好） | 中位相对差 | A 胜/负 | 全局 p（Holm） | 显著实例（Holm） |
|---|---:|---:|---:|---:|
| hybrid_swap vs static_swap | -0.00000 | 108/104 | 1.000e+00 | 0/11 |
| static_swap vs static_ref | -0.00090 | 143/0 | 3.412e-23 | 11/11 |
| static_post vs static_ref | -0.00061 | 139/0 | 1.536e-22 | 8/11 |
| adaptive_official vs static_ref | +0.00698 | 78/141 | 7.095e-03 | 3/11 |
| adaptive_hybrid vs static_ref | +0.00063 | 100/115 | 1.000e+00 | 0/11 |
| adaptive_best2 vs static_ref | +0.00185 | 90/129 | 9.539e-01 | 0/11 |
| adaptive_swap vs static_ref | -0.00309 | 129/90 | 9.539e-01 | 2/11 |
| hybrid_swap vs static_ref | -0.00512 | 132/85 | 4.222e-03 | 2/11 |
| eps0 vs static_ref | +0.01304 | 62/156 | 1.202e-08 | 3/11 |

## 聚焦 8 方法（更小 CD，更易区分）

- Friedman: chi2 = 25.6414, p = 5.836e-04
- Nemenyi CD = 3.1656（k=8, N=11, q=3.0309）

| 排名 | 方法 | 平均秩 | 平均 cost |
|---:|---|---:|---:|
| 1 | Static + swap | 2.409 | 0.7695 |
| 2 | Hybrid + swap | 2.909 | 0.7693 |
| 3 | Static + insertion | 3.591 | 0.7717 |
| 4 | Baseline SA | 4.364 | 0.7747 |
| 5 | Static-tuned SA | 5.273 | 0.7737 |
| 6 | Hybrid adaptive | 5.364 | 0.7742 |
| 7 | Adaptive best2 | 5.818 | 0.7754 |
| 8 | Adaptive (official) | 6.273 | 0.7779 |

| 显著配对（Nemenyi） | 秩差 |
|---|---:|
| static_swap vs adaptive_official | 3.86 |
| static_swap vs adaptive_best2 | 3.41 |
| adaptive_official vs hybrid_swap | 3.36 |

## 文件

- `statistics_friedman.csv`：平均秩与平均 cost；
- `statistics_nemenyi_pairs.csv`：Nemenyi 两两秩差与显著性；
- `statistics_wilcoxon_pairs.csv`：105 个方法对的全局 Wilcoxon + Holm；
- `statistics_wilcoxon_per_instance.csv`：逐实例 Wilcoxon p 值与 Holm 校正；
- `friedman_nemenyi_cd.png`：15 方法平均秩/CD 图；
- `statistics_friedman_focused.csv`、`statistics_nemenyi_pairs_focused.csv`、
  `friedman_nemenyi_cd_focused.png`：聚焦 8 方法的 Friedman/Nemenyi 结果。

> 说明：Wilcoxon 在实例内按种子配对（20 对），每个方法对的 11 个实例 p 值做 Holm 校正；
> 全局 p 值基于 220 个逐种子相对差（(A−B)/B），并在 105 个方法对上做 Holm 校正。
