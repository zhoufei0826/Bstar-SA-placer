#!/usr/bin/env python3
"""Time-quality / eval-to-target and refresh-interval overhead analysis for Route B.

Outputs results/route_b/p1_gaps/time_quality/TIME_QUALITY.md, CSVs and PNG.
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "route_b", "p1_gaps")
OUT = os.path.join(BASE, "time_quality")
MODERN = ["ariane", "blackparrot", "mempool", "nvdla"]
METHODS = ["static_swap", "learn_insert", "learn_swap", "random_insert"]


def load_modern_curves():
    curves = {}
    for m in METHODS:
        d = os.path.join(ROOT, "results", "modern", "route_b", "traces", m, "b100")
        if not os.path.isdir(d):
            continue
        acc = []
        for inst in MODERN:
            for seed in range(1, 21):
                p = os.path.join(d, f"{inst}_s{seed}.csv")
                if not os.path.exists(p):
                    continue
                t = pd.read_csv(p)
                ev = t["post_evals"].values.astype(float)
                c = t["cost"].values.astype(float)
                if len(ev) < 2 or ev[-1] <= 0:
                    continue
                grid = np.linspace(0, 1, 51)
                cg = np.interp(grid * ev[-1], ev, c)
                acc.append(cg)
        if acc:
            curves[m] = np.mean(np.asarray(acc), axis=0)
    return curves


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    lines = ["# Route B time-quality / overhead analysis\n"]
    # ---- wall-clock table on modern 20-seed results ----
    rows = []
    for m in METHODS:
        p = os.path.join(ROOT, "results", "modern", "route_b", f"{m}.csv")
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p)
        rows.append({"method": m, "n": len(d), "cost": d.cost.mean(),
                     "time_s": d.time_ms.mean() / 1000.0,
                     "time_rel_static": d.time_ms.mean() /
                     pd.read_csv(os.path.join(ROOT, "results", "modern", "route_b",
                                              "static_swap.csv")).time_ms.mean()})
    wall = pd.DataFrame(rows)
    wall.to_csv(os.path.join(OUT, "modern_walltime.csv"), index=False)
    lines += ["## Modern designs: wall-clock vs quality (20 seeds, 1.0E)\n",
              "| method | mean cost | mean time (s) | time / static |",
              "|---|---:|---:|---:|"]
    for _, r in wall.iterrows():
        lines.append(f"| {r.method} | {r.cost:.6f} | {r.time_s:.1f} | {r.time_rel_static:.2f}x |")
    lines.append("")

    # ---- post-compaction quality curves ----
    curves = load_modern_curves()
    if curves:
        fig, ax = plt.subplots(figsize=(6.4, 4.2))
        for m, c in curves.items():
            ax.plot(np.linspace(0, 100, len(c)), c, label=m, lw=1.6)
        ax.set_xlabel("post-compaction budget used (%)")
        ax.set_ylabel("mean cost")
        ax.set_title("Route B quality vs post-compaction budget (modern, 20 seeds)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "time_quality_modern.png"), dpi=150)
        plt.close(fig)
        grid = pd.DataFrame({"frac": np.linspace(0, 1, 51)})
        for m, c in curves.items():
            grid[m] = c
        grid.to_csv(os.path.join(OUT, "time_quality_modern_curves.csv"), index=False)
        lines += ["## Post-compaction quality curves\n",
                  "![time-quality](time_quality_modern.png)\n",
                  "Curves average the 4 modern designs × 20 seeds; x is fraction of the "
                  "post-compaction evaluation budget (0.4E).\n"]

    # ---- eval-to-target on modern traces ----
    etr = []
    for inst in MODERN:
        for seed in range(1, 21):
            ps = os.path.join(ROOT, "results", "modern", "route_b", "traces",
                              "static_swap", "b100", f"{inst}_s{seed}.csv")
            pl = os.path.join(ROOT, "results", "modern", "route_b", "traces",
                              "learn_insert", "b100", f"{inst}_s{seed}.csv")
            if not (os.path.exists(ps) and os.path.exists(pl)):
                continue
            ts = pd.read_csv(ps); tl = pd.read_csv(pl)
            target = ts.cost.values[-1]
            hit = np.where(tl.cost.values <= target + 1e-12)[0]
            hit_s = np.where(ts.cost.values <= target + 1e-12)[0]
            if len(hit) == 0 or len(hit_s) == 0:
                etr.append({"instance": inst, "seed": seed, "reached": 0,
                            "speedup": np.nan})
                continue
            t_l = tl.post_evals.values[hit[0]]
            t_s = ts.post_evals.values[hit_s[0]]
            etr.append({"instance": inst, "seed": seed, "reached": 1,
                        "speedup": t_s / max(1.0, t_l)})
    if etr:
        edf = pd.DataFrame(etr)
        edf.to_csv(os.path.join(OUT, "modern_eval_to_target.csv"), index=False)
        lines += ["## Eval-to-target on modern traces (20 seeds)\n",
                  f"- reached static final cost: {edf.reached.mean()*100:.0f}%",
                  f"- mean speedup among reached: {edf.loc[edf.reached==1,'speedup'].mean():.2f}x",
                  ""]

    # ---- refresh sensitivity ----
    for tag, folder in [("n200/n300 (4 seeds)", "refresh_small"),
                        ("modern (4 designs x 3 seeds)", "refresh_modern")]:
        d = os.path.join(BASE, folder)
        if not os.path.isdir(d):
            continue
        rows = []
        for p in sorted(glob.glob(os.path.join(d, "*.csv"))):
            df = pd.read_csv(p)
            name = os.path.basename(p)[:-4]
            r = int(name.replace("refresh", ""))
            rows.append({"refresh": r, "n": len(df), "cost": df.cost.mean(),
                         "time_s": df.time_ms.mean() / 1000.0})
        if not rows:
            continue
        rdf = pd.DataFrame(rows).sort_values("refresh")
        base_t = rdf.loc[rdf.refresh == 1, "time_s"].iloc[0]
        base_c = rdf.loc[rdf.refresh == 1, "cost"].iloc[0]
        rdf["time_rel_r1"] = rdf.time_s / base_t
        rdf["delta_cost"] = rdf.cost - base_c
        rdf.to_csv(os.path.join(OUT, f"refresh_{folder}.csv"), index=False)
        lines += [f"## Refresh-interval sensitivity: {tag}\n",
                  "| refresh_min | cost | delta vs refresh=1 | time (s) | time vs refresh=1 |",
                  "|---:|---:|---:|---:|---:|"]
        for _, r in rdf.iterrows():
            lines.append(f"| {int(r.refresh)} | {r.cost:.6f} | {r.delta_cost:+.6f} | "
                         f"{r.time_s:.1f} | {r.time_rel_r1:.2f}x |")
        lines.append("")

    text = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "TIME_QUALITY.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
