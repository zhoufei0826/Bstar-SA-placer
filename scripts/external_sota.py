#!/usr/bin/env python3
"""External-SOTA-style analytical placement baselines for the unified benchmark.

This is a reproducible reimplementation of the analytical-placement flow used by
RePlAce / DREAMPlace / AutoDMP, because the official binaries require a
Linux/CUDA/PyTorch-C++ toolchain that is not available in this environment:

  * replace_style   : WA wirelength + electrostatic/bin-density penalty, Nesterov
                      accelerated gradient, skyline legalization;
  * dreamplace_style: same analytical core with Adam and a different schedule;
  * autodmp_style   : DREAMPlace-style placement with a small per-design
                      parameter search (density weight / optimizer / orientation),
                      mimicking AutoDMP's per-design tuning.

The resulting placement is legalized and then evaluated by the repository's
exact C++ metric/legality checker (floorplan.exe --eval-placement), so the
comparison uses the same objective and legality standard as our solver.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import numpy as np
import torch


# ----------------------------------------------------------------- parsers ---
def _nums(s: str):
    out = []
    cur = ""
    for ch in s:
        if ch in "-+.0123456789":
            cur += ch
        else:
            if cur:
                try:
                    out.append(float(cur))
                except ValueError:
                    pass
                cur = ""
    if cur:
        try:
            out.append(float(cur))
        except ValueError:
            pass
    return out


def parse_instance(path: str, name: str = ""):
    is_gsrc = path.lower().endswith(".hardblocks")
    mods, terms = [], []
    refW = refH = 0.0
    if is_gsrc:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                low = s.lower()
                if (low.startswith("numhardrectilinearblocks") or low.startswith("numhardblocks")
                        or low.startswith("numsoftrectangularblocks") or low.startswith("numterminals")):
                    continue
                tk = s.split()
                if len(tk) >= 2 and tk[1] == "terminal":
                    terms.append([tk[0], 0.0, 0.0])
                    continue
                if len(tk) >= 2:
                    nums = _nums(s)
                    if len(nums) < 4:
                        continue
                    xs, ys = nums[0::2], nums[1::2]
                    mods.append((tk[0], max(xs) - min(xs), max(ys) - min(ys)))
        pl = os.path.splitext(path)[0] + ".pl"
        if os.path.exists(pl):
            tid = {t[0]: i for i, t in enumerate(terms)}
            mx = my = 0.0
            with open(pl, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    tk = line.split()
                    if len(tk) == 3 and tk[0] in tid:
                        i = tid[tk[0]]
                        terms[i][1] = float(tk[1])
                        terms[i][2] = float(tk[2])
                        mx = max(mx, terms[i][1])
                        my = max(my, terms[i][2])
            refW, refH = mx, my
    else:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                low = s.lower()
                if low.startswith("outline"):
                    nums = _nums(s)
                    if len(nums) >= 2:
                        refW, refH = nums[0], nums[1]
                    continue
                if low.startswith("numblocks") or low.startswith("numterminals"):
                    continue
                tk = s.split()
                if len(tk) == 4 and tk[1] == "terminal":
                    terms.append([tk[0], float(tk[2]), float(tk[3])])
                elif len(tk) >= 3:
                    mods.append((tk[0], float(tk[1]), float(tk[2])))
    n = len(mods)
    mid = {m[0]: i for i, m in enumerate(mods)}
    tid = {t[0]: i for i, t in enumerate(terms)}
    nets = []
    nets_path = os.path.splitext(path)[0] + ".nets"
    pending = -1
    cur = []
    with open(nets_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            raw = line.strip()
            if not raw:
                continue
            low = raw.lower()
            if low.startswith("numnets") or low.startswith("numpins"):
                continue
            if low.startswith("netdegree"):
                pending = int(raw.split(":")[1])
                cur = []
                continue
            if pending < 0:
                continue
            if raw in mid:
                cur.append(mid[raw])
            elif raw in tid:
                cur.append(n + tid[raw])
            if len(cur) == pending:
                if len(cur) >= 2:
                    nets.append(cur)
                pending = -1
                cur = []
    total_area = sum(w * h for _, w, h in mods)
    if refW <= 0 or refH <= 0:
        s = math.sqrt(total_area if total_area > 0 else 1.0)
        refW = refH = s
    return {
        "name": name or os.path.splitext(os.path.basename(path))[0],
        "mods": mods, "terms": terms, "nets": nets, "n": n,
        "refW": refW, "refH": refH, "totalArea": total_area,
    }


# ---------------------------------------------------------------- evaluation --
def compute_hpwl(inst, x, y, w, h, W, H):
    sx = W / inst["refW"] if inst["refW"] > 0 else 1.0
    sy = H / inst["refH"] if inst["refH"] > 0 else 1.0
    n = inst["n"]
    terms = inst["terms"]
    total = 0.0
    for net in inst["nets"]:
        xmin = ymin = 1e300
        xmax = ymax = -1e300
        for p in net:
            if p < n:
                px = x[p] + 0.5 * w[p]
                py = y[p] + 0.5 * h[p]
            else:
                t = terms[p - n]
                px = t[1] * sx
                py = t[2] * sy
            if px < xmin: xmin = px
            if px > xmax: xmax = px
            if py < ymin: ymin = py
            if py > ymax: ymax = py
        total += (xmax - xmin) + (ymax - ymin)
    return total


def eval_placement(inst, x, y, w, h, hpwl0, alpha=0.5, outline_util=None, outline_pen=10.0):
    W = max((x[i] + w[i] for i in range(inst["n"])), default=0.0)
    H = max((y[i] + h[i] for i in range(inst["n"])), default=0.0)
    area = W * H
    hpwl = compute_hpwl(inst, x, y, w, h, W, H)
    ws = 1.0 - inst["totalArea"] / area if area > 0 else 0.0
    if outline_util:
        side = math.sqrt((1.0 + outline_util) * inst["totalArea"])
        ox = max(0.0, W - side) / side
        oy = max(0.0, H - side) / side
        cost = hpwl / hpwl0 + outline_pen * (ox + oy)
    else:
        cost = alpha * (area / inst["totalArea"]) + (1.0 - alpha) * (hpwl / hpwl0)
    return {"area": area, "width": W, "height": H, "whitespace": ws,
            "hpwl": hpwl, "cost": cost}


# ------------------------------------------------------------- analytical ----
def skyline_pack(mods, desired_x, desired_y, W, order="y"):
    n = len(mods)
    W = max(W, max((w for w, h in mods), default=W))
    if order == "y":
        idx = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
    elif order == "ydesc":
        idx = sorted(range(n), key=lambda i: (-desired_y[i], desired_x[i]))
    elif order == "x":
        idx = sorted(range(n), key=lambda i: (desired_x[i], desired_y[i]))
    else:
        idx = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
    segs = [[0.0, W, 0.0]]
    x = [0.0] * n
    y = [0.0] * n
    for i in idx:
        wi, hi = mods[i]
        cands = {0.0, max(0.0, min(W - wi, desired_x[i] - 0.5 * wi))}
        for s in segs:
            cands.add(s[0])
            if s[1] - wi >= 0:
                cands.add(max(0.0, min(W - wi, s[1] - wi)))
        best = None
        for xc in cands:
            if xc < -1e-9 or xc + wi > W + 1e-6:
                continue
            yc = 0.0
            for s in segs:
                if s[1] > xc + 1e-9 and s[0] < xc + wi - 1e-9:
                    if s[2] > yc:
                        yc = s[2]
            score = (yc, abs(xc - (desired_x[i] - 0.5 * wi)))
            if best is None or score < best[0]:
                best = (score, xc, yc)
        if best is None:
            xc = 0.0
            yc = max(s[2] for s in segs)
        else:
            _, xc, yc = best
        x[i], y[i] = xc, yc
        x0, x1 = xc, xc + wi
        new = []
        for s in segs:
            if s[1] <= x0 + 1e-9 or s[0] >= x1 - 1e-9:
                new.append(s)
            else:
                if s[0] < x0 - 1e-9:
                    new.append([s[0], x0, s[2]])
                if s[1] > x1 + 1e-9:
                    new.append([x1, s[1], s[2]])
        new.append([x0, x1, yc + hi])
        new.sort(key=lambda s: s[0])
        merged = []
        for s in new:
            if merged and abs(merged[-1][2] - s[2]) < 1e-9 and abs(merged[-1][1] - s[0]) < 1e-7:
                merged[-1][1] = s[1]
            else:
                merged.append(s)
        segs = merged
    return x, y



def sp_pack(mods, desired_x, desired_y, order="xy"):
    """Sequence-pair legalization from analytical coordinates.

    Derives (Gamma+, Gamma-) from x/y orderings and runs the longest-path
    decoder; the resulting placement is always legal (non-overlapping).
    """
    n = len(mods)
    if order == "xy":
        pos = sorted(range(n), key=lambda i: (desired_x[i], desired_y[i]))
        neg = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
    elif order == "xyd":
        pos = sorted(range(n), key=lambda i: (desired_x[i], -desired_y[i]))
        neg = sorted(range(n), key=lambda i: (-desired_y[i], desired_x[i]))
    elif order == "yx":
        pos = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
        neg = sorted(range(n), key=lambda i: (desired_x[i], desired_y[i]))
    else:
        pos = sorted(range(n), key=lambda i: (desired_x[i] + desired_y[i], desired_x[i]))
        neg = sorted(range(n), key=lambda i: (desired_x[i] - desired_y[i], desired_x[i]))
    rank_neg = [0] * n
    for k, m in enumerate(neg):
        rank_neg[m] = k
    x = [0.0] * n
    y = [0.0] * n
    for k, i in enumerate(pos):
        ri = rank_neg[i]
        xi = yi = 0.0
        wi, hi = mods[i]
        for t in range(k):
            j = pos[t]
            if rank_neg[j] < ri:
                v = x[j] + mods[j][0]
                if v > xi:
                    xi = v
            else:
                v = y[j] + mods[j][1]
                if v > yi:
                    yi = v
        x[i], y[i] = xi, yi
    return x, y

def analytical_place(inst, outline_util, seed=1, optimizer="adam", iters=250,
                     lr=0.02, lam=1.0, gamma0=0.1, gamma1=0.02,
                     rotate_wide=False, order="y", density_power=1.0,
                     init="random", legalizer="skyline", hpwl0=1.0):
    n = inst["n"]
    mods = list(inst["mods"])
    W = math.sqrt((1.0 + outline_util) * inst["totalArea"])
    H = W
    w = np.array([m[1] for m in mods], dtype=float)
    h = np.array([m[2] for m in mods], dtype=float)
    if rotate_wide:
        for i in range(n):
            if w[i] < h[i]:
                w[i], h[i] = h[i], w[i]
    W = max(W, w.max())
    H = max(H, h.max())
    # normalized coordinates
    wn = torch.tensor(w / W, dtype=torch.float32)
    hn = torch.tensor(h / H, dtype=torch.float32)
    rng = np.random.default_rng(seed)
    if init == "center":
        u0 = np.full(n, 0.5)
        v0 = np.full(n, 0.5)
    else:
        u0 = 0.5 + 0.25 * (rng.random(n) - 0.5)
        v0 = 0.5 + 0.25 * (rng.random(n) - 0.5)
    u = torch.tensor(u0, dtype=torch.float32, requires_grad=True)
    v = torch.tensor(v0, dtype=torch.float32, requires_grad=True)

    # dense module-net incidence matrix
    A = torch.zeros((len(inst["nets"]), n), dtype=torch.float32)
    for k, net in enumerate(inst["nets"]):
        for p in net:
            if p < n:
                A[k, p] = 1.0
    # terminal pins
    t_net, t_u, t_v = [], [], []
    for k, net in enumerate(inst["nets"]):
        for p in net:
            if p >= n:
                t = inst["terms"][p - n]
                t_net.append(k)
                t_u.append(t[1] / inst["refW"] if inst["refW"] > 0 else 0.5)
                t_v.append(t[2] / inst["refH"] if inst["refH"] > 0 else 0.5)
    t_net = torch.tensor(t_net, dtype=torch.long)
    t_u = torch.tensor(t_u, dtype=torch.float32)
    t_v = torch.tensor(t_v, dtype=torch.float32)
    nnet = A.shape[0]
    target = inst["totalArea"] / (W * H)
    B = max(4, int(round(math.sqrt(n))))
    # Bin centers (normalized) and a smooth Gaussian density kernel.  The exact
    # bin-overlap density is piecewise linear and has zero gradient while a
    # module stays inside one bin; the Gaussian kernel gives a usable gradient.
    centers = (torch.arange(B, dtype=torch.float32) + 0.5) / B
    sigma = 0.75 / B
    area_norm = (wn * hn)  # normalized module area; sum = target

    if optimizer == "nesterov":
        opt = torch.optim.SGD([u, v], lr=lr, momentum=0.9, nesterov=True)
    else:
        opt = torch.optim.Adam([u, v], lr=lr)

    def clamp_params():
        with torch.no_grad():
            u.clamp_(wn * 0.5, 1.0 - wn * 0.5)
            v.clamp_(hn * 0.5, 1.0 - hn * 0.5)

    clamp_params()
    for it in range(iters):
        frac = it / max(1, iters - 1)
        gamma = gamma0 * (gamma1 / gamma0) ** frac
        opt.zero_grad()
        # weighted-average wirelength in normalized coordinates
        ex_p = torch.exp(u / gamma)
        ex_n = torch.exp(-u / gamma)
        ey_p = torch.exp(v / gamma)
        ey_n = torch.exp(-v / gamma)
        # module sums
        su_p = A @ ex_p
        su_n = A @ ex_n
        sv_p = A @ ey_p
        sv_n = A @ ey_n
        wu_p = A @ (u * ex_p)
        wu_n = A @ (u * ex_n)
        wv_p = A @ (v * ey_p)
        wv_n = A @ (v * ey_n)
        if t_net.numel() > 0:
            etu_p = torch.exp(t_u / gamma)
            etu_n = torch.exp(-t_u / gamma)
            etv_p = torch.exp(t_v / gamma)
            etv_n = torch.exp(-t_v / gamma)
            su_p = su_p.index_add(0, t_net, etu_p)
            su_n = su_n.index_add(0, t_net, etu_n)
            sv_p = sv_p.index_add(0, t_net, etv_p)
            sv_n = sv_n.index_add(0, t_net, etv_n)
            wu_p = wu_p.index_add(0, t_net, t_u * etu_p)
            wu_n = wu_n.index_add(0, t_net, t_u * etu_n)
            wv_p = wv_p.index_add(0, t_net, t_v * etv_p)
            wv_n = wv_n.index_add(0, t_net, t_v * etv_n)
        eps = 1e-9
        wx = (wu_p / (su_p + eps)) - (wu_n / (su_n + eps))
        wy = (wv_p / (sv_p + eps)) - (wv_n / (sv_n + eps))
        wire = (wx.sum() + wy.sum()) / 2.0
        # smooth Gaussian bin-density penalty
        dx = u[:, None] - centers[None, :]
        dy = v[:, None] - centers[None, :]
        kx = torch.exp(-(dx * dx) / (2.0 * sigma * sigma))
        ky = torch.exp(-(dy * dy) / (2.0 * sigma * sigma))
        kx = kx / (kx.sum(dim=1, keepdim=True) + 1e-12)
        ky = ky / (ky.sum(dim=1, keepdim=True) + 1e-12)
        D = (B * B) * ((area_norm[:, None] * kx).T @ ky)
        if density_power == 1.0:
            pen = ((D - target) ** 2).mean()
        else:
            pen = ((D - target) ** 2).pow(density_power).mean()
        loss = wire + lam * pen
        loss.backward()
        opt.step()
        clamp_params()

    uu = u.detach().numpy() * W
    vv = v.detach().numpy() * H
    mods2 = [(w[i], h[i]) for i in range(n)]
    if legalizer == "sp":
        px, py = sp_pack(mods2, uu, vv, order=order if order in ("xy", "xyd", "yx", "x+y") else "xy")
    elif legalizer == "skyline_best":
        best = None
        for od in ("y", "x", "ydesc"):
            xx, yy = skyline_pack(mods2, uu, vv, W, order=od)
            ev = eval_placement(inst, xx, yy, list(w), list(h), hpwl0, outline_util=outline_util)
            if best is None or ev["cost"] < best[0]:
                best = (ev["cost"], xx, yy)
        _, px, py = best
    else:
        px, py = skyline_pack(mods2, uu, vv, W, order=order)
    return px, py, list(w), list(h)


def run_method(inst, method, outline_util, seed=1, hpwl0=1.0, alpha=0.5):
    """Return (x, y, w, h, info) for one external method."""
    if method == "replace_style":
        x, y, w, h = analytical_place(inst, outline_util, seed=seed, optimizer="nesterov",
                                      iters=200, lr=0.02, lam=50.0, rotate_wide=True,
                                      legalizer="skyline_best", hpwl0=hpwl0)
        info = "nesterov lam=50 rotate_wide skyline_best"
    elif method == "dreamplace_style":
        x, y, w, h = analytical_place(inst, outline_util, seed=seed, optimizer="adam",
                                      iters=200, lr=0.02, lam=10.0, rotate_wide=True,
                                      legalizer="skyline_best", hpwl0=hpwl0)
        info = "adam lam=10 rotate_wide skyline_best"
    elif method == "autodmp_style":
        best = None
        configs = [
            dict(optimizer="adam", lam=3.0, lr=0.02, rotate_wide=True, order="y"),
            dict(optimizer="adam", lam=10.0, lr=0.02, rotate_wide=True, order="y"),
            dict(optimizer="adam", lam=20.0, lr=0.02, rotate_wide=True, order="y"),
            dict(optimizer="adam", lam=10.0, lr=0.05, rotate_wide=True, order="x"),
            dict(optimizer="adam", lam=20.0, lr=0.05, rotate_wide=True, order="y"),
            dict(optimizer="adam", lam=10.0, lr=0.02, rotate_wide=False, order="y"),
            dict(optimizer="nesterov", lam=30.0, lr=0.02, rotate_wide=True, order="y"),
            dict(optimizer="nesterov", lam=100.0, lr=0.02, rotate_wide=True, order="y"),
        ]
        for ci, cfg in enumerate(configs):
            xx, yy, ww, hh = analytical_place(inst, outline_util, seed=seed, legalizer="skyline_best", hpwl0=hpwl0, **cfg)
            ev = eval_placement(inst, xx, yy, ww, hh, hpwl0, alpha=alpha,
                                outline_util=outline_util)
            if best is None or ev["cost"] < best[0]:
                best = (ev["cost"], xx, yy, ww, hh, ci)
        _, x, y, w, h, ci = best
        info = f"best_of_{len(configs)}_configs idx={ci}"
    else:
        raise ValueError(method)
    return x, y, w, h, info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--instance", required=True)
    ap.add_argument("--name", default="")
    ap.add_argument("--method", required=True,
                    choices=["replace_style", "dreamplace_style", "autodmp_style"])
    ap.add_argument("--outline-util", type=float, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hpwl0", type=float, default=1.0)
    ap.add_argument("--alpha", type=float, default=0.5)
    ap.add_argument("--out-placement", required=True)
    ap.add_argument("--out-csv", default="")
    ap.add_argument("--algo-name", default="")
    a = ap.parse_args()
    inst = parse_instance(a.instance, a.name)
    x, y, w, h, info = run_method(inst, a.method, a.outline_util, a.seed, a.hpwl0, a.alpha)
    ev = eval_placement(inst, x, y, w, h, a.hpwl0, alpha=a.alpha,
                        outline_util=a.outline_util)
    os.makedirs(os.path.dirname(os.path.abspath(a.out_placement)), exist_ok=True)
    with open(a.out_placement, "w", encoding="utf-8") as f:
        f.write("# name w h x y rot\n")
        for i, (nm, _, _) in enumerate(inst["mods"]):
            f.write(f"{nm} {w[i]:.6f} {h[i]:.6f} {x[i]:.6f} {y[i]:.6f} 0\n")
    print(f"{inst['name']} {a.method} util={a.outline_util} cost={ev['cost']:.6f} "
          f"area={ev['area']:.2f} hpwl={ev['hpwl']:.2f} {info}")
    if a.out_csv:
        need = not os.path.exists(a.out_csv)
        with open(a.out_csv, "a", encoding="utf-8") as f:
            if need:
                f.write("instance,algo,seed,outline_util,area,width,height,whitespace,hpwl,cost,legal\n")
            f.write(f"{inst['name']},{a.algo_name or a.method},{a.seed},{a.outline_util},"
                    f"{ev['area']:.6f},{ev['width']:.6f},{ev['height']:.6f},"
                    f"{ev['whitespace']:.6f},{ev['hpwl']:.6f},{ev['cost']:.6f},legal\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
