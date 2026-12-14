// btree.cpp -- B*-Tree structure, contour (skyline) decoder and operators.
#include "floorplan.h"

#include <algorithm>
#include <cstdio>
#include <numeric>
#include <stdexcept>

namespace fp {
namespace {

inline uint64_t nextU64(uint64_t& s) {
    s += 0x9E3779B97F4A7C15ULL;
    uint64_t z = s;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

inline int nextInt(uint64_t& s, int bound) {
    return bound <= 1 ? 0 : static_cast<int>(nextU64(s) % static_cast<uint64_t>(bound));
}

inline void setSlot(std::vector<int>& L, std::vector<int>& R, int p, int side, int v) {
    if (side == 0) L[p] = v; else R[p] = v;
}

}  // namespace

void BTree::init(int n_) {
    n = n_;
    root = n_ > 0 ? 0 : -1;
    left.assign(n_, -1);
    right.assign(n_, -1);
    parent.assign(n_, -1);
    moduleOf.resize(n_);
    std::iota(moduleOf.begin(), moduleOf.end(), 0);
    rot.assign(n_, 0);
    nx_.assign(n_, 0.0);
    ny_.assign(n_, 0.0);
    nw_.assign(n_, 0.0);
    nh_.assign(n_, 0.0);
}

void BTree::randomInitWithOrder(const std::vector<int>& order, uint64_t seed) {
    init(n);
    uint64_t st = seed * 0x2545F4914F6CDD1DULL + 0x9E3779B97F4A7C15ULL;
    root = order[0];
    std::vector<std::pair<int, int>> slots;  // (node, side)
    std::vector<char> placed(n, 0);
    placed[root] = 1;
    std::vector<int> nodes{root};
    for (int i = 1; i < n; ++i) {
        slots.clear();
        for (int u : nodes) {
            if (left[u] < 0) slots.emplace_back(u, 0);
            if (right[u] < 0) slots.emplace_back(u, 1);
        }
        auto pick = slots[nextInt(st, static_cast<int>(slots.size()))];
        int u = pick.first, side = pick.second;
        int v = order[i];
        setSlot(left, right, u, side, v);
        parent[v] = u;
        placed[v] = 1;
        nodes.push_back(v);
    }
}

void BTree::randomInit(int n_, uint64_t seed) {
    init(n_);
    std::vector<int> order(n);
    std::iota(order.begin(), order.end(), 0);
    uint64_t st = seed * 0x9E3779B97F4A7C15ULL + 0x1234567ULL;
    for (int i = n - 1; i > 0; --i) std::swap(order[i], order[nextInt(st, i + 1)]);
    randomInitWithOrder(order, seed);
}

void BTree::buildFrom(const std::vector<int>& parentOf, const std::vector<int>& sideOf) {
    init(static_cast<int>(parentOf.size()));
    root = -1;
    for (int v = 0; v < n; ++v) {
        int p = parentOf[v];
        parent[v] = p;
        if (p < 0) {
            root = v;
        } else {
            setSlot(left, right, p, sideOf[v], v);
        }
    }
}

bool BTree::isValid(std::string* why) const {
    auto fail = [&](const char* msg) {
        if (why) *why = msg;
        return false;
    };
    if (n <= 0) return fail("empty tree");
    if (root < 0 || root >= n) return fail("bad root");
    if (parent[root] != -1) return fail("root has parent");
    std::vector<char> seen(n, 0);
    std::vector<int> stk{root};
    int count = 0;
    while (!stk.empty()) {
        int v = stk.back();
        stk.pop_back();
        if (seen[v]) return fail("cycle / duplicate node");
        seen[v] = 1;
        ++count;
        if (left[v] >= 0) {
            if (parent[left[v]] != v) return fail("left child parent mismatch");
            stk.push_back(left[v]);
        }
        if (right[v] >= 0) {
            if (parent[right[v]] != v) return fail("right child parent mismatch");
            stk.push_back(right[v]);
        }
    }
    if (count != n) return fail("unreachable nodes");
    std::vector<char> modSeen(n, 0);
    for (int v = 0; v < n; ++v) {
        int m = moduleOf[v];
        if (m < 0 || m >= n) return fail("module id out of range");
        if (modSeen[m]) return fail("duplicate module");
        modSeen[m] = 1;
    }
    return true;
}

// --------------------------------------------------------------- skyline ----
void BTree::skylineClear() const {
    sky_.clear();
    sky_.push_back({0.0, 0.0});
    sky_.reserve(static_cast<size_t>(n) + 2);
}

double BTree::skylineMax(double lo, double hi) const {
    if (sky_.empty()) return 0.0;
    // index of the last breakpoint with x <= lo
    int i = static_cast<int>(std::upper_bound(
                sky_.begin(), sky_.end(), lo,
                [](double v, const std::pair<double, double>& p) { return v < p.first; }) -
            sky_.begin());
    if (i > 0) --i;
    double m = 0.0;
    for (; i < static_cast<int>(sky_.size()) && sky_[i].first < hi; ++i)
        m = std::max(m, sky_[i].second);
    return m;
}

// Height of the contour at a single point x.
static double skylineHeightAt(const std::vector<std::pair<double, double>>& sky, double x) {
    if (sky.empty()) return 0.0;
    int i = static_cast<int>(std::upper_bound(
                sky.begin(), sky.end(), x,
                [](double v, const std::pair<double, double>& p) { return v < p.first; }) -
            sky.begin());
    if (i == 0) return 0.0;
    return sky[i - 1].second;
}

void BTree::skylineUpdate(double lo, double hi, double h) const {
    // The region [hi, ...) keeps whatever height it had, so a breakpoint must
    // survive at hi (this is what keeps "nothing placed yet" at height 0).
    const double hAfter = skylineHeightAt(sky_, hi);
    int i = static_cast<int>(std::upper_bound(
                sky_.begin(), sky_.end(), lo,
                [](double v, const std::pair<double, double>& p) { return v < p.first; }) -
            sky_.begin());
    int j = static_cast<int>(std::upper_bound(
                sky_.begin(), sky_.end(), hi,
                [](double v, const std::pair<double, double>& p) { return v < p.first; }) -
            sky_.begin());
    sky_.erase(sky_.begin() + i, sky_.begin() + j);  // drop breakpoints in (lo, hi]

    int k = static_cast<int>(std::lower_bound(
                sky_.begin(), sky_.end(), lo,
                [](const std::pair<double, double>& p, double v) { return p.first < v; }) -
            sky_.begin());
    if (k < static_cast<int>(sky_.size()) && sky_[k].first == lo)
        sky_[k].second = h;
    else
        sky_.insert(sky_.begin() + k, {lo, h});

    if (hAfter != h) sky_.insert(sky_.begin() + k + 1, {hi, hAfter});

    // merge with the previous segment when the heights coincide
    if (k > 0 && sky_[k - 1].second == h) {
        sky_.erase(sky_.begin() + k);
        --k;
    }
    // merge with the following segment when the heights coincide
    if (k + 1 < static_cast<int>(sky_.size()) && sky_[k + 1].second == h)
        sky_.erase(sky_.begin() + k + 1);
}

void BTree::decode(const Instance& inst, Placement& pl) const {
    if (n != inst.n) throw std::runtime_error("tree/instance size mismatch");
    pl.resize(n);
    nx_.assign(n, 0.0);
    ny_.assign(n, 0.0);
    nw_.assign(n, 0.0);
    nh_.assign(n, 0.0);
    skylineClear();

    double Wmax = 0.0, Hmax = 0.0;
    static thread_local std::vector<int> stk;
    stk.clear();
    if (root >= 0) stk.push_back(root);
    while (!stk.empty()) {
        int v = stk.back();
        stk.pop_back();
        const int m = moduleOf[v];
        double w = inst.mods[m].w, h = inst.mods[m].h;
        if (rot[m]) std::swap(w, h);
        const int p = parent[v];
        double x;
        if (p < 0) {
            x = 0.0;
        } else if (left[p] == v) {
            x = nx_[p] + nw_[p];
        } else {
            x = nx_[p];
        }
        const double y = skylineMax(x, x + w);
        nx_[v] = x;
        ny_[v] = y;
        nw_[v] = w;
        nh_[v] = h;
        skylineUpdate(x, x + w, y + h);
        Wmax = std::max(Wmax, x + w);
        Hmax = std::max(Hmax, y + h);
        pl.x[m] = x;
        pl.y[m] = y;
        pl.w[m] = w;
        pl.h[m] = h;
        if (right[v] >= 0) stk.push_back(right[v]);
        if (left[v] >= 0) stk.push_back(left[v]);
    }
    pl.W = Wmax;
    pl.H = Hmax;
}

int BTree::numLeaves() const {
    int c = 0;
    for (int v = 0; v < n; ++v)
        if (left[v] < 0 && right[v] < 0) ++c;
    return c;
}

int BTree::height() const {
    if (root < 0) return 0;
    std::vector<std::pair<int, int>> stk{{root, 1}};
    int best = 0;
    while (!stk.empty()) {
        auto [v, d] = stk.back();
        stk.pop_back();
        best = std::max(best, d);
        if (left[v] >= 0) stk.push_back({left[v], d + 1});
        if (right[v] >= 0) stk.push_back({right[v], d + 1});
    }
    return best;
}

// ------------------------------------------------------------- operators ----
// Deterministic delete-insert: remove node v (it must have at most one child)
// and re-attach it as the left/right child of u.  Used both by the random
// operator (type 2) and by the systematic compaction pass.
bool BTree::applyReinsert(int v, int u, int side, Move& mv) {
    mv = Move();
    mv.type = 2;
    if (n < 2 || v < 0 || v >= n || u < 0 || u >= n || u == v) return false;
    const int deg = (left[v] >= 0 ? 1 : 0) + (right[v] >= 0 ? 1 : 0);
    if (deg > 1) return false;

    mv.a = v;
    mv.oldLeft = left[v];
    mv.oldRight = right[v];
    mv.oldParent = parent[v];
    const int p = parent[v];
    mv.oldSide = (p < 0) ? -1 : (left[p] == v ? 0 : 1);
    const int c = (left[v] >= 0) ? left[v] : right[v];
    mv.movedChild = c;
    mv.movedParent = p;
    mv.movedSide = mv.oldSide;

    // detach v, promoting its single child
    if (p < 0) {
        root = c;
    } else {
        setSlot(left, right, p, mv.oldSide, c);
    }
    if (c >= 0) parent[c] = p;
    left[v] = right[v] = parent[v] = -1;

    // re-insert v at (u, side)
    const int tgt = (side == 0) ? left[u] : right[u];
    mv.b = u;
    mv.c = side;
    mv.tgtChild = tgt;
    setSlot(left, right, u, side, v);
    parent[v] = u;
    if (tgt >= 0) {  // v was a leaf, so its slot on `side` is free
        setSlot(left, right, v, side, tgt);
        parent[tgt] = v;
    }
    return true;
}

bool BTree::applyMove(int type, uint64_t& rngState, Move& mv) {
    mv = Move();
    mv.type = type;
    if (n < 2) return false;

    if (type == 0) {  // rotate one module
        // Module ids are 0..n-1 and every module occurs exactly once.  Square
        // modules are rotated as well; this is a uniform rule (a no-op move
        // simply yields delta = 0 and is then always accepted).
        const int m = nextInt(rngState, n);
        mv.a = m;
        mv.modA = m;
        rot[m] = rot[m] ? 0 : 1;
        return true;
    }

    if (type == 1) {  // swap module assignments of two tree nodes
        int a = nextInt(rngState, n);
        int b = nextInt(rngState, n - 1);
        if (b >= a) ++b;
        mv.a = a;
        mv.b = b;
        mv.modA = moduleOf[a];
        mv.modB = moduleOf[b];
        std::swap(moduleOf[a], moduleOf[b]);
        return true;
    }

    if (type == 5) {  // composite: swap two nodes, then rotate one of the two
        int a = nextInt(rngState, n);
        int b = nextInt(rngState, n - 1);
        if (b >= a) ++b;
        mv.a = a;
        mv.b = b;
        mv.modA = moduleOf[a];
        mv.modB = moduleOf[b];
        std::swap(moduleOf[a], moduleOf[b]);
        const int m = (nextInt(rngState, 2) == 0) ? mv.modA : mv.modB;
        mv.c = m;
        rot[m] = rot[m] ? 0 : 1;
        return true;
    }

    // type == 2: delete a node (with at most one child) and re-insert it
    // type == 3: the same delete-insert, followed by a rotation of the moved
    //            module (one composite perturbation for a single decode)
    // type == 4: delete-insert, followed by a rotation of a random module
    std::vector<int> cand;
    cand.reserve(n);
    for (int v = 0; v < n; ++v) {
        int deg = (left[v] >= 0 ? 1 : 0) + (right[v] >= 0 ? 1 : 0);
        if (deg <= 1) cand.push_back(v);
    }
    if (cand.empty()) return false;
    const int v = cand[nextInt(rngState, static_cast<int>(cand.size()))];
    int u = nextInt(rngState, n - 1);
    if (u >= v) ++u;
    const int side = nextInt(rngState, 2);
    if (!applyReinsert(v, u, side, mv)) return false;

    if (type == 3 || type == 4) {
        mv.type = type;
        const int m = (type == 3) ? moduleOf[v] : nextInt(rngState, n);
        mv.modA = m;
        rot[m] = rot[m] ? 0 : 1;
    }
    return true;
}

void BTree::undoMove(const Move& mv) {
    if (mv.type == 0) {
        rot[mv.modA] = rot[mv.modA] ? 0 : 1;
        return;
    }
    if (mv.type == 1) {
        std::swap(moduleOf[mv.a], moduleOf[mv.b]);
        return;
    }
    if (mv.type == 5) {
        rot[mv.c] = rot[mv.c] ? 0 : 1;
        std::swap(moduleOf[mv.a], moduleOf[mv.b]);
        return;
    }
    if (mv.type == 3 || mv.type == 4) {
        rot[mv.modA] = rot[mv.modA] ? 0 : 1;
        // fall through to undo the delete-insert
    }
    if (mv.type == 2 || mv.type == 3 || mv.type == 4) {
        const int v = mv.a, u = mv.b, side = mv.c;
        // undo insertion
        if (mv.tgtChild < 0) {
            setSlot(left, right, u, side, -1);
        } else {
            setSlot(left, right, u, side, mv.tgtChild);
            parent[mv.tgtChild] = u;
            setSlot(left, right, v, side, -1);
        }
        parent[v] = -1;
        // restore v's original links
        left[v] = mv.oldLeft;
        right[v] = mv.oldRight;
        parent[v] = mv.oldParent;
        if (mv.oldLeft >= 0) parent[mv.oldLeft] = v;
        if (mv.oldRight >= 0) parent[mv.oldRight] = v;
        if (mv.oldParent < 0) {
            root = v;
        } else {
            setSlot(left, right, mv.oldParent, mv.oldSide, v);
        }
        return;
    }
}

void BTree::save(std::vector<int>& L, std::vector<int>& R, std::vector<int>& P,
                 std::vector<int>& M, std::vector<char>& Rt, int* rootOut) const {
    L = left;
    R = right;
    P = parent;
    M = moduleOf;
    Rt = rot;
    if (rootOut) *rootOut = root;
}

void BTree::restore(const std::vector<int>& L, const std::vector<int>& R,
                    const std::vector<int>& P, const std::vector<int>& M,
                    const std::vector<char>& Rt, int rootIn) {
    left = L;
    right = R;
    parent = P;
    moduleOf = M;
    rot = Rt;
    if (rootIn >= 0) root = rootIn;
}

}  // namespace fp
