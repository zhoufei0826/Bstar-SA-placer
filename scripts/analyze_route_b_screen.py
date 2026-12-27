#!/usr/bin/env python3
"""Ablation of the Route B ranked-compaction settings on n200/n300 (seeds 1-4).

The screening runs live in small result directories without their own baseline;
the `static_swap` reference (same instances and seeds) comes from the 11-instance
main table (results/main11/raw/variants/static_swap.csv).  All runs use
`ranker_model_small.txt` (trained on the 9 small instances, seeds 1-20); n200 and
n300 are unseen instances for that model.

Reads   results/route_b/{hybrid,combo,fam2}/*.csv, results/route_b/main12/{learn_insert.csv,traces/}
Writes  results/route_b/SCREEN_ANALYSIS.md, results/route_b/screen_ablation.csv,
        results/route_b/main12/eval_to_target.csv, results/route_b/main12/ANALYSIS.md
        (the archived in-sample 11-instance x 12-seed table of the legacy model)
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RB = os.path.join(ROOT, "results", "route_b")
INST = ["n200", "n300"]
SEEDS = [1, 2, 3, 4]

# (label, directory, file)
VARIANTS = [
    ("learn insert top100", "hybrid", "ins25_top100"),
    ("learn insert top30 (default)", "hybrid", "ins25"),
    ("random insert top100", "combo", "random_f2"),
    ("guided insert top100", "combo", "guided_f2"),
    ("online insert top100 (linear logistic SGD)", "combo", "online_f2"),
    ("learn f1 (swap only)", "fam2", "hs_f1"),
    ("learn f3 (swap + insert)", "fam2", "hs_f3"),
    ("learn f5 (swap + swap+rotate)", "fam2", "hs_f5"),
    ("learn f7 (swap + insert + swap+rotate)", "fam2", "hs_f7"),
    ("learn swap-only, rankFrac=0.25", "combo", "learn_f1_rf25"),
    ("learn insert top200 (n200 only)", "combo", "top200"),
    ("learn insert top1000 (n200 only)", "combo", "top1000"),
]


def wp(d):
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d).pvalue)
    except Exception:
        return 1.0


def load_runs(sub: str, name: str) -> pd.DataFrame:
    d = pd.read_csv(os.path.join(RB, sub, name + ".csv"))
    d = d[d["instance"].isin(INST) & d["seed"].isin(SEEDS)]
    return d[["instance", "seed", "cost"]].copy()


def main() -> int:
    base = pd.read_csv(os.path.join(ROOT, "results", "main11", "raw", "variants", "static_swap.csv"))
    base = base[base["instance"].isin(INST) & base["seed"].isin(SEEDS)][["instance", "seed", "cost"]]
    lines = ["# Route B screening on n200/n300 (seeds 1-4; `ranker_model_small.txt`, zero-shot by instance)", "",
             f"`static_swap` reference (main table, same seeds): {base['cost'].mean():.6f}", "",
             "| variant | mean cost | delta vs `static_swap` | wins | p |", "|---|---:|---:|---:|---:|"]
    rows = []
    for label, sub, name in VARIANTS:
        p = os.path.join(RB, sub, name + ".csv")
        if not os.path.exists(p):
            continue
        v = load_runs(sub, name)
        m = v.merge(base, on=["instance", "seed"], suffixes=("_v", "_b"))
        d = m["cost_v"] - m["cost_b"]
        lines.append(f"| {label} | {v['cost'].mean():.6f} | {d.mean():+.6f} | {int((d < 0).sum())}/{len(d)} "
                     f"| {wp(d):.3g} |")
        rows.append({"variant": label, "dir": sub, "file": name, "n": len(d),
                     "mean_cost": v["cost"].mean(), "delta": d.mean(),
                     "wins": int((d < 0).sum()), "p": wp(d)})
    lines.append("")
    # rankFrac 0.25 vs 0.50 (identical results => the ranked phase converges inside 25%)
    for a, b, what in [(("hybrid", "ins25"), ("hybrid", "ins50"), "insert-ranked"),
                       (("hybrid", "f3_rf25"), ("hybrid", "f3_rf50"), "f3-ranked")]:
        pa, pb = os.path.join(RB, *a) + ".csv", os.path.join(RB, *b) + ".csv"
        if os.path.exists(pa) and os.path.exists(pb):
            x = pd.read_csv(pa)[["instance", "seed", "cost"]].merge(
                pd.read_csv(pb)[["instance", "seed", "cost"]], on=["instance", "seed"], suffixes=("_25", "_50"))
            same = int((np.abs(x["cost_25"] - x["cost_50"]) < 1e-12).sum())
            lines.append(f"- {what}, rankFrac 0.25 vs 0.50: {same}/{len(x)} runs identical")
    pd.DataFrame(rows).to_csv(os.path.join(RB, "screen_ablation.csv"), index=False)

    # ---- eval-to-target from the post traces of the archived main12 set ----
    tr = os.path.join(RB, "main12", "traces")
    trows = []
    for inst in INST:
        for s in SEEDS:
            fl = os.path.join(tr, f"learn_insert_{inst}_s{s}.csv")
            fs = os.path.join(tr, f"static_trace_{inst}_s{s}.csv")
            if not (os.path.exists(fl) and os.path.exists(fs)):
                continue
            L, S = pd.read_csv(fl), pd.read_csv(fs)
            ev_l, c_l = L["post_evals"].to_numpy(float), L["cost"].to_numpy(float)
            ev_s, c_s = S["post_evals"].to_numpy(float), S["cost"].to_numpy(float)
            target = c_s[-1]
            budget = max(ev_l[-1], ev_s[-1])
            idx = np.where(c_l <= target + 1e-12)[0]
            reach = float(ev_l[idx[0]]) if len(idx) else np.nan
            idx_s = np.where(c_s <= target + 1e-12)[0]
            reach_s = float(ev_s[idx_s[0]]) if len(idx_s) else np.nan
            sa_best = max(c_l[0], c_s[0])
            trap = getattr(np, "trapezoid", np.trapz)

            def auc(ev, c):
                xs = np.concatenate([[0.0], ev, [budget]])
                ys = np.concatenate([[sa_best - c[0]], sa_best - c, [sa_best - c[-1]]])
                return float(trap(ys, xs))
            trows.append({"instance": inst, "seed": s, "static_final": target, "learn_final": c_l[-1],
                          "static_evals_to_target": reach_s, "learn_evals_to_target": reach,
                          "speedup": reach_s / reach if reach else np.nan,
                          "auc_static": auc(ev_s, c_s), "auc_learn": auc(ev_l, c_l)})
    t = pd.DataFrame(trows)
    t.to_csv(os.path.join(RB, "main12", "eval_to_target.csv"), index=False)
    reached = t["speedup"].notna()
    lines += ["", "## Eval-to-target (post traces, n200/n300 seeds 1-4; `learn_insert` = archived main12 runs)", "",
              "| instance | seed | static final | learn final | learn - static | static evals | learn evals to static final | speedup | AUC static | AUC learn |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in t.iterrows():
        lines.append(f"| {r['instance']} | {int(r['seed'])} | {r['static_final']:.6f} | {r['learn_final']:.6f} "
                     f"| {r['learn_final'] - r['static_final']:+.6f} | {r['static_evals_to_target']:.0f} | "
                     f"{'' if np.isnan(r['learn_evals_to_target']) else format(r['learn_evals_to_target'], '.0f')} | "
                     f"{'' if np.isnan(r['speedup']) else format(r['speedup'], '.2f') + 'x'} | "
                     f"{r['auc_static']:.0f} | {r['auc_learn']:.0f} |")
    better = (t["learn_final"] < t["static_final"]).sum()
    lines += ["", f"- learned run ends below the static final cost in {better}/{len(t)} pairs; "
              f"it reaches the static final cost within the post budget in {int(reached.sum())}/{len(t)}",
              f"- mean speedup among reached pairs: {t.loc[reached, 'speedup'].mean():.2f}x" if reached.any() else "",
              f"- mean gain AUC: n200 {t[t['instance'] == 'n200'][['auc_static', 'auc_learn']].mean().round(0).tolist()}, "
              f"n300 {t[t['instance'] == 'n300'][['auc_static', 'auc_learn']].mean().round(0).tolist()} (static, learn)"]
    with open(os.path.join(RB, "SCREEN_ANALYSIS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    # ---- archived main12 table: needs the static_swap baseline next to the runs ----
    tmp = os.path.join(ROOT, "results", "a0fix", "route_b", "main12_base")
    os.makedirs(tmp, exist_ok=True)
    b12 = pd.read_csv(os.path.join(ROOT, "results", "main11", "raw", "variants", "static_swap.csv"))
    b12 = b12[b12["seed"] <= 12]
    b12.to_csv(os.path.join(tmp, "static_swap.csv"), index=False)
    shutil_copy = __import__("shutil").copy2
    shutil_copy(os.path.join(RB, "main12", "learn_insert.csv"), os.path.join(tmp, "learn_insert.csv"))
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "analyze_route_b.py"), "--dir", tmp,
                    "--baseline", "static_swap", "--out", os.path.join(RB, "main12", "ANALYSIS.md")],
                   cwd=ROOT, check=False, stdout=subprocess.DEVNULL)
    print("\nmain12/ANALYSIS.md regenerated (archived in-sample table of the legacy model)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
