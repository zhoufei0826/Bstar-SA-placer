# 固定轮廓实验结果（GSRC 6 实例 × util 0.10/0.25 × 4 组 × 20 种子）

## 实验设置

- 实例：GSRC `n10/n30/n50/n100/n200/n300`，共 6 个；
- 轮廓利用率：`--outline-util 0.10` 与 `0.25`（outline side = sqrt((1+u)·Σ模块面积)）；
- 四组：`baseline`、`static`（0.20/0.60/0.20）、`adaptive`（默认 reward=call）、`eps0`；
- 种子 1–20；共 6×2×4×20 = **960 次**，全部 `--check`；
- 固定轮廓代价：`HPWL/HPWL0 + 10·(overflow_x + overflow_y)`，其中
  `overflow_x = max(0, W − side)/side`，`overflow_y` 同理；
- 可行率：`W ≤ side` 且 `H ≤ side` 的运行比例。

## 总体结果

| util | 算法 | 平均 cost | 平均空白率 | 可行率 | 平均溢出 |
|---|---|---:|---:|---:|---:|
| 0.10 | baseline | 0.7633 | 10.82% | 61.7% | 0.0297 |
| 0.10 | static | 0.7217 | 10.59% | 60.0% | 0.0262 |
| 0.10 | adaptive | 0.7453 | 10.69% | 63.3% | 0.0281 |
| 0.10 | eps0 | 0.7667 | 10.84% | 59.2% | 0.0291 |
| 0.25 | baseline | 0.4335 | 16.41% | 95.0% | 0.0004 |
| 0.25 | static | 0.4260 | 16.20% | 99.2% | 0.0000 |
| 0.25 | adaptive | 0.4357 | 16.03% | 95.8% | 0.0002 |
| 0.25 | eps0 | 0.4365 | 16.50% | 97.5% | 0.0001 |

## 文件

- `raw/fixed_outline_u10_runs.csv`、`raw/fixed_outline_u25_runs.csv`：960 行原始结果；
- `summary/fixed_outline_summary.md`：逐实例 × 算法明细、配对检验；
- `summary/fixed_outline_summary.csv`：汇总表。

> 说明：固定轮廓代价与自由轮廓代价不可直接比较（目标函数不同）；
> 同 util 内可比较 cost，跨 util 主要看可行率/溢出/空白率。
