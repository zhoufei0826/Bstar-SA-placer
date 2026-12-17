// parquet_sa.cpp -- Parquet-style B*-tree SA baseline with a fast-SA
// (acceptance-targeted) temperature schedule.
//
// The representation (B*-tree), decoder and three moves are the same as the
// main solver, so this baseline isolates the effect of the temperature
// schedule: instead of a fixed geometric ladder it uses 10 stages with target
// worsening-move acceptance rates and adjusts T at the end of each stage.
#include "floorplan.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <vector>

namespace fp {
namespace {

using Clock = std::chrono::steady_clock;

inline uint64_t splitmix(uint64_t& s) {
    s += 0x9E3779B97F4A7C15ULL;
    uint64_t z = s;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

inline double uni01(uint64_t& s) {
    return static_cast<double>(splitmix(s) >> 11) * (1.0 / 9007199254740992.0);
}

}  // namespace

RunResult runParquetSA(const Instance& inst, const CostWeights& cw,
                       const Normalizer& nz, const SAConfig& cfg, int seed) {
    (void)nz;
    const auto wallStart = Clock::now();

    RunResult res;
    res.instance = inst.name;
    res.algo = algoName(cfg.algo);
    res.seed = seed;
    res.nModules = inst.n;
    res.nNets = inst.numNets();

    const int evalsBudget = cfg.evals > 0
                                ? cfg.evals
                                : cfg.evalsBase + cfg.evalsPerModule * inst.n;
    res.budget = evalsBudget;

    // Move probabilities (rotate, swap, delete-insert).
    double p[3] = {1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0};
    double ps = std::max(0.0, cfg.probs[0]) + std::max(0.0, cfg.probs[1]) +
                std::max(0.0, cfg.probs[2]);
    if (ps > 0.0) {
        for (int i = 0; i < 3; ++i) p[i] = std::max(0.0, cfg.probs[i]) / ps;
    }
    for (int i = 0; i < 3; ++i) res.finalProbs[i] = p[i];

    BTree tree;
    tree.randomInit(inst.n, static_cast<uint64_t>(seed));
    Placement pl;
    tree.decode(inst, pl);
    Metrics cur = computeMetrics(inst, pl, cw);
    double curCost = cur.cost;

    std::vector<int> bestL, bestR, bestP, bestM;
    std::vector<char> bestRot;
    int bestRoot = tree.root;
    tree.save(bestL, bestR, bestP, bestM, bestRot, &bestRoot);
    double bestCost = curCost;
    Metrics bestMetrics = cur;
    Placement bestPlacement = pl;
    long long bestIter = 0;

    uint64_t rng = static_cast<uint64_t>(seed) * 0x2545F4914F6CDD1DULL + 0xDEADBEEFULL;

    // Initial temperature calibration (same procedure as the main SA).
    double sumPos = 0.0;
    int cntPos = 0;
    {
        BTree probe = tree;
        uint64_t prng = rng ^ 0x51ED270BULL;
        for (int i = 0; i < 300; ++i) {
            BTree::Move mv;
            if (!probe.applyMove(i % 3, prng, mv)) continue;
            Placement p2;
            probe.decode(inst, p2);
            const double c2 = computeMetrics(inst, p2, cw).cost;
            probe.undoMove(mv);
            const double d = c2 - curCost;
            if (d > 0.0) {
                sumPos += d;
                ++cntPos;
            }
        }
    }
    const double t0 = cntPos > 0
                          ? (sumPos / cntPos) / std::log(1.0 / cfg.initAccept)
                          : 1e-3 * std::max(curCost, 1e-12);
    double T = t0;
    const double tMin = t0 * cfg.tendRatio * 1e-3;
    res.t0 = t0;
    res.tend = t0 * cfg.tendRatio;

    // Fast-SA stages: target acceptance rate of worsening moves.
    const int stages = 12;
    const double targets[stages] = {0.90, 0.78, 0.65, 0.52, 0.40, 0.28,
                                    0.18, 0.10, 0.05, 0.02, 0.006, 0.001};
    const long long movesPerStage = std::max<long long>(1, evalsBudget / stages);

    long long evals = 0;
    long long accepted = 0;
    int traceStride = cfg.traceStride;
    if (traceStride <= 0 && cfg.traceFrac > 0.0)
        traceStride = std::max(1, static_cast<int>(cfg.traceFrac * evalsBudget));
    if (traceStride > 0) {
        TracePoint tp;
        tp.evals = 0;
        tp.temp = T;
        tp.curCost = curCost;
        tp.bestCost = bestCost;
        for (int i = 0; i < 3; ++i) tp.p[i] = p[i];
        res.trace.push_back(tp);
    }

    Placement candPl;
    BTree::Move mv;
    bool done = false;

    auto pickOp = [&](uint64_t& r) -> int {
        const double u = uni01(r);
        return (u < p[0]) ? 0 : (u < p[0] + p[1] ? 1 : 2);
    };
    auto probeAcceptance = [&](double Tval, int probes, uint64_t prng) -> double {
        BTree probe = tree;
        int worse = 0, acc = 0;
        Placement p2;
        for (int i = 0; i < probes; ++i) {
            const int op = pickOp(prng);
            BTree::Move pmv;
            if (!probe.applyMove(op, prng, pmv)) continue;
            probe.decode(inst, p2);
            const double c2 = computeMetrics(inst, p2, cw).cost;
            probe.undoMove(pmv);
            const double d = c2 - curCost;
            if (d > 0.0) {
                ++worse;
                if (uni01(prng) < std::exp(-d / Tval)) ++acc;
            }
        }
        return worse > 0 ? static_cast<double>(acc) / worse : 1.0;
    };

    for (int st = 0; st < stages && !done; ++st) {
        // Calibrate T at the start of the stage so that the worsening-move
        // acceptance rate matches targets[st] (log-space bisection).
        {
            double lo = tMin;
            double hi = std::max(T, t0) * 2.0;
            uint64_t prng = rng ^ (0x9E3779B97F4A7C15ULL * static_cast<uint64_t>(st + 1));
            for (int it = 0; it < 12; ++it) {
                const double mid = std::sqrt(lo * hi);
                const double a = probeAcceptance(mid, 300, prng);
                if (a > targets[st]) hi = mid; else lo = mid;
            }
            T = std::sqrt(lo * hi);
        }
        for (long long it = 0; it < movesPerStage; ++it) {
            if (evals >= evalsBudget) {
                done = true;
                break;
            }
            const int op = pickOp(rng);
            if (!tree.applyMove(op, rng, mv)) continue;
            tree.decode(inst, candPl);
            const Metrics candM = computeMetrics(inst, candPl, cw);
            const double candCost = candM.cost;
            const double d = candCost - curCost;
            const bool accept = (d <= 0.0) || (uni01(rng) < std::exp(-d / T));
            ++res.uses[op];
            ++evals;

            const double bestBefore = bestCost;
            if (candCost < bestBefore) {
                bestCost = candCost;
                bestMetrics = candM;
                bestPlacement = candPl;
                tree.save(bestL, bestR, bestP, bestM, bestRot, &bestRoot);
                bestIter = evals;
            }

            if (accept) {
                curCost = candCost;
                ++accepted;
                ++res.accepts[op];
            } else {
                tree.undoMove(mv);
            }

            if (traceStride > 0 && evals % traceStride == 0) {
                TracePoint tp;
                tp.evals = evals;
                tp.temp = T;
                tp.curCost = curCost;
                tp.bestCost = bestCost;
                for (int i = 0; i < 3; ++i) tp.p[i] = p[i];
                tp.accepted = accepted;
                for (int i = 0; i < 3; ++i) tp.uses[i] = res.uses[i];
                res.trace.push_back(tp);
            }
        }
    }

    if (traceStride > 0 &&
        (res.trace.empty() || res.trace.back().evals != evals)) {
        TracePoint tp;
        tp.evals = evals;
        tp.temp = T;
        tp.curCost = curCost;
        tp.bestCost = bestCost;
        for (int i = 0; i < 3; ++i) tp.p[i] = p[i];
        tp.accepted = accepted;
        for (int i = 0; i < 3; ++i) tp.uses[i] = res.uses[i];
        res.trace.push_back(tp);
    }

    res.evals = evals;
    res.accepted = accepted;
    res.bestIter = bestIter;
    res.finalTemp = T;
    res.saBestCost = bestCost;
    res.postEvals = 0;
    res.postGain = 0.0;
    res.restarts = 0;
    res.best = bestMetrics;
    res.bestPlacement = bestPlacement;
    res.bestTree.init(inst.n);
    res.bestTree.restore(bestL, bestR, bestP, bestM, bestRot, bestRoot);

    const auto wallEnd = Clock::now();
    res.timeMs = std::chrono::duration<double, std::milli>(wallEnd - wallStart).count();
    return res;
}

}  // namespace fp
