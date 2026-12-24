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
| `static_swap`（静态 SA + 完整压缩） | **0.7693** | −0.00439（11/11 Holm 显著） |
| `hybrid_swap`（先验+带宽自适应 + 完整压缩） | 0.7700 | −0.00370 |
| `adaptive_swap`（best2 自适应 + 完整压缩） | 0.7706 | −0.00311 |
| `static_post`（静态 SA + 插入压缩） | 0.7715 | −0.00220 |
| `static_ref`（静态 SA，无压缩） | 0.7737 | 0 |
| `baseline`（三算子均匀 1/3） | 0.7752 | +0.00148 |
| `sp`（Sequence-Pair SA 基线） | 0.7762 | +0.00251 |
| `adaptive_official`（滑动窗口自适应） | 0.7779 | +0.00424 |
| `parquet`（Parquet 风格 fast-SA 基线） | 0.7827 | +0.00897 |
| `eps0`（无探索下限的自适应） | 0.7827 | +0.00902 |

`static_swap` 与 `hybrid_swap` 统计打平（配对差 +0.00069，Wilcoxon p = 0.413）；
`static_swap` 是总体最优配置。系统化退火后压缩是主要的质量杠杆，而自适应算子选择在先验良好
且带概率带宽时可以达到静态水平。

**学习型压缩（Route B）。** 在 11 实例 × 30 种子、干净 2-fold 种子交叉拟合口径下
（fold 模型分别只用 9 个训练实例的 seeds 1–15 / 16–30 训练，并评估另一半种子；n200/n300
为未见实例），`learn_insert` 将平均 cost 从 0.769315（`static_swap`）降到 0.768749
（−0.000565，胜/负 84/43，Wilcoxon p = 1.29e-5；n100+ −0.001564，p = 6.24e-4；
n200+n300 −0.001762，p = 8.59e-3）。扩展到 **50 种子**（seeds 31–50 使用 fold-A 模型，
未见这些种子）后，`learn_insert` 为 0.769140 vs `static_swap` 0.769717（−0.000577，
142/62 胜，p = 1.35e-8），相对 `random_insert` 为 −0.000251（91/64，p = 0.0304）；
现代设计 × 50 种子 `learn_insert` 0.595604 vs `static_swap` 0.596158（−0.000554，
p = 1.28e-7）、vs `random_insert` −0.000208（p = 0.00163）。合成 n1000 在 200k 评价压力
预算下 `learn_swap_only` 4/4 种子胜出（−0.0141），n200/n300 上达到静态最终代价所需后处理
评价约减少 1.9×。旧 `main12`/`main24` 使用了在 seeds 1–20 上训练的模型，属于训练集内/泄漏
结果，已归档，不进入论文主表。详见 3.7 节与 `results/route_b/REPORT.md`。

**P0 方法主线缺口（2026-12-20）。** 补充实验补齐方法主线缺口（详见 3.7 节与
`results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`）：(i) Route B × `hybrid_swap` 相对
`hybrid_swap` 改善 −0.000478（82/40 胜，p=2.6e-4），但 `hybrid_random_insert` 也有
−0.000498（p=9.1e-5），`hybrid_learn_insert` vs `hybrid_random_insert` 为 +0.000020
（p=0.935）；静态 `learn_insert` 仍是总体最优（0.768749 vs 0.769531）。(ii) 预算/规模自适应
候选族选择（`--ranker-families auto`）在系统化 swap fallback 可覆盖 `n(n-1)/2` 对时选
insert，否则选 swap；在现代设计 1.0E/0.5E/0.25E 上与 `learn_insert` 逐位一致（80/80 打平），
在合成 n500/n1000 上与 `learn_swap_only` 逐位一致；在真实 532 宏 `ariane_x4` 上全预算选
insert（0.699315 vs static 0.701020，p=0.027），0.25E 选 swap（0.823352 vs 0.828452，
p=0.049），避开了 0.25E 下 insert-first 的退化（0.828959）。(iii) 固定轮廓 Route B（util 0.5–0.8）在不损害可行性的前提下保持学习型压缩增益：配对 delta
在 util 0.50 为 −0.000786（p=0.0030）、0.60 为 +0.000038（p=0.541）、0.70 为 −0.000551
（p=0.415）、0.80 为 −0.001060（p=0.0056）；两方法可行率均为 99.1%/100%。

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
| `--trace-frac F` + `scripts/analyze_anytime.py` | anytime 收敛指标（AUC、胜率、time-to-target） | 自适应与静态曲线统计上不可区分（AUC +0.05%）；自适应约在 87% 预算时达到静态最终代价 |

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
  运行；2,028,518 条候选评价，882 条正样本（0.043%）。通过 `--log-candidates` 记录 SA 最优
  状态与候选标签。采用 2-fold 种子交叉拟合训练两个模型：fold A 训练 seeds 1–15
  （1,016,743 行 / 449 正例；验证 seeds 16–30：AUC 0.932，AP 0.0101，top-5% recall 0.624）；
  fold B 训练 seeds 16–30（1,011,775 行 / 433 正例；验证 seeds 1–15：AUC 0.925，
  AP 0.0087，top-5% recall 0.575）。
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
  最优候选族与规模有关：n200/n300 上排序 insertion 最有效（swap 已被完整覆盖），
  n500/n1000 上排序 swap 最有效（swap 预算饱和）。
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
| `static_swap` | **0.7693** | 7.04% | −0.00439 | 0 |
| `hybrid_swap` | 0.7700 | 7.23% | −0.00370 | +0.00069 |
| `adaptive_swap` | 0.7706 | 7.41% | −0.00311 | +0.00128 |
| `static_post` | 0.7715 | 7.16% | −0.00220 | +0.00220 |
| `hybrid_post` | 0.7720 | 7.34% | −0.00170 | +0.00269 |
| `adaptive_post` | 0.7731 | 7.55% | −0.00058 | +0.00381 |
| `adaptive_restart` | 0.7736 | 7.53% | −0.00008 | +0.00432 |
| `static_ref` | 0.7737 | 7.27% | 0 | +0.00439 |
| `hybrid` | 0.7745 | 7.42% | +0.00083 | +0.00522 |
| `baseline` | 0.7752 | 7.30% | +0.00148 | +0.00587 |
| `adaptive_best2` | 0.7757 | 7.66% | +0.00198 | +0.00637 |
| `sp`（Sequence-Pair SA） | 0.7762 | 7.28% | +0.00251 | +0.00690 |
| `adaptive_composite` | 0.7773 | 7.67% | +0.00359 | +0.00798 |
| `adaptive_official` | 0.7779 | 7.50% | +0.00424 | +0.00863 |
| `parquet`（Parquet 风格 fast-SA） | 0.7827 | 8.43% | +0.00897 | +0.01336 |
| `eps0` | 0.7827 | 7.95% | +0.00902 | +0.01341 |

关键配对检验（Wilcoxon + Holm，每次比较 330 对）：

- `static_swap` vs `static_ref`：−0.00439，胜 215/0，p = 5.0e-37，11/11 实例显著；
- `hybrid_swap` vs `static_ref`：−0.00370，胜 197/129，p = 2.8e-5，2/11 显著；
- `hybrid_swap` vs `static_swap`：+0.00069，胜 155/163，p = 0.413，0/11 显著（打平）；
- `adaptive_official` vs `static_ref`：+0.00424，p = 2.4e-7，3/11 显著；
- `eps0` vs `static_ref`：+0.00902，p = 5.3e-16，6/11 显著；
- `sp` vs `static_ref`：+0.00251，p = 0.221；
- `parquet` vs `static_ref`：+0.00897，p = 2.9e-14，4/11 显著。

Friedman / Nemenyi（16 方法，N = 11）：chi2 = 69.19，p = 6.2e-9，CD = 6.96。
平均秩：`static_swap` 3.68、`hybrid_swap` 4.55、`static_post` 5.05、
`adaptive_swap` 5.55、`hybrid_post` 5.64、…、`adaptive_official` 12.0、`eps0` 13.09。

### 3.2 固定轮廓结果（GSRC 6 实例，30 种子）

| util | baseline cost / 可行率 | static cost / 可行率 | adaptive cost / 可行率 | eps0 cost / 可行率 |
|---|---:|---:|---:|---:|
| 0.10 | 0.7633 / 61.7% | **0.7217** / 60.0% | 0.7453 / **63.3%** | 0.7667 / 59.2% |
| 0.25 | 0.4335 / 95.0% | **0.4260** / **99.2%** | 0.4357 / 95.8% | 0.4365 / 97.5% |
| 0.50 | 0.4423 / 99.1% | **0.4382** / 99.4% | 0.4440 / 99.4% | 0.4434 / 99.4% |
| 0.60 | 0.4363 / 98.8% | **0.4347** / 99.1% | 0.4409 / 99.1% | 0.4434 / 99.7% |
| 0.70 | 0.4364 / 100% | **0.4332** / 100% | 0.4392 / 100% | 0.4417 / 100% |
| 0.80 | 0.4341 / 100% | **0.4316** / 100% | 0.4381 / 100% | 0.4391 / 100% |

静态 SA 在每个利用率下 cost 均最低。自适应在最紧轮廓（util 0.10）可行率最高
（63.3% vs 60.0%），但在 util 0.5–0.8 的 cost 上显著差于静态。

### 3.3 α 扫描与 Pareto 前沿（20 种子）

| α | baseline | static_ref | static_swap | hybrid_swap |
|---:|---:|---:|---:|---:|
| 0.00（纯 HPWL） | 0.4078 | 0.4066 | **0.4037** | 0.4038 |
| 0.25 | 0.6039 | 0.6044 | 0.6000 | **0.5987** |
| 0.50 | 0.7747 | 0.7737 | 0.7695 | **0.7693** |
| 0.75 | 0.9286 | 0.9263 | 0.9217 | **0.9212** |
| 1.00（纯面积） | 1.0626 | 1.0590 | 1.0581 | **1.0573** |

`static_swap` 与 `hybrid_swap` 在每个 `alpha` 下均领先，并主导逐实例的
（面积, HPWL）Pareto 前沿（各 35 个非支配点；baseline 20 个、`static_ref` 4 个）。

### 3.4 组件消融与压缩敏感性

静态 SA + 0.4E 压缩预算，11 实例，30 种子：

| 层级 | 平均 cost | 空白率 | 平均 post_gain | 平均 post_evals |
|---|---:|---:|---:|---:|
| 无压缩 | 0.7737 | 7.27% | 0 | 0 |
| 仅交换 | 0.7705 | 7.09% | 0.00320 | 38459 |
| 仅插入 | 0.7713 | 7.12% | 0.00245 | 49219 |
| 仅朝向 | 0.7737 | 7.26% | 0.00003 | 131 |
| 插入 + 朝向 | 0.7709 | 7.12% | 0.00282 | 55533 |
| **完整（交换 + 插入 + 朝向）** | **0.7693** | **7.04%** | **0.00439** | 56265 |

Friedman chi2 = 49.25，p = 2.0e-9，CD = 2.27；full vs none：胜 143/0，11/11 显著
（p = 2.3e-24）；full vs swap-only：9/11 显著。压缩预算敏感性（20 种子）：
post-frac 从 0.1 到 0.6，cost 从 0.7705 降到 0.7691（边际递减；0.4 已拿到约 93% 收益）；
swap-frac 从 0 到 0.75，cost 从 0.7711 降到 0.7694（约 0.5 后饱和）。
系统化遍历用约 56k 次评价达到与随机贪心（约 98k 次评价）相同的代价。

### 3.5 hybrid 组件消融（30 种子）

| 配置 | 平均 cost | Δ vs `static_ref` | Δ vs `adaptive_best2` |
|---|---:|---:|---:|
| `static_ref` | **0.7737** | 0 | −0.00198（p = 0.010） |
| `hybrid`（prior + band + late） | 0.7745 | +0.00083 | **−0.00115（p = 0.087）** |
| `prior_band` | 0.7747 | +0.00099 | −0.00099（p = 0.088） |
| `late` | 0.7753 | +0.00157 | −0.00041 |
| `late_prior` | 0.7753 | +0.00162 | −0.00036 |
| `prior` | 0.7755 | +0.00183 | −0.00015 |
| `adaptive_best2` | 0.7757 | +0.00198 | 0 |

Friedman p = 0.25。相对 `best2` 的改进主要来自 prior 与 band，但 hybrid 仍略逊于直接使用
调优静态概率。

### 3.6 现代设计基准组（Ariane、BlackParrot、MemPool、NVDLA；20 种子）

现代设计组由开源 NanGate45 MacroPlacement 网表转换而来（`data/modern/`）；每个实例含
128–324 个硬宏和 578–15116 条网络。10 个方法在相同预算与 `--check` 下对比：

| 方法 | ariane | blackparrot | mempool | nvdla | 总体 | 空白率 (%) | 时间 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hybrid_swap` | 0.6015 | 0.5934 | 0.5985 | 0.5892 | **0.5956** | 4.87 | 81.8 |
| `static_swap` | 0.6074 | 0.5927 | 0.5997 | 0.5902 | 0.5975 | 5.07 | 85.7 |
| `static_post` | 0.6084 | 0.5968 | 0.6062 | 0.5912 | 0.6007 | 5.21 | 71.9 |
| `adaptive_best2` | 0.6082 | 0.5996 | 0.6070 | 0.5922 | 0.6018 | 5.17 | 62.6 |
| `static_ref` | 0.6092 | 0.5987 | 0.6078 | 0.5917 | 0.6018 | 5.22 | 63.3 |
| `adaptive_official` | 0.6061 | 0.6053 | 0.6084 | 0.5951 | 0.6037 | 5.34 | 54.4 |
| `baseline` | 0.6104 | 0.6060 | 0.6115 | 0.5922 | 0.6050 | 5.30 | 63.8 |
| `eps0` | 0.6093 | 0.6051 | 0.6103 | 0.6036 | 0.6071 | 5.64 | 64.3 |
| `parquet` | 0.6228 | 0.6110 | 0.6221 | 0.5961 | 0.6130 | 6.87 | 67.5 |
| `sp` | 0.6279 | 0.6082 | 0.6164 | 0.6195 | 0.6180 | 7.06 | 76.8 |

配对检验（Wilcoxon + Holm，每次比较 80 对）：

- `hybrid_swap` vs `static_ref`：−0.00620，胜 60/20，p = 2.9e-7，3/4 实例显著；
- `static_swap` vs `static_ref`：−0.00437，胜 80/0，p = 7.8e-15，4/4 显著；
- `hybrid_swap` vs `static_swap`：−0.00184，胜 43/37，p = 0.136，0/4 显著；
- `static_post` vs `static_ref`：−0.00119，胜 80/0，p = 7.8e-15，4/4 显著；
- `adaptive_best2` vs `static_ref`：−0.00008，p = 0.98（打平）；
- `adaptive_official` vs `static_ref`：+0.00189，p = 0.057；
- `baseline` vs `static_ref`：+0.00317，p = 0.013；
- `eps0` vs `static_ref`：+0.00523，p = 2.4e-4；
- `parquet` vs `static_ref`：+0.01117，p = 1.4e-11；
- `sp` vs `static_ref`：+0.01614，p = 3.0e-14。

Friedman / Nemenyi（10 方法，N = 4）：chi2 = 31.26，p = 2.7e-4，CD = 6.77。
平均秩：`hybrid_swap` 1.25、`static_swap` 2.00、`static_post` 3.50、`static_ref` 4.75、
`adaptive_best2` 4.75、`adaptive_official` 5.50、`baseline` 7.25、`eps0` 7.25、
`parquet` 9.25、`sp` 9.50。

在现代设计组上 `hybrid_swap` 是总体最优配置（也是唯一低于 0.596 的方法），`static_swap` 第二；
二者在配对检验中打平，但都显著优于 `static_ref`、`baseline`、`eps0`、`parquet` 与 `sp`。
现代组略微偏向 `hybrid_swap`，而 11 实例 MCNC+GSRC 主表中 `static_swap` 领先 0.0007（同样不显著）。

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
| 总体（330 对） | 0.769315 | **0.768749** | **−0.000565** | 84/43 | **1.29e-5** |
| n100+（n100/n200/n300，90 对） | — | — | −0.001564 | 53/33 | 6.24e-4 |
| n200+n300（60 对） | — | — | −0.001762 | 34/26 | 8.59e-3 |
| small（其余 8 实例，240 对） | — | — | −0.000191 | 31/10 | 9.74e-4 |

`random_insert` vs `static_swap`：0.768966，delta −0.000349，胜/负 83/41，p = 2.5e-4。
直接配对 `learn_insert` vs `random_insert`：delta −0.000217，胜/负 52/41，**p = 0.355**
（不显著；n100+ −0.000412，p = 0.376；n200+n300 −0.000552，p = 0.389）。
逐实例 `learn_insert` vs `static_swap` delta（30 种子）：apte −0.00007、xerox −0.00084、
hp +0.00002、ami33 −0.00042（p=0.012）、ami49 −0.00016、n10 +0.00008、n30 −0.00006、
n50 −0.00007（p=0.018）、n100 **−0.00117**（p=0.0022，Holm 0.024）、n200 **−0.00210**
（p=0.020，Holm 0.162）、n300 −0.00143（p=0.191）。完整表见
`results/route_b/clean/CLEAN_ANALYSIS.md`。

旧 `main12`（11 实例 × 12 种子）与 `main24`（n200/n300 seeds 13–24）使用了在 seeds 1–20
上训练的 `ranker_model_small.txt`，属于训练集内/泄漏结果，**已归档，不进入论文主表**；
其中 n200/n300 因实例未见仍为实例级干净结果，但已被上面的 30 种子 clean 表取代。

**合成大规模实例（`n500`/`n1000`，4 种子，200k 评价压力预算）。** 合成实例由
`scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸/net degree 分布重采样生成。

| 实例 | `static_swap` | `learn_swap_only` | Delta | 胜 | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.800412 | 0.798905 | −0.001507 | 2/4 | 0.875 |
| n1000 | 1.110783 | 1.096649 | **−0.014133** | **4/4** | 0.125 |
| 合并 | — | — | −0.007820 | 6/8 | 0.078 |

n1000 上 static 的 80k 后处理预算只能覆盖约前 84 个节点的 pair（<17% 的 swap 对）；排序器覆盖
全部 499,500 个 swap 对并优先评估高价值候选（post_gain 0.0981 vs 0.0839）。`learn_insert`
在大规模上不占优（n500 +0.0017，n1000 −0.0060）：最优候选族取决于 swap 阶段的预算饱和程度。

**消融（n200/n300，seeds 1–4，8 对；`static_swap` = 0.762957）。**

| 变体 | Delta vs `static_swap` | 胜 | p |
|---|---:|---:|---:|
| learn insert top100 | **−0.003720** | 6/8 | 0.0547 |
| random insert top100 | −0.003270 | 7/8 | 0.0547 |
| guided insert top100 | −0.002418 | 6/8 | 0.25 |
| online insert top100（线性 logistic SGD） | −0.001071 | 5/8 | 0.25 |
| learn f1（仅 swap） | −0.001134 | 4/8 | 0.547 |
| learn f3（swap + insert） | −0.002126 | 5/8 | 0.312 |
| learn f5（swap + swap+rotate） | +0.000884 | 2/8 | 0.312 |
| learn f7（swap + insert + swap+rotate） | −0.000635 | 5/8 | 0.383 |
| learn insert top30 | −0.002586 | 4/8 | 0.461 |
| learn insert top200（仅 n200） | −0.003603 | 4/4 | 0.125 |
| learn swap-only，rankFrac=0.25 | −0.000246 | 4/8 | 0.844 |

**eval-to-target 加速（post-trace，n200/n300 seeds 1–4）。** 在 learn 最终达到或优于 static
最终代价的 6/8 个配对中，learn 达到 static 最终代价所需的 post 评价为 static 的
1/1.43–1/2.37（平均约少 1.9×）；例如 n200 seed 1：81,036 vs 161,648（1.99×），
n300 seed 3：117,553 vs 278,556（2.37×）。post-gain AUC 在多数配对中 learn 更高
（n200 均值 1972 vs 1588；n300 均值 3350 vs 2968）。

**现代设计零样本结果（Ariane、BlackParrot、MemPool、NVDLA；30 种子）。**
排序器只在 MCNC/GSRC 上训练，现代设计完全未见。

| 方法 | ariane | blackparrot | mempool | nvdla | 总体 | 时间 (s) |
|---|---:|---:|---:|---:|---:|---:|
| `learn_insert`（Route B） | 0.6043 | 0.5920 | 0.5986 | 0.5889 | **0.5960** | 80.7 |
| `hybrid_swap` | 0.6033 | 0.5934 | 0.5983 | 0.5899 | 0.5962 | 79.8 |
| `random_insert` | 0.6046 | 0.5925 | 0.5990 | 0.5889 | 0.5963 | 78.2 |
| `static_swap` | 0.6045 | 0.5929 | 0.5997 | 0.5890 | 0.5965 | 82.1 |
| `learn_swap`（Route B） | 0.6045 | 0.5929 | 0.6002 | 0.5890 | 0.5966 | 81.7 |
| `static_ref` | 0.6063 | 0.5987 | 0.6081 | 0.5905 | 0.6009 | 60.2 |
| `parquet` | 0.6188 | 0.6135 | 0.6211 | 0.5958 | 0.6123 | 64.5 |
| `sp` | 0.6293 | 0.6080 | 0.6163 | 0.6189 | 0.6181 | 72.4 |

配对检验（30 种子，120 对）：

- `learn_insert` vs `static_swap`：−0.000573，95% CI [−0.000788, −0.000359]，dz = −0.479，
  rank-biserial = −0.494，胜 72/38，p = 6.9e-6，2/4 实例 Holm 显著
  （blackparrot −0.00094，p = 8e-4；mempool −0.00115，p = 9e-5；ariane −0.00014，p = 0.61；
  nvdla −0.00007，p = 0.61）；
- `learn_insert` vs `random_insert`：−0.00030，胜 61/36，p = 0.0033，dz = −0.254；
- `learn_insert` vs `hybrid_swap`：−0.00027，胜 64/56，p = 0.755（打平）；
- `hybrid_swap` vs `static_swap`：−0.00030，胜 58/62，p = 0.626（打平）；
- `random_insert` vs `static_swap`：−0.000273，p = 0.0035，1/4 实例 Holm 显著；
- `learn_swap` vs `static_swap`：+0.000108，p = 0.053（中性）；
- `parquet` vs `static_swap`：+0.01576，p = 4.7e-19，4/4 显著；
- `sp` vs `static_swap`：+0.02161，p = 2e-21，4/4 显著。

Friedman/Nemenyi（8 方法，30 种子）：chi2 = 22.92，p = 1.8e-3，CD = 5.25；平均秩：
`learn_insert` 1.75、`random_insert` 2.75、`hybrid_swap` 3.00、`static_swap` 3.50、
`learn_swap` 4.00、`static_ref` 6.00、`parquet` 7.50、`sp` 7.50。

**现代设计预算饱和（20 种子）。** 预算比例相对每实例自动预算 `100000 + 2000*n`。

| 预算 | `static_swap` | `learn_insert` | `random_insert` | `learn_swap` | `learn_insert` vs `static_swap` |
|---|---:|---:|---:|---:|---:|
| 1.00E | 0.5975 | 0.5968 | 0.5972 | 0.5976 | −0.00066（47/25，p=2.1e-4） |
| 0.50E | 0.6054 | 0.6044 | 0.6049 | 0.6054 | −0.00098（60/18，p=2.0e-7） |
| 0.25E | 0.6189 | 0.6183 | 0.6189 | 0.6190 | −0.00056（53/27，p=0.0103） |

`learn_insert` 是唯一在三个预算下都显著优于 `static_swap` 的方法；`random_insert` 在 0.25E
失去增益（p=0.939）。1.0E 平均耗时：`static_swap` 69.3s、`learn_insert` 80.2s（约 1.16×）、
`random_insert` 79.0s、`learn_swap` 82.0s。

**现代设计 eval-to-target（20 种子，80 对）。**

| 变体 | 达到 static 最终代价比例 | 平均加速 | AUC static | AUC learn |
|---|---:|---:|---:|---:|
| `learn_insert` | 69% | 2.16× | 843 | 827 |
| `random_insert` | 64% | 1.57× | 844 | 716 |
| `learn_swap` | 51% | 6.26× | 838 | 863 |

逐实例 `learn_insert`：ariane 60% 达到 / 3.18×；blackparrot 75% / 2.39×；
mempool 75% / 1.79×；nvdla 65% / 1.38×。

**领域适配（探索性，不进入主结果）。** 仅用每个训练设计 3 个候选日志种子的留一适配不稳定
（ariane/blackparrot 略差、mempool 略好、nvdla 打平）；零样本迁移已经很强，主现代对比只使用
零样本设置。探索性产物保留在 `results/modern/route_b_da/DA_REPORT.md`；正式的领域适配研究
需要每个设计 ≥10 个训练种子和更多设计，留作后续工作。

**P0 方法主线缺口（`results/route_b/p0_gaps/`）。**

*Route B × `hybrid_swap`（clean 2-fold 种子交叉拟合，11 实例 × 30 种子）。*
`hybrid_learn_insert` 0.769531 vs `hybrid_swap` 0.770009：delta −0.000478，82/40 胜，
p = 2.6e-4；但 `hybrid_random_insert` 0.769511 给出几乎相同的 −0.000498（p = 9.1e-5），
`hybrid_learn_insert` vs `hybrid_random_insert` 为 +0.000020（p = 0.935）。
`hybrid_learn_insert` vs `static_swap` 为 +0.000216（p = 0.911），vs 静态 `learn_insert`
为 +0.000782（p = 0.476）：hybrid 上的增益同样来自 insert-first 效应，静态 Route B 仍是
总体最优。在 n200/n300 上 `hybrid_learn_insert` 略低于静态 `learn_insert`（n200 −0.000754，
p = 0.556；n300 −0.001636，p = 0.360），不显著。

*预算/规模自适应候选族选择。* `--ranker-families auto` 在系统化 swap fallback 预算可覆盖
全部 `n(n-1)/2` 对时选 insertion，否则选 swap；`--ranker-refresh-min auto` 对 insert 用
refresh 1、对 swap 用 1000。现代设计（20 种子 × 3 预算）三个预算都选 insert，且与
`learn_insert` 逐位一致（每预算 0/0/80 打平；1.0E 0.596816、0.5E 0.604442、0.25E 0.618346）。
合成 n500/n1000（200k 压力预算）选 swap，与 `learn_swap_only` 逐位一致（0.798905 /
1.096649）。真实 532 宏 `ariane_x4`（10 种子，零样本）：全预算 `E = 1,164,000` 选 insert，
与 `learn_insert` 一致（0.699315 vs static 0.701020，−0.001706，8/2，p = 0.027；
`learn_swap` 0.699032，p = 0.131）；缩减预算 `0.25E = 291,000` 选 swap，与 `learn_swap`
一致（0.823352 vs static 0.828452，−0.005100，8/2，p = 0.049），而 `learn_insert` 退化
（0.828959，+0.000507，p = 1.0）。

*固定轮廓 Route B（util 0.5–0.8，11 实例 × 10 种子，fold-B clean 模型）。*
`learn_insert` vs `static_swap` 配对 delta：util 0.50 −0.000786（42/20 胜，p = 0.0030）；
0.60 +0.000038（38/26，p = 0.541）；0.70 −0.000551（29/32，p = 0.415）；0.80 −0.001060
（44/17，p = 0.0056）。可行率不变（0.50 为 99.1%，0.60–0.80 为 100%），overflow 约为 0；
学习型压缩的增益在固定轮廓约束下仍然存在，且不损害可行性。完整表见
`results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`。

**P1 排序器消融（`results/route_b/p1_gaps/ranker_ablation/`）。** 采集 9 个训练实例 × 20 种子
候选日志（1,356,428 行；seeds 1–15 训练 / 16–20 验证）以及 n200/n300 诊断日志（629,696 行，
seeds 1–4）。特征组消融（37 维 local 基线：验证 AUC 0.933 / top-5% recall 0.635；未见
n200/n300 AUC 0.868 / top-5% recall 0.461）：

| 配置 | 特征数 | 验证 AUC | 验证 rec@5% | 诊断 AUC | 诊断 rec@5% |
|---|---:|---:|---:|---:|---:|
| full_local_37 | 37 | 0.933 | 0.635 | 0.868 | 0.461 |
| drop_position | 29 | 0.799 | 0.299 | 0.754 | 0.205 |
| drop_area_aspect | 30 | 0.929 | 0.701 | 0.841 | 0.425 |
| drop_hpwl_net | 20 | 0.930 | 0.613 | 0.852 | 0.426 |
| drop_tree | 31 | 0.932 | 0.591 | 0.848 | 0.441 |
| drop_pair | 29 | 0.821 | 0.336 | 0.762 | 0.213 |
| drop_type | 32 | 0.911 | 0.489 | 0.851 | 0.378 |
| module_only | 13 | 0.912 | 0.577 | 0.809 | 0.378 |
| pair_type_only | 24 | 0.768 | 0.248 | 0.717 | 0.192 |

位置与配对特征是最重要的特征组（去掉后 AUC 降约 0.13–0.15）；面积/长宽比、HPWL/网络和树
特征有较大冗余；去掉候选类型 one-hot 后 AUC 仍有 0.911。训练实例数缩放（嵌套 3/6/9 个实例，
同 37 特征）验证 AUC 为 0.775/0.899/0.933，未见 n200/n300 AUC 为 0.683/0.821/0.868
（top-5% recall 0.126/0.335/0.461），零样本迁移随训练实例覆盖单调提升；完整表与下游
n200/n300 压缩结果见 `ranker_ablation/RANKER_ABLATION.md` 与
`RANKER_ABLATION_DOWNSTREAM.md`。下游 n200/n300 压缩（seeds 1–4；`static_swap` 0.762957）：
`full_local_37` 0.759059（−0.003898）；`drop_position` 0.761273、`drop_pair` 0.761792、
`drop_area_aspect` 0.761137、`drop_hpwl_net` 0.761558、`drop_tree` 0.761391（均比 full37
差 +0.0021–0.0027）；`inst3` 0.761417、`inst6` 0.759099、`inst9` 0.759059（3→6 实例明显
改善，6→9 基本持平）；`drop_type` 0.757835 在 8 次运行上更好但离线 AUC 仅 0.911，应视为
噪声而非删特征依据。

**P1 50 种子复核（`results/route_b/p1_gaps/s50_summary/S50_REPORT.md`）。** 新增 seeds 31–50
（static_swap / hybrid_swap / learn_insert / random_insert；11 实例与现代组 4 设计；11 实例
seeds31–50 使用从未见过这些种子的 fold-A 模型 `ranker_seed1_15.txt`）。50 种子配对结果：

| 组 | 比较 | n | mean diff | 95% CI | 胜/负/平 | p | dz | rank-biserial |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 11 实例 | learn_insert vs static_swap | 550 | −0.000577 | [−0.000796, −0.000358] | 142/62/346 | 1.35e-8 | −0.220 | −0.459 |
| 11 实例 | random_insert vs static_swap | 550 | −0.000326 | [−0.000556, −0.000097] | 130/67/353 | 1.22e-5 | −0.119 | −0.359 |
| 11 实例 | learn_insert vs random_insert | 550 | −0.000251 | [−0.000444, −0.000057] | 91/64/395 | **0.0304** | −0.108 | −0.200 |
| 11 实例 | learn_insert vs hybrid_swap | 550 | −0.000400 | [−0.001688, +0.000888] | 269/262/19 | 0.341 | −0.026 | −0.048 |
| 现代组 | learn_insert vs static_swap | 200 | −0.000554 | [−0.000725, −0.000382] | 116/68/16 | 1.28e-7 | −0.447 | −0.449 |
| 现代组 | random_insert vs static_swap | 200 | −0.000346 | [−0.000518, −0.000174] | 104/76/20 | 2.53e-4 | −0.279 | −0.314 |
| 现代组 | learn_insert vs random_insert | 200 | −0.000208 | [−0.000379, −0.000036] | 101/64/35 | **0.00163** | −0.168 | −0.283 |
| 现代组 | learn_insert vs hybrid_swap | 200 | −0.001096 | [−0.002449, +0.000256] | 112/88/0 | 0.097 | −0.112 | −0.135 |

50 种子下 `learn_insert` 在两组都显著优于 `static_swap` 与 `random_insert`；`hybrid_swap` vs
`static_swap` 仍打平（11 实例 p=0.921、现代组 p=0.515）；`learn_insert` vs `hybrid_swap` 在
0.05 水平不显著（11 实例 p=0.341、现代组 p=0.097）。

**P1 wall-clock、time-quality 与 refresh 开销（`results/route_b/p1_gaps/time_quality/`）。**
现代设计（20 种子，1.0E）：`static_swap` 69.3s、`learn_insert` 80.2s（1.16×）、`learn_swap`
82.0s（1.18×）、`random_insert` 79.0s（1.14×）。post 压缩质量曲线（平均 cost 对 0.4E post 预算
比例）与 eval-to-target 轨迹见 `TIME_QUALITY.md` / `time_quality_modern.png`；`learn_insert`
在 69% 的配对中达到 static 最终代价，平均 post 评价数约减少 2.16×。refresh 间隔敏感性
（`--ranker-refresh-min`）：

| refresh_min | n200/n300（4 种子）cost | 时间(s) | 现代组（4 设计 × 3 种子）cost | 时间(s) |
|---:|---:|---:|---:|---:|
| 1 | 0.759236 | 38.5 | 0.597219 | 68.9 |
| 10 | 0.759236 | 38.3 | 0.597219 | 68.0 |
| 50 | 0.759496 | 37.4 | 0.596994 | 68.0 |
| 100 | 0.759731 | 36.6 | 0.597312 | 63.4 |
| 1000 | 0.760667 | 28.1 | 0.597390 | 56.1 |

在 n200/n300 上 refresh=1000 节省 27% 时间但损失 +0.00143 cost；现代组节省 19% 时间仅损失
+0.00017 cost。因此 `--ranker-refresh-min auto` 对 insert 排序压缩使用 refresh=1（保质量），
对 swap 排序压缩使用 1000（预算饱和的大实例）；未额外实现特征缓存。

**外部 SOTA：官方工具结果（`results/external_sota_official/`）。** 三个工具已在用户态 WSL2
环境内从官方源码构建并运行（RTX 4060 Laptop 8 GB、CUDA 11.8、torch 2.0.1+cu118；确切
commit、全部兼容性补丁与基准转换见 `results/external_sota_official/ENVIRONMENT.md`）：
官方 DREAMPlace（master `4adf954`）、RePlAce（OpenROAD `global_placement` v2.0-17598 与
2020 年 standalone 二进制 `7c07cff` 两条官方路径）、AutoDMP（NVlabs `866a1cb`，内嵌
DREAMPlace fork + 官方 MOBOHB tuner）。11 个基准经 `scripts/official_sota/bench.py` 转换为
LEF/DEF 与 bookshelf——该转换精确复刻本仓库加载器（包括"模块名数字当坐标"的怪癖，使外部
工具看到的单元与我们的评估器一致）；转换正确性由零误差的线长交叉验证锚定（n100 上
`--term-mode fixed` 两条输入路径均完全一致）。所有布局都用 `floorplan.exe
--eval-placement` 按同一 cost/合法性/可行率标准评分；外部工具优化各自目标、不共享我们的
评估预算，因此只比较同一标准下的得分，运行时间单独报告。固定轮廓 11 实例平均 cost：

| util | DREAMPlace 默认 | DREAMPlace bins512 | RePlAce (OpenROAD) | RePlAce (standalone) | 本方法 static_swap | 本方法 learn_insert |
|---|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.4919 | **0.4560** | 0.7079 | 0.5365 | **0.4382** | **0.4178** |
| 0.60 | 0.5321 | **0.4681** | 0.6587 | 0.5287 | **0.4347** | **0.4160** |
| 0.70 | 0.5120 | **0.4781** | 0.6030 | 0.5242 | **0.4332** | **0.4171** |
| 0.80 | 0.5358 | **0.4839** | 0.5792 | 0.4825 | **0.4316** | **0.4110** |

要点：(i) 当前版 DREAMPlace 配 512×512 密度网格（AutoDMP 作为 base 配置发布的取值）是相当
强的基线——在三个最大的 GSRC 实例（n100/n200/n300）上胜过我们的 `static_swap`，同时 97–100%
的运行合法；工具默认的 bin 启发式在纯宏设计上退化为 2×2 网格，其密度权重更新发散（合法率
58–82%）。(ii) RePlAce 在 ami49 与 n300 上直接发散（`GPL-0305`），2020 年 standalone 二进制
在约一半实例上停滞；其全局布局用与分析重实现相同的 skyline 合法化器合法化。(iii) 官方
AutoDMP fork（2023）在**全部 11 个基准**上、在所有测试过的配置下发散——base 配置（132 跑）、
官方 tuner 对每个设计的搜索（单目标 BOHB，每设计 5 迭代，apte 另加 README 的 20 迭代预算）、
以及 NVIDIA 迁移来的最优配置——均报告 `placement failed`、rsmt = inf；tuner 机制本身经
兼容性修复后验证可用（ENVIRONMENT.md 有全部记录）。同一批外部布局的自由轮廓
cost（alpha=0.5）为 0.89–1.02，本方法为 0.7687–0.7700。
运行时间：外部工具每跑 2 秒–16 分钟（中位数 DREAMPlace ~32 秒、RePlAce ~3–92 秒），本方法
`static_swap` 4.3 秒。

**外部 SOTA 风格分析布局基线（`results/external_sota/`）——已被上面的官方结果取代，仅留作
参考。** 在官方工具得以运行之前，曾构建可复现的分析布局重实现（`replace_style`、
`dreamplace_style`、`autodmp_style`，全部经 skyline 合法化并用同一评估器）。其固定轮廓均值
（0.50–0.80：replace_style 0.6053–0.6075、dreamplace_style 0.5460–0.5596、autodmp_style
0.5158–0.5367）在定性上与官方结果一致，但**不是**官方工具数字；详见
`results/external_sota/REPORT.md`。

**局限。** 在 MCNC/GSRC 11 实例 × 50 种子上，`learn_insert` 显著优于 `static_swap`
（−0.000577，p = 1.35e-8）和 `random_insert`（−0.000251，p = 0.0304）；相对 random insert 的
学习排序净增益在 50 种子下虽小但显著（30 种子时 p=0.355 不显著），大部分增益仍来自
insert-first + fallback 效应。`learn_insert` vs `hybrid_swap` 在 0.05 水平不显著（11 实例
p=0.341、现代组 p=0.097）。n500/n1000 为合成数据且使用缩减的 200k 预算作为饱和压力测试；
学习排序器带来额外 wall-clock 开销（n300 约 1.3–1.5×，现代组约 1.16×；见
`p1_gaps/time_quality/` 的 refresh 间隔与 time-quality 分析）；现代设计组是 NanGate45 网表的
宏模块投影，与完整 Circuit Training proxy cost 结果不能直接比较。领域适配仅作探索性附录，
不进入主结果。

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
│   ├─ run_modern_route_b.py   现代设计 Route B：全/缩减预算 + trace
│   ├─ analyze_modern_route_b.py  现代 Route B 统计、预算饱和、eval-to-target
│   └─ run_modern_domain_adapt.py  留一现代设计排序器适配
├─ results/
│   ├─ main11/                 11 实例主表（20 种子）+ 变体
│   ├─ fixed_outline/          固定轮廓 util 0.10/0.25（960 次）
│   ├─ ablation/               组件消融汇总 + raw/（30 种子）
│   ├─ p0/                     P0 套件：sota、fixed_outline 0.5-0.8、alpha、hybrid_ablation、
│   │                          compaction_sensitivity、main30、summary/P0_REPORT.md
│   ├─ modern/                 现代设计结果：基础 20 种子 CSV、route_b/（Route B 全/缩减预算
│   │                          + traces）、route_b_s30/、s30/、route_b_da/、summary/
│   ├─ route_b/                Route B 学习型压缩：REPORT.md、clean/（clean 30 种子主结果）、
│   │                          main12/main24（归档 in-sample）、large、p0_gaps/（hybrid×Route B、
│   │                          auto 候选族、固定轮廓、ariane_x4 大规模）、traces、消融、模型文件
│   ├─ raw/                    早期 10 实例与筛选结果
│   └─ summary/                汇总表、图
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
