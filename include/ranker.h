// ranker.h -- candidate features and offline/online rankers for post-annealing
// compaction (Route B: budget-saturated compaction candidate ranking).
#ifndef RANKER_H
#define RANKER_H

#include "floorplan.h"

#include <string>
#include <vector>

namespace fp {

constexpr int kRankFeat = 41;

// Per-module / global features computed from the current placement and tree.
struct RankContext {
    const Instance* inst = nullptr;
    const CostWeights* cw = nullptr;
    int n = 0;
    double W = 1.0, H = 1.0;
    double totalArea = 1.0;
    double totalHPWL = 1.0;
    double whitespace = 0.0;
    double costNorm = 0.0;
    double layoutAspect = 0.0;
    std::vector<int> moduleOf;
    std::vector<int> nodeOf;
    std::vector<double> areaFrac, logAspect, hpwlFrac, netDegNorm;
    std::vector<double> cxNorm, cyNorm, targetX, targetY, targetDist;
    std::vector<double> depthNorm, subtreeFrac, areaRel;
    std::vector<char> boundary, leaf;
    std::vector<std::vector<int>> modNets;
};

void computeRankContext(const Instance& inst, const CostWeights& cw,
                        const Placement& pl, const BTree& tree, RankContext& ctx);

// Candidate move for the ranked compaction phase.  Candidates are expressed
// in terms of MODULE ids (not tree node ids), so their identity remains valid
// while earlier moves in the same sweep permute the tree nodes.
//   type 0: swap modules a <-> b
//   type 1: reinsert module a under parent module b (c=side), optional rotation d=1
//   type 2: swap modules a <-> b and toggle orientation of the more elongated one
struct RankCandidate {
    int type = 0;
    int a = -1, b = -1, c = 0, d = 0;
    float score = 0.0f;
};

void buildRankCandidates(const RankContext& ctx, int families, int insertTop,
                         std::vector<RankCandidate>& out);

void fillRankFeatures(const RankContext& ctx, const RankCandidate& cand, float* f);

// Apply / undo a candidate on the tree.  `nodeOf[module]` maps module -> tree
// node and is kept in sync across swaps.  Returns false when not applicable.
// `rotModule` receives the module whose orientation was toggled (or -1).
bool applyRankCandidate(const Instance& inst, BTree& tree, std::vector<int>& nodeOf,
                        const RankCandidate& cand, BTree::Move* mv, int* rotModule);
void undoRankCandidate(BTree& tree, std::vector<int>& nodeOf, const RankCandidate& cand,
                       const BTree::Move* mv, int rotModule);

// Ranker model loaded from a text file.  Supports two formats:
//   layers ...            small MLP (weights exported by train_ranker.py)
//   trees ...             gradient-boosted decision trees (HistGradientBoosting)
struct RankTreeNode {
    int feature = 0;
    int left = -1, right = -1;
    float threshold = 0.0f;
    float value = 0.0f;
    bool leaf = true;
};

struct RankModel {
    std::vector<int> layers;
    std::vector<std::vector<float>> weights;  // per layer: out x in
    std::vector<std::vector<float>> bias;
    std::vector<std::vector<RankTreeNode>> trees;
    float base = 0.0f;
    bool loaded = false;
    bool load(const std::string& path, std::string* err = nullptr);
    float score(const float* f) const;
};

// Online linear logistic policy (online RL / online-learning ablation).
struct OnlineLinear {
    double lr = 0.05;
    std::vector<double> w;  // kRankFeat + bias
    explicit OnlineLinear(double lr_) : lr(lr_), w(kRankFeat + 1, 0.0) {}
    float score(const float* f) const;
    void update(const float* f, double reward);
};

// Hand-crafted state-aware score (guided-swap style baseline).
float guidedScore(const RankCandidate& cand, const RankContext& ctx, const float* f);

}  // namespace fp

#endif  // RANKER_H
