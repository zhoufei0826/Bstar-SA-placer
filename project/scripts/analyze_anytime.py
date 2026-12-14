#!/usr/bin/env python3
"""Anytime (convergence-speed) analysis from per-run best-cost traces.

Each variant lives in its own directory under results/raw/anytime_traces/.
For every run we read (evals, best_cost) and evaluate the best cost at a grid
of budget fractions.  From that we report

  * the mean best cost at each checkpoint,
  * the area under the anytime curve (AUC, lower is better),
  * the paired win rate against a reference variant at each checkpoint,
  * the budget fraction needed to reach the reference's final cost
    (time-to-target; 1.0 means "never reached").

Usage:
  python scripts/analyze_anytime.py --variants static adaptive adapt_c1 \
      --ref static --trace-root results/raw/anytime_traces
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "summary")
NAME_RE = re.compile(r"^(.*)_(baseline|static|adaptive|eps0)_s(\d+)\.csv$")


def load_trace(path: str):
    df = pd.read_csv(path)
    if df.empty:
        return None
    ev = df["evals"].to_numpy(dtype=float)
    best = df["best_cost"].to_numpy(dtype=float)
    if ev[-1] <= 0:
        return None
    return ev / ev[-1], best


def checkpoint(fr, best, fractions):
    # best cost achieved by the last trace point at or before each fraction
    idx = np.searchsorted(fr, fractions, side="right") - 1
    idx = np.clip(idx, 0, len(best) - 1)
    return best[idx]


def collect(root: str, variant: str, fractions):
    """Return {(instance, seed): (checkpoints, final, full_fr, full_best)}."""
    out = {}
    for path in glob.glob(os.path.join(root, variant, "*.csv")):
        m = NAME_RE.match(os.path.basename(path))
        if not m:
            continue
        inst, _algo, seed = m.group(1), m.group(2), int(m.group(3))
        tr = load_trace(path)
        if tr is None:
            continue
        fr, best = tr
        out[(inst, seed)] = (checkpoint(fr, best, fractions), best[-1], fr, best)
    return out


def time_to_target(fr, best, target):
    hit = np.nonzero(best <= target + 1e-12)[0]
    if len(hit) == 0:
        return 1.0
    return float(fr[hit[0]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", required=True)
    ap.add_argument("--ref", default="static")
    ap.add_argument("--trace-root", default="results/raw/anytime_traces")
    ap.add_argument("--step", type=float, default=0.01)
    ap.add_argument("--out-prefix", default="anytime")
    a = ap.parse_args()

    root = os.path.join(ROOT, a.trace_root)
    fractions = np.round(np.arange(a.step, 1.0 + 1e-9, a.step), 6)
    data = {v: collect(root, v, fractions) for v in a.variants}
    if a.ref not in data or not data[a.ref]:
        print(f"error: no traces for reference '{a.ref}' under {root}", file=sys.stderr)
        return 1

    instances = sorted({k[0] for k in data[a.ref]})
    rows = []
    for v in a.variants:
        for inst in instances:
            seeds = sorted(s for (i, s) in data[v] if i == inst)
            if not seeds:
                continue
            cps = np.array([data[v][(inst, s)][0] for s in seeds])
            finals = np.array([data[v][(inst, s)][1] for s in seeds])
            auc = cps.mean(axis=0).mean()
            rows.append({
                "variant": v, "instance": inst, "n_seeds": len(seeds),
                "auc": auc, "final_mean": finals.mean(),
                "final_std": finals.std(ddof=1) if len(finals) > 1 else 0.0,
                **{f"f{int(round(f*100)):03d}": cps[:, k].mean()
                   for k, f in enumerate(fractions)},
            })
    df = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    df.to_csv(os.path.join(OUT, f"{a.out_prefix}_checkpoints.csv"), index=False)

    # ---- comparisons against the reference ----
    comp = []
    for v in a.variants:
        if v == a.ref:
            continue
        for inst in instances:
            seeds = sorted(set(s for (i, s) in data[v] if i == inst) &
                           set(s for (i, s) in data[a.ref] if i == inst))
            if not seeds:
                continue
            cv = np.array([data[v][(inst, s)][0] for s in seeds])
            cr = np.array([data[a.ref][(inst, s)][0] for s in seeds])
            fv = np.array([data[v][(inst, s)][1] for s in seeds])
            fr_ = np.array([data[a.ref][(inst, s)][1] for s in seeds])
            auc_v = cv.mean(axis=0).mean()
            auc_r = cr.mean(axis=0).mean()
            wins = (cv < cr - 1e-12).mean(axis=0)
            ttt = np.mean([
                time_to_target(data[v][(inst, s)][2], data[v][(inst, s)][3], fr_[k])
                for k, s in enumerate(seeds)
            ])
            comp.append({
                "variant": v, "instance": inst, "n_seeds": len(seeds),
                "auc_diff": auc_v - auc_r,
                "auc_rel_pct": (auc_v - auc_r) / auc_r * 100.0,
                "final_diff": fv.mean() - fr_.mean(),
                "win_rate": float(wins.mean()),
                "time_to_target": float(ttt),
            })
    cdf = pd.DataFrame(comp)
    cdf.to_csv(os.path.join(OUT, f"{a.out_prefix}_vs_{a.ref}.csv"), index=False)

    # ---- markdown summary ----
    lines = [f"# Anytime convergence metrics (reference: {a.ref})\n",
             f"Checkpoints every {a.step*100:.0f}% of the evaluation budget. "
             "AUC is the mean best cost over the checkpoints (lower is better); "
             "time-to-target is the budget fraction needed to reach the "
             "reference's final cost (1.0 = never).\n"]
    for v in a.variants:
        if v == a.ref:
            continue
        sub = cdf[cdf["variant"] == v]
        if sub.empty:
            continue
        lines.append(f"\n## {v}\n")
        lines.append("| instance | AUC diff | AUC rel. % | final diff | win rate | time-to-target |")
        lines.append("|---|---|---|---|---|---|")
        for _, r in sub.iterrows():
            lines.append(f"| {r.instance} | {r.auc_diff:+.5f} | {r.auc_rel_pct:+.2f}% | "
                         f"{r.final_diff:+.5f} | {r.win_rate*100:.0f}% | "
                         f"{r.time_to_target:.2f} |")
        lines.append(f"| **overall** | {sub.auc_diff.mean():+.5f} | "
                     f"{sub.auc_rel_pct.mean():+.2f}% | {sub.final_diff.mean():+.5f} | "
                     f"{sub.win_rate.mean()*100:.0f}% | {sub.time_to_target.mean():.2f} |")
    with open(os.path.join(OUT, f"{a.out_prefix}_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"traces: {root}")
    print(f"wrote {a.out_prefix}_checkpoints.csv, {a.out_prefix}_vs_{a.ref}.csv, "
          f"{a.out_prefix}_table.md -> {OUT}")
    if not cdf.empty:
        for v in cdf["variant"].unique():
            sub = cdf[cdf["variant"] == v]
            print(f"  {v:<22s} AUC {sub.auc_rel_pct.mean():+6.2f}%  "
                  f"final {sub.final_diff.mean():+.5f}  "
                  f"win {sub.win_rate.mean()*100:5.1f}%  "
                  f"ttt {sub.time_to_target.mean():.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
