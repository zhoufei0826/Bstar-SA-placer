// floorplan.h -- Core data structures for B*-Tree based VLSI macro floorplanning.
//
// Scope: rotatable hard rectangular macro blocks, variable (free) outline.
// Modules: 0..n-1 ; Terminals (pads): n..n+m-1 (fixed points used by HPWL only).
#ifndef FLOORPLAN_H
#define FLOORPLAN_H

#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace fp {

// ---------------------------------------------------------------- instance --
struct Module {
    std::string name;
    double w = 0.0;
    double h = 0.0;
    bool rotatable = true;
};

struct Terminal {
    std::string name;
    double x = 0.0;  // coordinate in the benchmark reference outline
    double y = 0.0;
};

// Net pins are stored flattened in Instance::pinPool.  A pin id < n is a
// module index, a pin id >= n is a terminal index (pin - n).
struct Net {
    int begin = 0;
    int degree = 0;
};

struct Instance {
    std::string name;
    std::string path;
    int n = 0;  // number of macro modules
    int m = 0;  // number of terminals
    std::vector<Module> mods;
    std::vector<Terminal> terms;
    std::vector<Net> nets;
    std::vector<int> pinPool;
    double refW = 0.0;  // reference outline used to rescale terminals
    double refH = 0.0;
    double totalArea = 0.0;  // sum of unrotated module areas (= A0)

    int numNets() const { return static_cast<int>(nets.size()); }
};

// Parse a benchmark instance.  `blockPath` may be a MCNC *.block file or a
// GSRC *.hardblocks file; the matching *.nets file is resolved next to it.
// For GSRC, a sibling *.pl file (if present) supplies terminal coordinates.
Instance loadInstance(const std::string& blockPath, const std::string& name);

// ------------------------------------------------------------------ layout --
struct Placement {
    int n = 0;
    std::vector<double> x, y, w, h;
    double W = 0.0, H = 0.0;
    void resize(int n_) {
        n = n_;
        x.assign(n, 0.0);
        y.assign(n, 0.0);
        w.assign(n, 0.0);
        h.assign(n, 0.0);
    }
};

// Pairwise overlap test (O(n^2)); intended for validation, not for the inner
// loop.  Returns true when the layout is legal (no overlap, inside bbox).
bool checkLegal(const Placement& pl, std::string* why = nullptr);

// ------------------------------------------------------------------ B*-Tree --
// A B*-Tree over n nodes.  Node ids are 0..n-1, `moduleOf[node]` maps a tree
// node to its macro module, `rot[module]` stores the orientation.
class BTree {
public:
    int n = 0;
    int root = -1;
    std::vector<int> left, right, parent;
    std::vector<int> moduleOf;
    std::vector<char> rot;  // per module: 1 = rotated by 90 degrees

    void init(int n_);
    // Random legal tree: module order is shuffled with `rng`, each module is
    // attached to a uniformly random empty slot of the current tree.
    void randomInit(int n_, uint64_t seed);
    // Same as randomInit but with an explicit shuffled module order.
    void randomInitWithOrder(const std::vector<int>& order, uint64_t seed);
    // Build a specific tree from parent/side arrays (used by tests).
    void buildFrom(const std::vector<int>& parentOf, const std::vector<int>& sideOf);

    bool isValid(std::string* why = nullptr) const;

    // Decode the tree into module coordinates (contour / skyline packing).
    void decode(const Instance& inst, Placement& pl) const;

    // ---- neighbourhood operators (apply mutates, undo restores) ----
    struct Move {
        int type = -1;  // 0 rotate, 1 swap, 2 delete-insert
        int a = -1, b = -1, c = -1;
        // undo bookkeeping
        int oldLeft = -1, oldRight = -1, oldParent = -1, oldSide = -1;
        int tgtChild = -1, tgtSide = -1, tgtParent = -1;
        int movedChild = -1, movedParent = -1, movedSide = -1;
        int modA = -1, modB = -1;
    };

    // Applies a uniformly chosen move of `type` (0/1/2/3/4/5).  Returns false
    // when the move is not applicable (e.g. n < 2); the tree is then untouched.
    bool applyMove(int type, uint64_t& rngState, Move& mv);
    // Deterministic delete-insert of node v under (u, side); used by the
    // random operator and by the systematic post-annealing compaction pass.
    bool applyReinsert(int v, int u, int side, Move& mv);
    void undoMove(const Move& mv);

    // Snapshot / restore for keeping the best solution.  The root must be part
    // of the snapshot: a delete-insert move can promote a new root, so a tree
    // restored without its root may be inconsistent.
    void save(std::vector<int>& L, std::vector<int>& R, std::vector<int>& P,
              std::vector<int>& M, std::vector<char>& Rt,
              int* rootOut = nullptr) const;
    void restore(const std::vector<int>& L, const std::vector<int>& R,
                 const std::vector<int>& P, const std::vector<int>& M,
                 const std::vector<char>& Rt, int rootIn = -1);

    int numLeaves() const;
    int height() const;

private:
    // skyline used by decode(); mutable so decode() stays const.
    // Sorted (x, height) breakpoints: height is constant on [x_i, x_{i+1}).
    mutable std::vector<std::pair<double, double>> sky_;
    mutable std::vector<double> nx_, ny_, nw_, nh_;

    void skylineClear() const;
    double skylineMax(double lo, double hi) const;
    void skylineUpdate(double lo, double hi, double h) const;
};

// -------------------------------------------------------------------- cost --
struct CostWeights {
    int useOutline = 0;      // 1 = fixed-outline formulation
    double outlineW = 0.0, outlineH = 0.0;
    double outlinePenalty = 10.0;
    double alpha = 0.5;
    double area0 = 1.0;  // A0
    double hpwl0 = 1.0;  // HPWL0
    int termMode = 0;    // 0 = scale terminals to current bbox, 1 = fixed coords
};

struct Metrics {
    double area = 0.0;
    double width = 0.0;
    double height = 0.0;
    double whitespace = 0.0;  // 1 - sum(module area) / area
    double hpwl = 0.0;
    double cost = 0.0;
};

// HPWL over module centres and (optionally rescaled) terminal coordinates.
double computeHPWL(const Instance& inst, const Placement& pl, int termMode);

// Area / whitespace / HPWL / normalised weighted cost.
Metrics computeMetrics(const Instance& inst, const Placement& pl,
                       const CostWeights& cw);

// Canonical normalisation constants for an instance: A0 = sum of module areas,
// HPWL0 = HPWL of the seed-0 initial placement (identical for all algorithms).
struct Normalizer {
    double area0 = 1.0;
    double hpwl0 = 1.0;
};
Normalizer buildNormalizer(const Instance& inst, int termMode);

// ---------------------------------------------------------------------- SA --
enum class Algo {
    Baseline = 0,
    StaticTuned = 1,
    Adaptive = 2,
    AblationEps0 = 3,
    Parquet = 4,   // Parquet-style B*-tree with fast-SA (acceptance-targeted) schedule
    SP = 5         // Sequence-Pair representation with SA
};

const char* algoName(Algo a);

struct SAConfig {
    Algo algo = Algo::Baseline;
    double alpha = 0.5;
    int levels = 100;          // number of temperature levels
    int evals = 0;             // evaluation budget (0 => auto from instance size)
    int evalsBase = 20000;     // auto budget = evalsBase + evalsPerModule * n
    int evalsPerModule = 100;
    double initAccept = 0.90;  // target initial acceptance of worsening moves
    double tendRatio = 1e-4;   // T_end = tendRatio * T0
    int K = 100;               // adaptive update period (evaluations)
    int window = 50;           // sliding window length per operator
    double eps = 0.05;         // exploration floor
    int nOps = 3;              // 3 = {rotate, swap, delete-insert}; 4 adds di+rotate
    double probs[4] = {1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0, 0.0};  // static probabilities
    int rewardMode = 0;
    int holdProbs = 0;
    double windowFrac = 0.0;
    int usePrior = 0;     // 1 = warm-start the adaptive probabilities at cfg.probs
    double band = 0.0;
    int epsMode = 0;       // 1 = temperature-dependent floor eps(T)
    double epsMin = 0.02, epsMax = 0.15;
    int selectMode = 0;    // 1 = UCB1-style scoring instead of plain proportional
    double ucbC = 0.25;
    double tFloorFrac = 0.01;  // T is floored at tFloorFrac*T0 in the reward
    int termMode = 0;
    int traceStride = 0;  // 0 => no trace, otherwise sample every k evals
    double traceFrac = 0.0;  // >0: sample every traceFrac * budget evaluations

    // ---- operator-set variants ----
    int compositeMode = 0;  // 0: DI; 1: DI+rot(moved); 2: DI+rot(random); 3: swap+rot
    double adaptStart = 0.0;  // fraction of the budget before adaptation starts

    // ---- stagnation restart (0 = disabled) ----
    double restartFrac = 0.0;  // stagnation window as a fraction of the budget
    double reheatFrac = 0.0;   // reheat to max(T, reheatFrac * T0)
    int kickMoves = 0;         // random moves applied after restoring the best
    int restartMode = 0;       // 0 = soft (best + kicks), 1 = hard (random tree)

    // ---- post-annealing compaction (0 = disabled) ----
    int postEvals = 0;    // extra greedy evaluations after the SA loop
    double postFrac = 0.0;  // or: postEvals = postFrac * budget (if postEvals == 0)
    int postPatience = 0; // stop after this many non-improving evals (0 => postEvals)
    int postMode = 0;     // 0 = random greedy, 1 = systematic best-insertion pass
    int postComponents = 7;  // bitmask: 1 = swap, 2 = insert, 4 = rotate (7 = full)
    double postSwapFrac = 0.0;  // fraction of the post budget spent on pair swaps first

    // ---- learned candidate ranking for compaction (Route B) ----
    int postRanker = 0;        // 0 = off, 1 = random, 2 = hand-guided, 3 = offline model, 4 = online SGD
    int rankerFamilies = 1;    // bitmask: 1 = swap, 2 = insert, 4 = swap+rotate; 0 = auto
    int rankerTopK = 0;        // candidates per ranked sweep (0 => use rankerTopFrac)
    double rankerTopFrac = 0.1;
    double rankerRankFrac = 1.0;  // fraction of post budget used by the ranked phase
    double rankerLr = 0.05;    // online linear SGD learning rate
    int rankerInsertTop = 30;  // parents kept for insert candidates when n > 120
    int rankerRefreshMin = 1;  // minimum evals between re-scoring rounds (0 = auto: 1 insert / 1000 swap)
    std::string rankerModel;   // path to exported MLP model
    std::string logCandidates; // path to write candidate features/labels (training)
    int logMax = 200000;       // max logged rows per run
    int logFamilies = 7;       // bitmask of candidate families to log
};

struct TracePoint {
    long long evals = 0;
    double temp = 0.0;
    double curCost = 0.0;
    double bestCost = 0.0;
    double p[4] = {0, 0, 0, 0};
    long long accepted = 0;
    long long uses[4] = {0, 0, 0, 0};
};

struct RunResult {
    std::string instance;
    std::string algo;
    int seed = 0;
    int nModules = 0;
    int nNets = 0;
    long long budget = 0;
    long long evals = 0;
    Metrics best;
    double timeMs = 0.0;
    double t0 = 0.0, tend = 0.0, finalTemp = 0.0;
    long long accepted = 0;
    long long bestIter = 0;
    long long uses[4] = {0, 0, 0, 0};
    long long accepts[4] = {0, 0, 0, 0};
    double finalProbs[4] = {0, 0, 0, 0};
    int restarts = 0;
    double saBestCost = 0.0;   // best cost at the end of the annealing loop
    long long postEvals = 0;   // evaluations spent by the compaction phase
    double postGain = 0.0;     // saBestCost - final best cost
    int rankerFamiliesUsed = 0;  // effective candidate-family bitmask (0 = no ranker)
    std::vector<TracePoint> trace;
    std::vector<std::pair<long long, double>> postTrace;  // (post_evals, best cost)
    Placement bestPlacement;
    BTree bestTree;
};

RunResult runSA(const Instance& inst, const CostWeights& cw,
                const Normalizer& nz, const SAConfig& cfg, int seed);

// SOTA baselines on the same instance/cost/budget.
RunResult runParquetSA(const Instance& inst, const CostWeights& cw,
                       const Normalizer& nz, const SAConfig& cfg, int seed);
RunResult runSPSA(const Instance& inst, const CostWeights& cw,
                  const Normalizer& nz, const SAConfig& cfg, int seed);

// Draw a placement file (module name, w, h, x, y, rotated).
void writePlacement(const std::string& path, const Instance& inst,
                    const Placement& pl);

}  // namespace fp

#endif  // FLOORPLAN_H
