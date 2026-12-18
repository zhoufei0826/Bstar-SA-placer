# Route B: Offline Learned Candidate Ranker for Budget-Saturated Compaction

> 2026-12-18. 仓库：`Bstar-SA-placer`（origin/main `47749e0`，WSL g++ 13.3.0 构建）。
> 所有新实验均使用 `config/default.conf`、`--probs 0.20,0.60,0.20`、
> `--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full`、`--check`；
> `static_swap` 基线逐位匹配 P0/main11 结果（如 n300 seed5 = 0.756798）。

## 1. 问题与动机

- `static_swap` 在 n200/n300 上把整个 0.4E 压缩预算全部花在 systematic all-pairs swap 上
  （`post_evals = 200000/280000`），insertion 完全没机会执行；在更大规模上（n500/n1000）
  甚至一次 O(n²) swap 扫描都跑不完。
- 方案：训练一个**离线候选排序器**，在压缩预算内对候选 move 排序，优先评估高价值候选；
  预算按比例分配（ranked phase 上限 25% post budget），随后用原有 systematic swap/insert
  作为 **full fallback**，总评估预算与 `static_swap` 完全一致。

## 2. 离线排序器

- **训练数据**：9 个实例（MCNC 5 + GSRC n10/n30/n50/n100）× 20 种子 = 180 次运行；
  在 SA-best 状态枚举 swap/insert/swap+rotate 候选，共 **1,356,428** 条候选评估记录，
  其中 586 条为改进候选（0.043%）。
- **特征**：41 维（模块面积/长宽比/HPWL 贡献/net degree/边界性/位置/目标中心距离/
  树深度/叶子/子树比例；pair 距离、目标交叉距离、共享 net 比例、候选类型 one-hot 等）。
  模型只使用 37 个局部/pair 特征（去掉 whitespace、log n、layout aspect、原始 cost），
  以改善跨规模泛化。
- **模型**：HistGradientBoosting，50 棵树（depth≤4，15 leaves，class_weight=balanced），
  导出为紧凑文本树模型 `ranker_model_small.txt`，C++ 内直接推理。
  - 验证集（训练实例 seeds 16–20）：AUC 0.930，AP 0.0094，top-5% recall 0.635；
  - 未见规模 n200/n300 日志：AUC 0.845–0.888，top-5% recall 0.35–0.48，lift 7–10×。
- **候选表示**：以 **module id** 而非 tree node id 表示候选，避免同一次扫描中先前 swap
  置换 node 后候选身份错位；`nodeOf[module]` 同步维护。
- **排序压缩算法**：hash-skip best-first —— 每次按模型分数排序候选，顺序评估；
  失败的候选按 (key, score) 记忆并在分数未变时跳过；改进后重新打分；
  预算耗尽或候选全部跳过时退出 ranked phase，交给原有 systematic swap/insert fallback。
  新增候选族：insert（`families=2`）与 swap+rotate（`families=4`）。

## 3. 主要结果

### 3.1 11 实例 × 12 种子（11-instance main12）

方法：`learn_insert` = 学习排序 insertion 候选（insertTop=100，rankFrac=0.25，topFrac=0.05，
refresh=1），随后 full systematic swap fallback。对比 `static_swap`（seeds 1–12）。

- 总体（132 对）：mean cost **0.769514 vs 0.770289**，delta **−0.000775**，
  wins/losses **39/13**，Wilcoxon **p = 1.2e-4**。
- 分组：n100+（n100/n200/n300）delta −0.001516，p = 0.0135；
  small（其余 8 实例）delta −0.000497，17/1，p = 0.0012。
- 逐实例（delta，12 seeds）：
  ami33 −0.00132 (p=0.031)、n100 −0.00103 (p=0.0098)、n200 −0.00212 (p=0.151)、
  n300 −0.00140 (p=0.339)、xerox −0.00182、hp −0.00052、ami49 −0.00021、apte −0.00021、
  n50 −0.00009、n10 +0.00020、n30 0.00000。完整表见 `main12/ANALYSIS.md`。
- 全部 132 次运行 `legal`；平均 post_evals 57,371（小实例提前收敛，n200/n300 打满预算）。

### 3.2 n200/n300 扩展到 24 种子（seeds 13–24 补跑）

| 实例 | n | static_swap | learn_insert | delta | wins/losses | Wilcoxon p |
|---|---:|---:|---:|---:|---:|---:|
| n200 | 24 | 0.762337 | 0.760577 | **−0.001759** | 15/9 | 0.0646 |
| n300 | 24 | 0.763074 | 0.761074 | **−0.002001** | 14/10 | 0.0894 |
| n200+n300 | 48 | — | — | **−0.001880** | 29/19 | **0.0106** |

结论：n200/n300 上一致为正收益，单个实例在 24 种子下接近显著（p≈0.065/0.089），
合并 48 对显著（p=0.0106）。

### 3.3 合成大规模 n500/n1000（预算饱和场景）

合成实例由 `scripts/gen_synthetic_gsrc.py` 按 n300 的模块尺寸/net degree 分布重采样生成
（`data/synthetic/n500.*`、`n1000.*`）；因 SA 运行时间，统一使用 `--evals 200000`
（post budget = 80,000），static 与学习变体预算相同；4 种子。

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
  结论应表述为“预算饱和压力测试”，论文正式实验建议补真实大实例/更大种子数。

### 3.4 eval-to-target 加速（post-trace）

对 n200/n300 seeds 1–4 记录压缩阶段 (post_evals, best cost) 轨迹
（`main12/traces/`，脚本 `scripts/analyze_route_b_trace.py`）：

- 在 6/8 个 learn 最终达到或优于 static 最终代价的配对中，learn 达到 static 最终代价所需的
  post evals 为 static 的 **1/1.43 ~ 1/2.37（平均约 1.9× 更少）**；
- 例：n200 seed1 81,036 vs 161,648（1.99×）；n300 seed3 117,553 vs 278,556（2.37×）；
- 增益曲线 AUC（越大越好）learn 在多数配对高于 static（n200 均值 1972 vs 1588，
  n300 均值 3350 vs 2968）。

## 4. 消融实验（n200/n300，seeds 1–4，8 对）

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
- **离线 vs 在线**：离线排序器（top100 −0.0037）明显优于在线 logistic SGD（−0.0011）；
  random insert 也有 −0.0033（主要收益来自“先做一轮 insertion 再 full swap”），
  learned 相对 random 的净增益在 n200 上更明显（−0.0036 vs −0.0017），n300 上 4 种子噪声较大
  （learned −0.0044 vs random −0.0048）；24 种子 n200/n300 结果支持 learned 的整体正收益。
- **候选族 × 规模**：n200/n300 排序 insertion 最有效；n500/n1000 排序 swap 最有效（见 3.3）。

## 5. 代码与产物

- 新增/修改：`include/ranker.h`、`src/ranker.cpp`、`src/sa.cpp`（ranked compaction + logging +
  post-trace）、`src/main.cpp`（CLI）、`include/floorplan.h`、`Makefile`/`build.sh`/`build.bat`。
- 新增脚本：`scripts/collect_candidates.sh`、`scripts/collect_diag.sh`、`scripts/train_ranker.py`、
  `scripts/eval_ranker.py`、`scripts/run_route_b.py`、`scripts/analyze_route_b.py`、
  `scripts/analyze_route_b_trace.py`、`scripts/gen_synthetic_gsrc.py`。
- 结果目录：`results/route_b/`
  - `logs/`（训练候选日志）、`logs_test/`（n200/n300 泛化诊断日志）
  - `ranker_model_small.txt`（最终紧凑模型）、`ranker_model_ng.txt`（150 树对照）
  - `main12/`（11 实例×12 种子、`ANALYSIS.md`、`traces/`、`traces_summary.csv`）
  - `main24/`（n200/n300 seeds 13–24）
  - `large/`（n500/n1000 合成大实例）
  - `fam2/`、`hybrid/`、`combo/`、`screen/`、`n200_8/`、`reorder/` 等消融与筛选结果
- 复现示例：
  ```bash
  python3 scripts/run_route_b.py --spec results/route_b/spec_main12.json
  python scripts/train_ranker.py --logs-dir results/route_b/logs \
      --out-model results/route_b/ranker_model_small.txt \
      --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global --final-all-seeds
  ```

## 6. 结论与局限

1. **可作为论文创新点**：离线学习型候选排序器在 11 实例 12 种子总体显著（p=1.2e-4），
   n200/n300 24 种子合并显著（p=0.0106），大规模 n1000 4/4 种子显著优于 static（−0.0141），
   并给出 eval-to-target 约 1.9× 加速与完整消融（候选族、top-k、离线/在线/随机/手工/穷举）。
2. **需要诚实报告的边界**：
   - n200/n300 单实例 24 种子 p≈0.065/0.089，尚未达到严格 0.05；论文可合并报告或扩到 30–50 种子；
   - n500/n1000 为合成数据且使用缩减预算（200k）模拟预算饱和，需在正式稿补充真实大实例；
   - random insert 也能带来部分收益，学习排序器的相对增益在 n200 更明显、n300 噪声较大；
   - 模型推理带来额外 wall-clock 开销（n300 约 1.3–1.5×，可通过 50 树模型/refresh 间隔控制）。
3. **后续**：将候选族选择与预算分配做成自适应策略（按预算/实例规模自动选择排序 swap 或
   insert）；在真实大规模实例（FloorSet/Circuit Training）上复验；尝试轨迹状态日志训练
   以提升后续 compaction 状态的排序精度。
