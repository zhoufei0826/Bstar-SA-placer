// sa.cpp -- simulated annealing driver: baseline, static-tuned, adaptive, eps=0 ablation.
//
// Operator set (cfg.nOps):
//   0 rotate, 1 swap, 2 delete-insert, 3 composite delete-insert + rotate.
// The first three are the original neighbourhood; operator 3 is opt-in so that
// every historical result (nOps = 3) is reproduced bit for bit.
#include "floorplan.h"
#include "ranker.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <unordered_map>

namespace fp {
namespace {

using Clock = std::chrono::steady_clock;

// Sliding-window accumulator over the last `horizon` evaluations.
//
// A window expressed in *calls* is unstable: an operator that has just been
// starved keeps the (large) rewards it earned at a hotter temperature and is
// then boosted back, which makes the probabilities oscillate.  Expiring entries
// by evaluation index removes that stale-reward feedback.
struct Window {
    std::deque<std::pair<long long, double>> buf;
    double sum = 0.0;
    long long horizon = 2000;  // evaluations
    long long cap = 2000;      // safety bound on stored entries

    void push(long long ev, double v) {
        buf.emplace_back(ev, v);
        sum += v;
        while (static_cast<long long>(buf.size()) > cap) {
            sum -= buf.front().second;
            buf.pop_front();
        }
    }
    void expire(long long now) {
        while (!buf.empty() && buf.front().first <= now - horizon) {
            sum -= buf.front().second;
            buf.pop_front();
        }
    }
    double mean() const {
        if (buf.empty()) return 0.0;
        return sum / static_cast<double>(buf.size());
    }
};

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

inline uint64_t rankCandidateKey(const RankCandidate& c) {
    uint64_t k = static_cast<uint64_t>(c.type) & 7ULL;
    k = (k << 16) | (static_cast<uint64_t>(c.a + 1) & 0xFFFFULL);
    k = (k << 16) | (static_cast<uint64_t>(c.b + 1) & 0xFFFFULL);
    k = (k << 8) | (static_cast<uint64_t>(c.c) & 0xFFULL);
    k = (k << 8) | (static_cast<uint64_t>(c.d) & 0xFFULL);
    return k;
}

inline uint64_t rankFeatureHash(const float* f) {
    uint64_t h = 1469598103934665603ULL;
    for (int i = 0; i < 37; ++i) {  // local/pair features used by the model
        uint32_t bits = 0;
        std::memcpy(&bits, &f[i], sizeof(bits));
        h ^= bits;
        h *= 1099511628211ULL;
    }
    return h;
}

}  // namespace

RunResult runSA(const Instance& inst, const CostWeights& cw,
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
    const int levels = std::max(2, cfg.levels);
    const int nOps = (cfg.nOps >= 4) ? 4 : 3;
    // Map an arm index to a concrete move type.  compositeMode replaces the
    // plain delete-insert arm with a composite perturbation, keeping the arm
    // count (and therefore the tuning of the other arms) unchanged.
    auto opToType = [&](int op) -> int {
        if (op == 2 && cfg.compositeMode > 0) return 2 + cfg.compositeMode;  // 3/4/5
        if (op == 3) return 3;
        return op;
    };
    res.budget = evalsBudget;

    // ---- initial solution (identical for every algorithm given the seed) ----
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

    // ---- initial temperature: calibrate so that a worsening move is accepted
    //      with probability ~initAccept at T0 (300 probe moves, equal for all
    //      algorithms and not counted in the evaluation budget) ----
    uint64_t rng = static_cast<uint64_t>(seed) * 0x2545F4914F6CDD1DULL + 0xDEADBEEFULL;
    double sumPos = 0.0;
    int cntPos = 0;
    {
        BTree probe = tree;
        uint64_t prng = rng ^ 0x51ED270BULL;
        for (int i = 0; i < 300; ++i) {
            BTree::Move mv;
            // Calibration always uses the three base operators, independent of
            // cfg.nOps, so T0 is identical across neighbourhood variants.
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
    double lambda = std::pow(cfg.tendRatio, 1.0 / (levels - 1));
    double T = t0;
    res.t0 = t0;
    res.tend = t0 * cfg.tendRatio;

    // ---- operator probabilities ----
    double p[4] = {0.0, 0.0, 0.0, 0.0};
    const bool adaptive = (cfg.algo == Algo::Adaptive || cfg.algo == Algo::AblationEps0);
    // The ablation group is *defined* by removing the exploration floor, so its
    // eps is forced to 0 regardless of what the shared configuration says.
    double eps = (cfg.algo == Algo::AblationEps0)
                     ? 0.0
                     : std::min(std::max(cfg.eps, 0.0), 1.0 / nOps);
    const bool useStaticProbs = (cfg.algo == Algo::StaticTuned) ||
                                (adaptive && cfg.usePrior);
    if (useStaticProbs) {
        double s = 0.0;
        for (int i = 0; i < nOps; ++i) s += std::max(0.0, cfg.probs[i]);
        if (s > 0) {
            for (int i = 0; i < nOps; ++i) p[i] = std::max(0.0, cfg.probs[i]) / s;
        } else {
            for (int i = 0; i < nOps; ++i) p[i] = 1.0 / nOps;
        }
    } else {
        for (int i = 0; i < nOps; ++i) p[i] = 1.0 / nOps;
    }
    for (int i = 0; i < nOps; ++i) res.finalProbs[i] = p[i];

    Window win[4];
    const long long winLen = cfg.windowFrac > 0.0
                                 ? std::max<long long>(1000, (long long)(cfg.windowFrac * evalsBudget))
                                 : std::max<long long>(1, cfg.window);
    for (int i = 0; i < 4; ++i) {
        win[i].horizon = winLen;
        win[i].cap = winLen;
    }

    long long evals = 0;
    long long accepted = 0;
    const long long movesPerLevel = std::max<long long>(1, evalsBudget / levels);
    int traceStride = cfg.traceStride;
    if (traceStride <= 0 && cfg.traceFrac > 0.0) {
        traceStride = std::max(1, static_cast<int>(cfg.traceFrac * evalsBudget));
    }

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
    BTree::Move mv;
    bool done = false;
    long long lastRestart = 0;

    for (int lv = 0; lv < levels && !done; ++lv) {
        for (long long it = 0; it < movesPerLevel; ++it) {
            if (evals >= evalsBudget) {
                done = true;
                break;
            }
            // ---- pick operator ----
            int op;
            if (cfg.algo == Algo::Baseline) {
                op = static_cast<int>(splitmix(rng) % static_cast<uint64_t>(nOps));
            } else {
                const double u = uni01(rng);
                op = nOps - 1;
                double acc = 0.0;
                for (int i = 0; i < nOps; ++i) {
                    acc += p[i];
                    if (u < acc) {
                        op = i;
                        break;
                    }
                }
            }

            if (!tree.applyMove(opToType(op), rng, mv)) continue;
            tree.decode(inst, candPl);
            const Metrics candM = computeMetrics(inst, candPl, cw);
            const double candCost = candM.cost;
            const double prevCost = curCost;
            const double d = candCost - prevCost;
            const bool accept = (d <= 0.0) || (uni01(rng) < std::exp(-d / T));
            ++res.uses[op];
            ++evals;

            // best-so-far is tracked over every evaluated candidate, so it must
            // be snapshotted while the tree still holds the candidate state.
            const double bestBefore = bestCost;
            const bool newBest = candCost < bestBefore;
            if (newBest) {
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

            // Reward of one operator call.
            //   mode 0: relative improvement of an accepted move (local payoff)
            //   mode 1: relative improvement of the global best (impact)
            if (adaptive) {
                double r = 0.0;
                if (cfg.rewardMode == 1) {
                    r = newBest ? (bestBefore - candCost) / std::max(bestBefore, 1e-12) : 0.0;
                } else if (cfg.rewardMode == 2) {
                    // squared gain: favour operators that produce large jumps,
                    // not those that produce frequent tiny improvements
                    if (newBest) {
                        const double g = (bestBefore - candCost) / std::max(bestBefore, 1e-12);
                        r = g * g;
                    }
                } else if (cfg.rewardMode == 3) {
                    // temperature-weighted absolute gain: a rare big structural
                    // win late in the run must not be starved by tiny local wins
                    if (accept && d < 0.0)
                        r = (-d) / std::max(T, cfg.tFloorFrac * t0);
                } else if (cfg.rewardMode == 4) {
                    if (accept && d < 0.0)
                        r = ((-d) / std::max(prevCost, 1e-12)) /
                            std::max(T, cfg.tFloorFrac * t0);
                } else if (accept && d < 0.0) {
                    r = (-d) / std::max(prevCost, 1e-12);
                }
                win[op].push(evals, r);
            }

            // ---- periodic probability update ----
            const bool adaptNow =
                adaptive && cfg.K > 0 && evals % cfg.K == 0 &&
                (cfg.adaptStart <= 0.0 ||
                 evals >= static_cast<long long>(cfg.adaptStart * evalsBudget));
            if (adaptNow) {
                double w[4] = {0.0, 0.0, 0.0, 0.0};
                double sw = 0.0;
                for (int i = 0; i < nOps; ++i) {
                    win[i].expire(evals);  // drop rewards older than the horizon
                    w[i] = std::max(0.0, win[i].mean());
                    sw += w[i];
                }
                if (cfg.epsMode == 1 && cfg.algo != Algo::AblationEps0) {
                    const double ratio = std::min(1.0, T / std::max(t0, 1e-12));
                    eps = cfg.epsMin + (cfg.epsMax - cfg.epsMin) * ratio;
                    eps = std::min(std::max(eps, 0.0), 1.0 / nOps);
                }
                if (cfg.selectMode == 1 && sw > 1e-12) {
                    double mx = 0.0;
                    for (int i = 0; i < nOps; ++i) mx = std::max(mx, w[i]);
                    const double N = static_cast<double>(evals + 1);
                    double sc[4] = {0.0, 0.0, 0.0, 0.0}, ss = 0.0;
                    for (int i = 0; i < nOps; ++i) {
                        const double ni = static_cast<double>(std::max<long long>(1, res.uses[i]));
                        sc[i] = w[i] / mx + cfg.ucbC * std::sqrt(std::log(N) / ni);
                        ss += sc[i];
                    }
                    for (int i = 0; i < nOps; ++i)
                        p[i] = eps + (1.0 - nOps * eps) * sc[i] / ss;
                } else if (sw > 1e-12) {
                    for (int i = 0; i < nOps; ++i)
                        p[i] = eps + (1.0 - nOps * eps) * w[i] / sw;
                    if (cfg.band > 0.0 && cfg.usePrior) {
                        double s2 = 0.0;
                        for (int i = 0; i < nOps; ++i) s2 += std::max(0.0, cfg.probs[i]);
                        const double hi = 1.0 - (nOps - 1) * eps;
                        for (int i = 0; i < nOps; ++i) {
                            const double pri = s2 > 0 ? std::max(0.0, cfg.probs[i]) / s2
                                                      : 1.0 / nOps;
                            p[i] = std::min(std::max(p[i], std::max(eps, pri - cfg.band)),
                                            std::min(hi, pri + cfg.band));
                        }
                        double t = 0.0;
                        for (int i = 0; i < nOps; ++i) t += p[i];
                        for (int i = 0; i < nOps; ++i) p[i] /= t;
                    }
                } else if (!cfg.holdProbs) {
                    for (int i = 0; i < nOps; ++i) p[i] = 1.0 / nOps;
                }  // holdProbs: no evidence -> keep the current mix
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

        // ---- stagnation restart (checked at level boundaries) ----
        if (cfg.restartFrac > 0.0 && !done && evals < evalsBudget) {
            const long long stagWin =
                std::max<long long>(1, static_cast<long long>(cfg.restartFrac * evalsBudget));
            const long long ref = std::max(bestIter, lastRestart);
            if (evals - ref >= stagWin) {
                ++res.restarts;
                lastRestart = evals;
                if (cfg.restartMode == 1) {
                    // hard restart: a fresh random tree, keeping the global best
                    tree.randomInit(inst.n, splitmix(rng));
                } else {
                    // soft restart: fall back to the best and kick it
                    tree.restore(bestL, bestR, bestP, bestM, bestRot, bestRoot);
                    for (int k = 0; k < cfg.kickMoves; ++k) {
                        BTree::Move km;
                        tree.applyMove(opToType(static_cast<int>(
                                          splitmix(rng) % static_cast<uint64_t>(nOps))),
                                       rng, km);
                    }
                }
                tree.decode(inst, pl);
                curCost = computeMetrics(inst, pl, cw).cost;

                // Reheat, then re-plan the remaining cooling so that the last
                // temperature level still starts at T0 * tendRatio.
                const int rem = levels - lv - 1;
                if (rem > 0) {
                    const double target = t0 * cfg.tendRatio;
                    T = std::max(T, t0 * cfg.reheatFrac);
                    lambda = (T > target) ? std::pow(target / T, 1.0 / rem) : 1.0;
                }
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

    // ---- post-annealing compaction: greedy hill climbing from the SA best ----
    // Only strictly improving moves are kept, so the reported best can never
    // get worse; the extra evaluations are reported separately.
    const double saBestCost = bestCost;
    long long postUsed = 0;
    const long long postBudget =
        cfg.postEvals > 0 ? cfg.postEvals
                          : static_cast<long long>(cfg.postFrac * evalsBudget);
    if (postBudget > 0) {
        tree.restore(bestL, bestR, bestP, bestM, bestRot, bestRoot);
        tree.decode(inst, pl);
        res.postTrace.emplace_back(0, bestCost);
        const bool doSwap = (cfg.postComponents & 1) != 0;
        const bool doInsert = (cfg.postComponents & 2) != 0;
        const bool doRotate = (cfg.postComponents & 4) != 0;

        auto applyImprovement = [&](const Metrics& pm, const Placement& pp) {
            bestCost = pm.cost;
            bestMetrics = pm;
            bestPlacement = pp;
            tree.save(bestL, bestR, bestP, bestM, bestRot, &bestRoot);
            bestIter = evals + postUsed;
            res.postTrace.emplace_back(postUsed, pm.cost);
        };

        // ---- candidate logging mode: dump features/labels at the SA-best state
        //      (used to train the offline ranker; does not alter the run) ----
        if (!cfg.logCandidates.empty()) {
            FILE* lf = std::fopen(cfg.logCandidates.c_str(), "a");
            if (!lf) throw std::runtime_error("cannot open " + cfg.logCandidates);
            std::fseek(lf, 0, SEEK_END);
            const long sz = std::ftell(lf);
            if (sz == 0) {
                std::fprintf(lf, "instance,seed,cand_type,delta,improved");
                for (int i = 0; i < kRankFeat; ++i) std::fprintf(lf, ",f%d", i);
                std::fprintf(lf, "\n");
            }
            RankContext ctx;
            computeRankContext(inst, cw, pl, tree, ctx);
            std::vector<RankCandidate> cands;
            buildRankCandidates(ctx, cfg.logFamilies, cfg.rankerInsertTop, cands);
            float fv[kRankFeat];
            std::vector<int> nodeOf(inst.n, -1);
            for (int v = 0; v < inst.n; ++v) nodeOf[tree.moduleOf[v]] = v;
            int logged = 0;
            for (const auto& cand : cands) {
                if (logged >= cfg.logMax) break;
                BTree::Move mv;
                int rotMod = -1;
                fillRankFeatures(ctx, cand, fv);
                if (!applyRankCandidate(inst, tree, nodeOf, cand, &mv, &rotMod)) continue;
                tree.decode(inst, candPl);
                const Metrics pm = computeMetrics(inst, candPl, cw);
                const double delta = bestCost - pm.cost;
                undoRankCandidate(tree, nodeOf, cand, &mv, rotMod);
                std::fprintf(lf, "%s,%d,%d,%.9g,%d", inst.name.c_str(), seed, cand.type,
                             delta, delta > 1e-12 ? 1 : 0);
                for (int i = 0; i < kRankFeat; ++i) std::fprintf(lf, ",%.7g", fv[i]);
                std::fprintf(lf, "\n");
                ++logged;
            }
            std::fclose(lf);
        }

        if (cfg.logCandidates.empty()) {
        // ---- learned candidate ranking phase (Route B) ----
        if (cfg.postRanker > 0) {
            // Budget/scale-adaptive candidate-family selection:
            // rank insertion first when the systematic swap fallback can still
            // cover all n(n-1)/2 pairs; otherwise rank swaps first.
            int effFamilies = cfg.rankerFamilies;
            if (effFamilies == 0) {
                const double pairs = 0.5 * static_cast<double>(inst.n) *
                                     static_cast<double>(inst.n - 1);
                const double rankedReserve =
                    std::min(1.0, std::max(0.0, cfg.rankerRankFrac)) *
                    static_cast<double>(postBudget);
                const double swapFallback =
                    std::max(0.0, cfg.postSwapFrac * static_cast<double>(postBudget) -
                                      rankedReserve);
                effFamilies = (swapFallback + 1e-9 >= pairs) ? 2 : 1;
            }
            res.rankerFamiliesUsed = effFamilies;
            int effRefresh = cfg.rankerRefreshMin;
            if (effRefresh <= 0) effRefresh = (effFamilies == 2) ? 1 : 1000;
            RankModel model;
            if (cfg.postRanker == 3) {
                std::string err;
                if (!model.load(cfg.rankerModel, &err))
                    throw std::runtime_error("ranker model: " + err);
            }
            OnlineLinear online(cfg.rankerLr);
            uint64_t rankRng = rng ^ 0xA5A5F00D1234567ULL;
            const long long rankBudget = std::min<long long>(
                postBudget, static_cast<long long>(cfg.rankerRankFrac * postBudget));
            RankContext ctx;
            tree.decode(inst, pl);
            computeRankContext(inst, cw, pl, tree, ctx);
            std::vector<int> nodeOf(inst.n, -1);
            for (int v = 0; v < inst.n; ++v) nodeOf[tree.moduleOf[v]] = v;
            std::vector<RankCandidate> cands;
            float fv[kRankFeat];
            std::unordered_map<uint64_t, float> failed;
            failed.reserve(static_cast<size_t>(inst.n) * 16);
            long long rankSweeps = 0, rankImprovements = 0, rankSkipped = 0;
            const long long rankEvalsStart = postUsed;
            while (postUsed < rankBudget) {
                ++rankSweeps;
                buildRankCandidates(ctx, effFamilies, cfg.rankerInsertTop, cands);
                if (cands.empty()) break;
                for (auto& cand : cands) {
                    fillRankFeatures(ctx, cand, fv);
                    if (cfg.postRanker == 1) {
                        cand.score = static_cast<float>(uni01(rankRng));
                    } else if (cfg.postRanker == 2) {
                        cand.score = guidedScore(cand, ctx, fv);
                    } else if (cfg.postRanker == 3) {
                        cand.score = model.score(fv);
                    } else {
                        cand.score = online.score(fv);
                    }
                }
                std::stable_sort(cands.begin(), cands.end(),
                                 [](const RankCandidate& x, const RankCandidate& y) {
                                     return x.score > y.score;
                                 });
                const int nC = static_cast<int>(cands.size());
                if (std::getenv("RANKER_DEBUG") && rankSweeps <= 3) {
                    std::fprintf(stderr,
                                 "[ranker-dbg] sweep=%lld nC=%d top=%.4f mid=%.4f bot=%.4f "
                                 "cand0=(t%d,a%d,b%d)\n",
                                 rankSweeps, nC, cands.front().score, cands[nC / 2].score,
                                 cands.back().score, cands.front().type, cands.front().a,
                                 cands.front().b);
                }
                const int chunk = cfg.rankerTopK > 0
                                      ? std::min(cfg.rankerTopK, nC)
                                      : std::max(1, static_cast<int>(cfg.rankerTopFrac * nC));
                bool anyImp = false;
                int cursor = 0;
                while (cursor < nC && postUsed < rankBudget) {
                    const int end = std::min(nC, cursor + chunk);
                    bool segImp = false;
                    const long long scoreAt = postUsed;
                    for (; cursor < end && postUsed < rankBudget; ++cursor) {
                        const RankCandidate& cand = cands[cursor];
                        BTree::Move mv;
                        int rotMod = -1;
                        fillRankFeatures(ctx, cand, fv);
                        const uint64_t ckey = rankCandidateKey(cand);
                        const auto fit = failed.find(ckey);
                        if (fit != failed.end() && std::fabs(fit->second - cand.score) < 1e-4f) {
                            ++rankSkipped;
                            continue;
                        }
                        if (!applyRankCandidate(inst, tree, nodeOf, cand, &mv, &rotMod)) continue;
                        tree.decode(inst, candPl);
                        const Metrics pm = computeMetrics(inst, candPl, cw);
                        ++postUsed;
                        const bool imp = pm.cost < bestCost - 1e-12;
                        if (cfg.postRanker == 4) online.update(fv, imp ? 1.0 : 0.0);
                        if (imp) {
                            applyImprovement(pm, candPl);
                            pl = candPl;
                            computeRankContext(inst, cw, pl, tree, ctx);
                            failed.erase(ckey);
                            anyImp = true;
                            segImp = true;
                            ++rankImprovements;
                        } else {
                            undoRankCandidate(tree, nodeOf, cand, &mv, rotMod);
                            failed[ckey] = cand.score;
                        }
                        if (segImp && (effRefresh <= 1 ||
                                       postUsed - scoreAt >= effRefresh)) {
                            ++cursor;
                            break;
                        }
                    }
                    // If this chunk improved the layout, stop the sweep and
                    // re-score on the new state.  Otherwise keep expanding into
                    // the next chunk of the same ranked list (progressive
                    // coverage, so a poor ranking degrades to a full sweep).
                    if (segImp) break;
                }
                if (!anyImp) break;  // all candidates exhausted without improvement
            }
            if (std::getenv("RANKER_DEBUG")) {
                std::fprintf(stderr,
                             "[ranker] mode=%d families=%d topFrac=%.3g refresh=%d "
                             "evals=%lld sweeps=%lld improvements=%lld skipped=%lld\n",
                             cfg.postRanker, effFamilies, cfg.rankerTopFrac,
                             effRefresh, postUsed - rankEvalsStart,
                             rankSweeps, rankImprovements, rankSkipped);
            }
        }

        // Optional first phase: systematic pair swaps.  Cheap (n^2/2) and
        // complementary to insertion, because a swap moves two modules at once
        // and can fix HPWL-dominated defects that single-module insertion
        // cannot reach without passing through a worse layout.
        if (doSwap && cfg.postSwapFrac > 0.0) {
            const long long swapBudget =
                static_cast<long long>(cfg.postSwapFrac * postBudget);
            bool improved = true;
            while (postUsed < swapBudget && improved) {
                improved = false;
                for (int a = 0; a < inst.n && postUsed < swapBudget; ++a) {
                    for (int b = a + 1; b < inst.n && postUsed < swapBudget; ++b) {
                        std::swap(tree.moduleOf[a], tree.moduleOf[b]);
                        tree.decode(inst, candPl);
                        const Metrics pm = computeMetrics(inst, candPl, cw);
                        ++postUsed;
                        if (pm.cost < bestCost - 1e-12) {
                            applyImprovement(pm, candPl);
                            improved = true;
                        } else {
                            std::swap(tree.moduleOf[a], tree.moduleOf[b]);
                        }
                    }
                }
            }
        }

        if (cfg.postMode == 1 && doInsert) {
            // Systematic best-insertion: for each node (in random order) test
            // both orientations and every (node, side) insertion slot, keep the
            // best strictly improving move, and repeat until no node improves.
            std::vector<int> order(inst.n);
            std::iota(order.begin(), order.end(), 0);
            bool anyPass = true;
            while (postUsed < postBudget && anyPass) {
                anyPass = false;
                for (int i = inst.n - 1; i > 0; --i)
                    std::swap(order[i], order[static_cast<int>(splitmix(rng) % (i + 1))]);
                for (int oi = 0; oi < inst.n && postUsed < postBudget; ++oi) {
                    const int v = order[oi];
                    const int m = tree.moduleOf[v];
                    const bool nonSquare = std::fabs(inst.mods[m].w - inst.mods[m].h) > 1e-9;

                    // (a) rotation in place
                    if (doRotate && nonSquare) {
                        tree.rot[m] = tree.rot[m] ? 0 : 1;
                        tree.decode(inst, candPl);
                        const Metrics pm = computeMetrics(inst, candPl, cw);
                        ++postUsed;
                        tree.rot[m] = tree.rot[m] ? 0 : 1;
                        if (pm.cost < bestCost - 1e-12) {
                            tree.rot[m] = tree.rot[m] ? 0 : 1;
                            applyImprovement(pm, candPl);
                            anyPass = true;
                            continue;
                        }
                    }

                    // (b) reinsert at every slot, in both orientations
                    double bestLocal = bestCost;
                    int bestU = -1, bestSide = 0;
                    bool bestRotate = false;
                    const int rotTries = (doRotate && nonSquare) ? 2 : 1;
                    for (int rt = 0; rt < rotTries && postUsed < postBudget; ++rt) {
                        if (rt == 1) tree.rot[m] = tree.rot[m] ? 0 : 1;
                        for (int u = 0; u < inst.n && postUsed < postBudget; ++u) {
                            if (u == v) continue;
                            for (int side = 0; side < 2 && postUsed < postBudget; ++side) {
                                BTree::Move pmv;
                                if (!tree.applyReinsert(v, u, side, pmv)) continue;
                                tree.decode(inst, candPl);
                                const Metrics pm = computeMetrics(inst, candPl, cw);
                                tree.undoMove(pmv);
                                ++postUsed;
                                if (pm.cost < bestLocal - 1e-12) {
                                    bestLocal = pm.cost;
                                    bestU = u;
                                    bestSide = side;
                                    bestRotate = (rt == 1);
                                }
                            }
                        }
                        if (rt == 1) tree.rot[m] = tree.rot[m] ? 0 : 1;
                    }
                    if (bestU >= 0) {
                        if (bestRotate) tree.rot[m] = tree.rot[m] ? 0 : 1;
                        BTree::Move pmv;
                        if (tree.applyReinsert(v, bestU, bestSide, pmv)) {
                            tree.decode(inst, candPl);
                            const Metrics pm = computeMetrics(inst, candPl, cw);
                            applyImprovement(pm, candPl);
                            anyPass = true;
                        } else if (bestRotate) {
                            tree.rot[m] = tree.rot[m] ? 0 : 1;
                        }
                    }
                }
            }
        } else if (doInsert) {
            const long long patience = cfg.postPatience > 0 ? cfg.postPatience : postBudget;
            long long noImp = 0;
            while (postUsed < postBudget && noImp < patience) {
                const int op = static_cast<int>(splitmix(rng) % static_cast<uint64_t>(nOps));
                BTree::Move pmv;
                if (!tree.applyMove(opToType(op), rng, pmv)) {
                    ++noImp;
                    continue;
                }
                tree.decode(inst, candPl);
                const Metrics pm = computeMetrics(inst, candPl, cw);
                ++postUsed;
                if (pm.cost < bestCost - 1e-12) {
                    applyImprovement(pm, candPl);
                    noImp = 0;
                } else {
                    tree.undoMove(pmv);
                    ++noImp;
                }
            }
        }

        if (doRotate && !doInsert) {
            bool anyPass = true;
            while (postUsed < postBudget && anyPass) {
                anyPass = false;
                for (int m = 0; m < inst.n && postUsed < postBudget; ++m) {
                    if (std::fabs(inst.mods[m].w - inst.mods[m].h) <= 1e-9) continue;
                    tree.rot[m] = tree.rot[m] ? 0 : 1;
                    tree.decode(inst, candPl);
                    const Metrics pm = computeMetrics(inst, candPl, cw);
                    ++postUsed;
                    tree.rot[m] = tree.rot[m] ? 0 : 1;
                    if (pm.cost < bestCost - 1e-12) {
                        tree.rot[m] = tree.rot[m] ? 0 : 1;
                        applyImprovement(pm, candPl);
                        anyPass = true;
                    }
                }
            }
        }
        }  // cfg.logCandidates.empty()
        if (res.postTrace.empty() || res.postTrace.back().first != postUsed ||
            res.postTrace.back().second != bestCost) {
            res.postTrace.emplace_back(postUsed, bestCost);
        }
    }

    res.evals = evals;
    res.accepted = accepted;
    res.bestIter = bestIter;
    res.finalTemp = T;
    res.saBestCost = saBestCost;
    res.postEvals = postUsed;
    res.postGain = saBestCost - bestCost;
    for (int i = 0; i < nOps; ++i) res.finalProbs[i] = p[i];
    res.best = bestMetrics;
    res.bestPlacement = bestPlacement;
    res.bestTree.init(inst.n);
    res.bestTree.restore(bestL, bestR, bestP, bestM, bestRot, bestRoot);

    const auto wallEnd = Clock::now();
    res.timeMs = std::chrono::duration<double, std::milli>(wallEnd - wallStart).count();
    return res;
}

void writePlacement(const std::string& path, const Instance& inst,
                    const Placement& pl) {
    FILE* f = std::fopen(path.c_str(), "w");
    if (!f) {
        std::fprintf(stderr, "[warn] cannot write %s\n", path.c_str());
        return;
    }
    std::fprintf(f, "# name w h x y rot\n");
    for (int m = 0; m < inst.n; ++m) {
        const bool rotated = (inst.mods[m].w != inst.mods[m].h) &&
                             (std::fabs(pl.w[m] - inst.mods[m].h) < 1e-9);
        std::fprintf(f, "%s %.6f %.6f %.6f %.6f %d\n", inst.mods[m].name.c_str(),
                     pl.w[m], pl.h[m], pl.x[m], pl.y[m], rotated ? 1 : 0);
    }
    std::fclose(f);
}

}  // namespace fp
