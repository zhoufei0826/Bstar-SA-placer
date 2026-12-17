# B*-Tree + 自适应邻域模拟退火的 VLSI 宏模块布局优化

本项目实现报告《基于 B*-Tree 与改进模拟退火的 VLSI 宏模块布局优化》中的全部算法与实验流程：

- B*-Tree 布局表示与轮廓（skyline）解码器，线性时间、无重叠、紧凑打包；
- 标准模拟退火（SA）基线：旋转 / 交换 / 删除-重插入三种算子，各 1/3 概率；
- 静态调优 SA：在调参集上网格搜索得到一组固定概率；
- 自适应邻域 SA（本文方法）：按滑动窗口收益动态更新三种算子的选择概率，并保留 ε 探索下限；
- ε = 0 消融版本；
- 在 MCNC 与 GSRC 公开基准上，每个实例 20 个随机种子、四组算法完全同预算对照；
- 批量调度、统计汇总与全部图表生成脚本。

所有参数（代价函数、温度调度、K、ε、预算等）均已冻结，定义见报告第十三章，并与
`config/default.conf` 一一对应。

---

## 1. 目录结构

```
.
├─ data/
│   ├─ mcnc/    apte, xerox, hp, ami33, ami49        (*.block + *.nets)
│   └─ gsrc/    n10, n30, n50, n100, n200, n300     (*.hardblocks + *.nets + *.pl)
├─ include/floorplan.h        核心数据结构与接口
├─ src/
│   ├─ instance.cpp           基准实例读取（MCNC / GSRC 两种格式）
│   ├─ btree.cpp              B*-Tree、轮廓解码、算子（apply/undo）
│   ├─ cost.cpp               合法性检查、HPWL、面积/空白率/归一化代价
│   ├─ sa.cpp                 SA 驱动（四组规范算法 + 改进变体）
│   ├─ parquet_sa.cpp         SOTA 基线 1：Parquet 风格 fast-SA
│   ├─ sp_sa.cpp              SOTA 基线 2：Sequence-Pair SA
│   └─ main.cpp               单次运行命令行入口
├─ tests/test_floorplan.cpp   解码手算、随机树合法性、算子还原、代价、解析器、SA 不变量
├─ config/
│   ├─ default.conf           全局实验配置
│   └─ static_probs.conf      由 scripts/tune_static.py 生成
├─ scripts/
│   ├─ run_experiments.py     四组规范算法批量调度
│   ├─ run_variant.py         任意变体批量运行（支持 trace）
│   ├─ tune_static.py         静态概率网格搜索
│   ├─ analyze.py             统计汇总 + 图表
│   ├─ analyze_anytime.py     anytime（收敛速度）分析
│   ├─ run_ablation.py        组件消融运行器
│   ├─ analyze_ablation.py    组件消融分析
│   ├─ convert_gsrc.py        GSRC/UCSC 数据格式转换（n10 等）
│   └─ analyze_p0.py          P0 实验汇总与统计检验
├─ results/
│   ├─ main11/                11 实例主表（MCNC 5 + GSRC 6，20 种子）
│   ├─ fixed_outline/         固定轮廓（util 0.10/0.25，960 次）
│   ├─ ablation/              组件消融（swap/insert/rotate/full）
│   ├─ p0/                    P0 补充实验（SOTA、固定轮廓 0.5–0.8、α/Pareto、
│   │                         hybrid 消融、压缩敏感性、30 种子主表）
│   ├─ raw/                   早期 10 实例与筛选实验原始数据
│   └─ summary/               汇总表、REPORT_TABLES.md、fig_*.png
├─ docs/
│   └─ PLAN.md                A 类期刊补充实验与创新性路线图
├─ Makefile / build.bat / build.sh
└─ README.md
```

## 2. 构建

需要支持 C++17 的 g++（本机为 MSYS2 UCRT64 g++ 16.2.0）。

```bash
# Windows
build.bat
# 或 Git Bash / MSYS2
./build.sh
# 或
make
```

产物：`bin/floorplan.exe`（主程序）、`bin/test_floorplan.exe`（测试）。

> 构建时使用 `-static-libgcc -static-libstdc++` 静态链接 C++ 运行时。
> 原因：本机 PATH 中存在多套 MinGW 运行时（Git 自带的 `libstdc++-6.dll`），
> 动态链接时会加载到不匹配的版本并崩溃。静态链接可避免该问题，且不改变程序语义。

## 3. 数据

| 家族 | 实例 | 来源与格式 |
|---|---|---|
| MCNC | apte(9), xerox(10), hp(11), ami33(33), ami49(49) | 经典 `*.block`（Outline / NumBlocks / 模块宽高 / 端子坐标）+ `*.nets` |
| GSRC | n30(30), n50(50), n100(100), n200(200), n300(300) | `*.hardblocks`（hardrectilinear 矩形）+ `*.nets` + `*.pl`（端子坐标） |

说明：

- 全部数据取自公开 GitHub 镜像（MCNC：`Ashley990921/B-Star-Tree/input_pa2`；
  GSRC：`romulus0914/fixed-outline_floorplanning/testcase`、`weijianluo114-ux/SA_Btree_Floorplanning/testcase`），
  文件原样保存于 `data/`，未做任何预处理；四种算法读取同一份文件。
- GSRC **n30 / n50** 已补齐（30 / 50 块，349 / 485 条网络，212 / 209 个端子），
  并与第二个独立来源 `ddddbqq/efloor/benchmarks/gsrc`（UCSC bookshelf 格式）逐块核对：
  30 / 50 个模块的宽高完全一致，模块总面积一致（208591 / 198579）。
- 加载器与实例名无关，`data/gsrc/n30.*`、`n50.*` 放入后直接可跑。
- GSRC 的端子坐标来自 `.pl`；MCNC 的端子坐标直接写在 `*.block` 中。

## 4. 运行

单次运行：

```bash
./bin/floorplan.exe --instance data/mcnc/apte.block --algo adaptive --seed 1 \
    --config config/default.conf --check
```

输出一行摘要，例如：

```
apte     adaptive  seed=1   n=9   evals=118000 area=... ws=0.0395 hpwl=... cost=... t=...ms legal
```

`--algo` 取 `baseline | static | adaptive | eps0`。常用选项：

| 选项 | 含义 |
|---|---|
| `--seed N` | 随机种子（实验使用 1–20） |
| `--evals N` | 覆盖评价预算（默认 `100000 + 2000·n`） |
| `--alpha F` | 代价权重（默认 0.5） |
| `--K N` / `--window N` / `--eps F` | 自适应参数（默认 100 / 50 / 0.05） |
| `--probs a,b,c` | 静态概率（static 组） |
| `--term-mode scale\|fixed` | 端子坐标缩放 / 固定（默认 scale） |
| `--out-csv F` | 追加一行原始结果 |
| `--trace F` / `--trace-stride N` | 输出收敛与算子概率轨迹 |
| `--placement F` | 输出最优布局（模块 w h x y rot） |
| `--check` | 对最优布局做两两重叠检测并写入结果 |

完整实验（20 种子 × 4 算法 × 10 实例 = 800 次运行；runs.csv 640 行 + gsrc30_*.csv 160 行）：

```bash
python scripts/tune_static.py          # 先在调参集上确定静态概率
python scripts/run_experiments.py --seeds 20 --workers 15
python scripts/analyze.py              # 生成 results/summary/ 下的表与图
```

### 4.1 自适应改进变体（2026-12 追加）

在四个原始开关之外，新增以下**默认关闭**的选项（不改变历史结果）：

| 选项 | 含义 |
|---|---|
| `--n-ops 4` | 第 4 个算子：删插 + 旋转（复合扰动） |
| `--composite 1\|2\|3` | 用复合扰动替换 3 算子中的"删插"臂：1=删插+旋转被移动模块；2=删插+旋转随机模块；3=交换+旋转 |
| `--restart-frac F --reheat-frac F --kick N [--restart-mode hard]` | 停滞软/硬重启：恢复最优 + N 次扰动，回温并重算剩余降温速率 |
| `--post-frac F --post-mode 1` | 退火后系统化压缩：对每个模块枚举朝向 × 插入位置 |
| `--post-swap-frac F` | 压缩预算中先做系统化两两交换的比例（1.0 = 全部交换） |
| `--adapt-start F` | 混合自适应：前 F 比例预算保持静态先验，之后才更新概率 |
| `--band F` | 自适应概率限制在先验 ±F 内再归一化 |
| `--trace-frac F` | 每 F·预算记录一次 anytime 轨迹 |

批量运行任意变体与 anytime 分析：

```bash
python scripts/run_variant.py --name hybrid_swap --algo adaptive \
  --extra "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10 \
           --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0" \
  --out results/raw/variants/hybrid_swap.csv --seeds 20 --workers 12

python scripts/analyze_anytime.py --variants static_ref adaptive_best2 adaptive_hybrid \
  --ref static_ref --trace-root results/raw/anytime_traces
```

关键结果（10 实例 × 20 种子，归一化代价，越小越好）：原始静态 0.7698；
静态 + 交换压缩 0.7654；混合自适应 + 交换压缩 0.7651。
即改进后的自适应**显著优于原始静态**（−0.0048，3/10 实例 95% CI 不含 0），
但与"同样做交换压缩的静态"统计上打平（−0.0003，CI 跨 0）。
完整数据见 `results/raw/variants/` 与 `results/summary/variants_vs_static.md`。

## 5. 参数摘要

| 参数 | 取值 |
|---|---|
| 代价函数 | `0.5·(A/A0) + 0.5·(HPWL/HPWL0)`，A0 = Σ模块面积，HPWL0 = 种子 0 规范初始布局的 HPWL |
| HPWL 口径 | 模块几何中心；端子按当前包围盒线性缩放（`term_mode = scale`） |
| 初始温度 | 300 次随机探测，T0 = 平均变差量 / ln(1/0.90) |
| 温度级数 / 终止 | 100 级，λ = (1e-4)^(1/99) ≈ 0.9116，T_end = 1e-4·T0 |
| 评价预算 | 100000 + 2000·n（n = 模块数），四组完全相同 |
| 自适应窗口 | W = 50 次调用 / 算子 |
| 概率更新周期 | K = 100 次评价 |
| 探索下限 | ε = 0.05（消融组 ε = 0） |
| 收益定义 | 被接受且改善：r = (C_before − C_after)/C_before；否则 0 |
| 概率映射 | p_i = ε + (1−3ε)·w_i/Σw；Σw=0 时回退均匀 |
| 静态概率 | (0.20, 0.60, 0.20)，调参集网格搜索 |
| 调参集 / 测试集 | apte, xerox, hp, n100 / ami33, ami49, n30, n50, n200, n300 |

## 6. 测试

```bash
./bin/test_floorplan.exe data
```

覆盖：手算小实例坐标、右孩子放置、旋转、500 棵随机树解码合法性、
三种算子 apply/undo 精确还原、代价函数手算、两种格式解析器、
自适应概率公式与约束、四组 SA 的合法性/预算/概率不变量、同种子确定性。

## 7. 环境

| 用途 | 工具 |
|---|---|
| 核心算法 | C++17，g++ 16.2.0 (MSYS2 UCRT64)，`-O2`，静态链接运行时 |
| 构建 | Makefile / build.bat / build.sh（无需 CMake） |
| 批量实验与分析 | Python 3.13.9 (Anaconda)，pandas 2.3.3，NumPy 2.3.5，Matplotlib 3.10.6 |
| 报告 | python-docx 1.2.0（仅用于生成报告，不参与算法） |
