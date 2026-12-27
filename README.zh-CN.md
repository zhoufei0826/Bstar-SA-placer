# B*-Tree 宏模块布局：静态调优 SA、自适应算子选择与系统化退火后压缩

[English](README.md) | **简体中文**

基于 B*-Tree 与模拟退火（SA）的 VLSI 宏模块布局 C++17 实现与实验研究。仓库包含求解器、
两个外部风格基线、基准数据，以及用于比较算子选择规则、退火后压缩策略、固定轮廓与多目标设置的
完整实验/分析流水线。

---

## 1. 概述

**问题定义。** 给定一组可旋转的硬矩形宏模块、网表以及（可选的）固定端子坐标，构造一个合法的
布局，使归一化加权代价最小：

```
cost = alpha * (A / A0) + (1 - alpha) * (HPWL / HPWL0)
```

其中 `A` 为包围盒面积，`HPWL` 为以模块几何中心计算的半周长线长，`A0` 为模块面积之和，
`HPWL0` 为种子 0 规范初始布局的 HPWL。固定轮廓模式下代价为
`HPWL / HPWL0 + 10 * (overflow_x + overflow_y)`，轮廓为边长
`sqrt((1 + util) * A0)` 的正方形。

**仓库范围。**

- B*-Tree 表示与 O(n) 轮廓（skyline）解码器，以及精确的算子 apply/undo；
- 四组规范 SA：`baseline`、`static`（调优后的固定算子概率）、`adaptive`（带探索下限的滑动窗口
  算子选择）、`eps0`（强制 `eps = 0` 的消融）；
- 退火后压缩：系统化两两交换、最佳插入、朝向遍历，通过组件位掩码选择；
- 自适应扩展：`best2` 收益、先验引导的后期自适应与概率带宽、复合扰动、停滞重启；
- 学习型压缩（Route B）：离线梯度提升候选排序器（41 维特征，使用 37 个局部/配对特征，
  导出为紧凑 C++ 树模型），在压缩预算饱和时优先评估 swap、insert、swap+rotate 候选；
  包含 random、手工 guided、在线 logistic-SGD 消融；
- 两个额外基线：Parquet 风格 fast-SA 与 Sequence-Pair SA；
- 基准：MCNC 5 个（`apte`、`xerox`、`hp`、`ami33`、`ami49`）+ GSRC 6 个
  （`n10`、`n30`、`n50`、`n100`、`n200`、`n300`）+ 现代设计 4 个
  （`ariane`、`blackparrot`、`mempool`、`nvdla`）+ 合成大规模压力实例（`n500`、`n1000`）。
  主表使用 MCNC+GSRC 11 个实例；现代设计组由开源 NanGate45 设计转换而来，单独评估。
- 评估：30 种子主表、固定轮廓 util 0.10–0.8、`alpha` 扫描与 Pareto 前沿、组件消融、
  压缩预算敏感性、anytime 收敛轨迹，以及配对 Wilcoxon/Holm + Friedman/Nemenyi 统计检验。

**主要实证结果（11 实例，30 种子）。**

| 配置 | 平均 cost | 相对 `static_ref` |
|---|---:|---:|
| `static_swap`（静态 SA + 完整压缩） | **0.7511** | −0.00344（11/11 Holm 显著） |
| `hybrid_swap`（先验+带宽自适应 + 完整压缩） | 0.7517 | −0.00281 |
| `adaptive_swap`（best2 自适应 + 完整压缩） | 0.7524 | −0.00211 |
| `static_post`（静态 SA + 插入压缩） | 0.7529 | −0.00168 |
| `static_ref`（静态 SA，无压缩） | 0.7545 | 0 |
| `sp`（Sequence-Pair SA 基线） | 0.7555 | +0.00093 |
| `baseline`（三算子均匀 1/3） | 0.7557 | +0.00113 |
| `adaptive_official`（滑动窗口自适应） | 0.7576 | +0.00311 |
| `eps0`（无探索下限的自适应） | 0.7618 | +0.00729 |
| `parquet`（Parquet 风格 fast-SA 基线） | 0.7627 | +0.00814 |

`static_swap` 与 `hybrid_swap` 统计打平（配对差 +0.00063，Wilcoxon p = 0.53）；
`static_swap` 是总体最优配置。系统化退火后压缩是主要的质量杠杆，而自适应算子选择在先验良好
且带概率带宽时可以达到静态水平。

**学习型压缩（Route B）。** 本 README 的全部数字均为 GSRC 加载器修正（2026-12-26，见 3.7 节）后
重跑的结果。在自由轮廓 11 实例 × 30 种子、干净 2-fold 种子交叉拟合口径下（fold 模型分别只用
9 个训练实例的 seeds 1–15 / 16–30 训练，并评估另一半种子；n200/n300 为未见实例），
`learn_insert` **中性**：0.750948 vs 0.751098（`static_swap`），−0.000150，胜/负 67/55，
Wilcoxon p = 0.13，与随机 insertion 顺序也无法区分（−0.000055，p = 0.36）；50 种子下结论不变
（−0.000147，p = 0.049；vs 随机 −0.000054，p = 0.54）。排序器在系统化过程跑不完或设计未见时
起作用：现代设计组（零样本，30 种子）`learn_insert` 0.5989 vs 0.6000（`static_swap`；
−0.001105，81/30 胜，p = 1.6e-8），并优于 `random_insert`（−0.000228，p = 0.017），预算缩减到
0.5E/0.25E 时增益不减（−0.0017/−0.0016，p ≤ 1e-8）；合成 n500/n1000 在 200k 饱和压力预算下
`learn_swap_only` 8/8 种子胜出（−0.00495，p = 0.0078）；真实 532 宏 `ariane_x4` 在 0.25E 下
`learn_swap` 10/10 胜出（−0.0047，p = 0.002）。全预算的 n200/n300 上没有任何排序变体优于系统化
过程；固定轮廓（util 0.5–0.8，基线同样使用完整压缩）下 `learn_insert` 中性（p ≥ 0.17）。
旧 `main12`/`main24` 使用了在 seeds 1–20 上训练的模型，属于训练集内评估结果，已归档，
不进入论文主表。详见 3.7 节与 `results/route_b/REPORT.md`。

**P0 方法主线缺口（2026-12-20）。** 补充实验补齐方法主线缺口（详见 3.7 节与
`results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`）：(i) Route B × `hybrid_swap` 无显著增益
（`hybrid_learn_insert` 0.751571 vs `hybrid_swap` 0.751731：−0.000161，p = 0.23），
`hybrid_random_insert` 同样（−0.000201，p = 0.049）；静态线（`static_swap` 0.751098、
`learn_insert` 0.750948）仍领先两者。(ii) 预算/规模自适应候选族选择（`--ranker-families auto`）
在系统化 swap fallback 可覆盖 `n(n-1)/2` 对时选 insert，否则选 swap；在现代设计
1.0E/0.5E/0.25E 上与 `learn_insert` 逐位一致（每个预算 80/80 打平），在合成 n500/n1000 上与
`learn_swap_only` 逐位一致；在真实 532 宏 `ariane_x4` 上全预算选 insert（0.596696 vs static
0.597046，p = 0.23），0.25E 选 swap（0.612058 vs static 0.616766，−0.004708，10/0，p = 0.002），
避开了 0.25E 下 insert-first 的退化（0.617973，+0.001207）。(iii) 固定轮廓 Route B（util 0.5–0.8，
基线同样使用完整压缩）为中性：配对 delta −0.000119（p = 0.71）、−0.000291（p = 0.17）、
−0.000053（p = 0.43）、−0.000882（p = 0.78），可行率不变（两方法均 99.1%/100%）。

---

## 2. 算法

### 2.1 表示与解码

B*-Tree 为每个模块保存一个节点（`moduleOf[node]`）和每个模块的朝向位。轮廓（skyline）解码器
按深度优先顺序放置节点：

- 根节点位于 `x = 0, y = 0`；
- 左孩子位于 `x_parent + w_parent`，右孩子位于 `x_parent`；
- `y` 取模块水平跨度内的最大轮廓高度；
- 更新 skyline 时在 `hi` 处保留断点，避免右邻居继承模块高度。

给定树时解码与节点数线性相关，且始终产生包围盒内无重叠的布局。算子 apply/undo 为 O(1) 的树
指针操作，每次评价重新解码。

### 2.2 代价函数与归一化

`computeMetrics()` 计算包围盒面积、空白率（`1 - A0/A`）、HPWL 与归一化代价。HPWL 使用模块
几何中心；端子按当前包围盒线性缩放（`term_mode = scale`）或保持固定（`fixed`）。`A0` 与
`HPWL0` 每个实例只计算一次（来自种子 0 规范初始布局），所有算法共享。

### 2.3 模拟退火调度与预算

- 评价预算：`E = 100000 + 2000 * n`（所有算法相同）。
- 温度：100 级几何降温，`T_end = 1e-4 * T0`，`lambda = (1e-4)^(1/99)`。
- 初始温度：300 次探测移动，`T0 = 平均正向变差 / ln(1/0.90)`。
- 算子选择：`baseline` 均匀随机，`static` 固定概率，`adaptive` / `eps0` 自适应；
  接受准则为标准 Metropolis。
- 每次评价都会更新最优解，并与树根一起快照保存。

### 2.4 基础算子

| 编号 | 算子 | 说明 |
|---:|---|---|
| 0 | rotate | 翻转一个模块的朝向 |
| 1 | swap | 交换两个树节点所对应的模块 |
| 2 | delete-insert | 删除至多有一个孩子的节点、提升其孩子，再把该节点重新插入随机 `(node, side)` 位置 |
| 3 | composite | 删插后追加旋转（通过 `--n-ops 4` 或 `--composite 1/2/3` 启用） |

`--composite 1` 旋转被移动模块；`--composite 2` 旋转随机模块；`--composite 3` 为交换 + 旋转。
`--n-ops 4` 把复合算子作为第 4 个臂。

### 2.5 四组规范 SA

| `--algo` | 算子选择 |
|---|---|
| `baseline` | 三个基础算子均匀随机 |
| `static` | 固定概率 `0.20 / 0.60 / 0.20`（rotate / swap / delete-insert），在 `apte`、`xerox`、`hp`、`n100` 上调优 |
| `adaptive` | 每个算子维护滑动窗口收益；每 `K = 100` 次评价更新概率，探索下限 `eps = 0.05` |
| `eps0` | 同 `adaptive`，但强制 `eps = 0`（探索下限消融） |

自适应细节：滑动窗口按**评价次数**计（`config/default.conf` 中 `W = 5000`），而不是按算子
调用次数。默认收益为被接受移动的相对改进；`--reward best|best2|Tabs|Trel` 可选其他定义
（全局最优改进、平方最优改进、温度加权变体）。概率映射为
`p_i = eps + (1 - 3*eps) * w_i / sum(w)`，当所有收益为 0 时回退均匀。

### 2.6 混合自适应选择

`--prior a,b,c --adapt-start F --band B` 实现先验引导的自适应策略：

- 从调优静态先验 `(0.20, 0.60, 0.20)` 起步；
- 前 `F` 比例预算保持先验（`--adapt-start 0.4`）；
- 之后正常更新概率，但在归一化前把每个概率限制在
  `[prior_i - B, prior_i + B]`（`--band 0.10`）。

这样在运行前期保留调优静态配比的低方差，同时允许后期有限自适应。

### 2.7 退火后压缩

SA 循环结束后恢复最优树，进入确定性爬山阶段，使用额外预算
（`--post-frac 0.4`，即 `0.4E` 次评价）。只接受严格改进的移动，因此最终代价不会劣于 SA 最优。
组件由 `--post-components` 选择：

- `1` — **swap**：系统化枚举所有模块对 `a < b` 交换其在树中的位置，重复多轮直到无改进或
  交换预算耗尽；
- `2` — **insert**：按随机顺序对每个节点尝试原地旋转，以及两种朝向下所有 `(node, side)`
  插入位置，保留最优改进移动；
- `4` — **rotate**：朝向遍历（与 insert 同时启用时并入插入遍历；单独启用时作为独立遍历）；
- `full` = `7`（默认）、`none` = `0`、`swap-only` = `1`、`insert-only` = `2`、
  `rotate-only` = `4`，或逗号列表（如 `insert,rotate`）。

`--post-swap-frac` 控制压缩预算中先分配给交换阶段的比例；`--post-mode 0` 使用随机贪心移动
而非系统化遍历。

### 2.8 其他变体

| 选项 | 变体 | 发现 |
|---|---|---|
| `--composite 1/2/3` | 删插 + 旋转，或交换 + 旋转 | 无增益：额外旋转稀释了调优的 swap 比例，且与压缩阶段的朝向搜索重叠 |
| `--restart-frac F --reheat-frac R --kick N [--restart-mode hard]` | 停滞软/硬重启：恢复最优、施加扰动、回温并重算剩余降温 | 中性：反复丢弃当前探索状态抵消了多样性收益 |
| `--trace-frac F` + `scripts/analyze_anytime.py` | anytime 收敛指标（AUC、胜率、time-to-target） | 在修正后的 11 实例种子 1 轨迹上（`results/summary/anytime_main11_table.md`），自适应曲线平均比静态高 0.17%（1% 检查点上的最优代价 AUC；胜率 52%），最终代价差 +0.0066；平均 time-to-target 为 0.85（能达到静态最终代价时约在 85% 预算处达到） |

### 2.9 外部风格基线

| `--algo` | 实现 |
|---|---|
| `parquet` | B*-Tree 上的 Parquet 风格 fast-SA：12 个温度阶段，目标 worsening-move 接受率 `0.90 -> 0.001`；每阶段用 300 次探测移动做对数空间二分校准 `T`；移动概率 `0.25 / 0.50 / 0.25` |
| `sp` | Sequence-Pair SA：`(Gamma+, Gamma-)` 表示 + 最长路解码（O(n^2)）；移动为旋转、`Gamma+` 内交换、`Gamma-` 内交换、双序列交换；100 级几何降温；移动概率 `0.20 / 0.30 / 0.30 / 0.20` |

两个基线使用与 B*-Tree 求解器相同的实例加载、代价函数、评价预算、`T0` 标定与 `--check`
合法性检查。

### 2.10 学习型压缩候选排序（Route B）

系统化 swap 在插入阶段之前会遍历全部 `n(n-1)/2` 对模块。在 n200/n300 上 0.4E 压缩预算
大部分被 swap 消耗；在更大实例上甚至一次全量 swap 扫描都跑不完。Route B 训练一个**离线
候选排序器**，优先评估高价值压缩候选，再把剩余预算交给原有系统化 swap/insert
（总预算与 `static_swap` 相同）。

- **训练数据（干净口径）**：9 个实例（MCNC 5 + GSRC n10/n30/n50/n100）× 30 种子 = 270 次
  运行；2,016,182 条候选评价，1,007 条正样本（0.050%）。通过 `--log-candidates` 记录 SA 最优
  状态与候选标签。采用 2-fold 种子交叉拟合训练两个模型：fold A 训练 seeds 1–15
  （1,009,370 行 / 504 正例；验证 seeds 16–30：AUC 0.936，AP 0.0111，top-5% recall 0.658）；
  fold B 训练 seeds 16–30（1,006,812 行 / 503 正例；验证 seeds 1–15：AUC 0.927，
  AP 0.0094，top-5% recall 0.600）。
- **特征**：41 维（模块面积/长宽比、HPWL 贡献、net degree、边界/叶子标记、位置、目标中心
  距离、树深度/子树比例、pair 距离、共享 net 比例、候选类型 one-hot）。部署模型使用 37 个
  局部/配对特征（去掉 whitespace、log n、布局长宽比与原始 cost，以改善跨规模泛化）。
- **模型**：`HistGradientBoostingClassifier`（50 棵树，depth ≤ 4，15 leaves，
  `class_weight=balanced`），导出为紧凑文本树模型
  `results/route_b/clean/ranker_seed1_15.txt` 与 `ranker_seed16_30.txt`，由 C++
  （`src/ranker.cpp`）直接推理。旧 `results/route_b/ranker_model_small.txt` 在 seeds 1–20 上
  训练，仅用于未见实例的现代设计组与合成 n500/n1000 零样本压力测试。
- **候选表示**：以 module id（而非 tree node id）表示候选并维护 `nodeOf[module]`，避免同一次
  扫描中先前 swap 置换节点后候选身份错位。
- **排序压缩**：hash-skip best-first —— 按模型分数排序候选并顺序评估；失败候选按
  `(key, score)` 记忆并在分数未变时跳过；改进后重新打分；预算比例耗尽或候选全部跳过时退出
  ranked phase，交给原有系统化 swap/insert fallback。
- **候选族**：`1` swap、`2` insert（把模块重新插入到父模块下，可选旋转）、`4` swap+rotate。
  哪个候选族值得排序取决于压缩预算的饱和程度：n200/n300 全预算下系统化 swap + insert 已能
  在预算内完成，任何排序变体都没有增益（见 3.7 节）；缩减预算下的 n500/n1000 与 `ariane_x4`
  上排序 swap 有效，未见的现代设计组上排序 insertion 有效；固定轮廓下与自由轮廓 11 实例
  基准上均为中性。
- **消融**：`--post-ranker random|guided|learn|online`；online 为基于候选奖励更新的线性
  logistic-SGD 策略。相关选项：`--ranker-families`、`--ranker-top-k`、`--ranker-top-frac`、
  `--ranker-rank-frac`、`--ranker-insert-top`、`--ranker-refresh-min`、`--ranker-model`、
  `--log-candidates`、`--log-max`、`--log-families`、`--post-trace`。

---

## 3. 结果

所有 P0 新实验使用同一二进制（MSYS2 UCRT64 g++ 16.2.0）与 `config/default.conf`，
每次运行均带 `--check`。逐运行原始 CSV 在 `results/p0/` 与 `results/ablation/raw/`；
汇总见 `results/p0/summary/P0_REPORT.md`。

### 3.1 30 种子主表（11 实例，16 方法）

| 方法 | 平均 cost | 空白率 | Δ vs `static_ref` | Δ vs `static_swap` |
|---|---:|---:|---:|---:|
| `static_swap` | **0.7511** | 6.39% | −0.00344 | 0 |
| `hybrid_swap` | 0.7517 | 6.52% | −0.00281 | +0.00063 |
| `adaptive_swap` | 0.7524 | 6.73% | −0.00211 | +0.00133 |
| `static_post` | 0.7529 | 6.45% | −0.00168 | +0.00175 |
| `hybrid_post` | 0.7532 | 6.58% | −0.00133 | +0.00211 |
| `adaptive_post` | 0.7542 | 6.80% | −0.00038 | +0.00306 |
| `adaptive_restart` | 0.7542 | 6.79% | −0.00037 | +0.00307 |
| `static_ref` | 0.7545 | 6.53% | 0 | +0.00344 |
| `hybrid` | 0.7553 | 6.64% | +0.00073 | +0.00416 |
| `sp`（Sequence-Pair SA） | 0.7555 | 6.50% | +0.00093 | +0.00437 |
| `baseline` | 0.7557 | 6.44% | +0.00113 | +0.00457 |
| `adaptive_best2` | 0.7561 | 6.87% | +0.00161 | +0.00505 |
| `adaptive_composite` | 0.7572 | 6.85% | +0.00267 | +0.00611 |
| `adaptive_official` | 0.7576 | 6.64% | +0.00311 | +0.00655 |
| `eps0` | 0.7618 | 7.09% | +0.00729 | +0.01073 |
| `parquet`（Parquet 风格 fast-SA） | 0.7627 | 7.51% | +0.00814 | +0.01158 |

关键配对检验（Wilcoxon + Holm，每次比较 330 对）：

- `static_swap` vs `static_ref`：−0.00344，胜 215/0，p = 5.0e-37，11/11 实例显著；
- `hybrid_swap` vs `static_ref`：−0.00281，胜 201/125，p = 4.5e-5，2/11 显著；
- `hybrid_swap` vs `static_swap`：+0.00063，胜 156/162，p = 0.53，0/11 显著（打平）；
- `adaptive_official` vs `static_ref`：+0.00311，p = 1.2e-5，2/11 显著；
- `eps0` vs `static_ref`：+0.00729，p = 2.7e-14，6/11 显著；
- `sp` vs `static_ref`：+0.00093，p = 0.59；
- `parquet` vs `static_ref`：+0.00814，p = 2.8e-15，5/11 显著。

Friedman / Nemenyi（16 方法，N = 11）：chi2 = 71.8，p = 2.1e-9，CD = 6.96。
平均秩：`static_swap` 4.05、`hybrid_swap` 4.18、`hybrid_post` 5.36、
`static_post` 5.50、`adaptive_swap` 5.55、…、`adaptive_official` 12.09、`eps0` 13.00、
`parquet` 13.91。

### 3.2 固定轮廓结果（GSRC 6 实例；util 0.10/0.25 为 20 种子，util 0.5–0.8 为 30 种子）

| util | baseline cost / 可行率 | static cost / 可行率 | adaptive cost / 可行率 | eps0 cost / 可行率 |
|---|---:|---:|---:|---:|
| 0.10 | 0.4608 / **69.2%** | **0.4445** / 63.3% | 0.4568 / 68.3% | 0.4837 / 63.3% |
| 0.25 | 0.3744 / **100%** | **0.3706** / 99.2% | 0.3785 / 99.2% | 0.3805 / **100%** |
| 0.50 | 0.4133 / 99.1% | **0.4100** / 99.4% | 0.4149 / 99.4% | 0.4138 / 99.4% |
| 0.60 | 0.4078 / 98.8% | **0.4067** / 99.1% | 0.4119 / 99.1% | 0.4139 / **99.7%** |
| 0.70 | 0.4080 / 100% | **0.4050** / 100% | 0.4103 / 100% | 0.4126 / 100% |
| 0.80 | 0.4056 / 100% | **0.4033** / 100% | 0.4096 / 100% | 0.4099 / 100% |

静态 SA 在每个利用率下平均 cost 均最低（与 `baseline` 配对：util 0.5–0.8 为 −0.0033 / −0.0011 /
−0.0030 / −0.0023，在 0.7 与 0.8 显著（p = 0.012 / 1.8e-4），在 0.5 与 0.6 不显著（p = 0.19 / 0.068））。
`adaptive` 在 util 0.25–0.8 的 cost 上显著差于静态（util 0.5–0.8 为 +0.0049 ~ +0.0062，p < 1e-7），
也显著差于 `baseline`。最紧轮廓（util 0.10）下 `baseline` 可行率最高（69.2%，`adaptive` 68.3%，
`static` 63.3%）；静态的低可行率来自 n200/n300——它们在 util 0.10 下几乎放不下（各组 5–20%）。

### 3.3 α 扫描与 Pareto 前沿（20 种子）

| α | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00（纯 HPWL） | 0.3827 | 0.3820 | 0.3796 | **0.3793** |
| 0.25 | 0.5814 | 0.5823 | 0.5788 | **0.5769** |
| 0.50 | 0.7551 | 0.7545 | **0.7511** | **0.7511** |
| 0.75 | 0.9136 | 0.9114 | 0.9084 | **0.9083** |
| 1.00（纯面积） | 1.0531 | 1.0509 | **1.0503** | 1.0505 |

`static_swap` 与 `hybrid_swap` 在每个 `alpha` 下均领先，并主导逐实例的
（面积, HPWL）Pareto 前沿（`hybrid_swap` 38 个、`static_swap` 34 个非支配点；baseline 18 个、
`static_ref` 3 个）。

### 3.4 组件消融与压缩敏感性

静态 SA + 0.4E 压缩预算，11 实例，30 种子：

| 层级 | 平均 cost | 空白率 | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|
| 无压缩 | 0.7545 | 6.53% | 0 | 0 |
| 仅交换 | 0.7522 | 6.43% | 0.00231 | 39193 |
| 仅插入 | 0.7530 | 6.44% | 0.00152 | 48699 |
| 仅朝向 | 0.7545 | 6.53% | 0.00004 | 131 |
| 插入 + 朝向 | 0.7527 | 6.44% | 0.00187 | 55609 |
| **完整（交换 + 插入 + 朝向）** | **0.7511** | **6.39%** | **0.00344** | 56403 |

Friedman chi2 = 48.05，p = 3.5e-9，CD = 2.27；full vs none：胜 215/0，11/11 显著
（p = 4.5e-36）；full vs swap-only：9/11 显著。压缩预算敏感性（20 种子）：
post-frac 从 0.1 到 0.6，cost 从 0.7518 降到 0.7510（边际递减；0.4 已拿到约 97% 收益）；
swap-frac 从 0 到 0.75，cost 从 0.7528 降到 0.7512（约 0.5 后饱和）。
系统化遍历用约 56k 次评价得到比随机贪心（约 98k 次评价）略低的代价。

### 3.5 hybrid 组件消融（30 种子）

| 配置 | 平均 cost | Δ vs `static_ref` | Δ vs `adaptive_best2` |
|---|---:|---:|---:|
| `static_ref` | **0.7545** | 0 | −0.00161（p = 0.028） |
| `hybrid`（prior + band + late） | 0.7553 | +0.00073 | **−0.00089（p = 0.083）** |
| `late` | 0.7556 | +0.00103 | −0.00058 |
| `prior` | 0.7559 | +0.00137 | −0.00024 |
| `late_prior` | 0.7561 | +0.00158 | −0.00003 |
| `adaptive_best2` | 0.7561 | +0.00161 | 0 |
| `prior_band` | 0.7562 | +0.00167 | +0.00006 |

Friedman p = 0.55。完整的 hybrid 策略补上了约一半 `best2` 与调优静态概率之间的差距，但任何
单个组件（包括单独的 prior + band）与 `best2` 均无显著差异，hybrid 仍略逊于直接使用调优静态概率。

### 3.6 现代设计基准组（Ariane、BlackParrot、MemPool、NVDLA；20 种子）

现代设计组由开源 NanGate45 MacroPlacement 网表转换而来（`data/modern/`）；每个实例含
128–324 个硬宏和 578–15116 条网络。10 个方法在相同预算与 `--check` 下对比：

| 方法 | ariane | blackparrot | mempool | nvdla | 总体 | 空白率 (%) | 时间 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `static_swap` | 0.6291 | 0.5805 | 0.5765 | 0.6160 | **0.6005** | 8.24 | 169.7 |
| `hybrid_swap` | 0.6262 | 0.5807 | 0.5780 | 0.6172 | **0.6005** | 8.20 | 164.7 |
| `static_post` | 0.6310 | 0.5832 | 0.5829 | 0.6173 | 0.6036 | 8.29 | 143.2 |
| `baseline` | 0.6273 | 0.5883 | 0.5844 | 0.6169 | 0.6042 | 7.72 | 117.5 |
| `static_ref` | 0.6327 | 0.5852 | 0.5851 | 0.6183 | 0.6053 | 8.35 | 110.0 |
| `adaptive_best2` | 0.6320 | 0.5883 | 0.5867 | 0.6226 | 0.6074 | 8.53 | 114.2 |
| `adaptive_official` | 0.6326 | 0.5908 | 0.5888 | 0.6184 | 0.6077 | 8.60 | 114.2 |
| `parquet` | 0.6366 | 0.5960 | 0.5876 | 0.6207 | 0.6102 | 9.16 | 121.9 |
| `eps0` | 0.6447 | 0.5911 | 0.5976 | 0.6280 | 0.6154 | 9.56 | 114.4 |
| `sp` | 0.6748 | 0.5919 | 0.6082 | 0.6590 | 0.6335 | 12.02 | 153.0 |

（"时间 (s)"一列是加载器修正后重跑时测得的墙钟时间，当时 20 核笔记本上并发 14 个 worker，
与更早的计时不可直接比较。）

配对检验（Wilcoxon + Holm，每次比较 80 对）：

- `hybrid_swap` vs `static_ref`：−0.00478，胜 58/22，p = 7.7e-5，2/4 实例显著；
- `static_swap` vs `static_ref`：−0.00477，胜 80/0，p = 7.8e-15，4/4 显著；
- `hybrid_swap` vs `static_swap`：−0.00001，胜 42/38，p = 0.86，0/4 显著（打平）；
- `static_post` vs `static_ref`：−0.00168，胜 80/0，p = 7.8e-15，4/4 显著；
- `adaptive_best2` vs `static_ref`：+0.00210，p = 0.35（打平）；
- `adaptive_official` vs `static_ref`：+0.00236，p = 0.047；
- `baseline` vs `static_ref`：−0.00108，p = 0.83（打平）；
- `eps0` vs `static_ref`：+0.01005，p = 7.8e-10；
- `parquet` vs `static_ref`：+0.00491，p = 7.5e-4；
- `sp` vs `static_ref`：+0.02818，p = 1.1e-14。

Friedman / Nemenyi（10 方法，N = 4）：chi2 = 32.46，p = 1.7e-4，CD = 6.77。
平均秩：`static_swap` 1.50、`hybrid_swap` 2.00、`baseline` 3.25、`static_post` 3.50、
`static_ref` 5.25、`adaptive_best2` 6.25、`adaptive_official` 6.75、`parquet` 8.00、
`eps0` 8.75、`sp` 9.75。

在现代设计组上 `static_swap` 与 `hybrid_swap` 打平（均为 0.6005，`static_swap` 平均秩第一）。
二者都显著优于 `static_ref`，`static_swap` 还显著优于 `baseline`、`adaptive_official`、
`eps0`、`parquet` 与 `sp`。与 11 实例 MCNC+GSRC 主表不同的是，这里 `baseline` 与 `static_ref`
在统计上无法区分。

### 3.7 学习型压缩候选排序（Route B）

所有 Route B 运行与 `static_swap` 使用相同预算与 `--check`；ranked phase 之后接完整的
系统化 swap/insert fallback。完整细节见 `results/route_b/REPORT.md`。

**干净口径：11 实例 × 30 种子（2-fold 种子交叉拟合）。** `learn_insert`（离线模型排序
insertion 候选，`insertTop=100`、`rankFrac=0.25`、`topFrac=0.05`、`refresh=1`，随后接完整
系统化 swap fallback）。fold A 模型用 seeds 1–15 训练、评估 seeds 16–30；fold B 模型用
seeds 16–30 训练、评估 seeds 1–15；每个 (实例, 种子) 均由未见该种子的模型评估；n200/n300
为未见实例。全部 330 次 `learn_insert` 与 330 次 `random_insert` 运行均 legal。

| 分组 | `static_swap` | `learn_insert` | Delta | 胜/负 | Wilcoxon p |
|---|---:|---:|---:|---:|---:|
| 总体（330 对） | 0.751098 | 0.750948 | −0.000150 | 67/55 | 0.132 |
| n100+（n100/n200/n300，90 对） | — | — | −0.000055 | 41/44 | 0.79 |
| n200+n300（60 对） | — | — | +0.000152 | 28/32 | 0.50 |
| small（其余 8 实例，240 对） | — | — | −0.000186 | 26/11 | 0.0021 |

`random_insert` vs `static_swap`：0.751003，delta −0.000095，胜/负 68/54，p = 0.105。
直接配对 `learn_insert` vs `random_insert`：delta −0.000055，胜/负 40/55，**p = 0.357**
（不显著；n100+ +0.000142，p = 0.46；n200+n300 +0.000104，p = 0.63）。
逐实例 `learn_insert` vs `static_swap` delta（30 种子）：apte −0.00007、xerox −0.00084、
hp −0.00001、ami33 −0.00041（p = 0.017）、ami49 −0.00012、n10 +0.00008、n30 −0.00006、
n50 −0.00005、n100 −0.00047、n200 −0.00007、n300 +0.00037（p = 0.44）；Holm 校正后没有任何
实例显著。完整表见 `results/route_b/clean/CLEAN_ANALYSIS.md`。

因此在自由轮廓的 11 实例基准上，学习型排序器相对 `static_swap` **没有显著增益**：总体 delta
为 −0.000150（p = 0.13），效应只出现在 8 个小实例上（−0.000186，p = 0.002）；在 n100/n200/n300
上系统化 swap + insert 回退本就能在 0.4E 预算内完成，学习排序与随机插入顺序都呈中性。
（在 2026-12-26 修正 GSRC 加载器、不再撑宽 n50–n300 模块之前，这一比较为 −0.000565、
p = 1.3e-5，增益主要来自 n200/n300；该结果是撑宽实例造成的假象，已被取代。）学习排序真正
见效的地方是 swap 阶段本身预算饱和的场景——缩减 200k 预算下的合成 n500/n1000 与 0.25E 下的
`ariane_x4`——以及未见的现代设计组；固定轮廓下（util 0.5–0.8，基线同样使用完整压缩）为中性。
见下文合成实例、现代设计、`ariane_x4` 与固定轮廓的结果。

旧 `main12`（11 实例 × 12 种子）与 `main24`（n200/n300 seeds 13–24）使用了在 seeds 1–20
上训练的 `ranker_model_small.txt`，属于训练集内/泄漏结果，**已归档，不进入论文主表**；
其中 n200/n300 因实例未见仍为实例级干净结果，但已被上面的 30 种子 clean 表取代。

**缩减预算下的大实例（合成 `n500`/`n1000`；4 种子，200k 评价压力预算）。**
合成实例由 `scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸/net degree 分布重采样生成。
两个学习变体都使用 `ranker_model_small.txt`（只在 9 个小实例上训练；n500/n1000 为未见实例）。

| 实例 | `static_swap` | `learn_swap_only` | Delta | 胜 | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.621427 | 0.615559 | −0.005868 | 4/0 | 0.125 |
| n1000 | 0.640920 | 0.636884 | −0.004036 | 4/0 | 0.125 |
| 合并（8 对） | — | — | **−0.004952** | **8/0** | **0.0078** |

n1000 上 static 的 80k 后处理预算只能覆盖约前 84 个节点的 pair（<17% 的 swap 对）；排序器覆盖
全部 499,500 个 swap 对并优先评估高价值候选（post_gain 在 n1000 上 0.0215 vs 0.0175，
在 n500 上 0.0233 vs 0.0175）。`learn_insert` 在这些大实例上没有帮助（n500 +0.001853，
n1000 +0.003214；胜/负 0/8，p = 0.0078）：当 swap 阶段预算饱和时，应当排序的候选族是 swap
而不是 insertion。`--ranker-families auto` 在此选择 swap，并与 `learn_swap_only` 逐位一致。

**消融（n200/n300，seeds 1–4，8 对；`static_swap` = 0.664602）。** 所有变体使用
`ranker_model_small.txt`（n200/n300 为实例级未见）；该表由 `scripts/analyze_route_b_screen.py`
生成（`results/route_b/SCREEN_ANALYSIS.md`）。

| 变体 | Delta vs `static_swap` | 胜 | p |
|---|---:|---:|---:|
| learn insert top100 | +0.000805 | 1/8 | 0.148 |
| learn insert top30（默认） | +0.001761 | 1/8 | 0.039 |
| random insert top100 | +0.000701 | 2/8 | 0.383 |
| guided insert top100 | +0.000993 | 2/8 | 0.109 |
| online insert top100（线性 logistic SGD） | +0.001685 | 2/8 | 0.109 |
| learn f1（仅 swap） | +0.001082 | 2/8 | 0.039 |
| learn f3（swap + insert） | +0.000638 | 3/8 | 0.312 |
| learn f5（swap + swap+rotate） | +0.000036 | 3/8 | 0.945 |
| learn f7（swap + insert + swap+rotate） | +0.000985 | 3/8 | 0.25 |
| learn swap-only，rankFrac=0.25 | +0.001034 | 3/8 | 0.109 |
| learn insert top200 / top1000（仅 n200） | +0.000749 | 0/4 | 0.125 |

n200/n300 全预算下没有任何排序变体胜过系统化遍历：静态压缩本身就一直在改进，直到 0.4E
预算临近用尽（n200 的 20 万次 post 评价中约用 19.3–19.8 万次，n300 的 28 万次中约用 27.6–28
万次），因此分给 ranked phase 的四分之一 post 预算是从系统化 swap 阶段挪走的，代价是
0.00004–0.0018 的 cost。insertion 排序下 `rankFrac` 0.25 与 0.50 结果逐位相同（8/8 次运行）：
ranked phase 在四分之一预算内即已收敛。

**eval-to-target（post-trace，n200/n300 seeds 1–4）。** 学习版只有在 1/8 个配对中最终低于
static 最终代价——n200 seed 2：0.673968 vs 0.678497，用 86,096 次 post 评价（而非 198,375 次）
达到 static 最终代价（少 2.30×）。其余 7 个配对中它最终比 `static_swap` 高 0.0003–0.0050，
始终未达到 static 最终代价；平均而言学习版的 post-gain AUC 更低（n200 均值 1024 vs 1235；
n300 均值 1381 vs 2042）。

**现代设计零样本结果（Ariane、BlackParrot、MemPool、NVDLA；30 种子）。**
排序器（`ranker_model_small.txt`）只在 MCNC/GSRC 上训练，现代设计完全未见。

| 方法 | ariane | blackparrot | mempool | nvdla | 总体 | 时间 (s) |
|---|---:|---:|---:|---:|---:|---:|
| `learn_insert`（Route B） | 0.6273 | 0.5785 | 0.5749 | 0.6150 | **0.5989** | 237.8 |
| `random_insert` | 0.6273 | 0.5789 | 0.5756 | 0.6147 | 0.5992 | 209.6 |
| `learn_swap`（Route B） | 0.6285 | 0.5793 | 0.5767 | 0.6150 | 0.5999 | 211.3 |
| `static_swap` | 0.6285 | 0.5798 | 0.5769 | 0.6150 | 0.6000 | 161.8 |
| `hybrid_swap` | 0.6271 | 0.5797 | 0.5775 | 0.6177 | 0.6005 | 160.9 |
| `static_ref` | 0.6323 | 0.5845 | 0.5850 | 0.6169 | 0.6047 | 110.2 |
| `parquet` | 0.6352 | 0.5953 | 0.5874 | 0.6210 | 0.6097 | 118.6 |
| `sp` | 0.6744 | 0.5916 | 0.6098 | 0.6587 | 0.6336 | 147.3 |

（`时间 (s)` 列为加载器修正重跑中 14 个并发 worker 下测得，不可与更早的低负载计时比较。）

配对检验（30 种子，120 对）：

- `learn_insert` vs `static_swap`：−0.001105，95% CI [−0.001650, −0.000560]，dz = −0.363，
  rank-biserial = −0.617，胜 81/30，p = 1.6e-8，2/4 实例 Holm 显著
  （blackparrot −0.00128，p = 1.2e-4；mempool −0.00196，p = 8.0e-6；ariane −0.00117，p = 0.14；
  nvdla −0.00001，p = 0.06）；
- `random_insert` vs `static_swap`：−0.000877，胜 84/27，p = 1.4e-9，4/4 显著；
- `learn_insert` vs `random_insert`：−0.000228，胜 66/39（15 平），p = 0.017，dz = −0.101
  （blackparrot −0.00037、mempool −0.00074、ariane −0.00003、nvdla +0.00024）；
- `learn_swap` vs `static_swap`：−0.000174，胜 65/42，p = 0.014，1/4 显著（blackparrot）；
- `learn_insert` vs `learn_swap`：−0.000931，胜 77/38，p = 8.3e-7；
- `learn_insert` vs `hybrid_swap`：−0.001576，胜 69/51，p = 0.19（不显著）；
- `hybrid_swap` vs `static_swap`：+0.000471，胜 61/59，p = 0.99（打平）；
- `learn_insert` vs `static_ref`：−0.005756，胜 120/0，p = 2.0e-21，4/4 显著；
- `parquet` vs `static_swap`：+0.00971，p = 4.8e-12，4/4 显著；
- `sp` vs `static_swap`：+0.03359，p = 2.1e-21，4/4 显著。

Friedman/Nemenyi（8 方法，30 种子）：chi2 = 23.58，p = 1.3e-3，CD = 5.25；平均秩：
`learn_insert` 1.75、`random_insert` 2.00、`learn_swap` 3.25、`hybrid_swap` 4.00、
`static_swap` 4.25、`static_ref` 5.75、`parquet` 7.25、`sp` 7.75。

**现代设计预算饱和（20 种子）。** 预算比例相对每实例自动预算 `100000 + 2000*n`。

| 预算 | `static_swap` | `learn_insert` | `random_insert` | `learn_swap` | `learn_insert` vs `static_swap` |
|---|---:|---:|---:|---:|---:|
| 1.00E | 0.6005 | 0.5992 | 0.5995 | 0.6003 | −0.00137（53/21，p=6.6e-6） |
| 0.50E | 0.6098 | 0.6081 | 0.6090 | 0.6099 | −0.00171（67/13，p=1.2e-9） |
| 0.25E | 0.6196 | 0.6179 | 0.6185 | 0.6193 | −0.00162（65/15，p=8.9e-9） |

`learn_insert` 在三个预算下都显著优于 `static_swap`（幅度 −0.0014 / −0.0017 / −0.0016）；
`random_insert` 在每个预算下也优于 `static_swap` 但幅度更小（−0.0010 / −0.0008 / −0.0011），
即学习顺序相对随机顺序多出 −0.0004 / −0.0009 / −0.0005（仅 1.0E 的配对检验单独看不显著，
p = 0.077）；`learn_swap` 在 0.5E/0.25E 为中性。1.0E 平均耗时（14 个并发 worker 下测得）：
`static_swap` 223.6s、`learn_insert` 271.2s（约 1.21×）、`random_insert` 239.2s、`learn_swap` 234.0s。

**现代设计 eval-to-target（20 种子，80 对）。**

| 变体 | 达到 static 最终代价比例 | 平均加速 | AUC static | AUC learn |
|---|---:|---:|---:|---:|
| `learn_insert` | 74% | 3.08× | 933 | 1052 |
| `random_insert` | 79% | 2.17× | 935 | 926 |
| `learn_swap` | 64% | 3.62× | 929 | 1014 |

逐实例 `learn_insert`：ariane 55% 达到 / 4.89×；blackparrot 85% / 3.83×；
mempool 85% / 2.46×；nvdla 70% / 1.48×。

**领域适配（探索性，不进入主结果）。** 仅用每个训练设计 3 个候选日志种子的留一适配并不能
优于零样本模型：适配版 vs 零样本在 ariane −0.00078（p = 0.95）、blackparrot +0.00049（p = 0.32）、
mempool +0.00207（p = 0.0098，显著更差）、nvdla −0.00014（p = 0.043）。零样本迁移已经很强，
主现代对比只使用零样本设置。探索性产物保留在 `results/modern/route_b_da/DA_REPORT.md`；
正式的领域适配研究需要每个设计 ≥10 个训练种子和更多设计，留作后续工作。

**P0 方法主线缺口（`results/route_b/p0_gaps/`）。**

*Route B × `hybrid_swap`（clean 2-fold 种子交叉拟合，11 实例 × 30 种子）。*
`hybrid_learn_insert` 0.751571 vs `hybrid_swap` 0.751731：delta −0.000161，75/50 胜（205 平），
p = 0.23——不显著；`hybrid_random_insert` 0.751531 给出 −0.000201（p = 0.049），
`hybrid_learn_insert` vs `hybrid_random_insert` 为 +0.000040（p = 0.29）。与静态线相比，
`hybrid_learn_insert` vs `static_swap` 为 +0.000473（p = 0.70），vs clean 静态 `learn_insert`
（0.750948）为 +0.000624（p = 0.62）；在 n200/n300 上比静态 `learn_insert` 低 0.000322 / 0.001053
（p = 0.81 / 0.32）。在自由轮廓基准上，学习顺序与 hybrid 自适应策略都没有额外增益。

*预算/规模自适应候选族选择。* `--ranker-families auto` 在系统化 swap fallback 预算可覆盖
全部 `n(n-1)/2` 对时选 insertion，否则选 swap；`--ranker-refresh-min auto` 对 insert 用
refresh 1、对 swap 用 1000。现代设计（20 种子 × 3 预算）三个预算都选 insert，且与
`learn_insert` 逐位一致（每预算 80/80 打平；如 1.0E 0.599166、0.5E 0.608105、0.25E 0.617940）。
合成 n500/n1000（200k 压力预算）选 swap，与 `learn_swap_only` 逐位一致（0.615559 /
0.636884）。真实 532 宏 `ariane_x4`（10 种子，零样本）：全预算 `E = 1,164,000` 选 insert，
与 `learn_insert` 一致（0.596696 vs static 0.597046，−0.000350，7/3，p = 0.23；
`learn_swap` 0.596710，−0.000336，8/2，p = 0.014）；缩减预算 `0.25E = 291,000` 选 swap，
与 `learn_swap` 一致（0.612058 vs static 0.616766，**−0.004708**，10/0，p = 0.002），
而 `learn_insert` 在此退化（0.617973，+0.001207，1/9，p = 0.020）。

*固定轮廓 Route B（util 0.5–0.8，11 实例 × 10 种子，fold-B clean 模型）。*
`learn_insert` vs `static_swap` 配对 delta（每 util 110 对；两方法使用同一套完整 systematic
swap + insert + orientation 压缩）：util 0.50 −0.000119（33/28 胜，p = 0.71）；0.60 −0.000291
（40/24，p = 0.17）；0.70 −0.000053（29/34，p = 0.43）；0.80 −0.000882（31/30，p = 0.78）
——没有任何利用率显著。可行率不变（0.50 为 99.1%，0.60–0.80 为 100%），overflow 约为 0：
固定轮廓约束下学习型 insertion 顺序既不帮忙也不添乱，与自由轮廓结论一致。完整表见
`results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`。

**P1 排序器消融（`results/route_b/p1_gaps/ranker_ablation/`）。** 使用 9 个训练实例的候选日志
（30 种子共 2,016,182 行；seeds 1–15 训练 / 16–20 验证）以及 n200/n300 诊断日志（628,450 行，
seeds 1–4）。特征组消融（37 维 local 基线：验证 AUC 0.937 / top-5% recall 0.650；未见
n200/n300 AUC 0.879 / top-5% recall 0.517）：

| 配置 | 特征数 | 验证 AUC | 验证 rec@5% | 诊断 AUC | 诊断 rec@5% |
|---|---:|---:|---:|---:|---:|
| full_local_37 | 37 | 0.937 | 0.650 | 0.879 | 0.517 |
| drop_position | 29 | 0.808 | 0.306 | 0.757 | 0.148 |
| drop_area_aspect | 30 | 0.926 | 0.607 | 0.866 | 0.485 |
| drop_hpwl_net | 20 | 0.933 | 0.590 | 0.885 | 0.520 |
| drop_tree | 31 | 0.936 | 0.628 | 0.878 | 0.501 |
| drop_pair | 29 | 0.835 | 0.322 | 0.768 | 0.269 |
| drop_type | 32 | 0.916 | 0.475 | 0.862 | 0.452 |
| module_only | 13 | 0.911 | 0.574 | 0.864 | 0.471 |
| pair_type_only | 24 | 0.774 | 0.344 | 0.713 | 0.169 |

位置与配对特征是最重要的特征组（去掉后验证 AUC 降 0.10–0.13，未见 n200/n300 上降
0.11–0.12）；面积/长宽比、HPWL/网络和树特征有较大冗余（去掉 HPWL/网络后未见实例 AUC 仍有
0.885）；去掉候选类型 one-hot 后 AUC 仍有 0.916。训练实例数缩放（嵌套 3/6/9 个实例，
同 37 特征）验证 AUC 为 0.779/0.878/0.937，未见 n200/n300 AUC 为 0.765/0.809/0.879
（top-5% recall 0.165/0.331/0.517），零样本迁移随训练实例覆盖单调提升；完整表与下游
n200/n300 压缩结果见 `ranker_ablation/RANKER_ABLATION.md` 与
`RANKER_ABLATION_DOWNSTREAM.md`。下游 n200/n300 压缩（seeds 1–4；`static_swap` 0.664602）：
`full_local_37` 0.664695（vs static +0.000093——中性，与上面的筛选表一致）；所有消融模型
都比 `static_swap` 更差（`drop_pair` +0.001421、`pair_type_only` +0.001686、`drop_area_aspect`
+0.002392、`drop_position` +0.001224、`inst3` +0.001293、`inst6` +0.000654、`drop_type`
+0.001016、`module_only` +0.000949、`drop_tree` +0.001279；`drop_hpwl_net` −0.000013）。
离线排序指标与下游代价的排序一致；消融说明在全预算下，更弱的排序器会把本已中性的变体
变成有害的变体。

**P1 50 种子复核（`results/route_b/p1_gaps/s50_summary/S50_REPORT.md`）。** 新增 seeds 31–50
（static_swap / hybrid_swap / learn_insert / random_insert；11 实例与现代组 4 设计；11 实例
seeds31–50 使用从未见过这些种子的 fold-A 模型 `ranker_seed1_15.txt`）。50 种子配对结果：

| 组 | 比较 | n | mean diff | 95% CI | 胜/负/平 | p | dz | rank-biserial |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 11 实例 | learn_insert vs static_swap | 550 | −0.000147 | [−0.000308, +0.000014] | 112/82/356 | 0.0486 | −0.076 | −0.163 |
| 11 实例 | random_insert vs static_swap | 550 | −0.000093 | [−0.000283, +0.000097] | 109/83/358 | 0.081 | −0.041 | −0.145 |
| 11 实例 | learn_insert vs random_insert | 550 | −0.000054 | [−0.000218, +0.000110] | 73/80/397 | 0.54 | −0.028 | +0.057 |
| 11 实例 | hybrid_swap vs static_swap | 550 | −0.000047 | [−0.001308, +0.001215] | 264/264/22 | 0.91 | −0.003 | +0.006 |
| 11 实例 | learn_insert vs hybrid_swap | 550 | −0.000100 | [−0.001361, +0.001160] | 262/269/19 | 0.78 | −0.007 | −0.014 |
| 现代组 | learn_insert vs static_swap | 200 | −0.000973 | [−0.001327, −0.000619] | 135/54/11 | **4.3e-13** | −0.381 | −0.608 |
| 现代组 | random_insert vs static_swap | 200 | −0.000734 | [−0.000981, −0.000488] | 136/52/12 | **2.3e-12** | −0.412 | −0.590 |
| 现代组 | learn_insert vs random_insert | 200 | −0.000239 | [−0.000501, +0.000024] | 111/69/20 | **0.0020** | −0.126 | −0.265 |
| 现代组 | hybrid_swap vs static_swap | 200 | +0.000507 | [−0.001054, +0.002068] | 93/107/0 | 0.61 | +0.045 | +0.042 |
| 现代组 | learn_insert vs hybrid_swap | 200 | −0.001480 | [−0.003034, +0.000074] | 120/80/0 | 0.046 | −0.132 | −0.162 |

50 种子下结论不变。自由轮廓 11 实例上 `learn_insert` 相对 `static_swap` 仅处于显著性边缘
（p = 0.049，dz = −0.08），与 `random_insert` 无法区分（p = 0.54，无实例 Holm 显著）；在未见的
现代设计组上则明确优于两者（vs `static_swap` p = 4.3e-13，3/4 实例；vs `random_insert`
p = 0.0020，1/4）。`hybrid_swap` vs `static_swap` 在两组都打平（p = 0.91 / 0.61）；
`learn_insert` vs `hybrid_swap` 在现代设计组显著（p = 0.046），在 11 实例上不显著（p = 0.78）。

**P1 wall-clock、time-quality 与 refresh 开销（`results/route_b/p1_gaps/time_quality/`）。**
现代设计（20 种子，1.0E）：`static_swap` 223.6s、`learn_insert` 271.2s（1.21×）、`learn_swap`
234.0s（1.05×）、`random_insert` 239.2s（1.07×）——加载器修正重跑中以 14 个并发 worker 测得，
只有比值有意义。post 压缩质量曲线（平均 cost 对 0.4E post 预算比例）与 eval-to-target 轨迹见
`TIME_QUALITY.md` / `time_quality_modern.png`；`learn_insert` 在 74% 的配对中达到 static 最终
代价，平均 post 评价数约减少 3.08×。refresh 间隔敏感性（`--ranker-refresh-min`）：

| refresh_min | n200/n300（4 种子）cost | 时间(s) | 现代组（4 设计 × 3 种子）cost | 时间(s) |
|---:|---:|---:|---:|---:|
| 1 | 0.665407 | 97.4 | 0.599513 | 174.5 |
| 10 | 0.665407 | 97.8 | 0.599337 | 175.0 |
| 50 | 0.665407 | 96.8 | 0.599571 | 174.6 |
| 100 | 0.665434 | 91.7 | 0.599736 | 156.4 |
| 1000 | 0.666151 | 73.1 | 0.599988 | 139.7 |

在 n200/n300 上 refresh=1000 节省 25% 时间但损失 +0.00074 cost；现代组节省 20% 时间、损失
+0.00048 cost（时间在同一并发负载下测得，只有比值有意义）。因此 `--ranker-refresh-min auto`
对 insert 排序压缩使用 refresh=1（保质量），对 swap 排序压缩使用 1000（预算饱和的大实例）；
未额外实现特征缓存。

**外部 SOTA：官方工具结果（`results/external_sota_official/`）——在修正 GSRC 加载器之前测得。**
三个工具已在用户态 WSL2 环境内从官方源码构建并运行（RTX 4060 Laptop 8 GB、CUDA 11.8、
torch 2.0.1+cu118；确切 commit、全部兼容性补丁与基准转换见
`results/external_sota_official/ENVIRONMENT.md`）：官方 DREAMPlace（master `4adf954`）、RePlAce
（OpenROAD `global_placement` v2.0-17598 与 2020 年 standalone 二进制 `7c07cff` 两条官方路径）、
AutoDMP（NVlabs `866a1cb`，内嵌 DREAMPlace fork + 官方 MOBOHB tuner）。11 个基准经
`scripts/official_sota/bench.py` 转换为 LEF/DEF 与 bookshelf——该转换复刻的是**当时**的仓库
加载器，包括"模块名数字当坐标"的 bug，因此工具看到的是被撑宽的 n50–n300 单元。**其得分
因此不能与本 README 其余部分修正后的结果相比较**，该报告中的"本方法"各列也是在同样的修复前
实例上测得的（该报告还把无压缩的 `static` 组标成了 `static_swap`；`analyze_official.py` 现在
已把两者区分开）。保留这份运行记录是因为它记录了各工具在纯宏网表上的行为方式；转换正确性
由零误差的线长交叉验证锚定（n100 上 `--term-mode fixed` 两条输入路径均完全一致），所有布局
都用 `floorplan.exe --eval-placement` 按同一 cost/合法性/可行率标准评分（外部工具优化各自
目标、不共享我们的评估预算，因此只比较同一标准下的得分，运行时间单独报告）。修复前实例上的
固定轮廓 11 实例平均 cost：

| util | DREAMPlace 默认 | DREAMPlace bins512 | RePlAce (OpenROAD) | RePlAce (standalone) |
|---|---:|---:|---:|---:|
| 0.50 | 0.4919 | **0.4560** | 0.7079 | 0.5365 |
| 0.60 | 0.5321 | **0.4681** | 0.6587 | 0.5287 |
| 0.70 | 0.5120 | **0.4781** | 0.6030 | 0.5242 |
| 0.80 | 0.5358 | **0.4839** | 0.5792 | 0.4825 |

工具行为（与基准修正无关，因为关乎发散而非排名）：(i) DREAMPlace 工具默认的 bin 启发式在
纯宏设计上退化为 2×2 网格，其密度权重更新发散（合法率 58–82%）；512×512 密度网格（AutoDMP
作为 base 配置发布的取值）在 97–100% 的运行中保持合法。(ii) RePlAce 在 ami49 与 n300 上
直接发散（`GPL-0305`），2020 年 standalone 二进制在约一半实例上停滞；其全局布局用与分析
重实现相同的 skyline 合法化器合法化。(iii) 官方 AutoDMP fork（2023）在**全部 11 个基准**上、
在所有测试过的配置下发散——base 配置（132 跑）、官方 tuner 对每个设计的搜索（单目标 BOHB，
每设计 5 迭代，apte 另加 README 的 20 迭代预算）、以及 NVIDIA 迁移来的最优配置——均报告
`placement failed`、rsmt = inf；tuner 机制本身经兼容性修复后验证可用（ENVIRONMENT.md 有全部
记录）。运行时间：外部工具每跑 2 秒–16 分钟（中位数 DREAMPlace ~32 秒、RePlAce ~3–92 秒）。
作为参照，在**修正后**的实例上本方法 util 0.5–0.8 的固定轮廓均值为 0.4100/0.4067/0.4050/0.4033
（静态 SA、无压缩、30 种子）与 0.3929/0.3909/0.3912/0.3860（`static_swap`、10 种子；固定轮廓下 Route B 为中性）；
直接比较需等三个工具在修正后的基准上重跑。

**外部 SOTA 风格分析布局基线（`results/external_sota/`）——已被上面的官方结果取代，仅留作
参考；同样在加载器修正前测得。** 在官方工具得以运行之前，曾构建可复现的分析布局重实现
（`replace_style`、`dreamplace_style`、`autodmp_style`，全部经 skyline 合法化并用同一评估器）。
其固定轮廓均值（0.50–0.80：replace_style 0.6053–0.6075、dreamplace_style 0.5460–0.5596、
autodmp_style 0.5158–0.5367）在定性上与官方结果一致，但**不是**官方工具数字；详见
`results/external_sota/REPORT.md`。

**局限。** 在自由轮廓 MCNC/GSRC 11 实例上，学习型排序器相对 `static_swap` 在 30 种子下无显著
增益（−0.000150，p = 0.13），50 种子下仅处于显著性边缘（−0.000147，p = 0.049，dz = −0.08），
且与随机 insertion 顺序无法区分（50 种子 p = 0.54）；固定轮廓（util 0.5–0.8，p ≥ 0.17）与全预算
n200/n300 上同样如此。其显著增益仅限于未见的现代设计组（30 种子 vs `static_swap` −0.0011、
vs `random_insert` −0.0002；50 种子确认）与预算饱和的 swap 压缩（合成 n500/n1000 的 200k 缩减
预算、`ariane_x4` 的 0.25E）；n500/n1000 为合成数据，后者只是压力测试而非基准结果。排序器带来
墙钟开销（现代设计组约 1.2×，refresh=1；见 `p1_gaps/time_quality/` 的 refresh 间隔与 time-quality
分析），且加载器修正重跑的全部计时都是在共享笔记本上以 14–24 个并发进程测得，绝对运行时间
不可与单进程测量比较。现代设计组是 NanGate45 网表的宏模块投影，与完整 Circuit Training
proxy cost 结果不能直接比较。每设计 3 个日志种子的领域适配并不优于零样本迁移，不进入主结果。

---

## 4. 目录结构

```
.
├─ data/
│   ├─ mcnc/                   apte, xerox, hp, ami33, ami49（*.block + *.nets）
│   ├─ gsrc/                   n10, n30, n50, n100, n200, n300（*.hardblocks + *.nets + *.pl）
│   ├─ modern/                 ariane, blackparrot, mempool, nvdla（转换的 NanGate45 设计）
│   ├─ large/                  ariane_x4（532 硬宏，转换的 ariane_X4_xflip_yflip）
│   └─ synthetic/              n500, n1000（由 n300 分布生成的压力测试实例）
├─ include/
│   ├─ floorplan.h             核心数据结构与接口
│   └─ ranker.h                候选特征、离线树模型、在线策略
├─ src/
│   ├─ instance.cpp            MCNC / GSRC / 现代设计基准读取
│   ├─ btree.cpp               B*-Tree、轮廓解码、算子（apply/undo）
│   ├─ cost.cpp                合法性检查、HPWL、面积/空白率/代价
│   ├─ sa.cpp                  SA 驱动：规范组、自适应/hybrid、压缩
│   ├─ ranker.cpp              学习型压缩候选排序（Route B）
│   ├─ parquet_sa.cpp          Parquet 风格 fast-SA 基线
│   ├─ sp_sa.cpp               Sequence-Pair SA 基线
│   └─ main.cpp                单次运行命令行入口
├─ tests/test_floorplan.cpp    95 项断言：解码、算子、代价、解析器、SA/基线、现代设计数据
├─ config/
│   ├─ default.conf            共享实验配置
│   └─ static_probs.conf       调优静态概率（0.20, 0.60, 0.20）
├─ scripts/
│   ├─ tune_static.py          调参集上的静态概率网格搜索
│   ├─ run_experiments.py      四组规范批量驱动
│   ├─ run_variant.py          任意变体 / 种子区间驱动（支持 trace）
│   ├─ run_ablation.py         组件消融运行器（写原始 CSV）
│   ├─ analyze_ablation.py     组件消融统计与 CD 图
│   ├─ analyze_anytime.py      anytime 收敛分析
│   ├─ run_p0_all.py           P0 实验套件一键驱动
│   ├─ analyze_p0.py           P0 汇总、配对检验、Friedman/Nemenyi、图
│   ├─ run_modern_all.py       现代设计基准套件驱动
│   ├─ analyze_modern.py       现代设计汇总、配对检验、图
│   ├─ convert_macroplacement.py  MacroPlacement 网表到仓库格式的转换器
│   ├─ convert_gsrc.py         UCSC/GSRC 到仓库格式的转换器（含自检）
│   ├─ gen_synthetic_gsrc.py   n500/n1000 合成实例生成器
│   ├─ collect_candidates.sh   训练候选特征/标签日志采集
│   ├─ collect_diag.sh         留出实例诊断日志采集
│   ├─ train_ranker.py         HistGradientBoosting 训练 + 文本树导出
│   ├─ eval_ranker.py          离线排序指标（AUC/AP/top-k）
│   ├─ run_route_b.py          Route B 实验运行器（JSON spec）
│   ├─ analyze_route_b.py      Route B 配对统计
│   ├─ analyze_route_b_clean.py  clean 2-fold 30 种子 Route B 统计
│   ├─ analyze_route_b_p0.py   P0 方法主线缺口：hybrid×Route B、auto 候选族、固定轮廓、大规模
│   ├─ ablate_ranker.py        排序器特征组与训练实例数消融
│   ├─ analyze_ranker_ablation_downstream.py  消融模型的下游压缩评估
│   ├─ analyze_route_b_s50.py  50 种子关键配对复核（11 实例 + 现代组）
│   ├─ analyze_time_quality.py time-quality 曲线与 refresh 间隔开销
│   ├─ external_sota.py        RePlAce/DREAMPlace/AutoDMP 风格分析布局 + skyline 合法化
│   ├─ run_external_sota.py    外部基线并行运行器（调用 C++ --eval-placement 精确评估）
│   ├─ analyze_external_sota.py 外部基线与本方法的统一口径对比
│   ├─ analyze_route_b_trace.py  Route B eval-to-target / post-trace 分析
│   ├─ analyze_route_b_screen.py  n200/n300 Route B 筛选表（基线取自主表）
│   ├─ run_modern_route_b.py   现代设计 Route B：全/缩减预算 + trace
│   ├─ analyze_modern_route_b.py  现代 Route B 统计、预算饱和、eval-to-target
│   ├─ run_modern_domain_adapt.py  留一现代设计排序器适配
│   ├─ analyze_fixed_outline.py  固定轮廓 util 0.10/0.25 汇总
│   ├─ summary_main11.py       30 种子主表各表（REPORT_TABLES.md、main11/README.md）
│   ├─ rerun_main11_seed1.py   重新采集主表种子 1 的轨迹 / 最优布局
│   ├─ rerun_a0fix*.py, run_a0fix_batch*.sh   加载器修正后受影响结果集的重跑
│   │                          （2026-12；暂存到 results/a0fix/，原始 spec 原样重跑）
│   └─ merge_a0fix*.py         把暂存的修正行合并回原结果树
├─ results/
│   ├─ main11/                 11 实例主表（20 种子）+ 变体、种子 1 轨迹/布局
│   ├─ fixed_outline/          固定轮廓 util 0.10/0.25（960 次）
│   ├─ ablation/               组件消融汇总 + raw/（30 种子）
│   ├─ p0/                     P0 套件：sota、fixed_outline 0.5-0.8、alpha、hybrid_ablation、
│   │                          compaction_sensitivity、main30、summary/P0_REPORT.md
│   ├─ modern/                 现代设计结果：基础 20 种子 CSV、route_b/（Route B 全/缩减预算
│   │                          + traces）、route_b_s30/、s30/、route_b_da/、summary/
│   │                          （表格、图、eval-to-target、预算饱和）
│   ├─ route_b/                Route B 学习型压缩：REPORT.md、clean/（clean 30 种子主结果）、
│   │                          main12/main24（归档 in-sample）、large/、p0_gaps/（hybrid×Route B、
│   │                          auto 候选族、固定轮廓、ariane_x4）、p1_gaps/（排序器消融、50 种子
│   │                          复核、time-quality/refresh）、SCREEN_ANALYSIS.md、模型文件、
│   │                          修正前的探索性筛选集（历史数据）
│   ├─ external_sota_official/ 官方 DREAMPlace/RePlAce/AutoDMP 运行（修正前，见其 README）
│   ├─ raw/, summary/          早期 10 实例结果与筛选运行——在加载器修正前测得，
│   │                          仅作历史数据保留（不被引用）
├─ docs/
│   └─ PLAN.md                 研究路线图与 P0/P1 实验计划
├─ Makefile / build.sh / build.bat
└─ README.md
```

## 5. 构建与测试

需要 C++17 编译器（开发环境为 MSYS2 UCRT64 g++ 16.2.0）。

```bash
# Windows
build.bat
# Git Bash / MSYS2
./build.sh
# 或
make
```

产物：`bin/floorplan.exe` 与 `bin/test_floorplan.exe`。

> 构建时静态链接 C++ 运行时（`-static-libgcc -static-libstdc++`），避免 PATH 中其他
> MinGW 安装的 `libstdc++-6.dll` 版本不匹配。

运行测试：

```bash
./bin/test_floorplan.exe data
```

95 项断言覆盖：手算解码坐标、右孩子放置、旋转、500 棵随机树、算子 apply/undo 精确还原、
代价手算、MCNC/GSRC 解析器、自适应概率约束、SA 不变量、确定性，以及两个额外基线。

## 6. 数据

| 家族 | 实例 | 格式 |
|---|---|---|
| MCNC | apte(9), xerox(10), hp(11), ami33(33), ami49(49) | `*.block`（轮廓、模块尺寸、端子坐标）+ `*.nets` |
| GSRC | n10(10), n30(30), n50(50), n100(100), n200(200), n300(300) | `*.hardblocks`（hardrectilinear 矩形）+ `*.nets` + `*.pl`（端子坐标） |
| 现代设计 | ariane(133), blackparrot(220), mempool(324), nvdla(128) | `*.hardblocks` + `*.nets` + `*.pl`，由 MacroPlacement NanGate45 网表转换 |
| 大规模真实设计 | ariane_x4(532) | `*.hardblocks` + `*.nets` + `*.pl`，由 MacroPlacement `ariane_X4_xflip_yflip` 转换 |
| 合成实例 | n500(500), n1000(1000) | `*.hardblocks` + `*.nets` + `*.pl`，按 n300 尺寸/net degree 分布生成 |

- MCNC 数据为经典 `*.block` / `*.nets` 布局；GSRC 与现代设计为 UCSC bookshelf 布局
  （`NumHardRectilinearBlocks`、`hardrectilinear`、`NetDegree`、`.pl`）。
- GSRC `n10` 由官方 GSRC 文件通过 `scripts/convert_gsrc.py` 转换
  （`python scripts/convert_gsrc.py --selftest` 运行合成样例与 n10 往返检查）。
- GSRC `n30` / `n50` 已与第二个独立来源交叉核对（模块尺寸与总面积一致：
  208591 / 198579）。
- 现代设计组由开源 [TILOS-AI-Institute/MacroPlacement](https://github.com/TILOS-AI-Institute/MacroPlacement)
  NanGate45 网表通过 `scripts/convert_macroplacement.py` 转换：硬宏作为可移动模块；
  标准单元簇（soft macro）作为固定端子（初始坐标）；网络由 pin 连通分量投影到硬宏与软宏
  端子；度数 > 100 的全局网络与不含硬宏的网络被剔除。逐实例统计与转换规则见
  `data/modern/README.md`。
- 合成实例 `n500` / `n1000` 由 `scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸与 net degree
  分布重采样生成；在 Route B 中作为预算饱和压力测试（200k 评价预算），不纳入 11 实例主表。
- `data/large/ariane_x4` 由同一 MacroPlacement 转换器从
  `CodeElements/SimulatedAnnealingGWTW/test/ariane_X4_xflip_yflip` 转换（532 个硬宏、
  2081 条网络、387 个端子），详见 `data/large/README.md`；用于真实大规模设计零样本测试
  （全预算 `E = 1,164,000` 与缩减预算 `0.25E = 291,000`）。
- 所有算法读取同一份文件；`A0` 与 `HPWL0` 每个实例计算一次并共享。

## 7. 用法

单次运行：

```bash
./bin/floorplan.exe --instance data/gsrc/n100.hardblocks --name n100 \
    --algo static --seed 1 --config config/default.conf --check
```

`--algo` 可取 `baseline`、`static`、`adaptive`、`eps0`、`parquet`、`sp`。

常用选项：

| 选项 | 含义 |
|---|---|
| `--seed N` | 随机种子 |
| `--evals N` | 覆盖评价预算（默认 `100000 + 2000*n`） |
| `--alpha F` | 代价权重（默认 0.5） |
| `--outline-util U` / `--outline-pen P` | 固定轮廓利用率与溢出惩罚 |
| `--probs a,b,c[,d]` | 静态 / SP 移动概率 |
| `--K N`、`--window N`、`--window-frac F`、`--eps F` | 自适应更新周期、滑动窗口、探索下限 |
| `--reward call\|best\|best2\|Tabs\|Trel` | 自适应收益定义 |
| `--prior a,b,c`、`--adapt-start F`、`--band F` | 先验引导的后期自适应与概率带宽 |
| `--n-ops 3\|4`、`--composite 1\|2\|3` | 算子集扩展 |
| `--restart-frac F`、`--reheat-frac F`、`--kick N`、`--restart-mode soft\|hard` | 停滞重启 |
| `--post-frac F`、`--post-mode 0\|1`、`--post-swap-frac F`、`--post-components MASK` | 退火后压缩 |
| `--post-ranker random\|guided\|learn\|online`、`--ranker-families MASK\|auto`、`--ranker-top-frac F`、`--ranker-top-k N`、`--ranker-rank-frac F`、`--ranker-insert-top N`、`--ranker-refresh-min N\|auto`、`--ranker-model FILE` | 学习型压缩候选排序（Route B）；`auto` 按 `post_budget` 与 `n(n-1)/2` 覆盖率自动选择 swap/insert |
| `--log-candidates FILE`、`--log-max N`、`--log-families MASK`、`--post-trace FILE` | 训练候选日志与压缩阶段轨迹 |
| `--term-mode scale\|fixed` | HPWL 端子处理 |
| `--trace F`、`--trace-stride N`、`--trace-frac F` | 收敛 / 算子轨迹 |
| `--placement F` | 写出最优布局（模块 w h x y rot） |
| `--eval-placement F`、`--eval-algo NAME`、`--eval-seed N` | 用本仓库精确 cost/合法性检查评估外部 placement |
| `--print-normalizer` | 输出 `name,n,area0,hpwl0,refW,refH,totalArea` 后退出 |
| `--out-csv F` | 追加一行结果 |
| `--check`、`--quiet` | 合法性检查与静默模式 |

批量示例：

```bash
# 四组规范（20 种子，11 实例）
python scripts/run_experiments.py --seeds 20 --workers 14

# 单个变体、指定种子区间
python scripts/run_variant.py --name hybrid_swap --algo adaptive \
  --extra "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10 \
           --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full" \
  --seeds 1-30 --out results/p0/main30/hybrid_swap.csv --workers 14

# 完整 P0 套件（main30、SOTA、固定轮廓 0.5-0.8、alpha、hybrid 消融、压缩、消融原始数据）
python scripts/run_p0_all.py --stage all --workers 14

# 现代设计基准组（Ariane、BlackParrot、MemPool、NVDLA；10 方法，20 种子）
python scripts/run_modern_all.py --seeds 1-20 --workers 14
python scripts/analyze_modern.py

# Route B 学习型压缩候选排序（单次运行，clean fold 模型）
./bin/floorplan.exe --instance data/gsrc/n100.hardblocks --name n100 \
  --algo static --seed 1 --config config/default.conf --probs 0.20,0.60,0.20 \
  --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full \
  --post-ranker learn --ranker-model results/route_b/clean/ranker_seed16_30.txt \
  --ranker-families 2 --ranker-top-frac 0.05 --ranker-refresh-min 1 \
  --ranker-rank-frac 0.25 --ranker-insert-top 100 --check

# Route B clean 批量 spec 与 2-fold 排序器训练
python3 scripts/run_route_b.py --spec results/route_b/clean/spec_clean.json
python scripts/train_ranker.py --logs-dir results/route_b/logs \
  --out-model results/route_b/clean/ranker_seed1_15.txt \
  --train-seeds 1-15 --val-seeds 16-30 \
  --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
python scripts/train_ranker.py --logs-dir results/route_b/logs \
  --out-model results/route_b/clean/ranker_seed16_30.txt \
  --train-seeds 16-30 --val-seeds 1-15 \
  --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
python scripts/analyze_route_b_clean.py

# P0 方法主线缺口：hybrid×Route B、预算/规模自适应候选族、固定轮廓 Route B、ariane_x4 大规模零样本
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_hybrid.json
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_auto_large.json
python scripts/run_modern_route_b.py --variants learn_auto --budgets 1.0,0.5,0.25 \
  --seeds 1-20 --workers 15 --out-dir results/route_b/p0_gaps/modern_auto
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_fixed_outline.json
python scripts/run_route_b.py --spec results/route_b/p0_gaps/spec_large_real.json
python scripts/analyze_route_b_p0.py

# P1 排序器消融、50 种子复核与 time-quality / refresh 开销
bash scripts/collect_candidates.sh results/route_b/p1_gaps/logs $(seq 1 20)
bash scripts/collect_diag.sh results/route_b/p1_gaps/logs_test \
  "n200:data/gsrc/n200.hardblocks n300:data/gsrc/n300.hardblocks" "1 2 3 4"
python scripts/ablate_ranker.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/ranker_ablation/spec_downstream.json
python scripts/analyze_ranker_ablation_downstream.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_s50_main.json
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_s50_modern.json
python scripts/analyze_route_b_s50.py
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_refresh_small.json
python scripts/run_route_b.py --spec results/route_b/p1_gaps/spec_refresh_modern.json
python scripts/analyze_time_quality.py

# 统一口径下的外部 SOTA 风格分析布局基线
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances main11 --utils 0.5,0.6,0.7,0.8 --seeds 1-3 --workers 8 \
  --out-dir results/external_sota
python scripts/analyze_external_sota.py
python scripts/run_external_sota.py --methods replace_style,dreamplace_style,autodmp_style \
  --instances modern --utils 0.5 --seeds 1-2 --workers 8 --out-dir results/external_sota_modern

# 现代设计 Route B：零样本全/缩减预算、30 种子扩展、领域适配
python scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 1.0 --seeds 1-20 --workers 14 --traces --out-dir results/modern/route_b
python scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 0.5,0.25 --seeds 1-20 --workers 14 --out-dir results/modern/route_b
python scripts/analyze_modern_route_b.py
python scripts/run_modern_domain_adapt.py --collect-seeds 1-3 --eval-seeds 1-10 --workers 14

# 汇总与统计
python scripts/analyze_p0.py
python scripts/analyze_ablation.py
```

## 8. 参数

| 参数 | 取值 |
|---|---|
| 代价 | `alpha * A/A0 + (1 - alpha) * HPWL/HPWL0`，`alpha = 0.5` |
| 归一化 | `A0 = sum(模块面积)`，`HPWL0 = 种子 0 初始布局的 HPWL` |
| 初始温度 | 300 次探测移动；`T0 = 平均正向变差 / ln(1/0.90)` |
| 温度调度 | 100 级，`lambda = (1e-4)^(1/99)`，`T_end = 1e-4 * T0` |
| 预算 | `100000 + 2000*n` 次评价 |
| 自适应更新周期 | `K = 100` 次评价 |
| 自适应窗口 | `W = 5000` 次评价（`config/default.conf`） |
| 探索下限 | `eps = 0.05`（`eps0` 强制 0） |
| 静态概率 | `0.20 / 0.60 / 0.20`（`config/static_probs.conf`） |
| 调参集 / 测试集 | apte, xerox, hp, n100 / ami33, ami49, n10, n30, n50, n200, n300 |
| 种子数 | `results/main11` 与现代基础表 20 种子；现代 Route B 关键对比（`s30`/`route_b_s30`）30 种子；P0 主表/SOTA/固定轮廓/hybrid/消融 30 种子；alpha/压缩敏感性 20 种子；hybrid×Route B（`p0_gaps/hybrid`，clean 2-fold）30 种子；现代 `learn_auto`（3 预算）20 种子；固定轮廓 Route B（`p0_gaps/fixed_outline`，fold-B clean）与 `ariane_x4`（`p0_gaps/large_real`）10 种子 |

## 9. 环境

| 用途 | 工具 |
|---|---|
| 核心求解器 | C++17，g++ 16.2.0（MSYS2 UCRT64），`-O2`，静态 C++ 运行时 |
| 构建 | Makefile / build.sh / build.bat |
| 实验与分析 | Python 3.13.9（Anaconda），pandas 2.3.3，NumPy 2.3.5，Matplotlib 3.10.6，SciPy 1.16.3 |
| 排序器训练 | scikit-learn 1.7.2（`HistGradientBoostingClassifier`）；导出的树模型由 C++ 直接推理，无运行时依赖 |
