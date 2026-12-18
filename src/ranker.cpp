// ranker.cpp -- candidate feature extraction, model inference, and ranking.
#include "ranker.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <numeric>

namespace fp {
namespace {

inline double clipd(double v, double lo, double hi) {
    return std::max(lo, std::min(hi, v));
}

}  // namespace

void computeRankContext(const Instance& inst, const CostWeights& cw,
                        const Placement& pl, const BTree& tree, RankContext& ctx) {
    const int n = inst.n;
    ctx.inst = &inst;
    ctx.cw = &cw;
    ctx.n = n;
    ctx.W = std::max(pl.W, 1e-9);
    ctx.H = std::max(pl.H, 1e-9);
    ctx.totalArea = std::max(inst.totalArea, 1e-12);
    ctx.whitespace = 1.0 - inst.totalArea / std::max(pl.W * pl.H, 1e-9);
    ctx.costNorm = computeMetrics(inst, pl, cw).cost;
    ctx.layoutAspect = clipd(std::log(ctx.W / ctx.H), -3.0, 3.0);
    ctx.moduleOf = tree.moduleOf;
    ctx.nodeOf.assign(n, -1);
    for (int v = 0; v < n; ++v) ctx.nodeOf[tree.moduleOf[v]] = v;

    ctx.areaFrac.assign(n, 0.0);
    ctx.logAspect.assign(n, 0.0);
    ctx.hpwlFrac.assign(n, 0.0);
    ctx.netDegNorm.assign(n, 0.0);
    ctx.cxNorm.assign(n, 0.0);
    ctx.cyNorm.assign(n, 0.0);
    ctx.targetX.assign(n, 0.5);
    ctx.targetY.assign(n, 0.5);
    ctx.targetDist.assign(n, 0.0);
    ctx.depthNorm.assign(n, 0.0);
    ctx.subtreeFrac.assign(n, 0.0);
    ctx.areaRel.assign(n, 0.0);
    ctx.boundary.assign(n, 0);
    ctx.leaf.assign(n, 0);
    ctx.modNets.assign(n, {});

    std::vector<double> contrib(n, 0.0), tx(n, 0.0), ty(n, 0.0), tw(n, 0.0);
    std::vector<int> deg(n, 0);
    const double sx = (cw.termMode == 0 && inst.refW > 0) ? pl.W / inst.refW : 1.0;
    const double sy = (cw.termMode == 0 && inst.refH > 0) ? pl.H / inst.refH : 1.0;
    double totalHPWL = 0.0;

    for (size_t ni = 0; ni < inst.nets.size(); ++ni) {
        const Net& net = inst.nets[ni];
        double xmin = 1e300, xmax = -1e300, ymin = 1e300, ymax = -1e300;
        std::vector<int> mods;
        for (int q = 0; q < net.degree; ++q) {
            const int pin = inst.pinPool[net.begin + q];
            double px, py;
            if (pin < n) {
                px = pl.x[pin] + 0.5 * pl.w[pin];
                py = pl.y[pin] + 0.5 * pl.h[pin];
                mods.push_back(pin);
            } else {
                const Terminal& t = inst.terms[pin - n];
                px = t.x * sx;
                py = t.y * sy;
            }
            xmin = std::min(xmin, px);
            xmax = std::max(xmax, px);
            ymin = std::min(ymin, py);
            ymax = std::max(ymax, py);
        }
        std::sort(mods.begin(), mods.end());
        mods.erase(std::unique(mods.begin(), mods.end()), mods.end());
        const double hpwl = (xmax - xmin) + (ymax - ymin);
        totalHPWL += hpwl;
        const double cx = 0.5 * (xmin + xmax), cy = 0.5 * (ymin + ymax);
        const double share = hpwl / static_cast<double>(std::max<size_t>(1, mods.size()));
        for (int m : mods) {
            contrib[m] += share;
            tx[m] += cx * hpwl;
            ty[m] += cy * hpwl;
            tw[m] += hpwl;
            ++deg[m];
            ctx.modNets[m].push_back(static_cast<int>(ni));
        }
    }
    ctx.totalHPWL = std::max(totalHPWL, 1e-12);

    double minCx = 1e300, maxCx = -1e300, minCy = 1e300, maxCy = -1e300;
    for (int m = 0; m < n; ++m) {
        const double cx = pl.x[m] + 0.5 * pl.w[m];
        const double cy = pl.y[m] + 0.5 * pl.h[m];
        minCx = std::min(minCx, cx); maxCx = std::max(maxCx, cx);
        minCy = std::min(minCy, cy); maxCy = std::max(maxCy, cy);
        ctx.cxNorm[m] = cx / ctx.W;
        ctx.cyNorm[m] = cy / ctx.H;
    }
    const double tol = 1e-7 * (ctx.W + ctx.H);
    const double avgArea = ctx.totalArea / std::max(1, n);
    for (int m = 0; m < n; ++m) {
        const double area = inst.mods[m].w * inst.mods[m].h;
        ctx.areaFrac[m] = area / ctx.totalArea;
        ctx.areaRel[m] = area / std::max(avgArea, 1e-12);
        ctx.logAspect[m] = clipd(std::log(std::max(pl.w[m], 1e-9) / std::max(pl.h[m], 1e-9)), -3.0, 3.0);
        ctx.hpwlFrac[m] = contrib[m] / ctx.totalHPWL;
        ctx.netDegNorm[m] = std::min(deg[m], 50) / 50.0;
        const double cx = pl.x[m] + 0.5 * pl.w[m];
        const double cy = pl.y[m] + 0.5 * pl.h[m];
        ctx.boundary[m] = (cx <= minCx + tol || cx >= maxCx - tol ||
                           cy <= minCy + tol || cy >= maxCy - tol) ? 1 : 0;
        const double wx = tw[m] > 1e-12 ? tx[m] / tw[m] : cx;
        const double wy = tw[m] > 1e-12 ? ty[m] / tw[m] : cy;
        ctx.targetX[m] = wx / ctx.W;
        ctx.targetY[m] = wy / ctx.H;
        ctx.targetDist[m] = std::fabs(cx - wx) / ctx.W + std::fabs(cy - wy) / ctx.H;
    }

    // tree features: depth, subtree size, leaf flag
    std::vector<int> order;
    order.reserve(n);
    if (tree.root >= 0) {
        std::vector<std::pair<int, int>> stk{{tree.root, 0}};
        while (!stk.empty()) {
            auto [v, d] = stk.back();
            stk.pop_back();
            if (v < 0) continue;
            ctx.depthNorm[tree.moduleOf[v]] = static_cast<double>(d) / std::max(1, n);
            order.push_back(v);
            if (tree.left[v] >= 0) stk.push_back({tree.left[v], d + 1});
            if (tree.right[v] >= 0) stk.push_back({tree.right[v], d + 1});
        }
    }
    std::vector<int> sz(n, 1);
    for (int i = static_cast<int>(order.size()) - 1; i >= 0; --i) {
        const int v = order[i];
        if (tree.left[v] >= 0) sz[v] += sz[tree.left[v]];
        if (tree.right[v] >= 0) sz[v] += sz[tree.right[v]];
    }
    for (int v = 0; v < n; ++v) {
        const int m = tree.moduleOf[v];
        ctx.leaf[m] = (tree.left[v] < 0 && tree.right[v] < 0) ? 1 : 0;
        ctx.subtreeFrac[m] = static_cast<double>(sz[v]) / std::max(1, n);
    }
}

void buildRankCandidates(const RankContext& ctx, int families, int insertTop,
                         std::vector<RankCandidate>& out) {
    out.clear();
    const int n = ctx.n;
    if (n < 2) return;
    const Instance& inst = *ctx.inst;

    if (families & 1) {  // swap (module pairs)
        for (int a = 0; a < n; ++a)
            for (int b = a + 1; b < n; ++b)
                out.push_back(RankCandidate{0, a, b, 0, 0, 0.0f});
    }
    if (families & 4) {  // swap + rotate
        for (int a = 0; a < n; ++a) {
            for (int b = a + 1; b < n; ++b) {
                const bool sqA = std::fabs(inst.mods[a].w - inst.mods[a].h) <= 1e-9;
                const bool sqB = std::fabs(inst.mods[b].w - inst.mods[b].h) <= 1e-9;
                if (sqA && sqB) continue;
                out.push_back(RankCandidate{2, a, b, 0, 1, 0.0f});
            }
        }
    }
    if (families & 2) {  // reinsert (delete-insert)
        std::vector<int> parents;
        if (n <= 120) {
            parents.resize(n);
            std::iota(parents.begin(), parents.end(), 0);
        } else {
            const int m = std::max(1, std::min(n, insertTop));
            std::vector<int> mods(n);
            std::iota(mods.begin(), mods.end(), 0);
            std::partial_sort(mods.begin(), mods.begin() + m, mods.end(), [&](int x, int y) {
                return ctx.hpwlFrac[x] > ctx.hpwlFrac[y];
            });
            parents.assign(mods.begin(), mods.begin() + m);
        }
        for (int mv = 0; mv < n; ++mv) {
            const bool nonSquare = std::fabs(inst.mods[mv].w - inst.mods[mv].h) > 1e-9;
            const int rotTries = nonSquare ? 2 : 1;
            for (int u : parents) {
                if (u == mv) continue;
                for (int side = 0; side < 2; ++side)
                    for (int rot = 0; rot < rotTries; ++rot)
                        out.push_back(RankCandidate{1, mv, u, side, rot, 0.0f});
            }
        }
    }
}

void fillRankFeatures(const RankContext& ctx, const RankCandidate& cand, float* f) {
    for (int i = 0; i < kRankFeat; ++i) f[i] = 0.0f;
    const int n = ctx.n;
    const int ma = (cand.a >= 0 && cand.a < n) ? cand.a : 0;
    const int mb = (cand.b >= 0 && cand.b < n) ? cand.b : 0;
    const bool flipA = (cand.type == 1 && cand.d == 1);
    auto put = [&](int off, int m, bool flip) {
        f[off + 0] = static_cast<float>(ctx.areaFrac[m]);
        f[off + 1] = static_cast<float>(flip ? -ctx.logAspect[m] : ctx.logAspect[m]);
        f[off + 2] = static_cast<float>(ctx.hpwlFrac[m]);
        f[off + 3] = static_cast<float>(ctx.netDegNorm[m]);
        f[off + 4] = static_cast<float>(ctx.boundary[m]);
        f[off + 5] = static_cast<float>(ctx.cxNorm[m]);
        f[off + 6] = static_cast<float>(ctx.cyNorm[m]);
        f[off + 7] = static_cast<float>(ctx.targetDist[m]);
        f[off + 8] = static_cast<float>(ctx.depthNorm[m]);
        f[off + 9] = static_cast<float>(ctx.leaf[m]);
        f[off + 10] = static_cast<float>(ctx.subtreeFrac[m]);
        f[off + 11] = static_cast<float>(ctx.areaRel[m]);
    };
    put(0, ma, flipA);
    put(12, mb, false);

    const double areaA = ctx.areaFrac[ma], areaB = ctx.areaFrac[mb];
    f[24] = static_cast<float>(areaA > 0 && areaB > 0
                                   ? std::min(areaA, areaB) / std::max(areaA, areaB)
                                   : 0.0);
    f[25] = static_cast<float>(std::fabs(ctx.cxNorm[ma] - ctx.cxNorm[mb]) +
                               std::fabs(ctx.cyNorm[ma] - ctx.cyNorm[mb]));
    f[26] = static_cast<float>(std::fabs(ctx.cxNorm[ma] - ctx.targetX[mb]) +
                               std::fabs(ctx.cyNorm[ma] - ctx.targetY[mb]) +
                               std::fabs(ctx.cxNorm[mb] - ctx.targetX[ma]) +
                               std::fabs(ctx.cyNorm[mb] - ctx.targetY[ma]));
    f[27] = static_cast<float>(ctx.hpwlFrac[ma] + ctx.hpwlFrac[mb]);
    f[28] = static_cast<float>(std::fabs(ctx.hpwlFrac[ma] - ctx.hpwlFrac[mb]));
    f[29] = static_cast<float>(ctx.boundary[ma] + ctx.boundary[mb]);
    f[30] = static_cast<float>(ctx.netDegNorm[ma] + ctx.netDegNorm[mb]);

    // shared-net fraction
    double shared = 0.0;
    const auto& na = ctx.modNets[ma];
    const auto& nb = ctx.modNets[mb];
    size_t i = 0, j = 0;
    while (i < na.size() && j < nb.size()) {
        if (na[i] == nb[j]) { ++shared; ++i; ++j; }
        else if (na[i] < nb[j]) ++i;
        else ++j;
    }
    const double minDeg = std::min(na.size(), nb.size());
    f[31] = static_cast<float>(minDeg > 0 ? shared / minDeg : 0.0);

    f[32] = (cand.type == 0) ? 1.0f : 0.0f;
    f[33] = (cand.type == 1) ? 1.0f : 0.0f;
    f[34] = (cand.type == 2) ? 1.0f : 0.0f;
    f[35] = (cand.type == 1) ? static_cast<float>(cand.c) : 0.0f;
    f[36] = (cand.type == 1) ? static_cast<float>(cand.d)
                             : ((cand.type == 2) ? 1.0f : 0.0f);
    f[37] = static_cast<float>(ctx.whitespace);
    f[38] = static_cast<float>(std::log(std::max(2, n)) / std::log(1000.0));
    f[39] = static_cast<float>(ctx.layoutAspect);
    f[40] = static_cast<float>(ctx.costNorm);
}

bool applyRankCandidate(const Instance& inst, BTree& tree, std::vector<int>& nodeOf,
                        const RankCandidate& cand, BTree::Move* mv, int* rotModule) {
    if (rotModule) *rotModule = -1;
    if (cand.type == 0) {
        const int va = nodeOf[cand.a], vb = nodeOf[cand.b];
        std::swap(tree.moduleOf[va], tree.moduleOf[vb]);
        nodeOf[cand.a] = vb;
        nodeOf[cand.b] = va;
        return true;
    }
    if (cand.type == 2) {
        const int ma = cand.a, mb = cand.b;
        const int va = nodeOf[ma], vb = nodeOf[mb];
        const double ra = std::max(inst.mods[ma].w, inst.mods[ma].h) /
                          std::max(1e-9, std::min(inst.mods[ma].w, inst.mods[ma].h));
        const double rb = std::max(inst.mods[mb].w, inst.mods[mb].h) /
                          std::max(1e-9, std::min(inst.mods[mb].w, inst.mods[mb].h));
        const int m = (ra >= rb) ? ma : mb;
        std::swap(tree.moduleOf[va], tree.moduleOf[vb]);
        nodeOf[ma] = vb;
        nodeOf[mb] = va;
        tree.rot[m] = tree.rot[m] ? 0 : 1;
        if (rotModule) *rotModule = m;
        return true;
    }
    if (cand.type == 1) {
        const int v = nodeOf[cand.a];
        const int u = nodeOf[cand.b];
        if (v == u) return false;
        BTree::Move local;
        if (!tree.applyReinsert(v, u, cand.c, local)) return false;
        if (cand.d == 1) {
            const int m = cand.a;
            tree.rot[m] = tree.rot[m] ? 0 : 1;
            if (rotModule) *rotModule = m;
        }
        if (mv) *mv = local;
        return true;
    }
    return false;
}

void undoRankCandidate(BTree& tree, std::vector<int>& nodeOf, const RankCandidate& cand,
                       const BTree::Move* mv, int rotModule) {
    if (cand.type == 0) {
        std::swap(tree.moduleOf[nodeOf[cand.a]], tree.moduleOf[nodeOf[cand.b]]);
        std::swap(nodeOf[cand.a], nodeOf[cand.b]);
        return;
    }
    if (cand.type == 2) {
        std::swap(tree.moduleOf[nodeOf[cand.a]], tree.moduleOf[nodeOf[cand.b]]);
        std::swap(nodeOf[cand.a], nodeOf[cand.b]);
        if (rotModule >= 0) tree.rot[rotModule] = tree.rot[rotModule] ? 0 : 1;
        return;
    }
    if (cand.type == 1) {
        if (rotModule >= 0) tree.rot[rotModule] = tree.rot[rotModule] ? 0 : 1;
        if (mv) tree.undoMove(*mv);
    }
}

bool RankModel::load(const std::string& path, std::string* err) {
    FILE* f = std::fopen(path.c_str(), "r");
    if (!f) {
        if (err) *err = "cannot open model file " + path;
        return false;
    }
    char tag[64];
    if (std::fscanf(f, "%63s", tag) != 1) {
        std::fclose(f);
        if (err) *err = "empty model file";
        return false;
    }
    if (std::strcmp(tag, "trees") == 0) {
        int nTrees = 0;
        if (std::fscanf(f, "%d %f", &nTrees, &base) != 2 || nTrees < 1) {
            std::fclose(f);
            if (err) *err = "bad trees header";
            return false;
        }
        trees.resize(nTrees);
        for (int t = 0; t < nTrees; ++t) {
            if (std::fscanf(f, "%63s", tag) != 1 || std::strcmp(tag, "tree") != 0) {
                std::fclose(f);
                if (err) *err = "bad tree tag";
                return false;
            }
            int nNodes = 0;
            if (std::fscanf(f, "%d", &nNodes) != 1 || nNodes < 1) {
                std::fclose(f);
                if (err) *err = "bad tree node count";
                return false;
            }
            trees[t].resize(nNodes);
            for (int i = 0; i < nNodes; ++i) {
                int feat = 0, left = -1, right = -1, leaf = 0;
                float thr = 0.0f, val = 0.0f;
                if (std::fscanf(f, "%d %f %d %d %f %d", &feat, &thr, &left, &right,
                                &val, &leaf) != 6) {
                    std::fclose(f);
                    if (err) *err = "bad tree node";
                    return false;
                }
                RankTreeNode& nd = trees[t][i];
                nd.feature = feat;
                nd.threshold = thr;
                nd.left = left;
                nd.right = right;
                nd.value = val;
                nd.leaf = (leaf != 0);
            }
        }
        std::fclose(f);
        loaded = true;
        return true;
    }
    if (std::strcmp(tag, "layers") != 0) {
        std::fclose(f);
        if (err) *err = "bad model header";
        return false;
    }
    int nl = 0;
    if (std::fscanf(f, "%d", &nl) != 1 || nl < 2) {
        std::fclose(f);
        if (err) *err = "bad layer count";
        return false;
    }
    layers.resize(nl);
    for (int i = 0; i < nl; ++i) {
        if (std::fscanf(f, "%d", &layers[i]) != 1) {
            std::fclose(f);
            if (err) *err = "bad layer sizes";
            return false;
        }
    }
    if (layers[0] != kRankFeat) {
        std::fclose(f);
        if (err) *err = "model input dimension mismatch";
        return false;
    }
    weights.resize(nl - 1);
    bias.resize(nl - 1);
    for (int l = 0; l + 1 < nl; ++l) {
        const int out = layers[l + 1], in = layers[l];
        if (std::fscanf(f, "%63s", tag) != 1 || std::strcmp(tag, "b") != 0) {
            std::fclose(f);
            if (err) *err = "bad bias tag";
            return false;
        }
        bias[l].resize(out);
        for (int o = 0; o < out; ++o)
            if (std::fscanf(f, "%f", &bias[l][o]) != 1) { std::fclose(f); if (err) *err = "bad bias"; return false; }
        weights[l].resize(static_cast<size_t>(out) * in);
        for (int o = 0; o < out; ++o) {
            if (std::fscanf(f, "%63s", tag) != 1 || std::strcmp(tag, "w") != 0) {
                std::fclose(f);
                if (err) *err = "bad weight tag";
                return false;
            }
            for (int i = 0; i < in; ++i)
                if (std::fscanf(f, "%f", &weights[l][static_cast<size_t>(o) * in + i]) != 1) {
                    std::fclose(f); if (err) *err = "bad weight"; return false;
                }
        }
    }
    std::fclose(f);
    loaded = true;
    return true;
}

float RankModel::score(const float* f) const {
    if (!loaded) return 0.0f;
    if (!trees.empty()) {
        float s = base;
        for (const auto& tree : trees) {
            int i = 0;
            const int n = static_cast<int>(tree.size());
            while (i >= 0 && i < n && !tree[i].leaf) {
                const RankTreeNode& nd = tree[i];
                if (f[nd.feature] <= nd.threshold) i = nd.left;
                else i = nd.right;
            }
            if (i >= 0 && i < n) s += tree[i].value;
        }
        return s;
    }
    if (layers.size() < 2) return 0.0f;
    std::vector<float> cur(f, f + layers[0]);
    std::vector<float> nxt;
    for (size_t l = 0; l + 1 < layers.size(); ++l) {
        const int in = layers[l], out = layers[l + 1];
        nxt.assign(out, 0.0f);
        const auto& W = weights[l];
        const auto& b = bias[l];
        for (int o = 0; o < out; ++o) {
            float s = b[o];
            const float* row = &W[static_cast<size_t>(o) * in];
            for (int i = 0; i < in; ++i) s += row[i] * cur[i];
            if (l + 2 < layers.size()) s = std::max(0.0f, s);
            nxt[o] = s;
        }
        cur.swap(nxt);
    }
    return cur.empty() ? 0.0f : cur[0];
}

float OnlineLinear::score(const float* f) const {
    double s = w[kRankFeat];
    for (int i = 0; i < kRankFeat; ++i) s += w[i] * static_cast<double>(f[i]);
    if (s > 30.0) s = 30.0;
    if (s < -30.0) s = -30.0;
    return static_cast<float>(1.0 / (1.0 + std::exp(-s)));
}

void OnlineLinear::update(const float* f, double reward) {
    const double p = score(f);
    const double g = lr * (reward - p);
    for (int i = 0; i < kRankFeat; ++i) w[i] += g * static_cast<double>(f[i]);
    w[kRankFeat] += g;
}

float guidedScore(const RankCandidate& cand, const RankContext& ctx, const float* f) {
    (void)cand;
    (void)ctx;
    // Prefer high-HPWL-contribution modules swapped toward each other's net
    // target centres (hand-crafted guided-swap heuristic).
    return 1.5f * f[27] - 1.0f * f[26] - 0.5f * f[25] + 0.2f * f[29];
}

}  // namespace fp
