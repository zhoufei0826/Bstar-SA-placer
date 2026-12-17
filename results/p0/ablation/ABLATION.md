# 组件消融（static SA + 0.4E 压缩预算，11 实例 × 30 种子）

## 总体结果

| 层级 | 平均 cost | 空白率(%) | HPWL | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|---:|
| No compaction | 0.7737 | 7.27 | 474223 | 0.000000 | 0 |
| Swap only | 0.7705 | 7.09 | 464219 | 0.003196 | 38459 |
| Insertion only | 0.7713 | 7.12 | 467844 | 0.002451 | 49219 |
| Orientation only | 0.7737 | 7.26 | 474132 | 0.000034 | 131 |
| Insertion + orientation | 0.7709 | 7.12 | 467360 | 0.002823 | 55533 |
| Full (swap + insert + orient.) | 0.7693 | 7.04 | 462453 | 0.004391 | 56265 |

## 逐实例平均 cost

| 实例 | No compaction | Swap only | Insertion only | Orientation only | Insertion + orientation | Full (swap + insert + orient.) |
|---|---|---|---|---|---|---|
| apte | 0.8249 | 0.8227 | 0.8228 | 0.8249 | 0.8223 | 0.8218 |
| xerox | 0.8283 | 0.8264 | 0.8262 | 0.8280 | 0.8259 | 0.8251 |
| hp | 0.8001 | 0.7984 | 0.7948 | 0.8001 | 0.7935 | 0.7924 |
| ami33 | 0.7706 | 0.7703 | 0.7702 | 0.7705 | 0.7697 | 0.7697 |
| ami49 | 0.6856 | 0.6856 | 0.6852 | 0.6856 | 0.6847 | 0.6847 |
| n10 | 0.8105 | 0.8090 | 0.8099 | 0.8105 | 0.8098 | 0.8085 |
| n30 | 0.7836 | 0.7834 | 0.7833 | 0.7836 | 0.7833 | 0.7833 |
| n50 | 0.7338 | 0.7338 | 0.7336 | 0.7338 | 0.7334 | 0.7334 |
| n100 | 0.7218 | 0.7207 | 0.7211 | 0.7218 | 0.7202 | 0.7198 |
| n200 | 0.7717 | 0.7633 | 0.7662 | 0.7717 | 0.7653 | 0.7617 |
| n300 | 0.7799 | 0.7620 | 0.7705 | 0.7798 | 0.7716 | 0.7620 |

## 配对检验 vs 无压缩（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 141/0 | 2.078e-24 | 5/11 |
| insert-only | -0.00025 | 195/0 | 5.689e-33 | 11/11 |
| rotate-only | +0.00000 | 76/0 | 3.606e-14 | 3/11 |
| insert+rotate | -0.00051 | 211/0 | 1.583e-35 | 11/11 |
| full | -0.00082 | 215/0 | 4.498e-36 | 11/11 |

## 配对检验 vs full（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 0/162 | 1.230e-27 | 9/11 |
| insert-only | +0.00000 | 6/147 | 1.726e-24 | 4/11 |
| rotate-only | +0.00082 | 0/213 | 8.504e-36 | 11/11 |
| insert+rotate | +0.00000 | 19/97 | 1.805e-14 | 2/11 |

## Friedman / Nemenyi（6 个层级）

- Friedman: chi2 = 49.2480, p = 1.975e-09
- Nemenyi CD = 2.2733（k=6, N=11, q=2.8497）

| 排名 | 层级 | 平均秩 | 平均 cost |
|---:|---|---:|---:|
| 1 | Full (swap + insert + orient.) | 1.136 | 0.7693 |
| 2 | Insertion + orientation | 2.227 | 0.7709 |
| 3 | Swap only | 3.273 | 0.7705 |
| 4 | Insertion only | 3.364 | 0.7713 |
| 5 | Orientation only | 5.227 | 0.7737 |
| 6 | No compaction | 5.773 | 0.7737 |

| 显著配对（Nemenyi） | 秩差 |
|---|---:|
| none vs full | 4.64 |
| rotate-only vs full | 4.09 |
| none vs insert+rotate | 3.55 |
| rotate-only vs insert+rotate | 3.00 |
| none vs swap-only | 2.50 |
| none vs insert-only | 2.41 |

## 文件

- `ablation_summary.csv`、`ablation_per_instance.csv`
- `ablation_paired.csv`、`ablation_paired_per_instance.csv`
- `ablation_friedman.csv`、`ablation_nemenyi_pairs.csv`、`ablation_cd.png`

> 说明：所有模式使用相同的 0.4E 后处理预算；`insert+rotate` 为无 swap 的插入+朝向；
> `full` 为 swap + 插入 + 朝向（与 `static_swap` 相同）。
