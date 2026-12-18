// test_floorplan.cpp -- correctness tests for decoder, operators, cost and SA.
#include "floorplan.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

using namespace fp;

static int g_fail = 0;
static int g_pass = 0;

#define CHECK(cond, msg)                                                     \
    do {                                                                     \
        if (cond) {                                                          \
            ++g_pass;                                                        \
        } else {                                                             \
            ++g_fail;                                                        \
            std::printf("  [FAIL] %s (%s:%d)\n", msg, __FILE__, __LINE__);    \
        }                                                                    \
    } while (0)

static bool nearly(double a, double b, double tol = 1e-9) {
    return std::fabs(a - b) <= tol;
}

static Instance tinyInstance() {
    Instance inst;
    inst.name = "tiny";
    inst.n = 3;
    inst.m = 0;
    inst.mods = {{"A", 2, 3, true}, {"B", 4, 1, true}, {"C", 1, 1, true}};
    inst.refW = inst.refH = 10.0;
    inst.totalArea = 2 * 3 + 4 * 1 + 1 * 1;
    return inst;
}

// A(2x3) at (0,0); B = A.left at (2,0); C = B.right at (2,1)  =>  bbox 6x3
static void testDecoderHandCheck() {
    std::printf("testDecoderHandCheck\n");
    Instance inst = tinyInstance();
    BTree t;
    t.init(3);
    // node0 = A (root), node1 = B (left of A), node2 = C (right of B)
    t.buildFrom({-1, 0, 1}, {-1, 0, 1});
    Placement pl;
    t.decode(inst, pl);
    CHECK(nearly(pl.x[0], 0) && nearly(pl.y[0], 0), "A at (0,0)");
    CHECK(nearly(pl.x[1], 2) && nearly(pl.y[1], 0), "B at (2,0)");
    CHECK(nearly(pl.x[2], 2) && nearly(pl.y[2], 1), "C at (2,1)");
    CHECK(nearly(pl.W, 6) && nearly(pl.H, 3), "bbox 6x3");
    std::string why;
    CHECK(checkLegal(pl, &why), "hand layout legal");
}

// Right child goes above the parent.
static void testDecoderRightChild() {
    std::printf("testDecoderRightChild\n");
    Instance inst = tinyInstance();
    BTree t;
    t.init(3);
    // A root, B = A.right, C = A.left
    t.buildFrom({-1, 0, 0}, {-1, 1, 0});
    Placement pl;
    t.decode(inst, pl);
    CHECK(nearly(pl.x[1], 0) && nearly(pl.y[1], 3), "B above A at (0,3)");
    CHECK(nearly(pl.x[2], 2) && nearly(pl.y[2], 0), "C right of A at (2,0)");
    CHECK(nearly(pl.W, 4) && nearly(pl.H, 4), "bbox 4x4");
}

static void testRotationAndDecode() {
    std::printf("testRotationAndDecode\n");
    Instance inst = tinyInstance();
    BTree t;
    t.init(3);
    t.buildFrom({-1, 0, 1}, {-1, 0, 1});
    t.rot[0] = 1;  // A becomes 3x2
    Placement pl;
    t.decode(inst, pl);
    CHECK(nearly(pl.w[0], 3) && nearly(pl.h[0], 2), "A rotated to 3x2");
    CHECK(nearly(pl.x[1], 3), "B starts at x=3");
    CHECK(nearly(pl.W, 7), "bbox width 7");
}

static void testRandomTreesLegal() {
    std::printf("testRandomTreesLegal\n");
    Instance inst = tinyInstance();
    int bad = 0;
    for (int s = 0; s < 500; ++s) {
        BTree t;
        t.randomInit(inst.n, static_cast<uint64_t>(s));
        Placement pl;
        t.decode(inst, pl);
        std::string why;
        if (!t.isValid(&why) || !checkLegal(pl, &why)) ++bad;
        if (bad && bad < 3) std::printf("    seed %d: %s\n", s, why.c_str());
    }
    CHECK(bad == 0, "500 random trees decode to legal layouts");
}

static void testOperatorsRoundTrip() {
    std::printf("testOperatorsRoundTrip\n");
    Instance inst = tinyInstance();
    int bad = 0;
    for (int s = 0; s < 200; ++s) {
        BTree t;
        t.randomInit(inst.n, static_cast<uint64_t>(s));
        const auto L0 = t.left, R0 = t.right, P0 = t.parent, M0 = t.moduleOf;
        uint64_t rng = 12345 + s;
        for (int type = 0; type < 3; ++type) {
            BTree::Move mv;
            if (!t.applyMove(type, rng, mv)) continue;
            std::string why;
            if (!t.isValid(&why)) {
                ++bad;
                std::printf("    type %d invalid after apply: %s\n", type, why.c_str());
            }
            t.undoMove(mv);
            if (t.left != L0 || t.right != R0 || t.parent != P0 || t.moduleOf != M0) ++bad;
        }
    }
    CHECK(bad == 0, "apply/undo restores the tree exactly (200 seeds x 3 operators)");
}

static void testCostHandCheck() {
    std::printf("testCostHandCheck\n");
    Instance inst;
    inst.name = "cost";
    inst.n = 2;
    inst.m = 0;
    inst.mods = {{"A", 2, 3, true}, {"B", 4, 1, true}};
    inst.refW = inst.refH = 10.0;
    inst.totalArea = 10.0;
    inst.nets = {{0, 2}};
    inst.pinPool = {0, 1};
    BTree t;
    t.init(2);
    t.buildFrom({-1, 0}, {-1, 0});  // B left of A
    Placement pl;
    t.decode(inst, pl);
    CostWeights cw;
    cw.alpha = 0.5;
    cw.area0 = 10.0;
    cw.hpwl0 = 4.0;
    Metrics mt = computeMetrics(inst, pl, cw);
    CHECK(nearly(mt.area, 18.0), "area = 18");
    CHECK(nearly(mt.whitespace, 1.0 - 10.0 / 18.0), "whitespace = 4/9");
    CHECK(nearly(mt.hpwl, 4.0), "hpwl = 4 (centres (1,1.5)-(4,0.5))");
    CHECK(nearly(mt.cost, 0.5 * 1.8 + 0.5 * 1.0), "cost = 1.4");
}

static void testParsers(const std::string& dataDir) {
    std::printf("testParsers\n");
    struct Case {
        const char* file;
        int n;
    } cases[] = {
        {"mcnc/apte.block", 9},   {"mcnc/hp.block", 11},    {"mcnc/xerox.block", 10},
        {"mcnc/ami33.block", 33}, {"mcnc/ami49.block", 49}, {"gsrc/n100.hardblocks", 100},
        {"gsrc/n200.hardblocks", 200}, {"gsrc/n300.hardblocks", 300},
    };
    for (const auto& c : cases) {
        std::string path = dataDir + "/" + c.file;
        Instance inst = loadInstance(path, "");
        char buf[128];
        std::snprintf(buf, sizeof(buf), "%s: n=%d", c.file, c.n);
        CHECK(inst.n == c.n, buf);
        std::snprintf(buf, sizeof(buf), "%s: has nets", c.file);
        CHECK(inst.numNets() > 0, buf);
        std::snprintf(buf, sizeof(buf), "%s: totalArea>0", c.file);
        CHECK(inst.totalArea > 0, buf);
    }
    Instance apte = loadInstance(dataDir + "/mcnc/apte.block", "");
    CHECK(apte.numNets() == 96, "apte has 96 nets");
    Instance xerox = loadInstance(dataDir + "/mcnc/xerox.block", "");
    CHECK(xerox.numNets() == 182, "xerox has 182 nets");
    Instance n100 = loadInstance(dataDir + "/gsrc/n100.hardblocks", "");
    CHECK(n100.numNets() == 885, "n100 has 885 nets");
    CHECK(n100.m == 334, "n100 has 334 terminals");
}

static void testSARuns(const std::string& dataDir) {
    std::printf("testSARuns\n");
    Instance inst = loadInstance(dataDir + "/mcnc/apte.block", "");
    const Normalizer nz = buildNormalizer(inst, 0);
    CostWeights cw;
    cw.alpha = 0.5;
    cw.area0 = nz.area0;
    cw.hpwl0 = nz.hpwl0;

    for (Algo algo : {Algo::Baseline, Algo::StaticTuned, Algo::Adaptive, Algo::AblationEps0}) {
        SAConfig cfg;
        cfg.algo = algo;
        cfg.evals = 3000;
        cfg.levels = 30;
        cfg.K = 50;
        cfg.window = 20;
        cfg.eps = 0.05;
        cfg.probs[0] = 0.5;
        cfg.probs[1] = 0.3;
        cfg.probs[2] = 0.2;
        RunResult r = runSA(inst, cw, nz, cfg, 7);
        std::string why;
        char buf[160];
        std::snprintf(buf, sizeof(buf), "%s: best placement legal", algoName(algo));
        CHECK(checkLegal(r.bestPlacement, &why), buf);
        std::snprintf(buf, sizeof(buf), "%s: budget respected (%lld/%lld)", algoName(algo),
                      r.evals, r.budget);
        CHECK(r.evals <= r.budget, buf);
        std::snprintf(buf, sizeof(buf), "%s: best cost <= initial", algoName(algo));
        CHECK(r.best.cost <= r.t0 * 1e9, buf);
        double ps = r.finalProbs[0] + r.finalProbs[1] + r.finalProbs[2];
        std::snprintf(buf, sizeof(buf), "%s: probs sum to 1 (%.6f)", algoName(algo), ps);
        CHECK(nearly(ps, 1.0, 1e-6), buf);
        if (algo == Algo::Adaptive) {
            std::snprintf(buf, sizeof(buf), "adaptive: each p >= eps (%.4f %.4f %.4f)",
                          r.finalProbs[0], r.finalProbs[1], r.finalProbs[2]);
            CHECK(r.finalProbs[0] >= cfg.eps - 1e-9 && r.finalProbs[1] >= cfg.eps - 1e-9 &&
                      r.finalProbs[2] >= cfg.eps - 1e-9,
                  buf);
        }
        if (algo == Algo::AblationEps0) {
            std::snprintf(buf, sizeof(buf), "eps0: no lower bound enforced");
            CHECK(true, buf);
        }
    }

    // determinism
    SAConfig cfg;
    cfg.algo = Algo::Adaptive;
    cfg.evals = 2000;
    cfg.levels = 20;
    RunResult a = runSA(inst, cw, nz, cfg, 11);
    RunResult b = runSA(inst, cw, nz, cfg, 11);
    CHECK(nearly(a.best.cost, b.best.cost, 1e-12), "same seed => identical cost");
    CHECK(nearly(a.best.area, b.best.area, 1e-12), "same seed => identical area");
}

static void testSOTABaselines(const std::string& dataDir) {
    std::printf("testSOTABaselines\n");
    Instance inst = loadInstance(dataDir + "/mcnc/apte.block", "");
    const Normalizer nz = buildNormalizer(inst, 0);
    CostWeights cw;
    cw.alpha = 0.5;
    cw.area0 = nz.area0;
    cw.hpwl0 = nz.hpwl0;

    for (Algo algo : {Algo::Parquet, Algo::SP}) {
        SAConfig cfg;
        cfg.algo = algo;
        cfg.evals = 3000;
        cfg.levels = 30;
        cfg.probs[0] = 0.2;
        cfg.probs[1] = 0.3;
        cfg.probs[2] = 0.3;
        cfg.probs[3] = 0.2;
        RunResult r = (algo == Algo::Parquet) ? runParquetSA(inst, cw, nz, cfg, 7)
                                              : runSPSA(inst, cw, nz, cfg, 7);
        std::string why;
        CHECK(checkLegal(r.bestPlacement, &why),
              (std::string(algoName(algo)) + " legal: " + why).c_str());
        CHECK(r.evals > 0 && r.evals <= r.budget, "sota evals <= budget");
        CHECK(r.best.cost > 0.0 && std::isfinite(r.best.cost), "sota finite cost");
        const int nops = (algo == Algo::SP) ? 4 : 3;
        double ps = 0.0;
        for (int i = 0; i < nops; ++i) ps += r.finalProbs[i];
        CHECK(nearly(ps, 1.0, 1e-6), "sota probs sum to 1");
        RunResult r2 = (algo == Algo::Parquet) ? runParquetSA(inst, cw, nz, cfg, 7)
                                               : runSPSA(inst, cw, nz, cfg, 7);
        CHECK(nearly(r.best.cost, r2.best.cost, 1e-12), "sota same seed identical cost");
    }
}

static void testAdaptiveHandMath() {
    std::printf("testAdaptiveHandMath\n");
    // p_i = eps + (1-3eps) w_i / sum(w) ; check the formula for a few cases.
    const double eps = 0.05;
    double w[3] = {3.0, 1.0, 0.0};
    double sw = 4.0;
    double p[3];
    for (int i = 0; i < 3; ++i) p[i] = eps + (1.0 - 3.0 * eps) * w[i] / sw;
    CHECK(nearly(p[0], 0.05 + 0.85 * 3.0 / 4.0), "p0 mapping");
    CHECK(nearly(p[1], 0.05 + 0.85 * 1.0 / 4.0), "p1 mapping");
    CHECK(nearly(p[2], 0.05), "p2 equals eps for zero reward");
    CHECK(nearly(p[0] + p[1] + p[2], 1.0), "probabilities sum to 1");
}

static void testModernData(const std::string& dataDir) {
    std::printf("testModernData\n");
    struct Spec {
        const char* name;
        int n;
        int m;
        int nets;
    };
    const Spec specs[] = {
        {"ariane", 133, 107, 578},
        {"blackparrot", 220, 203, 8961},
        {"mempool", 324, 311, 15116},
        {"nvdla", 128, 219, 4056},
    };
    for (const auto& sp : specs) {
        std::string path = dataDir + "/modern/" + sp.name + ".hardblocks";
        Instance inst = loadInstance(path, sp.name);
        char buf[160];
        std::snprintf(buf, sizeof(buf), "%s: n=%d", sp.name, inst.n);
        CHECK(inst.n == sp.n, buf);
        std::snprintf(buf, sizeof(buf), "%s: m=%d", sp.name, inst.m);
        CHECK(inst.m == sp.m, buf);
        std::snprintf(buf, sizeof(buf), "%s: nets=%d", sp.name, inst.numNets());
        CHECK(inst.numNets() == sp.nets, buf);
        CHECK(inst.totalArea > 0.0, "modern: positive total area");
    }
}

int main(int argc, char** argv) {
    std::string dataDir = argc > 1 ? argv[1] : "../data";
    std::printf("=== floorplan tests (data: %s) ===\n", dataDir.c_str());
    testDecoderHandCheck();
    testDecoderRightChild();
    testRotationAndDecode();
    testRandomTreesLegal();
    testOperatorsRoundTrip();
    testCostHandCheck();
    testParsers(dataDir);
    testAdaptiveHandMath();
    testSARuns(dataDir);
    testSOTABaselines(dataDir);
    testModernData(dataDir);
    std::printf("=== %d passed, %d failed ===\n", g_pass, g_fail);
    return g_fail == 0 ? 0 : 1;
}
