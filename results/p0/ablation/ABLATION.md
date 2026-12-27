# 组件消融（static SA + 0.4E 压缩预算，11 实例 × 30 种子）

## 总体结果

| 层级 | 平均 cost | 空白率(%) | HPWL | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|---:|
| No compaction | 0.7545 | 6.53 | 359124 | 0.000000 | 0 |
| Swap only | 0.7522 | 6.43 | 353294 | 0.002314 | 39193 |
| Insertion only | 0.7530 | 6.44 | 356673 | 0.001516 | 48699 |
| Orientation only | 0.7545 | 6.53 | 359061 | 0.000036 | 131 |
| Insertion + orientation | 0.7527 | 6.44 | 356079 | 0.001867 | 55609 |
| Full (swap + insert + orient.) | 0.7511 | 6.39 | 351904 | 0.003439 | 56403 |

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
| n50 | 0.7291 | 0.7290 | 0.7286 | 0.7291 | 0.7286 | 0.7286 |
| n100 | 0.7185 | 0.7171 | 0.7174 | 0.7184 | 0.7169 | 0.7160 |
| n200 | 0.6857 | 0.6797 | 0.6841 | 0.6856 | 0.6840 | 0.6792 |
| n300 | 0.6632 | 0.6528 | 0.6607 | 0.6631 | 0.6607 | 0.6528 |

## 配对检验 vs 无压缩（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 137/0 | 9.446e-24 | 5/11 |
| insert-only | -0.00028 | 198/0 | 1.833e-33 | 11/11 |
| rotate-only | +0.00000 | 81/0 | 5.363e-15 | 3/11 |
| insert+rotate | -0.00057 | 212/0 | 1.085e-35 | 11/11 |
| full | -0.00078 | 215/0 | 4.498e-36 | 11/11 |

## 配对检验 vs full（Wilcoxon + Holm）

| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |
|---|---:|---:|---:|---:|
| swap-only | +0.00000 | 0/162 | 1.230e-27 | 9/11 |
| insert-only | +0.00000 | 5/148 | 4.049e-24 | 4/11 |
| rotate-only | +0.00078 | 0/213 | 8.504e-36 | 11/11 |
| insert+rotate | +0.00000 | 10/109 | 5.104e-18 | 3/11 |

## Friedman / Nemenyi（6 个层级）

- Friedman: chi2 = 48.0526, p = 3.465e-09
- Nemenyi CD = 2.2733（k=6, N=11, q=2.8497）

| 排名 | 层级 | 平均秩 | 平均 cost |
|---:|---|---:|---:|
| 1 | Full (swap + insert + orient.) | 1.227 | 0.7511 |
| 2 | Insertion + orientation | 2.227 | 0.7527 |
| 3 | Swap only | 3.273 | 0.7522 |
| 4 | Insertion only | 3.273 | 0.7530 |
| 5 | Orientation only | 5.182 | 0.7545 |
| 6 | No compaction | 5.818 | 0.7545 |

| 显著配对（Nemenyi） | 秩差 |
|---|---:|
| none vs full | 4.59 |
| rotate-only vs full | 3.95 |
| none vs insert+rotate | 3.59 |
| rotate-only vs insert+rotate | 2.95 |
| none vs swap-only | 2.55 |
| none vs insert-only | 2.55 |

## 文件

- `ablation_summary.csv`、`ablation_per_instance.csv`
- `ablation_paired.csv`、`ablation_paired_per_instance.csv`
- `ablation_friedman.csv`、`ablation_nemenyi_pairs.csv`、`ablation_cd.png`

> 说明：所有模式使用相同的 0.4E 后处理预算；`insert+rotate` 为无 swap 的插入+朝向；
> `full` 为 swap + 插入 + 朝向（与 `static_swap` 相同）。
