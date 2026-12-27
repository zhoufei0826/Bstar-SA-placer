# Route B：面向预算饱和压缩的离线学习候选排序器

> 2026-12-18（clean-protocol revision）；**2026-12-27 按 GSRC loader 修正后的数据全面更新**。
> 仓库：`Bstar-SA-placer`（origin/main，WSL g++ 13.3.0 构建）。
> 所有实验均使用 `config/default.conf`、`--probs 0.20,0.60,0.20`、
> `--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full`、`--check`；
> 各组的 `static_swap` 基线与 P0/main11 主表同一份数据（逐种子相同）。

> **口径说明（重要）**
> 1. 本报告的主结果（11 实例 × 30 种子）使用 **2-fold seed cross-fitting**：fold A 模型只用
>    9 个训练实例的 seeds 1–15 训练、评估 seeds 16–30；fold B 模型只用 seeds 16–30 训练、
>    评估 seeds 1–15。每个 (实例, 种子) 都由未见该种子的模型评估；n200/n300 还是未见实例。
>    旧版 `main12`/`main24` 使用在 seeds 1–20 上重训的 `ranker_model_small.txt` 评估
>    seeds 1–12/13–24，其中 9 个训练实例存在训练集内评估，**已归档，不进入论文主表**。
> 2. **2026-12-26 修正了 `src/instance.cpp` 的 `loadGsrs`**（修正前模块名里的数字与多边形顶点数被
>    当作坐标对，撑大了 GSRC n50–n300 的包围盒）。本报告引用的全部结果集都已用修正后的二进制、
>    按原始 spec 原样重跑并合并，三个 ranker 模型也在修正后的候选日志上重训
>    （`scripts/rerun_a0fix*.py`、`run_a0fix_batch*.sh`、`merge_a0fix*.py`）。修正前的主结论
>    "11 实例上 learn_insert 显著优于 static_swap（−0.000565，p=1.29e-5）"是 inflated 实例上的
>    假象，修正后为 −0.000150（p=0.13，不显著）。
> 3. MCNC 与 n10/n30 不受修正影响：所有不含 ranker 的重跑行在这 7 个实例上与原行逐种子完全一致。
> 4. 重跑是在 14–30 个并发进程下完成的，CSV 中的 `time_ms` 只能在同一批内比较。

## 1. 问题与动机

- `static_swap` 的 0.4E 压缩预算依次做 systematic all-pairs swap、best-insertion、orientation。
  预算足够时（修正后的 n200/n300：约 193–198k / 200k、276–280k / 280k 次评估）systematic
  过程会一直改进到预算末尾，任何"先拿走一部分预算做排序尝试"的做法都是零和的。
- 真正预算饱和的场景：(a) 合成 n500/n1000 在 200k 压力预算下（post budget 80k，连一遍
  O(n²) swap 扫描都跑不完）；(b) 真实 532 宏设计 `ariane_x4` 的 0.25E 预算；(c) 训练集未见的
  现代设计组（在那里 insertion 排序相对 systematic 顺序仍有稳定优势）。
- 方案：训练一个**离线候选排序器**，在压缩预算内对候选 move 排序，优先评估高价值候选；
  预算按比例分配（ranked phase 上限 25% post budget），随后用原有 systematic swap/insert
  作为 **full fallback**，总评估预算与 `static_swap` 完全一致。

## 2. 离线排序器（clean 版本）

- **训练数据**：9 个实例（MCNC 5 + GSRC n10/n30/n50/n100）× 30 种子 = 270 次运行（修正后日志
  `results/route_b/logs_a0fix`）；在 SA-best 状态枚举 swap/insert/swap+rotate 候选，共
  **2,016,182** 条候选评估记录，其中 1,007 条为改进候选（0.050%）。
  - **Fold A**：训练 seeds 1–15（1,009,370 行 / 504 正例），验证 seeds 16–30：
    AUC 0.936，AP 0.0111，top-5% recall 0.658；
  - **Fold B**：训练 seeds 16–30（1,006,812 行 / 503 正例），验证 seeds 1–15：
    AUC 0.927，AP 0.0094，top-5% recall 0.600。
  - 导出模型：`results/route_b/clean/ranker_seed1_15.txt` 与
    `results/route_b/clean/ranker_seed16_30.txt`。训练在固定日志下是确定性的（三次重训逐字节一致）。
- **特征**：41 维（模块面积/长宽比/HPWL 贡献/net degree/边界性/位置/目标中心距离/
  树深度/叶子/子树比例；pair 距离、目标交叉距离、共享 net 比例、候选类型 one-hot 等）。
  模型只使用 37 个局部/pair 特征（去掉 whitespace、log n、layout aspect、原始 cost），
  以改善跨规模泛化。
- **模型**：HistGradientBoosting，50 棵树（depth≤4，15 leaves，class_weight=balanced），
  导出为紧凑文本树模型，C++ 内直接推理。
- **候选表示**：以 **module id** 而非 tree node id 表示候选，避免同一次扫描中先前 swap
  置换 node 后候选身份错位；`nodeOf[module]` 同步维护。
- **排序压缩算法**：hash-skip best-first —— 每次按模型分数排序候选，顺序评估；
  失败的候选按 (key, score) 记忆并在分数未变时跳过；改进后重新打分；
  预算耗尽或候选全部跳过时退出 ranked phase，交给原有 systematic swap/insert fallback。
  新增候选族：insert（`families=2`）与 swap+rotate（`families=4`）。运行结果跨进程可复现
  （`--ranker-families auto` 与显式 `families=1` 的 swap 排序在 n500/n1000 上逐种子相同）。

## 3. 主要结果

### 3.1 干净口径：11 实例 × 30 种子（2-fold seed cross-fitting）

方法：`learn_insert` = 学习排序 insertion 候选（insertTop=100，rankFrac=0.25，topFrac=0.05，
refresh=1），随后 full systematic swap fallback；每个 seed 由未见该 seed 的 fold 模型评估。
对照 `random_insert`（相同 insert 候选池/预算/fallback，但随机排序）和 `static_swap`。
完整逐实例表见 `results/route_b/clean/CLEAN_ANALYSIS.md`。

| 方法 | mean cost | delta vs static_swap | wins/losses/ties | Wilcoxon p |
|---|---:|---:|---:|---:|
| `static_swap` | 0.751098 | 0 | — | — |
| `random_insert` | 0.751003 | −0.000095 | 68/54/208 | 0.105 |
| `learn_insert` (clean) | 0.750948 | −0.000150 | 67/55/208 | 0.132 |

分组配对（`learn_insert` vs `static_swap`，330 对）：
- **n100+**（n100/n200/n300，90 对）：delta −0.000055，wins/losses 41/44，p = 0.79；
- **n200+n300**（60 对）：delta +0.000152，wins/losses 28/32，p = 0.50；
- **small**（其余 8 实例，240 对）：delta −0.000186，wins/losses 26/11，p = 0.0021。

逐实例（30 seeds，`learn_insert` vs `static_swap`）：

| 实例 | n | static_swap | learn_insert | delta | wins/losses | p (Holm) |
|---|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821779 | 0.821706 | −0.000073 | 1/2 | 1 (1) |
| xerox | 30 | 0.825079 | 0.824243 | −0.000836 | 4/1 | 0.080 (0.80) |
| hp | 30 | 0.792411 | 0.792397 | −0.000013 | 4/2 | 0.46 (1) |
| ami33 | 30 | 0.769699 | 0.769288 | −0.000411 | 7/1 | 0.017 (0.19) |
| ami49 | 30 | 0.684729 | 0.684607 | −0.000122 | 6/3 | 0.31 (1) |
| n10 | 30 | 0.808480 | 0.808561 | +0.000081 | 0/2 | 0.18 (1) |
| n30 | 30 | 0.783290 | 0.783225 | −0.000064 | 1/0 | 0.32 (1) |
| n50 | 30 | 0.728638 | 0.728592 | −0.000046 | 3/0 | 0.11 (0.98) |
| n100 | 30 | 0.715999 | 0.715531 | −0.000468 | 13/12 | 0.60 (1) |
| n200 | 30 | 0.679214 | 0.679143 | −0.000071 | 15/15 | 0.95 (1) |
| n300 | 30 | 0.652759 | 0.653133 | +0.000374 | 13/17 | 0.44 (1) |

**直接配对检验：`learn_insert` vs `random_insert`（330 对）**：总体 delta **−0.000055**，
wins/losses/ties 40/55/235，**Wilcoxon p = 0.357**（不显著）；n100+ +0.000142（p = 0.46），
n200+n300 +0.000104（p = 0.63），small −0.000129（p = 0.38）。

**结论**：在自由轮廓的 11 实例上，学习排序器相对 `static_swap` **没有显著增益**，与随机
insertion 顺序也无法区分；效应只出现在 8 个小实例上（−0.000186，p = 0.002），n100/n200/n300
上学习与随机都是中性的——那里 systematic swap + insert 已能完整放进 0.4E 预算。

**50 种子确认**（seeds 31–50 用 fold-A 模型；`p1_gaps/s50_summary/S50_REPORT.md`）：
learn_insert vs static_swap −0.000147，[−0.000308, +0.000014]，112/82/356，p = 0.0486（dz −0.08）；
learn vs random −0.000054，p = 0.54；random vs static −0.000093，p = 0.081；无实例 Holm 显著。

### 3.2 现代设计组（零样本；ariane / blackparrot / mempool / nvdla，30 种子）

ranker 只在 MCNC/GSRC 上训练（`ranker_model_small.txt`，seeds 1–20），现代设计全部未见。
`results/modern/summary/modern_s30_table.md`、`modern_paired_s30_*.csv`。

| 方法 | ariane | blackparrot | mempool | nvdla | overall |
|---|---:|---:|---:|---:|---:|
| `learn_insert` | 0.6273 | 0.5785 | 0.5749 | 0.6150 | **0.5989** |
| `random_insert` | 0.6273 | 0.5789 | 0.5756 | 0.6147 | 0.5992 |
| `learn_swap` | 0.6285 | 0.5793 | 0.5767 | 0.6150 | 0.5999 |
| `static_swap` | 0.6285 | 0.5798 | 0.5769 | 0.6150 | 0.6000 |
| `hybrid_swap` | 0.6271 | 0.5797 | 0.5775 | 0.6177 | 0.6005 |
| `static_ref` | 0.6323 | 0.5845 | 0.5850 | 0.6169 | 0.6047 |
| `parquet` | 0.6352 | 0.5953 | 0.5874 | 0.6210 | 0.6097 |
| `sp` | 0.6744 | 0.5916 | 0.6098 | 0.6587 | 0.6336 |

- `learn_insert` vs `static_swap`：−0.001105，[−0.001650, −0.000560]，81/30 胜，p = 1.6e-8，
  dz −0.36，2/4 实例 Holm 显著（blackparrot −0.00128，mempool −0.00196）；
- `random_insert` vs `static_swap`：−0.000877，p = 1.4e-9，4/4 显著；
- `learn_insert` vs `random_insert`：−0.000228，66/39（15 平），p = 0.017，dz −0.10；
- `learn_swap` vs `static_swap`：−0.000174，p = 0.014（1/4）；`learn_insert` vs `learn_swap` −0.000931，p = 8.3e-7；
- `hybrid_swap` vs `static_swap`：+0.000471，p = 0.99（平）；`learn_insert` vs `hybrid_swap` −0.001576，p = 0.19；
- Friedman/Nemenyi（8 方法，N=4）：chi2 = 23.58，p = 1.3e-3，CD = 5.25；平均秩 learn_insert 1.75、
  random_insert 2.00、learn_swap 3.25、hybrid_swap 4.00、static_swap 4.25、static_ref 5.75。
- 50 种子：learn vs static −0.000973，p = 4.3e-13；learn vs random −0.000239，p = 0.0020；
  learn vs hybrid −0.001480，p = 0.046。

**预算饱和（20 种子 × 3 预算）**（`results/modern/summary/modern_budget_saturation.md`）：

| 预算 | static_swap | learn_insert | random_insert | learn_swap | learn_insert vs static_swap |
|---|---:|---:|---:|---:|---:|
| 1.00E | 0.6005 | 0.5992 | 0.5995 | 0.6003 | −0.00137（53/21，p=6.6e-6） |
| 0.50E | 0.6098 | 0.6081 | 0.6090 | 0.6099 | −0.00171（67/13，p=1.2e-9） |
| 0.25E | 0.6196 | 0.6179 | 0.6185 | 0.6193 | −0.00162（65/15，p=8.9e-9） |

`learn_insert` 在三个预算下都显著优于 `static_swap`，`random_insert` 也优但幅度更小
（−0.0010/−0.0008/−0.0011），`learn_swap` 在 0.5E/0.25E 为中性。

**eval-to-target（post-trace，20 种子，80 对）**：`learn_insert` 在 74% 的配对中于 post 预算内
达到 static 最终代价，平均少用 3.08× post 评估（ariane 55% / 4.89×，blackparrot 85% / 3.83×，
mempool 85% / 2.46×，nvdla 70% / 1.48×）；gain AUC static 933 vs learn 1052。

**域适应（探索性，不进入主结果）**：leave-one-design-out（每个训练设计仅 3 个日志种子）结果见
`results/modern/route_b_da/DA_REPORT.md`；零样本迁移已经很强，主对比一律使用零样本。

### 3.3 合成大规模 n500/n1000（200k 压力预算，4 种子）与真实 ariane_x4

合成实例由 `scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸/net degree 分布重采样生成；
统一使用 `--evals 200000`（post budget = 80,000），static 与学习变体预算相同；
使用 `ranker_model_small.txt`（n500/n1000 为未见实例）。

| 实例 | static_swap | learn_swap_only (families=1, rankFrac=.25, refresh=1000) | delta | wins | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.621427 | 0.615559 | −0.005868 | 4/0 | 0.125 |
| n1000 | 0.640920 | 0.636884 | −0.004036 | 4/0 | 0.125 |
| 合计（8 对） | — | — | **−0.004952** | **8/0** | **0.0078** |

- 在 n1000 上 static 的 80k 预算只能覆盖约前 84 个 node 的 pair（<17% 的 swap 对）；
  排序器覆盖全部 499,500 个 swap 对并优先评估高价值候选：post_gain 0.0215 vs 0.0175（n1000），
  0.0233 vs 0.0175（n500）。
- `learn_insert`（只排序 insertion）在大规模上不占优（n500 +0.001853，n1000 +0.003214，0/8）：
  **swap 覆盖不足时应排序 swap，而不是 insert**。`--ranker-families auto` 在此选择 swap 并与
  `learn_swap_only` 逐种子相同。
- 注意：n500/n1000 为合成数据且预算缩减为 200k（原始 auto 预算为 1.1M/2.1M），
  结论应表述为"预算饱和压力测试"。

真实 532 宏设计 `ariane_x4`（10 种子，零样本；`p0_gaps/large_real`）：

| 预算 | static_swap | learn_insert | learn_swap | 说明 |
|---|---:|---:|---:|---|
| 1.00E（E = 1,164,000） | 0.597046 | 0.596696（−0.000350，7/3，p=0.23） | 0.596710（−0.000336，8/2，p=0.014） | auto 选 insert |
| 0.25E（291,000） | 0.616766 | 0.617973（+0.001207，1/9，p=0.020） | **0.612058（−0.004708，10/0，p=0.002）** | auto 选 swap |

全预算下增益很小（insert 排序不显著）；预算缩减到 0.25E 时 swap 排序 10/10 胜出，
而 insert-first 反而退化——auto 族选择避开了这一退化。

### 3.4 固定轮廓 Route B（util 0.5–0.8，11 实例 × 10 种子，fold-B clean 模型）

基线 `static_swap` 与 `learn_insert` 使用同一套 full systematic swap + insert + orientation
压缩（110 对/util；`p0_gaps/summary/P0_GAPS_REPORT.md`）：

| util | static_swap | learn_insert | delta | wins/losses | p | 可行率 static / learn |
|---|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.3929 | 0.3928 | −0.000119 | 33/28 | 0.71 | 99.1% / 99.1% |
| 0.60 | 0.3909 | 0.3906 | −0.000291 | 40/24 | 0.17 | 100% / 100% |
| 0.70 | 0.3912 | 0.3912 | −0.000053 | 29/34 | 0.43 | 100% / 100% |
| 0.80 | 0.3860 | 0.3851 | −0.000882 | 31/30 | 0.78 | 100% / 100% |

与自由轮廓结论一致：固定轮廓下学习 insertion 顺序既不帮忙也不添乱，可行性不变、溢出 ~0。
（修正前曾报告 util 0.50/0.80 显著，那是 inflated 实例上的结果。）

### 3.5 Route B × hybrid_swap（clean 2-fold，11 实例 × 30 种子）

| 方法 | mean cost | delta vs hybrid_swap | delta vs static_swap |
|---|---:|---:|---:|
| static_learn_insert (clean) | 0.750948 | −0.000785 | −0.000151 |
| static_swap | 0.751098 | −0.000633 | 0 |
| hybrid_random_insert | 0.751531 | −0.000201（p = 0.049） | +0.000433 |
| hybrid_learn_insert (clean) | 0.751571 | −0.000161（p = 0.23） | +0.000473 |
| hybrid_swap | 0.751731 | 0 | +0.000633 |

hybrid 自适应线上加 Route B 同样没有显著增益（learn vs random +0.000040，p = 0.29），
静态线保持领先。

## 4. 消融实验（n200/n300，seeds 1–4，8 对；`ranker_model_small.txt`，实例级零样本）

`scripts/analyze_route_b_screen.py` → `results/route_b/SCREEN_ANALYSIS.md`。
`static_swap` = 0.664602（主表同种子）。

| 变体 | 候选族/设置 | mean cost | delta vs static | wins | p |
|---|---|---:|---:|---:|---:|
| learn insert top30 | insert 排序，insertTop=30 | 0.666362 | +0.001761 | 1/8 | 0.039 |
| learn insert top100 | insert 排序，insertTop=100 | 0.665407 | +0.000805 | 1/8 | 0.148 |
| random insert top100 | 随机排序 insert | 0.665303 | +0.000701 | 2/8 | 0.383 |
| guided insert top100 | 手工启发式排序 insert | 0.665594 | +0.000993 | 2/8 | 0.109 |
| online insert top100 | 在线 logistic SGD 策略 | 0.666286 | +0.001685 | 2/8 | 0.109 |
| learn f1 | swap 排序，无 insert | 0.665683 | +0.001082 | 2/8 | 0.039 |
| learn f3 | swap+insert 排序 | 0.665240 | +0.000638 | 3/8 | 0.312 |
| learn f5 | swap+swaprot 排序 | 0.664637 | +0.000036 | 3/8 | 0.945 |
| learn f7 | swap+insert+swaprot | 0.665586 | +0.000985 | 3/8 | 0.25 |
| learn swap-only, rankFrac=.25 | 无 insert，25% swap ranked | 0.665635 | +0.001034 | 3/8 | 0.109 |
| learn insert top200 / top1000 (n200) | 全部 parent | 0.680898 | +0.000749 | 0/4 | 0.125 |

要点：
- 修正后的 n200/n300 在全预算下**没有任何排序变体优于 systematic 过程**：systematic 压缩
  一直改进到预算末尾，交给 ranked phase 的 1/4 预算是从 systematic swap 那里扣掉的，
  代价 +0.00004 ~ +0.0018。
- insert 排序：rankFrac 0.25 与 0.50 结果完全相同（8/8），说明 ranked phase 在 25% 预算内已收敛。
- eval-to-target（`main12/traces`）：learn 只在 1/8 配对（n200 seed 2）低于 static 最终代价
  （0.673968 vs 0.678497，86,096 vs 198,375 次 post 评估，2.30×）；其余 7 对高出 0.0003–0.0050
  且未达到 static 最终代价；gain AUC 平均更低（n200 1024 vs 1235，n300 1381 vs 2042）。
- 离线 vs 在线：离线排序器（top100 +0.0008）仍优于在线 logistic SGD（+0.0017），
  但在全预算 n200/n300 上都赶不上不排序。

## 5. 归档与历史数据（修正前，未重跑）

- `results/route_b/main12/`（11 实例 × 12 种子）与 `main24/`（n200/n300 seeds 13–24）：已用修正后的
  二进制与重训的 `ranker_model_small.txt` 重跑，但 9 个训练实例的 seeds 1–12 与训练集重叠，
  属于训练集内评估，**仅作归档**。
- 以下目录为 **loader 修正前的历史数据，未重跑，不可与修正后数字并列**：
  `quick/`、`quick2/`、`quick3/`、`reorder/`、`reorder_ng/`、`n200_8/`、`hash_quick/`、
  `screen/`、`screen2/`、`more/`、`refresh/`，以及只保留了 spec 的 `tune`/`families`/`mix`/`top`/
  `trace`/`ablation` 等筛选，和模型 `ranker_model.txt` / `ranker_model_ng.txt`（在修正前日志上训练、
  未重训）。它们只用于当时的方向筛选，README 与本报告的结论均不依赖它们。

## 6. 代码与产物

- 新增/修改：`include/ranker.h`、`src/ranker.cpp`、`src/sa.cpp`（ranked compaction + logging +
  post-trace）、`src/main.cpp`（CLI）、`include/floorplan.h`、`Makefile`/`build.sh`/`build.bat`。
- 新增脚本：`scripts/collect_candidates.sh`、`scripts/collect_diag.sh`、`scripts/train_ranker.py`、
  `scripts/eval_ranker.py`、`scripts/run_route_b.py`、`scripts/analyze_route_b.py`、
  `scripts/analyze_route_b_clean.py`、`scripts/analyze_route_b_trace.py`、
  `scripts/analyze_route_b_screen.py`、`scripts/gen_synthetic_gsrc.py`、
  `scripts/run_modern_route_b.py`、`scripts/analyze_modern_route_b.py`、`scripts/analyze_route_b_p0.py`。
- 结果目录：`results/route_b/`
  - `clean/`：**clean 主结果** —— `spec_clean.json`、`ranker_seed1_15.txt`、
    `ranker_seed16_30.txt`、`learn_A.csv`、`learn_B.csv`、`learn_insert.csv`、
    `random_insert.csv`、`CLEAN_ANALYSIS.md`
  - `logs/`、`logs_test/`：修正前的候选/诊断日志（历史，本地，已 gitignore）；修正后的日志在
    `logs_a0fix/`，三个部署模型均由后者训练；`p1_gaps/logs_test` 为修正后重采的 n200/n300 诊断日志
  - `large/`（n500/n1000 压力测试）、`p0_gaps/`（hybrid×Route B、auto 族、固定轮廓、ariane_x4）、
    `p1_gaps/`（ranker 消融、50 种子、refresh/时序-质量）
  - `main12/`、`main24/`：归档（训练集内评估）
- 复现 clean 主结果：
  ```bash
  # 1) 收集 9 个训练实例 seeds 1-30 候选日志（本地）
  bash scripts/collect_candidates.sh results/route_b/logs 1 2 ... 30
  # 2) 训练两个 fold 模型
  python scripts/train_ranker.py --logs-dir results/route_b/logs \
      --out-model results/route_b/clean/ranker_seed1_15.txt \
      --train-seeds 1-15 --val-seeds 16-30 \
      --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
  python scripts/train_ranker.py --logs-dir results/route_b/logs \
      --out-model results/route_b/clean/ranker_seed16_30.txt \
      --train-seeds 16-30 --val-seeds 1-15 \
      --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
  # 3) 运行 11 实例 × 30 种子 clean 评估（fold A/B + random_insert）
  python scripts/run_route_b.py --spec results/route_b/clean/spec_clean.json
  # 4) 汇总配对统计
  python scripts/analyze_route_b_clean.py
  ```

## 7. 结论与局限

1. **自由轮廓 11 实例**：`learn_insert` 相对 `static_swap` 无显著增益（30 种子 −0.000150，p=0.13；
   50 种子 −0.000147，p=0.049，dz −0.08），与 `random_insert` 无法区分（p=0.36 / 0.54）；
   固定轮廓下同样中性。全预算的 n200/n300 上任何排序变体都不及 systematic 过程。
2. **学习排序真正起作用的地方**：(a) 未见的现代设计组——30 种子 −0.0011（p=1.6e-8），
   且相对随机 insertion 顺序也有显著但很小的增益（−0.00023，p=0.017；50 种子 p=0.002），
   预算缩减到 0.5E/0.25E 时增益不减；(b) swap 覆盖不足的预算饱和场景——合成 n500/n1000
   200k 压力预算下 swap 排序 8/8 胜（−0.00495，p=0.0078），`ariane_x4` 0.25E 下 10/10 胜
   （−0.0047，p=0.002）。
3. **候选族选择由预算饱和程度决定**：`--ranker-families auto`（swap 能被 systematic fallback
   完整覆盖则排 insert，否则排 swap）在现代设计组、合成大实例与 `ariane_x4` 上都与手工选择的
   最优族逐种子一致。
4. **局限**：n500/n1000 为合成数据且使用缩减预算，仅作压力测试；现代设计组为 NanGate45 宏单元
   投影，非完整 Circuit Training proxy cost；学习排序器带来约 1.2×（现代设计组）的墙钟开销；
   旧版 main12/main24 存在训练集内评估，已归档。
