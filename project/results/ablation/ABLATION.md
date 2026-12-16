# 组件消融（static SA + 0.4E 压缩预算，11 实例 × 20 种子）

## 总体结果

| 层级 | 平均 cost | 空白率(%) | HPWL | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|---:|
| No compaction | 0.7737 | 7.26 | 473053 | 0.000000 | 0 |
| Swap only | 0.7705 | 7.09 | 462908 | 0.003295 | 38901 |
| Insertion only | 0.7714 | 7.11 | 466486 | 0.002395 | 49040 |
| Orientation only | 0.7737 | 7.26 | 472971 | 0.000022 | 127 |
| Insertion + orientation | 0.7711 | 7.09 | 466321 | 0.002695 | 55243 |
| Full (swap + insert + orient.) | 0.7695 | 7.03 | 461471 | 0.004288 | 56394 |

## 逐实例平均 cost

| 实例 | No compaction | Swap only | Insertion only | Orientation only | Insertion + orientation | Full (swap + insert + orient.) |
|---|---|---|---|---|---|---|
| apte | 0.8226 | 0.8204 | 0.8205 | 0.8226 | 0.8201 | 0.8196 |
| xerox | 0.8259 | 0.8235 | 0.8232 | 0.8259 | 0.8231 | 0.8222 |
| hp | 0.8000 | 0.7978 | 0.7958 | 0.8000 | 0.7956 | 0.7940 |
| ami33 | 0.7720 | 0.7716 | 0.7715 | 0.7720 | 0.7708 | 0.7708 |
| ami49 | 0.6852 | 0.6852 | 0.6847 | 0.6852 | 0.6844 | 0.6844 |
| n10 | 0.8130 | 0.8110 | 0.8122 | 0.8130 | 0.8122 | 0.8105 |
| n30 | 0.7846 | 0.7844 | 0.7843 | 0.7846 | 0.7843 | 0.7842 |
| n50 | 0.7357 | 0.7356 | 0.7354 | 0.7357 | 0.7351 | 0.7351 |
| n100 | 0.7210 | 0.7200 | 0.7204 | 0.7210 | 0.7195 | 0.7190 |
| n200 | 0.7721 | 0.7639 | 0.7671 | 0.7721 | 0.7658 | 0.7627 |
| n300 | 0.7790 | 0.7615 | 0.7698 | 0.7789 | 0.7706 | 0.7615 |

## 配对检验 vs 无压缩（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 97/0 | 4.872e-17 | 3/11 |
| insert-only | -0.00027 | 127/0 | 8.337e-22 | 6/11 |
| rotate-only | +0.00000 | 50/0 | 7.557e-10 | 2/11 |
| insert+rotate | -0.00061 | 139/0 | 1.034e-23 | 8/11 |
| full | -0.00090 | 143/0 | 2.925e-24 | 11/11 |

## 配对检验 vs full（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 0/107 | 1.366e-18 | 4/11 |
| insert-only | +0.00000 | 4/101 | 6.246e-17 | 3/11 |
| rotate-only | +0.00090 | 0/141 | 5.542e-24 | 9/11 |
| insert+rotate | +0.00000 | 15/66 | 6.633e-10 | 2/11 |

## Friedman / Nemenyi（6 个层级）

- Friedman: chi2 = 48.8451, p = 2.387e-09
- Nemenyi CD = 2.2733（k=6, N=11, q=2.8497）

| 排名 | 层级 | 平均秩 | 平均 cost |
|---:|---|---:|---:|
| 1 | Full (swap + insert + orient.) | 1.136 | 0.7695 |
| 2 | Insertion + orientation | 2.273 | 0.7711 |
| 3 | Swap only | 3.273 | 0.7705 |
| 4 | Insertion only | 3.318 | 0.7714 |
| 5 | Orientation only | 5.182 | 0.7737 |
| 6 | No compaction | 5.818 | 0.7737 |

| 显著配对（Nemenyi） | 秩差 |
|---|---:|
| none vs full | 4.68 |
| rotate-only vs full | 4.05 |
| none vs insert+rotate | 3.55 |
| rotate-only vs insert+rotate | 2.91 |
| none vs swap-only | 2.55 |
| none vs insert-only | 2.50 |

## 文件

- `ablation_summary.csv`、`ablation_per_instance.csv`
- `ablation_paired.csv`、`ablation_paired_per_instance.csv`
- `ablation_friedman.csv`、`ablation_nemenyi_pairs.csv`、`ablation_cd.png`

> 说明：所有模式使用相同的 0.4E 后处理预算；`insert+rotate` 为无 swap 的插入+朝向；
> `full` 为 swap + 插入 + 朝向（与 `static_swap` 相同）。
