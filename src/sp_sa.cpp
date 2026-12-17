// sp_sa.cpp -- Sequence-Pair (SP) representation with simulated annealing.
//
// Classic floorplanning baseline (Murata et al. 1996): a sequence pair
// (Gamma+, Gamma-) defines horizontal/vertical precedence constraints; the
// decoder computes the longest paths in both constraint graphs.  SA uses four
// moves: rotate, swap in Gamma+, swap in Gamma-, and swap a pair of modules in
// both sequences.  The budget and cost function match the B*-tree solver.
#include "floorplan.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <numeric>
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

inline int nextInt(uint64_t& s, int bound) {
    return bound <= 1 ? 0 : static_cast<int>(splitmix(s) % static_cast<uint64_t>(bound));
}

struct SPState {
    std::vector<int> pos;
    std::vector<int> neg;
    std::vector<char> rot;
};

struct SPMove {
    int type = 0;
    int a = 0, b = 0;
};

void decodeSP(const Instance& inst, const SPState& s, Placement& pl,
              std::vector<double>& x, std::vector<double>& y,
              std::vector<double>& w, std::vector<double>& h,
              std::vector<int>& rankNeg) {
    const int n = inst.n;
    pl.resize(n);
    rankNeg.assign(n, 0);
    for (int i = 0; i < n; ++i) rankNeg[s.neg[i]] = i;
    for (int m = 0; m < n; ++m) {
        double ww = inst.mods[m].w, hh = inst.mods[m].h;
        if (s.rot[m]) std::swap(ww, hh);
        w[m] = ww;
        h[m] = hh;
    }
    double W = 0.0, H = 0.0;
    for (int k = 0; k < n; ++k) {
        const int i = s.pos[k];
        const int ri = rankNeg[i];
        double xi = 0.0, yi = 0.0;
        for (int t = 0; t < k; ++t) {
            const int j = s.pos[t];
            if (rankNeg[j] < ri) {
                const double v = x[j] + w[j];
                if (v > xi) xi = v;
            } else {
                const double v = y[j] + h[j];
                if (v > yi) yi = v;
            }
        }
        x[i] = xi;
        y[i] = yi;
        if (xi + w[i] > W) W = xi + w[i];
        if (yi + h[i] > H) H = yi + h[i];
    }
    for (int m = 0; m < n; ++m) {
        pl.x[m] = x[m];
        pl.y[m] = y[m];
        pl.w[m] = w[m];
        pl.h[m] = h[m];
    }
    pl.W = W;
    pl.H = H;
}

bool applySPMove(SPState& s, int type, uint64_t& rng, SPMove& mv) {
    const int n = static_cast<int>(s.pos.size());
    if (n < 2) return false;
    mv = SPMove();
    mv.type = type;
    if (type == 0) {
        const int m = nextInt(rng, n);
        mv.a = m;
        s.rot[m] = s.rot[m] ? 0 : 1;
        return true;
    }
    if (type == 1) {
        int i = nextInt(rng, n);
        int j = nextInt(rng, n - 1);
        if (j >= i) ++j;
        mv.a = i;
        mv.b = j;
        std::swap(s.pos[i], s.pos[j]);
        return true;
    }
    if (type == 2) {
        int i = nextInt(rng, n);
        int j = nextInt(rng, n - 1);
        if (j >= i) ++j;
        mv.a = i;
        mv.b = j;
        std::swap(s.neg[i], s.neg[j]);
        return true;
    }
    // type 3: swap two modules in both sequences
    int i = nextInt(rng, n);
    int j = nextInt(rng, n - 1);
    if (j >= i) ++j;
    const int mi = s.pos[i], mj = s.pos[j];
    mv.a = i;
    mv.b = j;
    std::swap(s.pos[i], s.pos[j]);
    int pi = -1, pj = -1;
    for (int t = 0; t < n; ++t) {
        if (s.neg[t] == mi) pi = t;
        else if (s.neg[t] == mj) pj = t;
    }
    if (pi >= 0 && pj >= 0) std::swap(s.neg[pi], s.neg[pj]);
    return true;
}

void undoSPMove(SPState& s, const SPMove& mv) {
    if (mv.type == 0) {
        s.rot[mv.a] = s.rot[mv.a] ? 0 : 1;
    } else if (mv.type == 1) {
        std::swap(s.pos[mv.a], s.pos[mv.b]);
    } else if (mv.type == 2) {
        std::swap(s.neg[mv.a], s.neg[mv.b]);
    } else {
        std::swap(s.pos[mv.a], s.pos[mv.b]);
        const int mi = s.pos[mv.a], mj = s.pos[mv.b];
        int pi = -1, pj = -1;
        for (int t = 0; t < static_cast<int>(s.neg.size()); ++t) {
            if (s.neg[t] == mi) pi = t;
            else if (s.neg[t] == mj) pj = t;
        }
        if (pi >= 0 && pj >= 0) std::swap(s.neg[pi], s.neg[pj]);
    }
}

void randomSP(SPState& s, int n, uint64_t seed) {
    s.pos.resize(n);
    s.neg.resize(n);
    s.rot.assign(n, 0);
    std::iota(s.pos.begin(), s.pos.end(), 0);
    std::iota(s.neg.begin(), s.neg.end(), 0);
    uint64_t st = seed * 0x9E3779B97F4A7C15ULL + 0x1234567ULL;
    for (int i = n - 1; i > 0; --i) std::swap(s.pos[i], s.pos[nextInt(st, i + 1)]);
    for (int i = n - 1; i > 0; --i) std::swap(s.neg[i], s.neg[nextInt(st, i + 1)]);
}

}  // namespace

RunResult runSPSA(const Instance& inst, const CostWeights& cw,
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

    // Four moves: rotate, swap in Gamma+, swap in Gamma-, swap both.
    double p[4] = {0.20, 0.30, 0.30, 0.20};
    double ps = 0.0;
    for (int i = 0; i < 4; ++i) ps += std::max(0.0, cfg.probs[i]);
    if (ps > 0.0) {
        for (int i = 0; i < 4; ++i) p[i] = std::max(0.0, cfg.probs[i]) / ps;
    }
    for (int i = 0; i < 4; ++i) res.finalProbs[i] = p[i];

    SPState st;
    randomSP(st, inst.n, static_cast<uint64_t>(seed));
    std::vector<double> x(inst.n, 0.0), y(inst.n, 0.0), w(inst.n, 0.0), h(inst.n, 0.0);
    std::vector<int> rankNeg(inst.n, 0);
    Placement pl;
    decodeSP(inst, st, pl, x, y, w, h, rankNeg);
    Metrics cur = computeMetrics(inst, pl, cw);
    double curCost = cur.cost;

    SPState bestSt = st;
    double bestCost = curCost;
    Metrics bestMetrics = cur;
    Placement bestPlacement = pl;
    long long bestIter = 0;

    uint64_t rng = static_cast<uint64_t>(seed) * 0x2545F4914F6CDD1DULL + 0xDEADBEEFULL;

    // Initial temperature calibration (same procedure as the main SA).
    double sumPos = 0.0;
    int cntPos = 0;
    {
        SPState probe = st;
        uint64_t prng = rng ^ 0x51ED270BULL;
        Placement p2;
        for (int i = 0; i < 300; ++i) {
            SPMove mv;
            if (!applySPMove(probe, i % 4, prng, mv)) continue;
            decodeSP(inst, probe, p2, x, y, w, h, rankNeg);
            const double c2 = computeMetrics(inst, p2, cw).cost;
            undoSPMove(probe, mv);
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
    const int levels = std::max(2, cfg.levels);
    const double lambda = std::pow(cfg.tendRatio, 1.0 / (levels - 1));
    double T = t0;
    res.t0 = t0;
    res.tend = t0 * cfg.tendRatio;

    long long evals = 0;
    long long accepted = 0;
    const long long movesPerLevel = std::max<long long>(1, evalsBudget / levels);
    int traceStride = cfg.traceStride;
    if (traceStride <= 0 && cfg.traceFrac > 0.0)
        traceStride = std::max(1, static_cast<int>(cfg.traceFrac * evalsBudget));
    if (traceStride > 0) {
        TracePoint tp;
        tp.evals = 0;
        tp.temp = T;
        tp.curCost = curCost;
        tp.bestCost = bestCost;
        for (int i = 0; i < 4; ++i) tp.p[i] = p[i];
        res.trace.push_back(tp);
    }

    Placement candPl;
    SPMove mv;
    bool done = false;
    for (int lv = 0; lv < levels && !done; ++lv) {
        for (long long it = 0; it < movesPerLevel; ++it) {
            if (evals >= evalsBudget) {
                done = true;
                break;
            }
            const double u = uni01(rng);
            int op = 3;
            double acc = 0.0;
            for (int i = 0; i < 4; ++i) {
                acc += p[i];
                if (u < acc) {
                    op = i;
                    break;
                }
            }
            if (!applySPMove(st, op, rng, mv)) continue;
            decodeSP(inst, st, candPl, x, y, w, h, rankNeg);
            const Metrics candM = computeMetrics(inst, candPl, cw);
            const double candCost = candM.cost;
            const double d = candCost - curCost;
            const bool accept = (d <= 0.0) || (uni01(rng) < std::exp(-d / T));
            ++res.uses[op];
            ++evals;

            if (candCost < bestCost) {
                bestCost = candCost;
                bestMetrics = candM;
                bestPlacement = candPl;
                bestSt = st;
                bestIter = evals;
            }

            if (accept) {
                curCost = candCost;
                ++accepted;
                ++res.accepts[op];
            } else {
                undoSPMove(st, mv);
            }

            if (traceStride > 0 && evals % traceStride == 0) {
                TracePoint tp;
                tp.evals = evals;
                tp.temp = T;
                tp.curCost = curCost;
                tp.bestCost = bestCost;
                for (int i = 0; i < 4; ++i) tp.p[i] = p[i];
                tp.accepted = accepted;
                for (int i = 0; i < 4; ++i) tp.uses[i] = res.uses[i];
                res.trace.push_back(tp);
            }
        }
        T *= lambda;
    }

    if (traceStride > 0 &&
        (res.trace.empty() || res.trace.back().evals != evals)) {
        TracePoint tp;
        tp.evals = evals;
        tp.temp = T;
        tp.curCost = curCost;
        tp.bestCost = bestCost;
        for (int i = 0; i < 4; ++i) tp.p[i] = p[i];
        tp.accepted = accepted;
        for (int i = 0; i < 4; ++i) tp.uses[i] = res.uses[i];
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

    const auto wallEnd = Clock::now();
    res.timeMs = std::chrono::duration<double, std::milli>(wallEnd - wallStart).count();
    return res;
}

}  // namespace fp
