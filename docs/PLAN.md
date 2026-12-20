# A 类期刊补充实验与创新性路线图（PLAN）

> 最后更新：2026-12-17
> 适用仓库：`D:\TJCSCourse\EDA`（2026-12-17 已把原 `project/` 重构到仓库根目录）
> 目标：在现有 11 实例主表、固定轮廓、统计检验、组件消融的基础上，补齐 P0 实验，
> 并把论文从“调参 + 实验报告”提升为有明确创新点、有 SOTA 对比、可复现的 A 类投稿。

---

## 0. 当前基线（截至 2026-12-16）

- 表示：B*-Tree + 轮廓（skyline）解码；四种规范算法 `baseline / static / adaptive / eps0`；
- 基准：MCNC 5（apte, xerox, hp, ami33, ami49）+ GSRC 6（n10, n30, n50, n100, n200, n300）= **11 实例**；
- 预算：`E = 100000 + 2000·n`；代价：`0.5·A/A0 + 0.5·HPWL/HPWL0`（自由轮廓）；
- 已有结果：
  - 11 实例主表（20 种子）：`static_swap` 0.7695、`hybrid_swap` 0.7693、`static_ref` 0.7737、
    `baseline` 0.7747、`adaptive_official` 0.7779、`eps0` 0.7825；
  - `static_swap` vs 原始静态：−0.00429（10/11 CI 显著、11/11 Holm 显著）；
  - `hybrid_swap` vs `static_swap`：−0.00011（Wilcoxon p=1.0，0/11 显著）→ **统计打平**；
  - 固定轮廓（util 0.10/0.25，960 次）：static 在 cost 与 util=0.25 可行率上最好，
    adaptive 在 util=0.10 可行率略高（63.3% vs 60.0%）；
  - 组件消融（1100 次）：full 0.7695 > swap-only 0.7705 > insert-only 0.7714 >
    rotate-only 0.7737 ≈ none 0.7737；full vs none 11/11 显著；
  - 统计：Wilcoxon/Holm + Friedman/Nemenyi 已实现。

---

## 1. 与 A 类期刊的差距

1. **没有 SOTA 对比**：只有自己的 baseline/static/adaptive/eps0，没有 Parquet 风格 fast-SA、
   Sequence-Pair SA 等公开方法；
2. **核心方法没有赢**：`hybrid_swap` 与 `static_swap` 打平，最大增益来自通用后处理压缩；
3. **固定轮廓设置不标准**：只有 util 0.10/0.25，缺少文献常用的 0.5–0.8；
4. **实验维度偏窄**：20 种子；没有 α 扫描/Pareto、预算-质量/anytime、运行时间/规模扩展、
   软模块/混合尺寸、参数敏感性；hybrid 组件没有独立消融；
5. **方法学小瑕疵**：hybrid 的 `adapt-start=0.4, band=0.10` 曾在含测试实例的 n100/n200/n300 上筛选；
   n10 转换脚本、ablation 原始逐运行数据未入库；
6. **创新性不足**：需要把“先验引导的带宽自适应 + 系统化压缩”上升为有机制/理论支撑的贡献，
   或增加一个真正显著的净增益点（见第 2 节）。

---

## 2. 创新性路线（选一条主线，不要铺太宽）

### 路线 A（现有工作的深化，推荐作为骨架）

**先验引导的带宽自适应 + 系统化退火后压缩框架**：

- 贡献 1：`prior + adapt-start + band` 的带宽自适应算子选择；把“响应面平坦 → 带宽收缩最优”
  做成机制分析/bandit 解释；展示先验正确时匹配静态、先验错配时自动纠错（第 11.1 节已有证据）；
- 贡献 2：系统化退火后压缩 `swap → insert → orientation`，给出组件消融、复杂度与预算-增益曲线；
- 贡献 3：11 实例 + 标准固定轮廓 + α/Pareto + 规模/anytime 的严格统计评估；
  诚实报告“自适应与静态调优打平”的边界并解释原因。

适合：IEEE TVLSI / ACM TODAES / Integration；若叠加 B 或 C 的强结果，可冲 IEEE TCAD。

### 路线 B（强 novelty：上下文 bandit / 轻量学习型算子选择）

- 用温度、接受率、树高、叶子比例、实例规模/度分布等状态特征做 contextual bandit
  （LinUCB / Thompson）或小型 MLP，替代手工 best2 奖励；
- 目标：在 11 实例上显著超过 `static_swap`（例如 >0.002 且 Holm 显著）；
- 需要新方法 + 理论/强实验；若成功，是论文最强的创新点。

### 路线 C（差异化：固定轮廓可行性优先 / 软模块 / 多目标）

- 针对紧轮廓做 overflow-aware 修复算子 + 自适应；把 util=0.10 可行率 63.3% > 60.0% 的亮点做大；
- 或扩展软模块/混合尺寸、α-Pareto、3D；
- 适合作为“问题扩展 + 新方法”型论文。

**推荐**：以 A 为骨架，叠加 B 或 C 中的一个强点。P0 先补齐 A 所需的全部实验门槛。

---

## 3. 路线图

| 阶段 | 目标 | 内容 |
|---|---|---|
| **P0（本次）** | 达到 A 类实验门槛 | SOTA 基线（≥2）+ 标准固定轮廓 util 0.5–0.8 + α 扫描/Pareto + hybrid 组件消融 + 压缩敏感性 + 30–50 种子统计 + n10 转换/ablation 原始数据 |
| **P1** | 拉开创新性 | 选 B（contextual bandit）或 C（固定轮廓可行性优先）做新方法；补预算-质量/anytime、n500/n1000 规模、参数敏感性、软模块/混合尺寸 |
| **P2** | 成稿 | 理论/机制小节、复杂度、相关工作、图表、artifact、目标期刊选择与 cover letter |

---

## 4. P0 实验清单（本次执行）

所有新实验统一使用 `bin/floorplan.exe`（MSYS2 g++ 16.2.0 重建）、`config/default.conf`、
11 实例、`--check`，输出在 `results/p0/`（原始逐运行 CSV）。

| 编号 | 实验 | 变体 / 设置 | 种子 | 预计运行数 | 输出 |
|---|---|---|---:|---:|---|
| P0-1 | **SOTA 基线 1**：Parquet 风格 fast-SA | `--algo parquet --probs 0.25,0.50,0.25`；12 阶段、目标接受率 0.90→0.001，阶段内 log 二分校准 T | 1–30 | 330 | `results/p0/sota/parquet.csv` |
| P0-1 | **SOTA 基线 2**：Sequence-Pair SA | `--algo sp --probs 0.20,0.30,0.30,0.20`；4 移动（旋转/Γ+ 交换/Γ- 交换/双序列交换），100 级几何降温 | 1–30 | 330 | `results/p0/sota/sp.csv` |
| P0-2 | **标准固定轮廓** | util 0.5 / 0.6 / 0.7 / 0.8（AR=1.0）；4 组 `baseline / static / adaptive / eps0` | 1–30 | 4×4×11×30 = 5280 | `results/p0/fixed_outline/u{50,60,70,80}_{algo}.csv` |
| P0-3 | **α 扫描 / Pareto** | α = 0, 0.25, 0.5, 0.75, 1.0；方法 `baseline / static_ref / static_swap / hybrid_swap` | 1–20 | 4×5×11×20 = 4400 | `results/p0/alpha/a{000,025,050,075,100}_{method}.csv` |
| P0-4 | **hybrid 组件消融** | 7 配置：static_ref；adaptive（无先验/无带宽/从 0 开始）；+prior；+prior+band；late（0.4，无先验）；late+prior；hybrid（prior+band+late） | 1–30 | 7×11×30 = 2310 | `results/p0/hybrid_ablation/*.csv` |
| P0-5 | **压缩敏感性** | post-frac {0.1,0.2,0.3,0.4,0.6}（swap-frac=1.0）；swap-frac {0,0.25,0.5,0.75}（post-frac=0.4）；random-greedy（post-mode 0, 0.4） | 1–20 | 10×11×20 = 2200 | `results/p0/compaction_sensitivity/*.csv` |
| P0-6 | **30 种子主表** | 14 个方法（4 规范 + 10 变体）补齐 seeds 21–30；seeds 1–20 复用 `results/main11`（已验证逐位一致） | 21–30 | 14×11×10 = 1540 | `results/p0/main30/*_s21-30.csv` |
| P0-7 | **ablation 原始数据** | 6 模式（none/swap/insert/rotate/insert+rotate/full），同 0.4E 预算 | 1–30 | 6×11×30 = 1980 | `results/ablation/raw/*.csv` |
| P0-8 | **n10 转换脚本** | 从 UCSC/GSRC `.blocks/.nets/.pl` 转换到仓库 `.hardblocks/.nets/.pl`；含合成样例测试 | — | — | `scripts/convert_gsrc.py` |
| P0-9 | **P0 汇总分析** | 主表、SOTA 对比、固定轮廓、α/Pareto、hybrid 消融、压缩敏感性、统计检验、图表 | — | — | `results/p0/summary/` |

**验收标准**：
- 每个 CSV 的 `legal` 列全部为 `legal`；
- 每个实验的种子/实例/方法数量与上表一致；
- 主表 30 种子：给出 `static_ref / static_swap / hybrid_swap / parquet / sp` 的配对 Wilcoxon + Holm、
  Friedman/Nemenyi、CD 图；
- 固定轮廓：每个 util 给出 cost / 可行率 / 溢出 / 空白率；
- α 扫描：给出每个 α 的均值与 Pareto 前沿；
- hybrid 消融：给出 7 配置的总体代价、配对检验与 Friedman 秩；
- 压缩敏感性：给出 post-frac/swap-frac 曲线与边际收益；
- ablation 原始 CSV 可被 `scripts/analyze_ablation.py` 直接读取并复现 `ABLATION.md`。

---

## 5. 数据集补充

| 数据集/设置 | 状态 | 说明 |
|---|---|---|
| MCNC 5 | 已有 | apte/xerox/hp/ami33/ami49 |
| GSRC 6（n10–n300） | 已有 | 补齐 n10 转换脚本与数据审计表 |
| 标准固定轮廓 util 0.5–0.8 | **P0 执行** | 11 实例 × 4 util × 4 组 × 30 种子 |
| 合成大规模 n500/n1000 | P1 | 按 GSRC 尺寸/度分布生成，测试扩展性 |
| 软模块 / 混合尺寸 | P1 | 长宽比可变，测试泛化性 |
| ISPD / OpenCores 真实设计 | P1（可选） | 需确认格式可转换 |
| 多来源交叉校验 | P1 | 每个基准至少两个独立来源核对尺寸/面积/网络数 |

---

## 6. 统计与实验规范

- **种子**：主表、SOTA、hybrid 消融、固定轮廓使用 30 种子；α 扫描、压缩敏感性使用 20 种子；
  ablation 原始数据 30 种子；后续可扩到 50 种子复核关键配对。
- **配对检验**：同实例同种子配对；每个实例内 Wilcoxon signed-rank（30 对），11 个实例的 p 值做
  Holm 校正；方法对之间再做全局 Holm（如已有 `statistics_wilcoxon_pairs.csv` 的做法）。
- **多方法比较**：Friedman + Nemenyi（CD 图）；报告平均秩与平均 cost。
- **效应量/区间**：bootstrap 95% CI（均值差）、Cliff's delta / rank-biserial。
- **报告指标**：归一化 cost、原始 area/HPWL、空白率、可行率/overflow（固定轮廓）、
  post_gain/post_evals、运行时间。
- **公平性**：SOTA 基线与规范组使用相同预算 E；带压缩的变体额外使用 0.4E 后处理预算，
  对比时必须同时给出“同压缩预算的静态”与“原始静态”两个参照；α 扫描固定同一 α 比较。

---

## 7. 可复现性与产物

- 所有 P0 原始逐运行 CSV 入库（`results/p0/`、`results/ablation/raw/`）；
- `scripts/run_p0_all.py` 可一键复跑 P0（支持 `--stage`）；
- `scripts/analyze_p0.py` 生成 `results/p0/summary/` 下全部表格/图；
- `scripts/convert_gsrc.py` 可复现 n10 转换；
- 记录编译器/硬件：MSYS2 UCRT64 g++ 16.2.0、Windows 10 x64、16 逻辑核；
- 历史 20 种子 `results/main11` 与 30 种子主表通过 seeds 1–20 复用衔接（已验证逐位一致）。

---

## 8. 风险与应对

| 风险 | 应对 |
|---|---|
| SOTA 基线实现不够强被质疑 | Parquet 风格 fast-SA 与 SP-SA 均在同预算下与 static 接近；补充文献结果对照与参数说明 |
| 固定轮廓 30 种子耗时 | 后台并行 14 workers；必要时先跑 20 种子并注明 |
| α 扫描组合数大 | 只跑 4 个代表方法（baseline/static_ref/static_swap/hybrid_swap）与 5 个 α |
| 自适应仍打平 | 论文诚实定位为“框架 + 机制分析”，P1 再叠加 B/C 强创新点 |
| 编译器差异 | 统一用本机 g++ 重建，P0 全部新实验同一二进制；与 main11 的 20 种子逐位复验 |

---

## 9. 执行记录

- [x] 目录重构：`project/` → 仓库根目录（`src/ include/ tests/ scripts/ config/ data/ results/`），
      `docs/PLAN.md` 建立；历史文件保留在 `zcode_note/intermediate/project_backup_before_refactor.zip`。
- [x] SOTA 基线实现：`src/parquet_sa.cpp`、`src/sp_sa.cpp`，已通过 79/79 测试与 `--check` 冒烟。
- [x] `scripts/run_variant.py` 支持 `--seeds 21-30`、独立 parts 目录、n10 实例。
- [x] P0-1 SOTA 基线：Parquet-style 0.7827、Sequence-Pair SA 0.7762（11 实例 × 30 种子）。
- [x] P0-2 标准固定轮廓 util 0.5–0.8：static 在 0.5–0.8 每个 util 的 cost 均最低；
      util 0.10 时 adaptive 可行率 63.3% 最高。
- [x] P0-3 α 扫描 / Pareto：static_swap / hybrid_swap 在所有 α 领先并主导 Pareto 前沿。
- [x] P0-4 hybrid 组件消融：prior+band+late 比 best2 改善约 0.0012（p≈0.09），
      但仍略逊于 static_ref；Friedman p=0.25。
- [x] P0-5 压缩敏感性：post-frac 0.4 为性价比拐点；swap-frac 0.5–0.75 饱和；
      systematic 比 random-greedy 省约 43% evals。
- [x] P0-6 30 种子主表：static_swap 0.7693 第一、hybrid_swap 0.7700 第二（打平）；
      static_swap vs static_ref −0.00439（11/11 显著）；SP-SA 0.7762、Parquet 0.7827。
- [x] P0-7 ablation 原始数据：1980 行已入库 `results/ablation/raw/`；30 种子 full 0.7693。
- [x] P0-8 n10 转换脚本：`scripts/convert_gsrc.py --selftest` 通过。
- [x] P0-9 汇总：`scripts/analyze_p0.py` → `results/p0/summary/`；
      总结报告 `results/p0/summary/P0_REPORT.md`。
- [x] 新增测试：`testSOTABaselines`，总计 79/79 通过；全部 18370 次 P0 运行合法。
- [x] 现代设计基准组（2026-12-17）：Ariane / BlackParrot / MemPool / NVDLA 转换，
      10 方法 × 4 实例 × 20 种子（800 次），结果见 `results/modern/`。
- [x] 学习型压缩候选排序（队友，2026-12-18）：`results/route_b/REPORT.md`；
      注意此处的 “Route B” 指离线监督候选排序器（HistGradientBoosting，导出 C++ 树模型）
      + 在线线性 logistic-SGD 消融，与第 2 节规划中的“路线 B（上下文 bandit）”命名不同。
      **clean 口径（2026-12-18 修订）**：旧 main12/main24 使用在 seeds 1–20 上训练的模型评估
      seeds 1–12/13–24，9 个训练实例存在训练集内评估，已归档为 in-sample 结果；
      新主结果 `results/route_b/clean/` 采用 2-fold seed cross-fitting（fold A 训练 seeds 1–15
      评估 16–30；fold B 训练 seeds 16–30 评估 1–15），11 实例 × 30 种子：
      `learn_insert` 0.768749 vs `static_swap` 0.769315（delta −0.000565，84/43 胜，p=1.29e-5；
      n100+ −0.001564 p=6.24e-4；n200+n300 −0.001762 p=8.59e-3）；
      `random_insert` 0.768966（−0.000349，p=2.5e-4）；`learn_insert` vs `random_insert`
      −0.000217，p=0.355（不显著；11 实例增益部分来自 insert-first，学习排序的额外增益在
      现代设计组 30 种子显著 p=0.0033）。合成 n1000 压力测试 4/4 胜（−0.0141）。
- [x] 现代设计组 × Route B/SOTA 对比矩阵（2026-12-18）：
      零样本 `learn_insert` 在 30 种子下 0.5960 vs `static_swap` 0.5965（p=6.9e-6，2/4 Holm 显著），
      优于 `random_insert`（p=0.0033）；预算 1.0E/0.5E/0.25E 均显著优于 `static_swap`；
      eval-to-target 达到 static 最终代价的比例 69%、平均加速 2.16×；
      留一现代设计领域适配不稳定优于零样本。结果见 `results/modern/summary/`。
- [x] P0 方法主线缺口（2026-12-20，`results/route_b/p0_gaps/`）：
      ① Route B × `hybrid_swap`（clean folds，30 种子）：`hybrid_learn_insert` 0.769531 vs
      `hybrid_swap` 0.770009（−0.000478，p=2.6e-4），但 `hybrid_random_insert` 0.769511
      （−0.000498，p=9.1e-5），learn vs random p=0.935；静态 `learn_insert` 仍最优 0.768749。
      ② 预算/规模自适应候选族（`--ranker-families auto` / `--ranker-refresh-min auto`）：
      现代组 3 预算与 `learn_insert` 逐位一致，n500/n1000 与 `learn_swap_only` 逐位一致；
      真实 532 宏 `ariane_x4` 全预算选 insert（0.699315 vs 0.701020，p=0.027），
      0.25E 选 swap（0.823352 vs 0.828452，p=0.049），避免 0.25E insert-first 退化。
      ③ 固定轮廓 Route B（util 0.5–0.8，11 实例 × 10 种子，fold-B clean）：配对 delta
      0.50 −0.000786（p=0.0030）、0.60 +0.000038（p=0.541）、0.70 −0.000551（p=0.415）、
      0.80 −0.001060（p=0.0056）；可行率不变（99.1%/100%），overflow≈0。
      新增 `data/large/ariane_x4`、`scripts/analyze_route_b_p0.py` 与
      `results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md`；95/95 测试通过，新增运行全部 legal。
- [x] P1 统计、开销与消融（2026-12-20，`results/route_b/p1_gaps/`）：
      ① 特征组与训练实例数消融：9 实例 × 20 种子候选日志（1,356,428 行）+ n200/n300 诊断日志
      （629,696 行）；full_local_37 验证 AUC 0.933 / 诊断 0.868，drop_position 0.799/0.754、
      drop_pair 0.821/0.762 最伤；训练实例数 3/6/9 的验证 AUC 0.775/0.899/0.933、未见
      n200/n300 AUC 0.683/0.821/0.868；下游 n200/n300 压缩 full37 0.759059 vs static 0.762957，
      drop_position/drop_pair/inst3 均退化至 0.7612–0.7618。
      ② 50 种子复核：11 实例 550 对 learn_insert 0.769140 vs static_swap 0.769717
      （−0.000577，p=1.35e-8），vs random_insert −0.000251（p=0.0304），vs hybrid_swap
      −0.000400（p=0.341）；现代组 200 对 learn_insert 0.595604 vs static 0.596158
      （−0.000554，p=1.28e-7），vs random_insert −0.000208（p=0.00163），vs hybrid_swap
      −0.001096（p=0.097）。报告 `results/route_b/p1_gaps/s50_summary/S50_REPORT.md`。
      ③ time-quality / refresh 开销：现代组 static 69.3s、learn_insert 80.2s（1.16×）；
      eval-to-target 69% 达到、平均加速 2.16×；n200/n300 refresh=1000 省 27% 时间但 +0.00143
      cost，现代组 refresh=1000 省 19% 时间仅 +0.00017 cost；报告
      `results/route_b/p1_gaps/time_quality/TIME_QUALITY.md`。
      ④ 领域适配：主文仅用零样本；留一 DA 降级为探索性附录
      （`results/modern/route_b_da/DA_REPORT.md`），不进入主结果表。
- [x] 外部 SOTA 口径复现（2026-12-20，`results/external_sota/`）：
      官方 DREAMPlace/RePlAce/AutoDMP 因环境限制（无 CUDA/CMake/Boost/Bison/MSVC、Docker 不可用、
      AutoDMP 需 MacroPlacement RTL/PDK 流程）无法直接构建；实现可复现的分析布局重实现
      （replace_style / dreamplace_style / autodmp_style），并用新增
      `floorplan.exe --eval-placement` 与主求解器同 cost/合法性格局评估。
      11 实例固定轮廓 util0.5–0.8 外部最佳（autodmp_style）0.5158/0.5187/0.5272/0.5367，
      本方法 static_swap 0.4382/0.4347/0.4332/0.4316、learn_insert 0.4178/0.4160/0.4171/0.4110；
      外部可行率 81.8–100%，本方法 99.1–100%；自由轮廓与现代组同口径对比同样本方法显著更优。
      注意：外部为分析布局重实现（无官方 detailed placement），非官方二进制。
