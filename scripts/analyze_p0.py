#!/usr/bin/env python3
"""Aggregate and statistically analyze the P0 experiment suite.

Reads (if present):
    results/main11/...                     seeds 1-20 (historical, verified identical)
    results/p0/main30/*.csv                seeds 21-30
    results/p0/sota/*.csv                  parquet, sp (seeds 1-30)
    results/p0/fixed_outline/*.csv         util 0.5-0.8 (seeds 1-30)
    results/fixed_outline/raw/*.csv        util 0.10/0.25 (historical)
    results/p0/alpha/*.csv                 alpha 0/0.25/0.5/0.75/1 (seeds 1-20)
    results/p0/hybrid_ablation/*.csv       7 prior/band/adapt-start configs (seeds 1-30)
    results/p0/compaction_sensitivity/*.csv  post-frac / swap-frac sweep (seeds 1-20)

Writes everything to results/p0/summary/ (CSV, Markdown, PNG) plus P0_REPORT.md.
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
from scipy.stats import friedmanchisquare, rankdata, studentized_range, wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P0 = os.path.join(ROOT, "results", "p0")
OUT = os.path.join(P0, "summary")
MAIN11 = os.path.join(ROOT, "results", "main11")
INST = ["apte", "xerox", "hp", "ami33", "ami49",
        "n10", "n30", "n50", "n100", "n200", "n300"]

MAIN_METHODS = [
    "baseline", "static_ref", "static_post", "static_swap",
    "adaptive_official", "adaptive_best2", "adaptive_composite", "adaptive_restart",
    "adaptive_post", "adaptive_swap", "adaptive_hybrid", "adaptive_hybrid_post",
    "hybrid_swap", "adaptive_hybrid_c1_post", "eps0", "parquet", "sp",
]
LABEL = {
    "baseline": "Baseline SA",
    "static_ref": "Static-tuned SA",
    "static_post": "Static + insertion comp.",
    "static_swap": "Static + swap comp.",
    "adaptive_official": "Adaptive (official)",
    "adaptive_best2": "Adaptive best2",
    "adaptive_composite": "Adaptive + composite",
    "adaptive_restart": "Adaptive + restart",
    "adaptive_post": "Adaptive best2 + ins. comp.",
    "adaptive_swap": "Adaptive best2 + swap comp.",
    "adaptive_hybrid": "Hybrid adaptive",
    "adaptive_hybrid_post": "Hybrid + ins. comp.",
    "hybrid_swap": "Hybrid + swap comp.",
    "adaptive_hybrid_c1_post": "Hybrid + composite + comp.",
    "eps0": "Ablation (eps=0)",
    "parquet": "Parquet-style fast-SA",
    "sp": "Sequence-Pair SA",
}


# ------------------------------------------------------------------ stats ----
def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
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


def paired_stats(df, a, b, metric="cost"):
    """Paired (same instance, same seed) comparison a - b.

    Returns (per_instance_df, summary_dict).
    """
    rows = []
    rel_all = []
    for inst in INST:
        sub = df[df["instance"] == inst]
        xa = sub[sub["method"] == a].set_index("seed")[metric]
        xb = sub[sub["method"] == b].set_index("seed")[metric]
        common = sorted(set(xa.index) & set(xb.index))
        if len(common) < 3:
            continue
        va = xa.loc[common].to_numpy(dtype=float)
        vb = xb.loc[common].to_numpy(dtype=float)
        d = va - vb
        rel = d / np.maximum(np.abs(vb), 1e-12)
        rel_all.extend(rel.tolist())
        rows.append({
            "instance": inst, "n": len(common),
            "mean_diff": float(np.mean(d)),
            "median_rel": float(np.median(rel)),
            "wins": int((d < 0).sum()),
            "losses": int((d > 0).sum()),
            "p": wilcoxon_p(d),
        })
    per = pd.DataFrame(rows)
    if per.empty:
        return per, {"mean_diff": np.nan, "median_rel": np.nan, "wins": 0,
                     "losses": 0, "global_p": 1.0, "sig_instances_holm": 0}
    per["p_holm"] = holm(per["p"].to_numpy())
    per["significant"] = per["p_holm"] < 0.05
    rel_all = np.asarray(rel_all, dtype=float)
    summary = {
        "mean_diff": float(per["mean_diff"].mean()),
        "median_rel": float(np.median(rel_all)),
        "wins": int((rel_all < 0).sum()),
        "losses": int((rel_all > 0).sum()),
        "global_p": wilcoxon_p(rel_all),
        "sig_instances_holm": int(per["significant"].sum()),
        "n_instances": len(per),
    }
    return per, summary


def friedman_nemenyi(df, methods, metric="cost"):
    mat = []
    used_inst = []
    for inst in INST:
        vals = []
        ok = True
        for m in methods:
            s = df[(df["instance"] == inst) & (df["method"] == m)][metric]
            if len(s) == 0:
                ok = False
                break
            vals.append(s.mean())
        if ok:
            mat.append(vals)
            used_inst.append(inst)
    mat = np.asarray(mat, dtype=float).T  # methods x instances
    if mat.shape[1] < 2:
        return None, None, None
    stat, p = friedmanchisquare(*[mat[i, :] for i in range(mat.shape[0])])
    ranks = np.zeros_like(mat)
    for j in range(mat.shape[1]):
        ranks[:, j] = rankdata(mat[:, j])
    mean_ranks = ranks.mean(axis=1)
    k, n = mat.shape
    q = studentized_range.ppf(0.95, k, np.inf) / np.sqrt(2)
    cd = float(q * np.sqrt(k * (k + 1) / (6.0 * n)))
    fr = pd.DataFrame({
        "method": methods, "mean_rank": mean_ranks,
        "mean_cost": mat.mean(axis=1),
    }).sort_values("mean_rank").reset_index(drop=True)
    pairs = []
    for i in range(k):
        for j in range(i + 1, k):
            diff = abs(mean_ranks[i] - mean_ranks[j])
            pairs.append({"method_a": methods[i], "method_b": methods[j],
                          "rank_diff": float(diff), "cd": cd,
                          "significant": bool(diff > cd)})
    return fr, pd.DataFrame(pairs), {"chi2": float(stat), "p": float(p),
                                     "cd": cd, "k": k, "n": n}


# ------------------------------------------------------------ main 30-seed ----
def load_main30():
    frames = []
    runs_path = os.path.join(MAIN11, "raw", "runs.csv")
    if os.path.exists(runs_path):
        runs = pd.read_csv(runs_path)
        amap = {"baseline": "baseline", "static": "static_ref",
                "adaptive": "adaptive_official", "eps0": "eps0"}
        for algo, method in amap.items():
            d = runs[runs["algo"] == algo].copy()
            d["method"] = method
            frames.append(d[d["seed"] <= 20])
    for p in sorted(glob.glob(os.path.join(MAIN11, "raw", "variants", "*.csv"))):
        name = os.path.splitext(os.path.basename(p))[0]
        if name in ("static_ref", "adaptive_official"):
            continue
        d = pd.read_csv(p)
        d["method"] = name
        frames.append(d[d["seed"] <= 20])
    for p in sorted(glob.glob(os.path.join(P0, "main30", "*.csv"))):
        name = os.path.splitext(os.path.basename(p))[0]
        d = pd.read_csv(p)
        d["method"] = name
        frames.append(d[d["seed"] >= 21])
    for name in ("parquet", "sp"):
        p = os.path.join(P0, "sota", name + ".csv")
        if os.path.exists(p):
            d = pd.read_csv(p)
            d["method"] = name
            frames.append(d)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "hpwl", "area", "seed"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    df["instance"] = pd.Categorical(df["instance"], [i for i in INST if i in set(df["instance"])],
                                    ordered=True)
    return df.dropna(subset=["cost", "seed"])


def analyze_main30():
    df = load_main30()
    if df.empty:
        print("[skip] main30: no data")
        return
    methods = [m for m in MAIN_METHODS if m in set(df["method"])]
    # keep only complete cells (30 seeds x 11 instances)
    counts = df.groupby(["method", "instance"], observed=True).size().unstack()
    full = [m for m in methods if m in counts.index and
            counts.shape[1] == len(INST) and (counts.loc[m] == 30).all()]
    partial = [m for m in methods if m not in full]
    if partial:
        print("[main30] incomplete methods (excluded):", partial)
    methods = full
    df = df[df["method"].isin(methods)]

    agg = df.groupby(["method", "instance"], observed=True).agg(
        n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean"),
    ).reset_index()
    agg.to_csv(os.path.join(OUT, "main30_summary.csv"), index=False)

    # paired vs static_ref and static_swap
    for ref in ("static_ref", "static_swap"):
        if ref not in methods:
            continue
        rows, sums = [], []
        for m in methods:
            if m == ref:
                continue
            per, s = paired_stats(df, m, ref)
            per["method"] = m
            per["ref"] = ref
            rows.append(per)
            sums.append({"method": m, "ref": ref, **s})
        if rows:
            pd.concat(rows, ignore_index=True).to_csv(
                os.path.join(OUT, f"main30_paired_vs_{ref}.csv"), index=False)
            pd.DataFrame(sums).to_csv(
                os.path.join(OUT, f"main30_paired_summary_vs_{ref}.csv"), index=False)

    # Friedman / Nemenyi
    fr, pairs, info = friedman_nemenyi(df, methods)
    if fr is not None:
        fr.to_csv(os.path.join(OUT, "main30_friedman.csv"), index=False)
        pairs.to_csv(os.path.join(OUT, "main30_nemenyi_pairs.csv"), index=False)

    # ---- markdown ----
    lines = ["# 30-seed main table (11 instances)\n",
             f"- methods: {len(methods)}, seeds: 30, instances: {len(INST)}\n"]
    lines.append("## Overall mean cost\n")
    lines.append("| method | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs static_swap |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    ref_stats = {}
    for ref in ("static_ref", "static_swap"):
        if ref in methods:
            ref_stats[ref] = {m: paired_stats(df, m, ref)[1]["mean_diff"]
                              for m in methods if m != ref}
    order = agg.groupby("method")["cost_mean"].mean().sort_values().index.tolist()
    for m in order:
        sub = agg[agg["method"] == m]
        d1 = ref_stats.get("static_ref", {}).get(m, 0.0 if m == "static_ref" else np.nan)
        d2 = ref_stats.get("static_swap", {}).get(m, 0.0 if m == "static_swap" else np.nan)
        lines.append(f"| {LABEL.get(m, m)} | {sub.cost_mean.mean():.4f} | "
                     f"{sub.ws_mean.mean():.2f} | {sub.hpwl_mean.mean():.0f} | "
                     f"{d1:+.5f} | {d2:+.5f} |")
    lines.append("\n## Per-instance mean cost (selected)\n")
    sel = [m for m in ["baseline", "static_ref", "static_swap", "hybrid_swap",
                       "adaptive_official", "eps0", "parquet", "sp"] if m in methods]
    lines.append("| instance | " + " | ".join(LABEL.get(m, m) for m in sel) + " |")
    lines.append("|---|" + "---|" * len(sel))
    for inst in INST:
        cells = []
        for m in sel:
            r = agg[(agg["instance"] == inst) & (agg["method"] == m)]
            cells.append(f"{r.cost_mean.iloc[0]:.4f}" if len(r) else "-")
        lines.append(f"| {inst} | " + " | ".join(cells) + " |")
    if fr is not None:
        lines.append(f"\n## Friedman / Nemenyi\n\n- chi2={info['chi2']:.3f}, p={info['p']:.3e}, "
                     f"CD={info['cd']:.3f} (k={info['k']}, N={info['n']})\n")
        lines.append("| rank | method | mean rank | mean cost |")
        lines.append("|---:|---|---:|---:|")
        for i, r in fr.iterrows():
            lines.append(f"| {i+1} | {LABEL.get(r.method, r.method)} | "
                         f"{r.mean_rank:.2f} | {r.mean_cost:.4f} |")
    with open(os.path.join(OUT, "main30_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # ---- boxplot + CD plot ----
    try:
        fig, ax = plt.subplots(figsize=(12, 4.5))
        data = [df[df["method"] == m]["cost"].to_numpy() for m in methods]
        ax.boxplot(data, tick_labels=[LABEL.get(m, m) for m in methods], showfliers=False)
        ax.set_ylabel("normalized cost")
        ax.tick_params(axis="x", rotation=60, labelsize=8)
        ax.set_title("30-seed cost distribution over 11 instances")
        ax.grid(alpha=0.3, axis="y")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "main30_boxplot.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] boxplot:", e)
    if fr is not None:
        try:
            fig, ax = plt.subplots(figsize=(7, 0.45 * len(fr) + 1.5))
            y = np.arange(len(fr))[::-1]
            ax.scatter(fr.mean_rank, y, color="tab:blue")
            for yi, (_, r) in zip(y, fr.iterrows()):
                ax.text(r.mean_rank + 0.15, yi, f"{LABEL.get(r.method, r.method)} ({r.mean_rank:.1f})",
                        va="center", fontsize=8)
            ax.set_yticks([])
            ax.set_xlabel("Friedman mean rank (lower is better)")
            ax.set_title(f"Nemenyi CD={info['cd']:.2f} (k={info['k']}, N={info['n']})")
            ax.grid(alpha=0.3, axis="x")
            fig.tight_layout()
            fig.savefig(os.path.join(OUT, "main30_cd.png"), dpi=150, bbox_inches="tight")
            plt.close(fig)
        except Exception as e:
            print("[warn] cd plot:", e)
    print(f"[ok] main30: {len(methods)} methods, {len(df)} rows")


# -------------------------------------------------------- fixed outline ----
def analyze_fixed_outline():
    frames = []
    # historical 0.10 / 0.25
    for util, path in [(0.10, os.path.join(ROOT, "results", "fixed_outline", "raw",
                                           "fixed_outline_u10_runs.csv")),
                       (0.25, os.path.join(ROOT, "results", "fixed_outline", "raw",
                                           "fixed_outline_u25_runs.csv"))]:
        if os.path.exists(path):
            d = pd.read_csv(path)
            d["util"] = util
            frames.append(d)
    # new 0.5 - 0.8
    for p in sorted(glob.glob(os.path.join(P0, "fixed_outline", "*.csv"))):
        base = os.path.splitext(os.path.basename(p))[0]
        m = base.split("_")[0]
        if not m.startswith("u"):
            continue
        try:
            util = int(m[1:]) / 100.0
        except ValueError:
            continue
        d = pd.read_csv(p)
        d["util"] = util
        frames.append(d)
    if not frames:
        print("[skip] fixed_outline: no data")
        return
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "hpwl", "area", "width", "height", "seed", "util"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["total_area"] = df["area"] * (1.0 - df["whitespace"])
    df["side"] = np.sqrt((1.0 + df["util"]) * df["total_area"])
    eps = 1e-6
    df["feasible"] = (df["width"] <= df["side"] + eps) & (df["height"] <= df["side"] + eps)
    df["overflow"] = (np.maximum(0.0, df["width"] - df["side"]) / df["side"] +
                      np.maximum(0.0, df["height"] - df["side"]) / df["side"])
    df["ws_pct"] = df["whitespace"] * 100.0

    agg = df.groupby(["util", "algo"]).agg(
        n=("seed", "count"), cost_mean=("cost", "mean"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean"),
        feas_rate=("feasible", "mean"), overflow_mean=("overflow", "mean"),
    ).reset_index()
    agg.to_csv(os.path.join(OUT, "fixed_outline_summary.csv"), index=False)

    # paired tests vs baseline and static per util
    rows = []
    for util in sorted(df["util"].unique()):
        sub = df[df["util"] == util]
        for ref in ("baseline", "static"):
            if ref not in set(sub["algo"]):
                continue
            for algo in sorted(set(sub["algo"])):
                if algo == ref:
                    continue
                d = sub[sub["algo"] == algo].set_index(["instance", "seed"])["cost"]
                r = sub[sub["algo"] == ref].set_index(["instance", "seed"])["cost"]
                common = d.index.intersection(r.index)
                if len(common) < 3:
                    continue
                diff = (d.loc[common] - r.loc[common]).to_numpy()
                rel = diff / np.maximum(np.abs(r.loc[common].to_numpy()), 1e-12)
                rows.append({"util": util, "algo": algo, "ref": ref, "n": len(diff),
                             "mean_diff": float(np.mean(diff)),
                             "median_rel": float(np.median(rel)),
                             "wins": int((diff < 0).sum()),
                             "losses": int((diff > 0).sum()),
                             "p": wilcoxon_p(diff)})
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(OUT, "fixed_outline_paired.csv"), index=False)

    lines = ["# Fixed-outline results (GSRC 6 instances)\n",
             "| util | algo | cost | ws (%) | feasible | overflow |",
             "|---|---|---:|---:|---:|---:|"]
    for _, r in agg.sort_values(["util", "algo"]).iterrows():
        lines.append(f"| {r.util:.2f} | {r.algo} | {r.cost_mean:.4f} | {r.ws_mean:.2f} | "
                     f"{r.feas_rate*100:.1f}% | {r.overflow_mean:.4f} |")
    with open(os.path.join(OUT, "fixed_outline_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    try:
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        for algo, color in [("baseline", "#4C72B0"), ("static", "#55A868"),
                            ("adaptive", "#C44E52"), ("eps0", "#8172B2")]:
            sub = agg[agg["algo"] == algo].sort_values("util")
            if sub.empty:
                continue
            axes[0].plot(sub["util"], sub["feas_rate"] * 100, marker="o", label=algo, color=color)
            axes[1].plot(sub["util"], sub["cost_mean"], marker="o", label=algo, color=color)
        axes[0].set_xlabel("outline utilization")
        axes[0].set_ylabel("feasibility rate (%)")
        axes[0].set_title("Feasibility vs utilization")
        axes[1].set_xlabel("outline utilization")
        axes[1].set_ylabel("mean fixed-outline cost")
        axes[1].set_title("Cost vs utilization")
        for ax in axes:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "fixed_outline_curves.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] fixed-outline plot:", e)
    print(f"[ok] fixed_outline: {len(df)} rows, utils={sorted(df['util'].unique())}")


# ------------------------------------------------------------- alpha/Pareto ----
def analyze_alpha():
    files = sorted(glob.glob(os.path.join(P0, "alpha", "*.csv")))
    if not files:
        print("[skip] alpha: no data")
        return
    frames = []
    for p in files:
        d = pd.read_csv(p)
        base = os.path.splitext(os.path.basename(p))[0]
        parts = base.split("_", 1)
        if len(parts) == 2:
            d["method"] = parts[1]
        d["file_tag"] = base
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "area", "hpwl", "whitespace", "seed", "alpha"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    methods = sorted(df["method"].unique())
    alphas = sorted(df["alpha"].unique())

    # Normalizers per instance from alpha=1 (A0) and alpha=0 (HPWL0)
    norm = {}
    for inst in df["instance"].unique():
        sub = df[df["instance"] == inst]
        a1 = sub[np.isclose(sub["alpha"], 1.0)]
        a0 = sub[np.isclose(sub["alpha"], 0.0)]
        A0 = float((a1["area"] / a1["cost"]).median()) if len(a1) else np.nan
        H0 = float((a0["hpwl"] / a0["cost"]).median()) if len(a0) else np.nan
        norm[inst] = (A0, H0)
    df["A_norm"] = [r.area / norm[r.instance][0] if norm[r.instance][0] > 0 else np.nan
                    for r in df.itertuples()]
    df["HPWL_norm"] = [r.hpwl / norm[r.instance][1] if norm[r.instance][1] > 0 else np.nan
                       for r in df.itertuples()]

    agg = df.groupby(["alpha", "method"]).agg(
        n=("seed", "count"), cost_mean=("cost", "mean"),
        area_norm=("A_norm", "mean"), hpwl_norm=("HPWL_norm", "mean"),
        ws_mean=("ws_pct", "mean"),
    ).reset_index()
    agg.to_csv(os.path.join(OUT, "alpha_summary.csv"), index=False)

    # Pareto flags per instance among (method, alpha) mean points
    prow = []
    for inst in df["instance"].unique():
        sub = df[df["instance"] == inst]
        pts = sub.groupby(["method", "alpha"]).agg(
            area=("A_norm", "mean"), hpwl=("HPWL_norm", "mean"),
            cost=("cost", "mean")).reset_index()
        pts["pareto"] = False
        for i, r in pts.iterrows():
            dominated = ((pts["area"] <= r.area + 1e-12) &
                         (pts["hpwl"] <= r.hpwl + 1e-12) &
                         ((pts["area"] < r.area - 1e-12) | (pts["hpwl"] < r.hpwl - 1e-12))).any()
            pts.loc[i, "pareto"] = not dominated
        pts["instance"] = inst
        prow.append(pts)
    pdf = pd.concat(prow, ignore_index=True)
    pdf.to_csv(os.path.join(OUT, "alpha_pareto.csv"), index=False)

    lines = ["# alpha sweep / Pareto\n",
             "| alpha | " + " | ".join(methods) + " |",
             "|---|" + "---|" * len(methods)]
    for a in alphas:
        cells = []
        for m in methods:
            r = agg[(np.isclose(agg.alpha, a)) & (agg.method == m)]
            cells.append(f"{r.cost_mean.iloc[0]:.4f}" if len(r) else "-")
        lines.append(f"| {a:.2f} | " + " | ".join(cells) + " |")
    lines.append("\n## Pareto-front membership (count of instances where a method is non-dominated)\n")
    lines.append("| method | " + " | ".join(f"{a:.2f}" for a in alphas) + " | total |")
    lines.append("|---|" + "---|" * (len(alphas) + 1))
    for m in methods:
        cnts = []
        for a in alphas:
            cnts.append(int(pdf[(pdf.method == m) & np.isclose(pdf.alpha, a)]["pareto"].sum()))
        lines.append(f"| {m} | " + " | ".join(str(c) for c in cnts) + f" | {sum(cnts)} |")
    with open(os.path.join(OUT, "alpha_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    try:
        fig, ax = plt.subplots(figsize=(6.5, 4.8))
        for m in methods:
            sub = agg[agg.method == m].sort_values("alpha")
            ax.plot(sub["area_norm"], sub["hpwl_norm"], marker="o", label=m)
            for _, r in sub.iterrows():
                ax.annotate(f"{r.alpha:.2f}", (r.area_norm, r.hpwl_norm), fontsize=6,
                            xytext=(2, 2), textcoords="offset points")
        ax.set_xlabel("normalized area (A/A0)")
        ax.set_ylabel("normalized HPWL (HPWL/HPWL0)")
        ax.set_title("Mean area-HPWL trade-off over alpha (lower-left is better)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "alpha_pareto.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] alpha plot:", e)
    print(f"[ok] alpha: {len(df)} rows, methods={methods}, alphas={alphas}")


# ------------------------------------------------------- hybrid ablation ----
def analyze_hybrid_ablation():
    files = sorted(glob.glob(os.path.join(P0, "hybrid_ablation", "*.csv")))
    if not files:
        print("[skip] hybrid_ablation: no data")
        return
    frames = []
    for p in files:
        d = pd.read_csv(p)
        d["method"] = os.path.splitext(os.path.basename(p))[0]
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "hpwl", "seed"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    methods = sorted(df["method"].unique())
    agg = df.groupby("method").agg(
        n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean")).reset_index()
    agg.to_csv(os.path.join(OUT, "hybrid_ablation_summary.csv"), index=False)

    for ref in ("static_ref", "adaptive_best2"):
        if ref not in methods:
            continue
        rows = []
        for m in methods:
            if m == ref:
                continue
            per, s = paired_stats(df, m, ref)
            rows.append({"method": m, "ref": ref, **s})
        pd.DataFrame(rows).to_csv(
            os.path.join(OUT, f"hybrid_ablation_vs_{ref}.csv"), index=False)

    fr, pairs, info = friedman_nemenyi(df, methods)
    if fr is not None:
        fr.to_csv(os.path.join(OUT, "hybrid_ablation_friedman.csv"), index=False)
        pairs.to_csv(os.path.join(OUT, "hybrid_ablation_nemenyi_pairs.csv"), index=False)

    lines = ["# Hybrid component ablation (30 seeds, 11 instances)\n",
             "| config | mean cost | ws (%) | HPWL | Δ vs static_ref | Δ vs adaptive_best2 |",
             "|---|---:|---:|---:|---:|---:|"]
    d_static = {}
    if "static_ref" in methods:
        for m in methods:
            if m != "static_ref":
                d_static[m] = paired_stats(df, m, "static_ref")[1]["mean_diff"]
    d_best2 = {}
    if "adaptive_best2" in methods:
        for m in methods:
            if m != "adaptive_best2":
                d_best2[m] = paired_stats(df, m, "adaptive_best2")[1]["mean_diff"]
    order = agg.sort_values("cost_mean")["method"].tolist()
    for m in order:
        r = agg[agg.method == m].iloc[0]
        ds = d_static.get(m, 0.0 if m == "static_ref" else np.nan)
        db = d_best2.get(m, 0.0 if m == "adaptive_best2" else np.nan)
        lines.append(f"| {m} | {r.cost_mean:.4f} | {r.ws_mean:.2f} | {r.hpwl_mean:.0f} | "
                     f"{ds:+.5f} | {db:+.5f} |")
    if fr is not None:
        lines.append(f"\nFriedman chi2={info['chi2']:.3f}, p={info['p']:.3e}, CD={info['cd']:.3f}\n")
        lines.append("| rank | config | mean rank | mean cost |")
        lines.append("|---:|---|---:|---:|")
        for i, r in fr.iterrows():
            lines.append(f"| {i+1} | {r.method} | {r.mean_rank:.2f} | {r.mean_cost:.4f} |")
    with open(os.path.join(OUT, "hybrid_ablation_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    try:
        fig, ax = plt.subplots(figsize=(7.5, 3.8))
        order = agg.sort_values("cost_mean")
        ax.bar(order["method"], order["cost_mean"], yerr=order["cost_std"], capsize=3)
        ax.set_ylabel("mean cost")
        ax.set_title("Hybrid component ablation (30 seeds, 11 instances)")
        ax.tick_params(axis="x", rotation=35)
        ax.grid(alpha=0.3, axis="y")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "hybrid_ablation.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] hybrid ablation plot:", e)
    print(f"[ok] hybrid_ablation: {len(df)} rows, configs={methods}")


# ------------------------------------------------ compaction sensitivity ----
def analyze_compaction():
    files = sorted(glob.glob(os.path.join(P0, "compaction_sensitivity", "*.csv")))
    if not files:
        print("[skip] compaction: no data")
        return
    frames = []
    for p in files:
        d = pd.read_csv(p)
        d["config"] = os.path.splitext(os.path.basename(p))[0]
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "hpwl", "seed", "post_evals", "post_gain"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0

    # none reference (static_ref, seeds 1-20)
    ref_path = os.path.join(MAIN11, "raw", "variants", "static_ref.csv")
    none_cost = np.nan
    if os.path.exists(ref_path):
        r = pd.read_csv(ref_path)
        r = r[r["seed"] <= 20]
        none_cost = float(pd.to_numeric(r["cost"], errors="coerce").mean())
        r2 = r.copy()
        r2["config"] = "none"
        for c in ("cost", "whitespace", "hpwl", "seed", "post_evals", "post_gain"):
            if c in r2:
                r2[c] = pd.to_numeric(r2[c], errors="coerce")
        r2["ws_pct"] = r2["whitespace"] * 100.0
        df = pd.concat([df, r2[df.columns.intersection(r2.columns)]], ignore_index=True)

    meta = {
        "none": (np.nan, np.nan, "none"),
        "pf10": (0.1, 1.0, "systematic"), "pf20": (0.2, 1.0, "systematic"),
        "pf30": (0.3, 1.0, "systematic"), "pf40": (0.4, 1.0, "systematic"),
        "pf60": (0.6, 1.0, "systematic"),
        "sf00": (0.4, 0.0, "systematic"), "sf25": (0.4, 0.25, "systematic"),
        "sf50": (0.4, 0.50, "systematic"), "sf75": (0.4, 0.75, "systematic"),
        "rg40": (0.4, np.nan, "random-greedy"),
    }
    df["post_frac"] = [meta.get(c, (np.nan, np.nan, ""))[0] for c in df["config"]]
    df["swap_frac"] = [meta.get(c, (np.nan, np.nan, ""))[1] for c in df["config"]]
    df["post_mode"] = [meta.get(c, (np.nan, np.nan, ""))[2] for c in df["config"]]

    agg = df.groupby("config").agg(
        n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean"),
        post_evals=("post_evals", "mean"), post_gain=("post_gain", "mean"),
    ).reset_index()
    agg["post_frac"] = [meta.get(c, (np.nan, np.nan, ""))[0] for c in agg["config"]]
    agg["swap_frac"] = [meta.get(c, (np.nan, np.nan, ""))[1] for c in agg["config"]]
    agg["post_mode"] = [meta.get(c, (np.nan, np.nan, ""))[2] for c in agg["config"]]
    agg["delta_vs_none"] = agg["cost_mean"] - none_cost
    agg.to_csv(os.path.join(OUT, "compaction_sensitivity_summary.csv"), index=False)

    lines = ["# Compaction sensitivity (static SA, 20 seeds, 11 instances)\n",
             f"- no-compaction reference mean cost: {none_cost:.4f}\n",
             "| config | post_frac | swap_frac | post_mode | cost | Δ vs none | post_evals | post_gain |",
             "|---|---:|---:|---|---:|---:|---:|---:|"]
    order = ["none", "pf10", "pf20", "pf30", "pf40", "pf60",
             "sf00", "sf25", "sf50", "sf75", "rg40"]
    for c in order:
        r = agg[agg.config == c]
        if r.empty:
            continue
        r = r.iloc[0]
        lines.append(f"| {c} | {r.post_frac if pd.notna(r.post_frac) else '-'} | "
                     f"{r.swap_frac if pd.notna(r.swap_frac) else '-'} | {r['post_mode']} | "
                     f"{r.cost_mean:.4f} | {r.delta_vs_none:+.5f} | "
                     f"{r.post_evals:.0f} | {r.post_gain:.5f} |")
    with open(os.path.join(OUT, "compaction_sensitivity_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    try:
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        sub = agg[agg.config.isin(["pf10", "pf20", "pf30", "pf40", "pf60"])].sort_values("post_frac")
        axes[0].plot(sub["post_frac"], sub["cost_mean"], marker="o")
        if np.isfinite(none_cost):
            axes[0].axhline(none_cost, ls="--", color="grey", label="no compaction")
        axes[0].set_xlabel("post-processing budget fraction")
        axes[0].set_ylabel("mean cost")
        axes[0].set_title("Post-frac sensitivity (swap-frac=1.0)")
        axes[0].grid(alpha=0.3)
        axes[0].legend(fontsize=8)
        sub2 = agg[agg.config.isin(["sf00", "sf25", "sf50", "sf75", "pf40"])].sort_values("swap_frac")
        axes[1].plot(sub2["swap_frac"], sub2["cost_mean"], marker="o")
        if np.isfinite(none_cost):
            axes[1].axhline(none_cost, ls="--", color="grey", label="no compaction")
        axes[1].set_xlabel("swap-frac (post-frac=0.4)")
        axes[1].set_ylabel("mean cost")
        axes[1].set_title("Swap-frac sensitivity")
        axes[1].grid(alpha=0.3)
        axes[1].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "compaction_sensitivity.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as e:
        print("[warn] compaction plot:", e)
    print(f"[ok] compaction: {len(df)} rows")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    analyze_main30()
    analyze_fixed_outline()
    analyze_alpha()
    analyze_hybrid_ablation()
    analyze_compaction()
    print(f"P0 summary -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
