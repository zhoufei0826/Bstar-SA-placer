// main.cpp -- command line driver for a single floorplanning run.
#include "floorplan.h"

#include <sys/stat.h>

#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>

using namespace fp;

namespace {

std::string trim(const std::string& s) {
    size_t b = s.find_first_not_of(" \t\r\n");
    if (b == std::string::npos) return "";
    size_t e = s.find_last_not_of(" \t\r\n");
    return s.substr(b, e - b + 1);
}

bool fileExists(const std::string& p) {
    struct stat st;
    return ::stat(p.c_str(), &st) == 0;
}

std::map<std::string, std::string> readConfig(const std::string& path) {
    std::map<std::string, std::string> kv;
    std::ifstream f(path);
    if (!f) {
        std::fprintf(stderr, "[warn] cannot open config %s\n", path.c_str());
        return kv;
    }
    std::string line;
    while (std::getline(f, line)) {
        line = trim(line);
        if (line.empty() || line[0] == '#') continue;
        size_t eq = line.find('=');
        if (eq == std::string::npos) continue;
        kv[trim(line.substr(0, eq))] = trim(line.substr(eq + 1));
    }
    return kv;
}

void parseProbs(const std::string& s, double out[4]) {
    double v[4] = {1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0, 0.0};
    std::string tmp = s;
    for (char& c : tmp) if (c == ',') c = ' ';
    std::istringstream is(tmp);
    double a = 0, b = 0, c = 0, d = 0;
    if (is >> a >> b >> c) {
        v[0] = a;
        v[1] = b;
        v[2] = c;
        if (is >> d) v[3] = d;
    }
    for (int i = 0; i < 4; ++i) out[i] = v[i];
}

int parsePostComponents(const std::string& s) {
    if (s == "full") return 7;
    if (s == "none") return 0;
    if (s == "swap-only") return 1;
    if (s == "insert-only") return 2;
    if (s == "rotate-only") return 4;
    int mask = 0;
    std::string tmp = s;
    for (char& c : tmp) if (c == ',') c = ' ';
    std::istringstream is(tmp);
    std::string tok;
    while (is >> tok) {
        if (tok == "swap") mask |= 1;
        else if (tok == "insert") mask |= 2;
        else if (tok == "rotate") mask |= 4;
    }
    return mask;
}

Algo parseAlgo(const std::string& s) {
    if (s == "baseline" || s == "0") return Algo::Baseline;
    if (s == "static" || s == "static_tuned" || s == "1") return Algo::StaticTuned;
    if (s == "adaptive" || s == "2") return Algo::Adaptive;
    if (s == "eps0" || s == "ablation" || s == "3") return Algo::AblationEps0;
    if (s == "parquet" || s == "parquet_sa" || s == "4") return Algo::Parquet;
    if (s == "sp" || s == "sequence_pair" || s == "5") return Algo::SP;
    throw std::runtime_error("unknown --algo: " + s);
}

}  // namespace

int main(int argc, char** argv) {
    try {
        SAConfig cfg;
        std::string instancePath, instanceName, outCsv, tracePath, placementPath, configPath, postTracePath;
        std::string evalPlacementPath, evalAlgo = "external";
        int evalSeed = 1;
        bool printNormalizer = false;
        int seed = 1;
        bool quiet = false, doCheck = false;
        double outlineUtil = 0.0, outlinePen = 10.0;

        // ---- first pass: config file (CLI overrides it) ----
        for (int i = 1; i < argc; ++i) {
            std::string a = argv[i];
            if (a == "--config" && i + 1 < argc) configPath = argv[++i];
        }
        if (!configPath.empty()) {
            auto kv = readConfig(configPath);
            for (const auto& [k, v] : kv) {
                if (k == "alpha") cfg.alpha = std::atof(v.c_str());
                else if (k == "levels") cfg.levels = std::atoi(v.c_str());
                else if (k == "evals") cfg.evals = std::atoi(v.c_str());
                else if (k == "evals_base") cfg.evalsBase = std::atoi(v.c_str());
                else if (k == "evals_per_module") cfg.evalsPerModule = std::atoi(v.c_str());
                else if (k == "init_accept") cfg.initAccept = std::atof(v.c_str());
                else if (k == "t_end_ratio") cfg.tendRatio = std::atof(v.c_str());
                else if (k == "K") cfg.K = std::atoi(v.c_str());
                else if (k == "window") cfg.window = std::atoi(v.c_str());
                else if (k == "eps") cfg.eps = std::atof(v.c_str());
                else if (k == "static_probs") parseProbs(v, cfg.probs);
                else if (k == "term_mode") cfg.termMode = (v == "fixed") ? 1 : 0;
                else if (k == "reward_mode") cfg.rewardMode = (v == "best") ? 1 : (v == "best2") ? 2 : (v == "Tabs") ? 3 : (v == "Trel") ? 4 : 0;
                else if (k == "hold_probs") cfg.holdProbs = (v == "1" || v == "true") ? 1 : 0;
                else if (k == "trace_stride") cfg.traceStride = std::atoi(v.c_str());
                else if (k == "n_ops") cfg.nOps = std::atoi(v.c_str());
                else if (k == "restart_frac") cfg.restartFrac = std::atof(v.c_str());
                else if (k == "reheat_frac") cfg.reheatFrac = std::atof(v.c_str());
                else if (k == "kick_moves") cfg.kickMoves = std::atoi(v.c_str());
                else if (k == "restart_mode") cfg.restartMode = (v == "hard") ? 1 : 0;
                else if (k == "post_evals") cfg.postEvals = std::atoi(v.c_str());
                else if (k == "post_frac") cfg.postFrac = std::atof(v.c_str());
                else if (k == "post_patience") cfg.postPatience = std::atoi(v.c_str());
                else if (k == "post_mode") cfg.postMode = std::atoi(v.c_str());
                else if (k == "post_components") cfg.postComponents = parsePostComponents(v);
                else if (k == "post_swap_frac") cfg.postSwapFrac = std::atof(v.c_str());
                else if (k == "post_ranker") cfg.postRanker = std::atoi(v.c_str());
                else if (k == "ranker_families") cfg.rankerFamilies = std::atoi(v.c_str());
                else if (k == "ranker_top_k") cfg.rankerTopK = std::atoi(v.c_str());
                else if (k == "ranker_top_frac") cfg.rankerTopFrac = std::atof(v.c_str());
                else if (k == "ranker_rank_frac") cfg.rankerRankFrac = std::atof(v.c_str());
                else if (k == "ranker_lr") cfg.rankerLr = std::atof(v.c_str());
                else if (k == "ranker_insert_top") cfg.rankerInsertTop = std::atoi(v.c_str());
                else if (k == "ranker_refresh_min") cfg.rankerRefreshMin = std::atoi(v.c_str());
                else if (k == "ranker_model") cfg.rankerModel = v;
                else if (k == "log_candidates") cfg.logCandidates = v;
                else if (k == "log_max") cfg.logMax = std::atoi(v.c_str());
                else if (k == "log_families") cfg.logFamilies = std::atoi(v.c_str());
                else if (k == "composite_mode") cfg.compositeMode = std::atoi(v.c_str());
                else if (k == "adapt_start") cfg.adaptStart = std::atof(v.c_str());
                else if (k == "trace_frac") cfg.traceFrac = std::atof(v.c_str());
            }
        }

        // ---- second pass: command line ----
        for (int i = 1; i < argc; ++i) {
            std::string a = argv[i];
            auto need = [&](const char* opt) -> std::string {
                if (i + 1 >= argc) throw std::runtime_error(std::string("missing value for ") + opt);
                return argv[++i];
            };
            if (a == "--instance") instancePath = need("--instance");
            else if (a == "--name") instanceName = need("--name");
            else if (a == "--algo") cfg.algo = parseAlgo(need("--algo"));
            else if (a == "--seed") seed = std::atoi(need("--seed").c_str());
            else if (a == "--alpha") cfg.alpha = std::atof(need("--alpha").c_str());
            else if (a == "--evals") cfg.evals = std::atoi(need("--evals").c_str());
            else if (a == "--levels") cfg.levels = std::atoi(need("--levels").c_str());
            else if (a == "--K") cfg.K = std::atoi(need("--K").c_str());
            else if (a == "--window") cfg.window = std::atoi(need("--window").c_str());
            else if (a == "--window-frac") cfg.windowFrac = std::atof(need("--window-frac").c_str());
            else if (a == "--eps") cfg.eps = std::atof(need("--eps").c_str());
            else if (a == "--probs") parseProbs(need("--probs"), cfg.probs);
            else if (a == "--reward") { std::string v = need("--reward");
                cfg.rewardMode = (v == "best") ? 1 : (v == "best2") ? 2 : (v == "Tabs") ? 3 : (v == "Trel") ? 4 : 0; }
            else if (a == "--hold") cfg.holdProbs = 1;
            else if (a == "--prior") { parseProbs(need("--prior"), cfg.probs); cfg.usePrior = 1; }
            else if (a == "--band") cfg.band = std::atof(need("--band").c_str());
            else if (a == "--eps-mode") cfg.epsMode = std::atoi(need("--eps-mode").c_str());
            else if (a == "--eps-min") cfg.epsMin = std::atof(need("--eps-min").c_str());
            else if (a == "--eps-max") cfg.epsMax = std::atof(need("--eps-max").c_str());
            else if (a == "--select") cfg.selectMode = (need("--select") == "ucb") ? 1 : 0;
            else if (a == "--ucb-c") cfg.ucbC = std::atof(need("--ucb-c").c_str());
            else if (a == "--outline-util") outlineUtil = std::atof(need("--outline-util").c_str());
            else if (a == "--outline-pen") outlinePen = std::atof(need("--outline-pen").c_str());
            else if (a == "--term-mode") {
                std::string v = need("--term-mode");
                cfg.termMode = (v == "fixed") ? 1 : 0;
            } else if (a == "--trace-stride") cfg.traceStride = std::atoi(need("--trace-stride").c_str());
            else if (a == "--trace-frac") cfg.traceFrac = std::atof(need("--trace-frac").c_str());
            else if (a == "--n-ops") cfg.nOps = std::atoi(need("--n-ops").c_str());
            else if (a == "--restart-frac") cfg.restartFrac = std::atof(need("--restart-frac").c_str());
            else if (a == "--reheat-frac") cfg.reheatFrac = std::atof(need("--reheat-frac").c_str());
            else if (a == "--kick") cfg.kickMoves = std::atoi(need("--kick").c_str());
            else if (a == "--restart-mode") cfg.restartMode = (need("--restart-mode") == "hard") ? 1 : 0;
            else if (a == "--post-evals") cfg.postEvals = std::atoi(need("--post-evals").c_str());
            else if (a == "--post-frac") cfg.postFrac = std::atof(need("--post-frac").c_str());
            else if (a == "--post-patience") cfg.postPatience = std::atoi(need("--post-patience").c_str());
            else if (a == "--post-mode") cfg.postMode = std::atoi(need("--post-mode").c_str());
            else if (a == "--post-components") cfg.postComponents = parsePostComponents(need("--post-components"));
            else if (a == "--post-swap-frac") cfg.postSwapFrac = std::atof(need("--post-swap-frac").c_str());
            else if (a == "--post-ranker") {
                std::string v = need("--post-ranker");
                cfg.postRanker = (v == "random") ? 1 : (v == "guided") ? 2
                               : (v == "learn") ? 3 : (v == "online") ? 4
                               : std::atoi(v.c_str());
            }
            else if (a == "--ranker-families") {
                std::string v = need("--ranker-families");
                cfg.rankerFamilies = (v == "auto") ? 0 : std::atoi(v.c_str());
            }
            else if (a == "--ranker-top-k") cfg.rankerTopK = std::atoi(need("--ranker-top-k").c_str());
            else if (a == "--ranker-top-frac") cfg.rankerTopFrac = std::atof(need("--ranker-top-frac").c_str());
            else if (a == "--ranker-rank-frac") cfg.rankerRankFrac = std::atof(need("--ranker-rank-frac").c_str());
            else if (a == "--ranker-lr") cfg.rankerLr = std::atof(need("--ranker-lr").c_str());
            else if (a == "--ranker-insert-top") cfg.rankerInsertTop = std::atoi(need("--ranker-insert-top").c_str());
            else if (a == "--ranker-refresh-min") {
                std::string v = need("--ranker-refresh-min");
                cfg.rankerRefreshMin = (v == "auto") ? 0 : std::atoi(v.c_str());
            }
            else if (a == "--ranker-model") cfg.rankerModel = need("--ranker-model");
            else if (a == "--log-candidates") cfg.logCandidates = need("--log-candidates");
            else if (a == "--log-max") cfg.logMax = std::atoi(need("--log-max").c_str());
            else if (a == "--log-families") cfg.logFamilies = std::atoi(need("--log-families").c_str());
            else if (a == "--composite") cfg.compositeMode = std::atoi(need("--composite").c_str());
            else if (a == "--adapt-start") cfg.adaptStart = std::atof(need("--adapt-start").c_str());
            else if (a == "--out-csv") outCsv = need("--out-csv");
            else if (a == "--trace") tracePath = need("--trace");
            else if (a == "--post-trace") postTracePath = need("--post-trace");
            else if (a == "--placement") placementPath = need("--placement");
            else if (a == "--eval-placement") evalPlacementPath = need("--eval-placement");
            else if (a == "--eval-algo") evalAlgo = need("--eval-algo");
            else if (a == "--eval-seed") evalSeed = std::atoi(need("--eval-seed").c_str());
            else if (a == "--print-normalizer") printNormalizer = true;
            else if (a == "--config") { (void)need("--config"); }
            else if (a == "--quiet") quiet = true;
            else if (a == "--check") doCheck = true;
            else if (a == "--help" || a == "-h") {
                std::printf(
                    "usage: floorplan --instance PATH [--algo baseline|static|adaptive|eps0]\n"
                    "                 [--seed N] [--alpha F] [--evals N] [--levels N]\n"
                    "                 [--K N] [--window N] [--eps F] [--probs a,b,c[,d]]\n"
                    "                 [--n-ops 3|4] [--restart-frac F] [--reheat-frac F]\n"
                    "                 [--kick N] [--restart-mode soft|hard]\n"
                    "                 [--post-evals N] [--post-patience N]\n"
                    "                 [--term-mode scale|fixed] [--config FILE]\n"
                    "                 [--out-csv FILE] [--trace FILE] [--placement FILE]\n"
                    "                 [--trace-stride N] [--trace-frac F] [--check] [--quiet]\n");
                return 0;
            } else {
                throw std::runtime_error("unknown option: " + a);
            }
        }
        if (instancePath.empty()) throw std::runtime_error("--instance is required");

        Instance inst = loadInstance(instancePath, instanceName);
        const Normalizer nz = buildNormalizer(inst, cfg.termMode);
        CostWeights cw;
        cw.alpha = cfg.alpha;
        cw.area0 = nz.area0;
        cw.hpwl0 = nz.hpwl0;
        cw.termMode = cfg.termMode;
        if (outlineUtil > 0.0) {
            const double side = std::sqrt((1.0 + outlineUtil) * inst.totalArea);
            cw.useOutline = 1;
            cw.outlineW = cw.outlineH = side;
            cw.outlinePenalty = outlinePen;
        }

        if (printNormalizer) {
            std::printf("%s,%d,%.9g,%.9g,%.9g,%.9g,%.9g\n", inst.name.c_str(), inst.n,
                        nz.area0, nz.hpwl0, inst.refW, inst.refH, inst.totalArea);
            return 0;
        }

        if (!evalPlacementPath.empty()) {
            // Evaluate an externally produced placement with the repository's
            // exact metrics and legality checker.  File format matches
            // --placement output: "<name> <w> <h> <x> <y> <rot>".
            std::ifstream ef(evalPlacementPath);
            if (!ef) throw std::runtime_error("cannot open placement " + evalPlacementPath);
            std::map<std::string, int> id;
            for (int i = 0; i < inst.n; ++i) id[inst.mods[i].name] = i;
            Placement pl;
            pl.resize(inst.n);
            std::vector<char> seen(inst.n, 0);
            for (int i = 0; i < inst.n; ++i) {
                pl.w[i] = inst.mods[i].w;
                pl.h[i] = inst.mods[i].h;
            }
            std::string line;
            while (std::getline(ef, line)) {
                std::string s = trim(line);
                if (s.empty() || s[0] == '#') continue;
                std::istringstream is(s);
                std::string name;
                double w = 0, h = 0, x = 0, y = 0;
                int rot = 0;
                if (!(is >> name >> w >> h >> x >> y)) continue;
                is >> rot;
                auto it = id.find(name);
                if (it == id.end()) continue;
                const int m = it->second;
                pl.x[m] = x; pl.y[m] = y;
                if (w > 0 && h > 0) { pl.w[m] = w; pl.h[m] = h; }
                else if (rot) { std::swap(pl.w[m], pl.h[m]); }
                seen[m] = 1;
            }
            for (int i = 0; i < inst.n; ++i)
                if (!seen[i]) throw std::runtime_error("placement missing module " + inst.mods[i].name);
            double maxX = 0.0, maxY = 0.0;
            for (int i = 0; i < inst.n; ++i) {
                maxX = std::max(maxX, pl.x[i] + pl.w[i]);
                maxY = std::max(maxY, pl.y[i] + pl.h[i]);
            }
            pl.W = maxX; pl.H = maxY;
            const Metrics mt = computeMetrics(inst, pl, cw);
            std::string legalNote = "legal";
            std::string why;
            if (!checkLegal(pl, &why)) legalNote = "ILLEGAL: " + why;
            if (!quiet) {
                std::printf("%-10s %-16s seed=%-3d area=%.2f (%.2fx%.2f) ws=%.4f hpwl=%.2f "
                            "cost=%.6f %s\n", inst.name.c_str(), evalAlgo.c_str(), evalSeed,
                            mt.area, mt.width, mt.height, mt.whitespace, mt.hpwl, mt.cost,
                            legalNote.c_str());
            }
            if (!outCsv.empty()) {
                const bool needHeader = !fileExists(outCsv);
                FILE* f = std::fopen(outCsv.c_str(), "a");
                if (!f) throw std::runtime_error("cannot append to " + outCsv);
                if (needHeader)
                    std::fprintf(f, "instance,algo,seed,n_modules,n_nets,area,width,height,"
                                    "whitespace,hpwl,cost,legal\n");
                std::fprintf(f, "%s,%s,%d,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%s\n",
                             inst.name.c_str(), evalAlgo.c_str(), evalSeed, inst.n,
                             inst.numNets(), mt.area, mt.width, mt.height, mt.whitespace,
                             mt.hpwl, mt.cost, legalNote.c_str());
                std::fclose(f);
            }
            return 0;
        }

        RunResult res;
        if (cfg.algo == Algo::Parquet) {
            res = runParquetSA(inst, cw, nz, cfg, seed);
        } else if (cfg.algo == Algo::SP) {
            res = runSPSA(inst, cw, nz, cfg, seed);
        } else {
            res = runSA(inst, cw, nz, cfg, seed);
        }

        std::string legalNote = "legal";
        if (doCheck) {
            std::string why;
            if (!checkLegal(res.bestPlacement, &why)) legalNote = "ILLEGAL: " + why;
        }

        if (!quiet) {
            std::printf(
                "%-8s %-9s seed=%-3d n=%-3d evals=%-7lld area=%-11.2f (%gx%g) "
                "ws=%.4f hpwl=%.2f cost=%.6f t=%.0fms %s\n",
                res.instance.c_str(), res.algo.c_str(), res.seed, res.nModules, res.evals,
                res.best.area, res.best.width, res.best.height, res.best.whitespace,
                res.best.hpwl, res.best.cost, res.timeMs, legalNote.c_str());
        }

        if (!outCsv.empty()) {
            const bool needHeader = !fileExists(outCsv);
            FILE* f = std::fopen(outCsv.c_str(), "a");
            if (!f) throw std::runtime_error("cannot append to " + outCsv);
            if (needHeader) {
                std::fprintf(f,
                             "instance,algo,seed,n_modules,n_nets,budget_evals,evals,area,"
                             "width,height,whitespace,hpwl,cost,time_ms,t0,tend,final_temp,"
                             "accepted,accept_rate,best_iter,alpha,eps,K,window,"
                             "p_rot,p_swap,p_di,p_dr,rot_uses,swap_uses,di_uses,dr_uses,"
                             "rot_acc,swap_acc,di_acc,dr_acc,reward,restarts,sa_best_cost,"
                             "post_evals,post_gain,legal,ranker_families\n");
            }
            const double accRate = res.evals > 0 ? double(res.accepted) / double(res.evals) : 0.0;
            std::fprintf(
                f,
                "%s,%s,%d,%d,%d,%lld,%lld,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.3f,%.6f,%.6f,"
                "%.6f,%lld,%.6f,%lld,%.4f,%.4f,%d,%d,%.6f,%.6f,%.6f,%.6f,%lld,%lld,%lld,"
                "%lld,%lld,%lld,%lld,%lld,%s,%d,%.6f,%lld,%.6f,%s,%d\n",
                res.instance.c_str(), res.algo.c_str(), res.seed, res.nModules, res.nNets,
                res.budget, res.evals, res.best.area, res.best.width, res.best.height,
                res.best.whitespace, res.best.hpwl, res.best.cost, res.timeMs, res.t0,
                res.tend, res.finalTemp, res.accepted, accRate, res.bestIter, cw.alpha,
                cfg.eps, cfg.K, cfg.window, res.finalProbs[0], res.finalProbs[1],
                res.finalProbs[2], res.finalProbs[3], res.uses[0], res.uses[1],
                res.uses[2], res.uses[3], res.accepts[0], res.accepts[1], res.accepts[2],
                res.accepts[3],
                cfg.rewardMode == 4 ? "Trel" : cfg.rewardMode == 3 ? "Tabs" : cfg.rewardMode == 2 ? "best2" : (cfg.rewardMode == 1 ? "best" : "call"),
                res.restarts, res.saBestCost, res.postEvals, res.postGain,
                legalNote.c_str(), res.rankerFamiliesUsed);
            std::fclose(f);
        }

        if (!tracePath.empty()) {
            FILE* f = std::fopen(tracePath.c_str(), "w");
            if (!f) throw std::runtime_error("cannot write " + tracePath);
            std::fprintf(f, "evals,temp,cur_cost,best_cost,p_rot,p_swap,p_di,p_dr,accepted,"
                            "uses_rot,uses_swap,uses_di,uses_dr\n");
            for (const auto& tp : res.trace) {
                std::fprintf(f, "%lld,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%lld,%lld,%lld,%lld,%lld\n",
                             tp.evals, tp.temp, tp.curCost, tp.bestCost, tp.p[0], tp.p[1],
                             tp.p[2], tp.p[3], tp.accepted, tp.uses[0], tp.uses[1],
                             tp.uses[2], tp.uses[3]);
            }
            std::fclose(f);
        }

        if (!postTracePath.empty()) {
            FILE* f = std::fopen(postTracePath.c_str(), "w");
            if (!f) throw std::runtime_error("cannot write " + postTracePath);
            std::fprintf(f, "post_evals,cost\n");
            for (const auto& pt : res.postTrace)
                std::fprintf(f, "%lld,%.9g\n", pt.first, pt.second);
            std::fclose(f);
        }

        if (!placementPath.empty()) writePlacement(placementPath, inst, res.bestPlacement);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
}
