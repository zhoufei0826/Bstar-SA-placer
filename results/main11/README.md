# 11 实例主表实验结果（MCNC 5 + GSRC hard 6）

## 1. 实验设置

- 实例：MCNC `apte/xerox/hp/ami33/ami49` + GSRC `n10/n30/n50/n100/n200/n300`，共 **11 个**；
- 规范四组：`baseline`、`static`（0.20/0.60/0.20）、`adaptive`（默认 reward=call）、`eps0`；
- 改进变体：`static_post`、`static_swap`、`adaptive_best2`、`adaptive_composite`、`adaptive_restart`、
  `adaptive_post`、`adaptive_swap`、`adaptive_hybrid`、`adaptive_hybrid_post`、`hybrid_swap`、
  `adaptive_hybrid_c1_post`；`static_ref`/`adaptive_official` 由规范组直接派生；
- 种子：1–20；配置：`config/default.conf`（α=0.5，预算 100000+2000·n，K=100，window=5000，ε=0.05）；
- 所有运行均带 `--check`，布局合法；运行环境 WSL2 Ubuntu `g++ 13.3.0`；
- GSRC 模块尺寸由 `loadGsrs` 只读取坐标对得到（模块名中的数字与顶点数不计入包围盒）；
  n50/n100/n200/n300 的行在修正该加载器后重跑（`scripts/rerun_a0fix.py`），MCNC 与 n10/n30 不受影响。

## 2. 四组规范结果：空白率（%）

| 实例 | Baseline | Static | Adaptive | ε=0 |
|---|---:|---:|---:|---:|
| apte | 2.90 | 2.92 | 3.42 | 2.68 |
| xerox | 5.29 | 5.99 | 5.43 | 5.48 |
| hp | 6.03 | 6.93 | 6.23 | 7.49 |
| ami33 | 6.64 | 7.21 | 7.47 | 7.95 |
| ami49 | 7.89 | 7.84 | 7.59 | 8.69 |
| n10 | 5.31 | 6.26 | 5.96 | 6.42 |
| n30 | 7.07 | 6.59 | 6.82 | 7.86 |
| n50 | 5.98 | 5.80 | 6.15 | 7.20 |
| n100 | 6.80 | 6.89 | 7.06 | 7.73 |
| n200 | 7.61 | 7.41 | 7.65 | 8.40 |
| n300 | 7.98 | 8.00 | 8.30 | 8.84 |

## 3. 四组规范结果：归一化代价

| 实例 | Baseline | Static | Adaptive | ε=0 |
|---|---:|---:|---:|---:|
| apte | 0.8222 | 0.8226 | 0.8300 | 0.8243 |
| xerox | 0.8214 | 0.8259 | 0.8224 | 0.8220 |
| hp | 0.8020 | 0.8000 | 0.8016 | 0.7931 |
| ami33 | 0.7696 | 0.7720 | 0.7795 | 0.7835 |
| ami49 | 0.6851 | 0.6852 | 0.6841 | 0.6922 |
| n10 | 0.8085 | 0.8130 | 0.8099 | 0.8147 |
| n30 | 0.7865 | 0.7846 | 0.7907 | 0.7957 |
| n50 | 0.7313 | 0.7284 | 0.7318 | 0.7419 |
| n100 | 0.7215 | 0.7185 | 0.7224 | 0.7297 |
| n200 | 0.6916 | 0.6874 | 0.6915 | 0.7015 |
| n300 | 0.6667 | 0.6620 | 0.6683 | 0.6787 |

## 4. 配对代价差 vs Baseline（负值更好；`*` = 95% CI 不含 0）

| 实例 | Static | Adaptive | ε=0 |
|---|---:|---:|---:|
| apte | +0.0004 | +0.0078 | +0.0022 |
| xerox | +0.0045 | +0.0010 | +0.0005 |
| hp | -0.0020 | -0.0004 | -0.0089 |
| ami33 | +0.0024 | +0.0099* | +0.0139* |
| ami49 | +0.0001 | -0.0010 | +0.0071 |
| n10 | +0.0045 | +0.0014 | +0.0062* |
| n30 | -0.0019 | +0.0042 | +0.0092* |
| n50 | -0.0028 | +0.0006 | +0.0106* |
| n100 | -0.0030 | +0.0009 | +0.0082* |
| n200 | -0.0041* | -0.0001 | +0.0099* |
| n300 | -0.0047* | +0.0016 | +0.0119* |

## 5. 各变体总体归一化代价（11 实例等权平均，越小越好）

| 变体 | 总体代价 | 相对 static_ref |
|---|---:|---:|
| hybrid_swap | 0.7511 | -0.0034 |
| static_swap | 0.7511 | -0.0034 |
| adaptive_swap | 0.7522 | -0.0023 |
| adaptive_hybrid_post | 0.7527 | -0.0019 |
| static_post | 0.7530 | -0.0016 |
| adaptive_hybrid_c1_post | 0.7533 | -0.0012 |
| adaptive_post | 0.7540 | -0.0005 |
| adaptive_restart | 0.7540 | -0.0005 |
| static_ref | 0.7545 | +0.0000 |
| adaptive_hybrid | 0.7549 | +0.0004 |
| baseline | 0.7551 | +0.0006 |
| adaptive_best2 | 0.7559 | +0.0013 |
| adaptive_composite | 0.7570 | +0.0024 |
| adaptive_official | 0.7575 | +0.0029 |
| eps0 | 0.7616 | +0.0070 |

## 6. 各变体 vs static_ref 的配对差（11 实例平均）

| 变体 | 平均配对差 | 显著实例数/11 |
|---|---:|---:|
| hybrid_swap | -0.00344 | 3/11 |
| static_swap | -0.00340 | 10/11 |
| adaptive_swap | -0.00231 | 3/11 |
| adaptive_hybrid_post | -0.00187 | 3/11 |
| static_post | -0.00156 | 8/11 |
| adaptive_hybrid_c1_post | -0.00121 | 2/11 |
| adaptive_post | -0.00054 | 0/11 |
| adaptive_restart | -0.00053 | 2/11 |
| static_ref | +nan | 0/0 |
| adaptive_hybrid | +0.00042 | 1/11 |
| baseline | +0.00059 | 2/11 |
| adaptive_best2 | +0.00133 | 1/11 |
| adaptive_composite | +0.00245 | 2/11 |
| adaptive_official | +0.00295 | 4/11 |
| eps0 | +0.00703 | 7/11 |

## 7. 文件说明

- `raw/runs.csv`：规范四组 11 实例 × 20 种子 = 880 行；
- `raw/variants/*.csv`：13 个变体各 220 行（其中 static_ref/adaptive_official 由规范组派生）；
- `raw/traces/`、`raw/placements/`：种子 1 的轨迹与最优布局（44 组），由修正后的二进制重新采集
  （`python scripts/rerun_main11_seed1.py`，逐项校验与 `raw/runs.csv` 的种子 1 代价一致）；
- `summary/`：`REPORT_TABLES.md`（30 种子总表）、`variants_cost.csv`、`paired_vs_baseline.csv`、
  `variants_vs_*.csv`、`statistics/`。均由 `python scripts/summary_main11.py` 生成，本文件亦然。

> 说明：本目录为新增的 11 实例实验结果，未覆盖仓库原有 `results/` 数据；
> n10 数据由官方 GSRC `n10.blocks/nets/pl` 转换为仓库格式（转换脚本：`scripts/convert_gsrc.py`，
> 可用 `python scripts/convert_gsrc.py --selftest` 做合成样例与 n10 往返自检）；
> GSRC n50–n300 的全部行已按 `loadGsrs` 修正（2026-12-26）用修正后的二进制重跑并合并，
> MCNC 与 n10/n30 不受该修正影响（重跑行与原行逐种子一致）。
