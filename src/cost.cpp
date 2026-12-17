// cost.cpp -- legality check, HPWL, area / whitespace / weighted cost.
#include "floorplan.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace fp {

const char* algoName(Algo a) {
    switch (a) {
        case Algo::Baseline: return "baseline";
        case Algo::StaticTuned: return "static";
        case Algo::Adaptive: return "adaptive";
        case Algo::AblationEps0: return "eps0";
        case Algo::Parquet: return "parquet";
        case Algo::SP: return "sp";
    }
    return "unknown";
}

bool checkLegal(const Placement& pl, std::string* why) {
    auto fail = [&](const char* msg) {
        if (why) *why = msg;
        return false;
    };
    const double eps = 1e-6;
    for (int i = 0; i < pl.n; ++i) {
        if (!(pl.w[i] > 0.0) || !(pl.h[i] > 0.0)) return fail("non-positive module size");
        if (pl.x[i] < -eps || pl.y[i] < -eps) return fail("negative coordinate");
        if (pl.x[i] + pl.w[i] > pl.W + eps) return fail("module exceeds bounding box (x)");
        if (pl.y[i] + pl.h[i] > pl.H + eps) return fail("module exceeds bounding box (y)");
    }
    for (int i = 0; i < pl.n; ++i) {
        for (int j = i + 1; j < pl.n; ++j) {
            const double ox = std::min(pl.x[i] + pl.w[i], pl.x[j] + pl.w[j]) -
                              std::max(pl.x[i], pl.x[j]);
            const double oy = std::min(pl.y[i] + pl.h[i], pl.y[j] + pl.h[j]) -
                              std::max(pl.y[i], pl.y[j]);
            if (ox > eps && oy > eps) {
                if (why) {
                    char buf[160];
                    std::snprintf(buf, sizeof(buf), "overlap between modules %d and %d", i, j);
                    *why = buf;
                }
                return false;
            }
        }
    }
    return true;
}

double computeHPWL(const Instance& inst, const Placement& pl, int termMode) {
    const double sx = (termMode == 0 && inst.refW > 0) ? pl.W / inst.refW : 1.0;
    const double sy = (termMode == 0 && inst.refH > 0) ? pl.H / inst.refH : 1.0;
    double total = 0.0;
    for (const auto& net : inst.nets) {
        double xmin = 1e300, xmax = -1e300, ymin = 1e300, ymax = -1e300;
        for (int k = 0; k < net.degree; ++k) {
            const int pin = inst.pinPool[net.begin + k];
            double px, py;
            if (pin < inst.n) {
                px = pl.x[pin] + 0.5 * pl.w[pin];
                py = pl.y[pin] + 0.5 * pl.h[pin];
            } else {
                const Terminal& t = inst.terms[pin - inst.n];
                px = t.x * sx;
                py = t.y * sy;
            }
            xmin = std::min(xmin, px);
            xmax = std::max(xmax, px);
            ymin = std::min(ymin, py);
            ymax = std::max(ymax, py);
        }
        total += (xmax - xmin) + (ymax - ymin);
    }
    return total;
}

Metrics computeMetrics(const Instance& inst, const Placement& pl,
                       const CostWeights& cw) {
    Metrics mt;
    mt.width = pl.W;
    mt.height = pl.H;
    mt.area = pl.W * pl.H;
    mt.whitespace = mt.area > 0 ? 1.0 - inst.totalArea / mt.area : 0.0;
    mt.hpwl = computeHPWL(inst, pl, cw.termMode);
    const double a0 = cw.area0 > 0 ? cw.area0 : 1.0;
    const double h0 = cw.hpwl0 > 0 ? cw.hpwl0 : 1.0;
    if (cw.useOutline) {
        const double ox = std::max(0.0, pl.W - cw.outlineW) / cw.outlineW;
        const double oy = std::max(0.0, pl.H - cw.outlineH) / cw.outlineH;
        mt.cost = mt.hpwl / h0 + cw.outlinePenalty * (ox + oy);
    } else {
        mt.cost = cw.alpha * (mt.area / a0) + (1.0 - cw.alpha) * (mt.hpwl / h0);
    }
    return mt;
}

Normalizer buildNormalizer(const Instance& inst, int termMode) {
    Normalizer nz;
    nz.area0 = inst.totalArea > 0 ? inst.totalArea : 1.0;
    BTree t;
    t.randomInit(inst.n, 0);  // canonical seed-0 initial placement
    Placement pl;
    t.decode(inst, pl);
    nz.hpwl0 = computeHPWL(inst, pl, termMode);
    if (!(nz.hpwl0 > 1e-9)) nz.hpwl0 = 1.0;
    return nz;
}

}  // namespace fp
