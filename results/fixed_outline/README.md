# 固定轮廓实验结果（GSRC 6 实例 × util 0.10/0.25 × 4 组 × 20 种子）

> 2026-12-27 更新：GSRC n50–n300 的全部行已按 `loadGsrs` 修正（2026-12-26）用修正后的二进制
> 重跑并合并（`scripts/run_a0fix_batch3b.sh` 第 2 步 → `scripts/merge_a0fix_batch3.py`）。
> 修正前模块名数字与顶点数被当作坐标对、撑大了 n50–n300 的包围盒，使紧轮廓问题被人为变难
> （util 0.10 的平均代价从 0.72–0.77 降到 0.44–0.48，可行率从 ~60% 升到 63–69%）。
> n10/n30 不受影响（重跑行与原行逐种子一致，未替换）。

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
| 0.10 | baseline | 0.4608 | 8.84% | **69.2%** | 0.0050 |
| 0.10 | static | **0.4445** | 8.76% | 63.3% | 0.0038 |
| 0.10 | adaptive | 0.4568 | 8.76% | 68.3% | 0.0046 |
| 0.10 | eps0 | 0.4837 | 9.03% | 63.3% | 0.0066 |
| 0.25 | baseline | 0.3744 | 16.30% | **100.0%** | 0.0000 |
| 0.25 | static | **0.3706** | 16.18% | 99.2% | 0.0000 |
| 0.25 | adaptive | 0.3785 | 16.06% | 99.2% | 0.0000 |
| 0.25 | eps0 | 0.3805 | 16.21% | **100.0%** | 0.0000 |

- util 0.10（紧轮廓）：static 的 cost 最低（比 baseline 低 0.0163，配对 Wilcoxon p = 0.005），
  但可行率最低（63.3%）；baseline 可行率最高（69.2%），adaptive 次之（68.3%）。
  差异主要来自 n200/n300：这两个实例在 util 0.10 下几乎不可行（static 15%/5%，
  adaptive 20%/10%），static 在它们上的 cost 优势（−0.040/−0.048）来自溢出惩罚项更小。
- util 0.25：static cost 最低（比 baseline 低 0.0039，p = 2.4e-4）；adaptive 比 static 差
  0.0079（p = 2.2e-11），也比 baseline 差 0.0040（p = 0.003）；四组可行率均 ≥ 99.2%。
- 与修正前相比：static 仍是每个 util 下 cost 最低的一组；"adaptive 在 util 0.10 可行率
  最高"不再成立（baseline 69.2% > adaptive 68.3%），adaptive 只在 n200/n300 上保有局部优势。

## 文件

- `raw/fixed_outline_u10_runs.csv`、`raw/fixed_outline_u25_runs.csv`：960 行原始结果
  （`*.pre-a0fix` 为修正前备份，已 gitignore）；
- `summary/fixed_outline_summary.md`：逐实例 × 算法明细、配对检验；
- `summary/fixed_outline_summary.csv`：汇总表。

> 说明：固定轮廓代价与自由轮廓代价不可直接比较（目标函数不同）；
> 同 util 内可比较 cost，跨 util 主要看可行率/溢出/空白率。
> util 0.5–0.8 的固定轮廓结果见 `results/p0/summary/fixed_outline_table.md`（30 种子）。
