# Route B: Offline Learned Candidate Ranker for Budget-Saturated Compaction

> 2026-12-18（clean-protocol revision）. 仓库：`Bstar-SA-placer`（origin/main `4d862fd`，WSL g++ 13.3.0 构建）。
> 所有新实验均使用 `config/default.conf`、`--probs 0.20,0.60,0.20`、
> `--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full`、`--check`；
> `static_swap` 基线逐位匹配 P0/main11 结果（如 n300 seed5 = 0.756798）。

> **口径说明（重要）**：本报告的主结果（11 实例 × 30 种子）使用 **2-fold seed cross-fitting**：
> fold A 模型只用 9 个训练实例的 seeds 1–15 训练、评估 seeds 16–30；fold B 模型只用
> seeds 16–30 训练、评估 seeds 1–15。因此每个 (实例, 种子) 都由未见该种子的模型评估；
> n200/n300 还是未见实例。旧版 `main12`/`main24` 使用在 seeds 1–20 上重训的
> `ranker_model_small.txt` 评估 seeds 1–12/13–24，其中 9 个训练实例存在训练集内评估，
> **已标记为历史/泄漏结果，不进入论文主表**。n200/n300、现代设计组和合成 n500/n1000
> 是未见实例，旧模型结果在实例级仍是干净零样本，保留作补充/压力测试。

## 1. 问题与动机

- `static_swap` 在 n200/n300 上把整个 0.4E 压缩预算全部花在 systematic all-pairs swap 上
  （`post_evals = 200000/280000`），insertion 完全没机会执行；在更大规模上（n500/n1000）
  甚至一次 O(n²) swap 扫描都跑不完。
- 方案：训练一个**离线候选排序器**，在压缩预算内对候选 move 排序，优先评估高价值候选；
  预算按比例分配（ranked phase 上限 25% post budget），随后用原有 systematic swap/insert
  作为 **full fallback**，总评估预算与 `static_swap` 完全一致。

## 2. 离线排序器（clean 版本）

- **训练数据**：9 个实例（MCNC 5 + GSRC n10/n30/n50/n100）× 30 种子 = 270 次运行；
  在 SA-best 状态枚举 swap/insert/swap+rotate 候选，共 **2,028,518** 条候选评估记录，
  其中 882 条为改进候选（0.043%）。
  - **Fold A**：训练 seeds 1–15（1,016,743 行 / 449 正例），验证 seeds 16–30
    （1,011,775 行 / 433 正例）：AUC 0.932，AP 0.0101，top-5% recall 0.624；
  - **Fold B**：训练 seeds 16–30（1,011,775 行 / 433 正例），验证 seeds 1–15
    （1,016,743 行 / 449 正例）：AUC 0.925，AP 0.0087，top-5% recall 0.575。
  - 导出模型：`results/route_b/clean/ranker_seed1_15.txt` 与
    `results/route_b/clean/ranker_seed16_30.txt`。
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
  新增候选族：insert（`families=2`）与 swap+rotate（`families=4`）。

## 3. 主要结果

### 3.1 干净口径：11 实例 × 30 种子（2-fold seed cross-fitting）

方法：`learn_insert` = 学习排序 insertion 候选（insertTop=100，rankFrac=0.25，topFrac=0.05，
refresh=1），随后 full systematic swap fallback；每个 seed 由未见该 seed 的 fold 模型评估。
对照 `random_insert`（相同 insert 候选池/预算/fallback，但随机排序）和 `static_swap`。
完整逐实例表见 `results/route_b/clean/CLEAN_ANALYSIS.md`，汇总 CSV：
`results/route_b/clean/learn_insert.csv`（330 行）与 `random_insert.csv`（330 行）。

| 方法 | mean cost | delta vs static_swap | wins/losses/ties | Wilcoxon p |
|---|---:|---:|---:|---:|
| `static_swap` | 0.769315 | 0 | — | — |
| `random_insert` | 0.768966 | **−0.000349** | 83/41/206 | 2.5e-4 |
| `learn_insert` (clean) | **0.768749** | **−0.000565** | 84/43/203 | **1.29e-5** |

分组配对（`learn_insert` vs `static_swap`，330 对）：
- **n100+**（n100/n200/n300，90 对）：delta **−0.001564**，wins/losses 53/33，
  p = 6.24e-4；
- **n200+n300**（60 对）：delta **−0.001762**，wins/losses 34/26，p = 8.59e-3；
- **small**（其余 8 实例，240 对）：delta −0.000191，wins/losses 31/10，p = 9.74e-4。

逐实例（30 seeds，`learn_insert` vs `static_swap`）：

| 实例 | n | static_swap | learn_insert | delta | wins/losses | p (Holm) |
|---|---:|---:|---:|---:|---:|---:|
| apte | 30 | 0.821779 | 0.821706 | −0.000073 | 1/2 | 1 (1) |
| xerox | 30 | 0.825079 | 0.824243 | −0.000836 | 4/1 | 0.0796 (0.557) |
| hp | 30 | 0.792411 | 0.792430 | +0.000019 | 4/1 | 0.5 (1) |
| ami33 | 30 | 0.769699 | 0.769281 | −0.000419 | 8/0 | 0.0117 (0.117) |
| ami49 | 30 | 0.684729 | 0.684567 | −0.000162 | 6/4 | 0.386 (1) |
| n10 | 30 | 0.808480 | 0.808561 | +0.000081 | 0/2 | 0.18 (1) |
| n30 | 30 | 0.783290 | 0.783225 | −0.000064 | 1/0 | 0.317 (1) |
| n50 | 30 | 0.733423 | 0.733352 | −0.000071 | 7/0 | 0.018 (0.162) |
| n100 | 30 | 0.719847 | 0.718677 | **−0.001170** | 19/7 | **0.00221 (0.0243)** |
| n200 | 30 | 0.761740 | 0.759643 | **−0.002097** | 17/13 | 0.0197 (0.162) |
| n300 | 30 | 0.761984 | 0.760558 | −0.001426 | 17/13 | 0.191 (1) |

**直接配对检验：`learn_insert` vs `random_insert`（11 实例 × 30 种子 = 330 对）**：
- 总体 delta **−0.000217**，wins/losses/ties 52/41/237，**Wilcoxon p = 0.355**（不显著）；
- n100+：delta −0.000412，44/35，p = 0.376；
- n200+n300：delta −0.000552，31/29，p = 0.389；
- small：delta −0.000143，8/6，p = 0.778。
- 结论：在 MCNC/GSRC 11 实例上，`learn_insert` 相对 `static_swap` 的显著收益**部分来自
  “先做一轮 insertion 再 full swap”本身**（random_insert 也有 −0.000349，p=2.5e-4）；
  学习排序器在 11 实例上的相对 random 净增益为 −0.000217，未达统计显著。
  但在现代设计组 30 种子（未见设计，见 README §3.7）上，`learn_insert` 相对
  `random_insert` 为 −0.00030（61/36 胜，p=0.0033），说明学习排序器在跨设计泛化场景
  有可测量的额外收益；论文中应明确这一边界，不能把 11 实例的全部增益归因于学习排序。

### 3.2 合成大规模 n500/n1000（预算饱和压力测试）

合成实例由 `scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸/net degree 分布重采样生成
（`data/synthetic/n500.*`、`n1000.*`）；因 SA 运行时间，统一使用 `--evals 200000`
（post budget = 80,000），static 与学习变体预算相同；4 种子。使用的
`ranker_model_small.txt` 只在 9 个小实例上训练，n500/n1000 是未见合成实例（实例级零样本）。

| 实例 | static_swap | learn_swap_only (families=1, rankFrac=.25, refresh=1000) | delta | wins | p |
|---|---:|---:|---:|---:|---:|
| n500 | 0.800412 | 0.798905 | −0.001507 | 2/4 | 0.875 |
| n1000 | 1.110783 | 1.096649 | **−0.014133** | **4/4** | 0.125 |
| 合计 | — | — | −0.007820 | 6/8 | 0.078 |

- 在 n1000 上 static 的 80k 预算只能覆盖约前 84 个 node 的 pair（<17% 的 swap 对）；
  排序器覆盖全部 499,500 个 swap 对并优先评估高价值候选，4/4 种子胜出，post_gain
  0.0981 vs 0.0839。
- `learn_insert`（只排序 insertion）在大规模上不占优（n500 +0.0017，n1000 −0.0060），
  说明 **预算饱和程度决定应排序哪个候选族**：n200/n300 的 swap 已被完整覆盖 → 排序 insertion
  收益最大；n500/n1000 的 swap 覆盖不足 → 排序 swap 收益最大。
- 注意：n500/n1000 为合成数据且预算缩减为 200k（原始 auto 预算为 1.1M/2.1M），
  结论应表述为“预算饱和压力测试”。

### 3.3 eval-to-target 加速（post-trace，n200/n300 seeds 1–4）

对 n200/n300 seeds 1–4 记录压缩阶段 (post_evals, best cost) 轨迹
（`main12/traces/`，脚本 `scripts/analyze_route_b_trace.py`）。n200/n300 是旧模型训练时
未见实例，因此该轨迹分析在实例级是干净的（旧模型只在 9 个小实例上训练）：

- 在 6/8 个 learn 最终达到或优于 static 最终代价的配对中，learn 达到 static 最终代价所需的
  post evals 为 static 的 **1/1.43 ~ 1/2.37（平均约 1.9× 更少）**；
- 例：n200 seed1 81,036 vs 161,648（1.99×）；n300 seed3 117,553 vs 278,556（2.37×）；
- 增益曲线 AUC（越大越好）learn 在多数配对高于 static（n200 均值 1972 vs 1588，
  n300 均值 3350 vs 2968）。

## 4. 消融实验（n200/n300，seeds 1–4，8 对；实例级零样本）

以下消融均在 n200/n300 上完成（训练只使用 9 个小实例；n200/n300 未见，实例级干净）。
`static_swap` = 0.762957。

| 变体 | 候选族/设置 | mean cost | delta vs static | wins | p |
|---|---|---:|---:|---:|---:|
| static_swap (exhaustive) | swap 全扫 + insert fallback | 0.762957 | 0 | — | — |
| learn f1 | swap 排序，无 insert | 0.761822 | −0.001134 | 4/8 | 0.547 |
| learn f3 | swap+insert 排序 | 0.760831 | −0.002126 | 5/8 | 0.312 |
| learn f5 | swap+swaprot 排序 | 0.763840 | +0.000884 | 2/8 | 0.312 |
| learn f7 | swap+insert+swaprot | 0.762321 | −0.000635 | 5/8 | 0.383 |
| **learn insert top30** | insert 排序，insertTop=30 | 0.760371 | −0.002586 | 4/8 | 0.461 |
| **learn insert top100** | insert 排序，insertTop=100 | **0.759236** | **−0.003720** | **6/8** | 0.0547 |
| learn insert top200 (n200) | 全部 parent（n=200） | 0.761177 (n200) | −0.003603 | 4/4 | 0.125 |
| random insert top100 | 随机排序 insert | 0.759687 | −0.003270 | 7/8 | 0.0547 |
| guided insert top100 | 手工启发式排序 insert | 0.760538 | −0.002418 | 6/8 | 0.25 |
| online insert top100 | 在线 logistic SGD 策略 | 0.761886 | −0.001071 | 5/8 | 0.25 |
| learn swap-only rankFrac=.25 | 无 insert，25% swap ranked | 0.762710 | −0.000246 | 4/8 | 0.844 |

要点：
- **新候选族**：insert 有效（top100 −0.0037，6/8）；swap+rotate 无效甚至变差
  （f5 +0.0009），混合 f7 被 swaprot 稀释；top30→top100 候选池扩大明显提升。
- **预算分配**：rankFrac=0.25 与 0.50 结果完全相同（ranked insert phase 在 25% 预算内已收敛），
  说明 fallback 自动接管剩余预算。
- **离线 vs 在线**：离线排序器（top100 −0.0037）优于在线 logistic SGD（−0.0011）；
  random insert 也有 −0.0033；4 种子下 learned 相对 random 的差异不稳定，需结合
  §3.1 的 30 种子直接检验（p=0.355）与 README 现代设计组的 30 种子检验（p=0.0033）。
- **候选族 × 规模**：n200/n300 排序 insertion 最有效；n500/n1000 排序 swap 最有效（见 3.2）。

## 5. 旧版（in-sample / 泄漏）结果归档

以下旧结果**不得用于论文主表**，仅保留作历史记录：

- `results/route_b/main12/`（11 实例 × 12 种子，旧模型 `ranker_model_small.txt` 在
  seeds 1–20 上训练）：其中 9 个训练实例的 seeds 1–12 与训练集重叠，存在训练集内评估；
  旧结果 delta −0.000775（p=1.2e-4）不能作为干净证据。
- `results/route_b/main24/`（n200/n300 seeds 13–24，旧模型）：n200/n300 是未见实例，
  实例级零样本仍干净，但已被 §3.1 的 30 种子 clean 表（含 n200/n300）取代为主表。
- 旧模型 `ranker_model_small.txt` 仍用于现代设计组（`results/modern/`）与合成
  n500/n1000 的零样本测试：这些实例都不在训练集中，实例级评估是干净的。

## 6. 代码与产物

- 新增/修改：`include/ranker.h`、`src/ranker.cpp`、`src/sa.cpp`（ranked compaction + logging +
  post-trace）、`src/main.cpp`（CLI）、`include/floorplan.h`、`Makefile`/`build.sh`/`build.bat`。
- 新增脚本：`scripts/collect_candidates.sh`、`scripts/collect_diag.sh`、`scripts/train_ranker.py`、
  `scripts/eval_ranker.py`、`scripts/run_route_b.py`、`scripts/analyze_route_b.py`、
  `scripts/analyze_route_b_clean.py`、`scripts/analyze_route_b_trace.py`、
  `scripts/gen_synthetic_gsrc.py`。
- 结果目录：`results/route_b/`
  - `clean/`：**clean 主结果** —— `spec_clean.json`、`ranker_seed1_15.txt`、
    `ranker_seed16_30.txt`、`learn_A.csv`、`learn_B.csv`、`learn_insert.csv`、
    `random_insert.csv`、`CLEAN_ANALYSIS.md`、`parts/`
  - `logs/`（9 实例 × 30 种子训练候选日志，2,028,518 行；本地大文件已 gitignore）
  - `logs_test/`（n200/n300 泛化诊断日志）
  - `main12/`、`main24/`：旧版（in-sample，归档，不用于论文主表）
  - `large/`（n500/n1000 合成大实例压力测试）
  - `fam2/`、`hybrid/`、`combo/`、`screen/`、`n200_8/`、`reorder/` 等消融与筛选结果
- 复现 clean 主结果：
  ```bash
  # 1) 收集 9 个训练实例 seeds 1-30 候选日志（本地）
  bash scripts/collect_candidates.sh results/route_b/logs 1 2 ... 30
  # 2) 训练两个 fold 模型（不再使用 --final-all-seeds）
  python scripts/train_ranker.py --logs-dir results/route_b/logs \
      --out-model results/route_b/clean/ranker_seed1_15.txt \
      --train-seeds 1-15 --val-seeds 16-30 \
      --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
  python scripts/train_ranker.py --logs-dir results/route_b/logs \
      --out-model results/route_b/clean/ranker_seed16_30.txt \
      --train-seeds 16-30 --val-seeds 1-15 \
      --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global
  # 3) 运行 11 实例 × 30 种子 clean 评估（fold A/B + random_insert）
  python3 scripts/run_route_b.py --spec results/route_b/clean/spec_clean.json
  # 4) 汇总配对统计
  python scripts/analyze_route_b_clean.py
  ```

## 7. 结论与局限

1. **干净口径结论**：11 实例 × 30 种子下 `learn_insert` 相对 `static_swap` 总体
   delta −0.000565（84/43 胜/负，p=1.29e-5），n100+ −0.001564（p=6.24e-4），
   n200+n300 −0.001762（p=8.59e-3）；逐实例 `n100` 经 Holm 校正后仍显著
   （−0.00117，Holm p=0.0243）。
2. **必须诚实报告的边界**：`learn_insert` vs `random_insert` 在 11 实例 30 种子上
   delta −0.000217，p=0.355（不显著）；`random_insert` 相对 static 也有 −0.000349
   （p=2.5e-4）。因此 11 实例上的主要收益可归因于“insert-first + fallback”策略，
   学习排序器的额外增益在 MCNC/GSRC 上未达显著，但在未见现代设计组（30 种子）
   上显著（−0.00030，p=0.0033）。论文中不应把 11 实例增益全部归因于学习排序。
3. 旧版 main12/main24 结果存在训练集内评估，已归档并替换为 `clean/` 结果；
   n500/n1000 为合成数据且使用缩减预算，仅作预算饱和压力测试；现代设计组为
   NanGate45 宏单元投影，非完整 Circuit Training proxy cost。
4. **后续**：将候选族选择与预算分配做成自适应策略；在更多真实设计/更大规模上复验；
   尝试轨迹状态日志训练以提升后续 compaction 状态的排序精度。
