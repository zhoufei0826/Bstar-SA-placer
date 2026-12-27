// instance.cpp -- Benchmark readers (MCNC *.block/*.nets, GSRC *.hardblocks/*.nets/*.pl)
#include "floorplan.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <unordered_map>

namespace fp {
namespace {

std::string trim(const std::string& s) {
    size_t b = s.find_first_not_of(" \t\r\n");
    if (b == std::string::npos) return "";
    size_t e = s.find_last_not_of(" \t\r\n");
    return s.substr(b, e - b + 1);
}

std::vector<std::string> tokens(const std::string& line) {
    std::vector<std::string> out;
    std::istringstream is(line);
    std::string t;
    while (is >> t) out.push_back(t);
    return out;
}

std::vector<std::string> readLines(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open " + path);
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(f, line)) lines.push_back(trim(line));
    return lines;
}

std::string dirOf(const std::string& path) {
    size_t p = path.find_last_of("/\\");
    return p == std::string::npos ? std::string(".") : path.substr(0, p);
}

std::string stemOf(const std::string& path) {
    size_t p = path.find_last_of("/\\");
    std::string base = (p == std::string::npos) ? path : path.substr(p + 1);
    size_t d = base.find_last_of('.');
    return d == std::string::npos ? base : base.substr(0, d);
}

// Extracts all floating point numbers from a string such as
// "(0, 0) (0, 33) (43, 33) (43, 0)".
std::vector<double> numbers(const std::string& s) {
    std::vector<double> out;
    const char* p = s.c_str();
    while (*p) {
        if (*p == '-' || *p == '+' || (*p >= '0' && *p <= '9') || *p == '.') {
            char* end = nullptr;
            double v = std::strtod(p, &end);
            if (end == p) { ++p; continue; }
            out.push_back(v);
            p = end;
        } else {
            ++p;
        }
    }
    return out;
}

// Nets files of both families share the "NetDegree : k" + k names layout.
void loadNets(const std::string& netsPath, Instance& inst,
              const std::unordered_map<std::string, int>& modId,
              const std::unordered_map<std::string, int>& termId) {
    auto lines = readLines(netsPath);
    int pending = -1;
    std::vector<int> cur;
    for (const auto& raw : lines) {
        if (raw.empty()) continue;
        std::string low = raw;
        std::transform(low.begin(), low.end(), low.begin(),
                       [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (low.rfind("numnets", 0) == 0 || low.rfind("numpins", 0) == 0) continue;
        if (low.rfind("netdegree", 0) == 0) {
            size_t c = raw.find(':');
            pending = std::atoi(raw.c_str() + c + 1);
            cur.clear();
            continue;
        }
        if (pending < 0) continue;  // stray header/comment line
        auto it = modId.find(raw);
        if (it != modId.end()) {
            cur.push_back(it->second);
        } else {
            auto it2 = termId.find(raw);
            if (it2 != termId.end()) cur.push_back(inst.n + it2->second);
            // unknown names are ignored (some nets files list spare pads)
        }
        if (static_cast<int>(cur.size()) == pending) {
            if (cur.size() >= 2) {
                Net net;
                net.begin = static_cast<int>(inst.pinPool.size());
                net.degree = static_cast<int>(cur.size());
                inst.nets.push_back(net);
                for (int p : cur) inst.pinPool.push_back(p);
            }
            pending = -1;
            cur.clear();
        }
    }
}

void loadMcnc(const std::string& path, Instance& inst) {
    auto lines = readLines(path);
    std::unordered_map<std::string, int> modId, termId;
    int declaredBlocks = -1, declaredTerms = -1;
    bool haveOutline = false;
    for (const auto& raw : lines) {
        if (raw.empty()) continue;
        std::string low = raw;
        std::transform(low.begin(), low.end(), low.begin(),
                       [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (low.rfind("outline", 0) == 0) {
            auto nums = numbers(raw);
            if (nums.size() >= 2) {
                inst.refW = nums[0];
                inst.refH = nums[1];
                haveOutline = true;
            }
            continue;
        }
        if (low.rfind("numblocks", 0) == 0) {
            declaredBlocks = std::atoi(raw.c_str() + raw.find(':') + 1);
            continue;
        }
        if (low.rfind("numterminals", 0) == 0) {
            declaredTerms = std::atoi(raw.c_str() + raw.find(':') + 1);
            continue;
        }
        auto tk = tokens(raw);
        if (tk.size() == 4 && tk[1] == "terminal") {
            Terminal t;
            t.name = tk[0];
            t.x = std::atof(tk[2].c_str());
            t.y = std::atof(tk[3].c_str());
            termId[t.name] = static_cast<int>(inst.terms.size());
            inst.terms.push_back(t);
        } else if (tk.size() >= 3) {
            Module m;
            m.name = tk[0];
            m.w = std::atof(tk[1].c_str());
            m.h = std::atof(tk[2].c_str());
            modId[m.name] = static_cast<int>(inst.mods.size());
            inst.mods.push_back(m);
        }
    }
    inst.n = static_cast<int>(inst.mods.size());
    inst.m = static_cast<int>(inst.terms.size());
    if (declaredBlocks >= 0 && declaredBlocks != inst.n)
        std::fprintf(stderr, "[warn] %s: declared %d blocks, parsed %d\n",
                     path.c_str(), declaredBlocks, inst.n);
    if (declaredTerms >= 0 && declaredTerms != inst.m)
        std::fprintf(stderr, "[warn] %s: declared %d terminals, parsed %d\n",
                     path.c_str(), declaredTerms, inst.m);
    (void)haveOutline;
    loadNets(dirOf(path) + "/" + stemOf(path) + ".nets", inst, modId, termId);
}

void loadGsrs(const std::string& path, Instance& inst) {
    auto lines = readLines(path);
    std::unordered_map<std::string, int> modId, termId;
    for (const auto& raw : lines) {
        if (raw.empty()) continue;
        std::string low = raw;
        std::transform(low.begin(), low.end(), low.begin(),
                       [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (low.rfind("numhardrectilinearblocks", 0) == 0 ||
            low.rfind("numhardblocks", 0) == 0 ||
            low.rfind("numsoftrectangularblocks", 0) == 0 ||
            low.rfind("numterminals", 0) == 0)
            continue;
        auto tk = tokens(raw);
        if (tk.size() >= 2 && tk[1] == "terminal") {
            Terminal t;
            t.name = tk[0];
            termId[t.name] = static_cast<int>(inst.terms.size());
            inst.terms.push_back(t);  // coordinates come from the .pl file
            continue;
        }
        if (tk.size() >= 2) {
            // name hardrectilinear 4 (x,y) (x,y) (x,y) (x,y)
            // Coordinates only: scanning the whole line would also pick up
            // digits from the block name (e.g. "sb299") and the vertex count,
            // extending the bounding box to max(name, coords).
            auto lp = raw.find('(');
            if (lp == std::string::npos) continue;
            auto nums = numbers(raw.substr(lp));
            if (nums.size() < 4) continue;
            double xmin = nums[0], xmax = nums[0], ymin = nums[1], ymax = nums[1];
            for (size_t i = 0; i + 1 < nums.size(); i += 2) {
                xmin = std::min(xmin, nums[i]);
                xmax = std::max(xmax, nums[i]);
                ymin = std::min(ymin, nums[i + 1]);
                ymax = std::max(ymax, nums[i + 1]);
            }
            Module m;
            m.name = tk[0];
            m.w = xmax - xmin;
            m.h = ymax - ymin;
            modId[m.name] = static_cast<int>(inst.mods.size());
            inst.mods.push_back(m);
        }
    }
    inst.n = static_cast<int>(inst.mods.size());
    inst.m = static_cast<int>(inst.terms.size());

    // Terminal coordinates: GSRC stores them in the companion .pl file.
    std::string plPath = dirOf(path) + "/" + stemOf(path) + ".pl";
    std::ifstream pl(plPath);
    double maxX = 0.0, maxY = 0.0;
    if (pl) {
        std::string line;
        while (std::getline(pl, line)) {
            auto tk = tokens(line);
            if (tk.size() == 3) {
                auto it = termId.find(tk[0]);
                if (it == termId.end()) continue;
                inst.terms[it->second].x = std::atof(tk[1].c_str());
                inst.terms[it->second].y = std::atof(tk[2].c_str());
                maxX = std::max(maxX, inst.terms[it->second].x);
                maxY = std::max(maxY, inst.terms[it->second].y);
            }
        }
    } else {
        std::fprintf(stderr, "[warn] no .pl file for %s; terminals at (0,0)\n", path.c_str());
    }
    inst.refW = maxX > 0 ? maxX : 0.0;
    inst.refH = maxY > 0 ? maxY : 0.0;

    loadNets(dirOf(path) + "/" + stemOf(path) + ".nets", inst, modId, termId);
}

}  // namespace

Instance loadInstance(const std::string& blockPath, const std::string& name) {
    Instance inst;
    inst.path = blockPath;
    inst.name = name.empty() ? stemOf(blockPath) : name;
    std::string lower = blockPath;
    std::transform(lower.begin(), lower.end(), lower.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    if (lower.size() >= 11 && lower.compare(lower.size() - 11, 11, ".hardblocks") == 0)
        loadGsrs(blockPath, inst);
    else
        loadMcnc(blockPath, inst);

    inst.totalArea = 0.0;
    for (const auto& m : inst.mods) inst.totalArea += m.w * m.h;

    if (inst.refW <= 0.0 || inst.refH <= 0.0) {
        double s = std::sqrt(inst.totalArea > 0 ? inst.totalArea : 1.0);
        inst.refW = inst.refH = s;
    }
    if (inst.n <= 0) throw std::runtime_error("no modules parsed from " + blockPath);
    return inst;
}

}  // namespace fp
