#!/usr/bin/env python3
"""Aggregate the modern-design benchmark results (results/modern/*.csv).

Writes tables and figures to results/modern/summary/:
    modern_summary.csv
    modern_table.md
    modern_paired_vs_static_ref.csv
    modern_paired_vs_static_swap.csv
    modern_friedman.csv
    modern_boxplot.png
    modern_cost_bar.png
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import friedmanchisquare, rankdata, studentized_range, wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "modern")
OUT = os.path.join(RAW, "summary")
INST = ["ariane", "blackparrot", "mempool", "nvdla"]
METHODS = ["baseline", "static_ref", "adaptive_official", "adaptive_best2", "eps0",
           "static_post", "static_swap", "hybrid_swap", "parquet", "sp"]
LABEL = {
    "baseline": "Baseline SA",
    "static_ref": "Static-tuned SA",
    "adaptive_official": "Adaptive (official)",
    "adaptive_best2": "Adaptive best2",
    "eps0": "Ablation (eps=0)",
    "static_post": "Static + insertion comp.",
    "static_swap": "Static + swap comp.",
    "hybrid_swap": "Hybrid + swap comp.",
    "parquet": "Parquet-style fast-SA",
    "sp": "Sequence-Pair SA",
}


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * float(p[idx]))
        val = max(val, prev)
        adj[idx] = val
        prev = val
    return adj


def wilcoxon_p(d):
    d = np.asarray(d, dtype=float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)
    except Exception:
        return 1.0


def paired(df, a, b):
    rows = []
    rel_all = []
    for inst in INST:
        sub = df[df["instance"] == inst]
        xa = sub[sub["method"] == a].set_index("seed")["cost"]
        xb = sub[sub["method"] == b].set_index("seed")["cost"]
        common = sorted(set(xa.index) & set(xb.index))
        if len(common) < 3:
            continue
        va = xa.loc[common].to_numpy(float)
        vb = xb.loc[common].to_numpy(float)
        d = va - vb
        rel = d / np.maximum(np.abs(vb), 1e-12)
        rel_all.extend(rel.tolist())
        rows.append({"instance": inst, "n": len(common), "mean_diff": float(np.mean(d)),
                     "median_rel": float(np.median(rel)), "wins": int((d < 0).sum()),
                     "losses": int((d > 0).sum()), "p": wilcoxon_p(d)})
    per = pd.DataFrame(rows)
    if per.empty:
        return per, {}
    per["p_holm"] = holm(per["p"].to_numpy())
    per["significant"] = per["p_holm"] < 0.05
    rel_all = np.asarray(rel_all, float)
    return per, {
        "mean_diff": float(per["mean_diff"].mean()),
        "median_rel": float(np.median(rel_all)),
        "wins": int((rel_all < 0).sum()),
        "losses": int((rel_all > 0).sum()),
        "global_p": wilcoxon_p(rel_all),
        "sig_instances_holm": int(per["significant"].sum()),
        "n_instances": len(per),
    }


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for p in sorted(glob.glob(os.path.join(RAW, "*.csv"))):
        name = os.path.splitext(os.path.basename(p))[0]
        if name not in METHODS:
            continue
        d = pd.read_csv(p)
        d["method"] = name
        frames.append(d)
    if not frames:
        print("no modern results found")
        return 1
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "hpwl", "area", "seed", "time_ms"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    methods = [m for m in METHODS if m in set(df["method"])]

    # complete cells check
    counts = df.groupby(["method", "instance"], observed=True).size().unstack()
    full = [m for m in methods if m in counts.index and counts.shape[1] == len(INST)
            and (counts.loc[m] == counts.loc[m].iloc[0]).all()]
    methods = full
    df = df[df["method"].isin(methods)]

    agg = df.groupby(["method", "instance"], observed=True).agg(
        n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean"),
        time_mean=("time_ms", "mean"),
    ).reset_index()
    agg.to_csv(os.path.join(OUT, "modern_summary.csv"), index=False)

    # paired comparisons
    for ref in ("static_ref", "static_swap"):
        if ref not in methods:
            continue
        rows, sums = [], []
        for m in methods:
            if m == ref:
                continue
            per, s = paired(df, m, ref)
            per["method"] = m
            per["ref"] = ref
            rows.append(per)
            sums.append({"method": m, "ref": ref, **s})
        if rows:
            pd.concat(rows, ignore_index=True).to_csv(
                os.path.join(OUT, f"modern_paired_vs_{ref}.csv"), index=False)
            pd.DataFrame(sums).to_csv(
                os.path.join(OUT, f"modern_paired_summary_vs_{ref}.csv"), index=False)

    # Friedman / Nemenyi
    mat = []
    used_inst = []
    for inst in INST:
        vals = []
        ok = True
        for m in methods:
            s = df[(df["instance"] == inst) & (df["method"] == m)]["cost"]
            if len(s) == 0:
                ok = False
                break
            vals.append(s.mean())
        if ok:
            mat.append(vals)
            used_inst.append(inst)
    mat = np.asarray(mat, float).T if mat else np.empty((0, 0))
    fr = None
    info = {}
    if mat.size and mat.shape[1] >= 2:
        stat, p = friedmanchisquare(*[mat[i, :] for i in range(mat.shape[0])])
        ranks = np.zeros_like(mat)
        for j in range(mat.shape[1]):
            ranks[:, j] = rankdata(mat[:, j])
        mean_ranks = ranks.mean(axis=1)
        k, n = mat.shape
        q = studentized_range.ppf(0.95, k, np.inf) / np.sqrt(2)
        cd = float(q * np.sqrt(k * (k + 1) / (6.0 * n)))
        fr = pd.DataFrame({"method": methods, "mean_rank": mean_ranks,
                           "mean_cost": mat.mean(axis=1)}).sort_values("mean_rank").reset_index(drop=True)
        fr.to_csv(os.path.join(OUT, "modern_friedman.csv"), index=False)
        info = {"chi2": float(stat), "p": float(p), "cd": cd, "k": k, "n": n}

    # markdown table
    lines = ["# Modern-design benchmark results (Ariane, BlackParrot, MemPool, NVDLA)\n",
             f"- instances: {', '.join(INST)}; seeds per cell: "
             f"{int(df.groupby(['method','instance']).size().max())}\n"]
    lines.append("## Per-instance mean cost\n")
    lines.append("| method | " + " | ".join(INST) + " | overall | ws (%) | HPWL | time (s) |")
    lines.append("|---|" + "---|" * (len(INST) + 4))
    order = agg.groupby("method")["cost_mean"].mean().sort_values().index.tolist()
    for m in order:
        sub = agg[agg["method"] == m]
        cells = []
        for inst in INST:
            r = sub[sub["instance"] == inst]
            cells.append(f"{r.cost_mean.iloc[0]:.4f}" if len(r) else "-")
        lines.append(f"| {LABEL.get(m, m)} | " + " | ".join(cells) +
                     f" | {sub.cost_mean.mean():.4f} | {sub.ws_mean.mean():.2f} | "
                     f"{sub.hpwl_mean.mean():.0f} | {sub.time_mean.mean()/1000:.1f} |")
    if fr is not None:
        lines.append(f"\n## Friedman / Nemenyi\n\n- chi2={info['chi2']:.3f}, "
                     f"p={info['p']:.3e}, CD={info['cd']:.3f} (k={info['k']}, N={info['n']})\n")
        lines.append("| rank | method | mean rank | mean cost |")
        lines.append("|---:|---|---:|---:|")
        for i, r in fr.iterrows():
            lines.append(f"| {i+1} | {LABEL.get(r.method, r.method)} | "
                         f"{r.mean_rank:.2f} | {r.mean_cost:.4f} |")
    with open(os.path.join(OUT, "modern_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # figures
    try:
        fig, ax = plt.subplots(figsize=(11, 4.5))
        data = [df[df["method"] == m]["cost"].to_numpy() for m in methods]
        ax.boxplot(data, tick_labels=[LABEL.get(m, m) for m in methods], showfliers=False)
        ax.set_ylabel("normalized cost")
        ax.tick_params(axis="x", rotation=55, labelsize=8)
        ax.set_title("Modern-design benchmarks: cost distribution")
        ax.grid(alpha=0.3, axis="y")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "modern_boxplot.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] boxplot:", e)
    try:
        means = agg.groupby("method")["cost_mean"].mean().sort_values()
        fig, ax = plt.subplots(figsize=(8, 3.8))
        ax.bar([LABEL.get(m, m) for m in means.index], means.values)
        ax.set_ylabel("mean cost")
        ax.set_title("Modern-design benchmarks: overall mean cost")
        ax.tick_params(axis="x", rotation=55, labelsize=8)
        ax.grid(alpha=0.3, axis="y")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "modern_cost_bar.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] bar:", e)

    print(f"modern results: {len(df)} rows, methods={len(methods)}")
    for m in order:
        sub = agg[agg["method"] == m]
        print(f"  {LABEL.get(m, m):<28s} {sub.cost_mean.mean():.4f}")
    print(f"tables + figures -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
