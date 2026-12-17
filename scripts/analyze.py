#!/usr/bin/env python3
"""Aggregate the raw runs and draw every figure used in the report.

Reads  results/raw/runs.csv  (written by scripts/run_experiments.py) and
       results/raw/traces/*.csv (seed 1 traces)
Writes results/summary/summary.csv, tables, and results/summary/fig_*.png
"""
from __future__ import annotations

import glob
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "raw")
OUT = os.path.join(ROOT, "results", "summary")

INST_ORDER = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300", "ariane", "blackparrot", "mempool", "nvdla"]
ALGO_ORDER = ["baseline", "static", "adaptive", "eps0"]
ALGO_LABEL = {
    "baseline": "Baseline SA",
    "static": "Static-tuned SA",
    "adaptive": "Adaptive SA (ours)",
    "eps0": "Ablation (eps=0)",
}
COLORS = {
    "baseline": "#4C72B0",
    "static": "#55A868",
    "adaptive": "#C44E52",
    "eps0": "#8172B2",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.axisbelow": True,
})


def evals_formatter():
    """Compact '100k' tick labels; the raw evaluation counts are too wide."""
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    def fmt(x, _):
        if abs(x) >= 1000:
            v = x / 1000.0
            return f"{v:.0f}k" if abs(v - round(v)) < 1e-9 else f"{v:.1f}k"
        return f"{x:.0f}"

    return FuncFormatter(fmt), MaxNLocator(4)


def load() -> pd.DataFrame:
    path = os.path.join(RAW, "runs.csv")
    if not os.path.exists(path):
        raise SystemExit(f"missing {path}; run scripts/run_experiments.py first")
    df = pd.read_csv(path)
    num = ["area", "width", "height", "whitespace", "hpwl", "cost", "time_ms",
           "accepted", "accept_rate", "best_iter", "t0", "tend", "final_temp",
           "p_rot", "p_swap", "p_di", "rot_uses", "swap_uses", "di_uses"]
    for c in num:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    df["algo"] = pd.Categorical(df["algo"], ALGO_ORDER, ordered=True)
    df["instance"] = pd.Categorical(df["instance"],
                                    [i for i in INST_ORDER if i in set(df["instance"])],
                                    ordered=True)
    return df.sort_values(["instance", "algo", "seed"])


def grouped_boxplot(df: pd.DataFrame, value: str, ylabel: str, fname: str,
                    title: str) -> None:
    insts = list(df["instance"].cat.categories)
    algos = [a for a in ALGO_ORDER if a in set(df["algo"].astype(str))]
    width = 0.8 / len(algos)
    fig, ax = plt.subplots(figsize=(8.8, 3.9))
    for k, algo in enumerate(algos):
        data = [df[(df["instance"] == i) & (df["algo"] == algo)][value].dropna().values
                for i in insts]
        pos = np.arange(len(insts)) + (k - (len(algos) - 1) / 2) * width
        bp = ax.boxplot(data, positions=pos, widths=width * 0.9, patch_artist=True,
                        showfliers=True, medianprops=dict(color="black", lw=1.0))
        for patch in bp["boxes"]:
            patch.set_facecolor(COLORS[algo])
            patch.set_alpha(0.75)
    ax.set_xticks(np.arange(len(insts)))
    ax.set_xticklabels(insts)
    ax.set_ylabel(ylabel)
    ax.set_xlabel("benchmark instance")
    ax.set_title(title)
    ax.legend([plt.Rectangle((0, 0), 1, 1, fc=COLORS[a], alpha=0.75) for a in algos],
              [ALGO_LABEL[a] for a in algos], ncol=len(algos), fontsize=9,
              loc="upper center", bbox_to_anchor=(0.5, -0.18), frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, fname), bbox_inches="tight")
    plt.close(fig)


def plot_convergence() -> None:
    traces = sorted(glob.glob(os.path.join(RAW, "traces", "*.csv")))
    if not traces:
        return
    insts = [i for i in INST_ORDER if any(f"/{i}_" in t.replace("\\", "/") for t in traces)]
    if not insts:
        return
    ncol = 4
    nrow = int(np.ceil(len(insts) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(10.6, 5.3))
    axes = np.atleast_1d(axes).ravel()
    for ax, inst in zip(axes, insts):
        for algo in ALGO_ORDER:
            path = os.path.join(RAW, "traces", f"{inst}_{algo}_s1.csv")
            if not os.path.exists(path):
                continue
            t = pd.read_csv(path)
            ax.plot(t["evals"], t["best_cost"], color=COLORS[algo], lw=1.1,
                    label=ALGO_LABEL[algo])
        ax.set_title(inst, fontsize=12)
        ax.set_xlabel("evaluations", fontsize=9)
        ax.set_ylabel("best cost", fontsize=9)
        ax.tick_params(labelsize=8)
        fmt, loc = evals_formatter()  # locators are stateful: one per axis
        ax.xaxis.set_major_formatter(fmt)
        ax.xaxis.set_major_locator(loc)
    for ax in axes[len(insts):]:
        ax.axis("off")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=4, loc="lower center", frameon=False, fontsize=10)
    fig.suptitle("Convergence of the best cost (seed 1)", y=1.0, fontsize=12)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(os.path.join(OUT, "fig_convergence.png"), bbox_inches="tight")
    plt.close(fig)


def plot_operator_probs() -> None:
    path_a = os.path.join(RAW, "traces", "n300_adaptive_s1.csv")
    path_b = os.path.join(RAW, "traces", "n300_eps0_s1.csv")
    if not (os.path.exists(path_a) and os.path.exists(path_b)):
        return
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.5), sharey=True)
    for ax, path, title in ((axes[0], path_a, "Adaptive SA (eps=0.05)"),
                            (axes[1], path_b, "Ablation (eps=0)")):
        t = pd.read_csv(path)
        ax.plot(t["evals"], t["p_rot"], label="rotate", color="#4C72B0", lw=1.1)
        ax.plot(t["evals"], t["p_swap"], label="swap", color="#DD8452", lw=1.1)
        ax.plot(t["evals"], t["p_di"], label="delete-insert", color="#55A868", lw=1.1)
        if title.startswith("Adaptive"):
            ax.axhline(0.05, color="grey", ls="--", lw=0.9, label="eps = 0.05")
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("evaluations", fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.tick_params(labelsize=8)
        fmt, loc = evals_formatter()
        ax.xaxis.set_major_formatter(fmt)
        ax.xaxis.set_major_locator(loc)
        ax.legend(fontsize=8, loc="upper left", framealpha=0.9)
    axes[0].set_ylabel("operator selection probability", fontsize=9)
    fig.suptitle("Operator probability trajectories (n300, seed 1)", fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_operator_probs.png"), bbox_inches="tight")
    plt.close(fig)


def plot_runtime(df: pd.DataFrame) -> None:
    insts = list(df["instance"].cat.categories)
    algos = [a for a in ALGO_ORDER if a in set(df["algo"].astype(str))]
    width = 0.8 / len(algos)
    fig, ax = plt.subplots(figsize=(9.0, 3.6))
    for k, algo in enumerate(algos):
        means = [df[(df["instance"] == i) & (df["algo"] == algo)]["time_ms"].mean() / 1000.0
                 for i in insts]
        ax.bar(np.arange(len(insts)) + (k - (len(algos) - 1) / 2) * width, means,
               width=width * 0.9, color=COLORS[algo], label=ALGO_LABEL[algo])
    ax.set_xticks(np.arange(len(insts)))
    ax.set_xticklabels(insts)
    ax.set_ylabel("wall-clock time (s, log scale)")
    ax.set_yscale("log")
    ax.set_title("Mean runtime per run")
    ax.legend(fontsize=9, ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_runtime.png"), bbox_inches="tight")
    plt.close(fig)


def plot_improvement(agg: pd.DataFrame) -> None:
    insts = list(agg.index.get_level_values(0).unique())
    # the baseline is the reference, so it has no bars and must not be in the legend
    algos = [a for a in ALGO_ORDER[1:]
             if a in set(agg.index.get_level_values(1))]
    base = agg.xs("baseline", level=1)
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8))
    for ax, metric, ylabel in ((axes[0], "ws_mean", "dead-space change vs baseline (%)"),
                               (axes[1], "cost_mean", "cost change vs baseline (%)")):
        width = 0.8 / len(algos)
        for k, algo in enumerate(algos):
            cur = agg.xs(algo, level=1)
            vals = [(cur.loc[i, metric] - base.loc[i, metric]) / base.loc[i, metric] * 100.0
                    for i in insts]
            ax.bar(np.arange(len(insts)) + (k - (len(algos) - 1) / 2) * width, vals,
                   width=width * 0.9, color=COLORS[algo], label=ALGO_LABEL[algo])
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(np.arange(len(insts)))
        ax.set_xticklabels(insts, rotation=20)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.tick_params(labelsize=8)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=3, loc="lower center", frameon=False, fontsize=9)
    fig.suptitle("Relative change with respect to the baseline SA (negative = better)",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(os.path.join(OUT, "fig_improvement.png"), bbox_inches="tight")
    plt.close(fig)


def paired_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Seed-matched comparison of every group against the baseline.

    Seeds are shared by all algorithms, so pairing removes most of the run-to-run
    noise.  We report the mean paired difference of the cost, its standard error
    over the seeds, and a normal-approximation 95% interval.
    """
    rows = []
    for inst in df["instance"].cat.categories:
        sub = df[df["instance"] == inst]
        base = sub[sub["algo"] == "baseline"].set_index("seed")
        if base.empty:
            continue
        for algo in ALGO_ORDER:
            if algo == "baseline":
                continue
            cur = sub[sub["algo"] == algo].set_index("seed")
            common = sorted(set(base.index) & set(cur.index))
            if len(common) < 3:
                continue
            d = (cur.loc[common, "cost"] - base.loc[common, "cost"]).values
            n = len(d)
            mean = float(np.mean(d))
            se = float(np.std(d, ddof=1) / np.sqrt(n))
            lo, hi = mean - 1.96 * se, mean + 1.96 * se
            dws = (cur.loc[common, "ws_pct"] - base.loc[common, "ws_pct"]).values
            rows.append({
                "instance": inst, "algo": algo, "n_pairs": n,
                "cost_diff_mean": mean, "cost_diff_se": se,
                "cost_ci_lo": lo, "cost_ci_hi": hi,
                "cost_sig": "yes" if (lo > 0 or hi < 0) else "no",
                "ws_diff_mean": float(np.mean(dws)),
                "cost_wins": int((d < 0).sum()),
            })
    out = pd.DataFrame(rows)
    if not out.empty:
        out.to_csv(os.path.join(OUT, "paired_vs_baseline.csv"), index=False)
    return out


def write_tables(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["instance", "algo"], observed=True)
    agg = g.agg(
        runs=("seed", "count"),
        area_mean=("area", "mean"), area_std=("area", "std"),
        ws_mean=("ws_pct", "mean"), ws_std=("ws_pct", "std"),
        ws_min=("ws_pct", "min"),
        hpwl_mean=("hpwl", "mean"), hpwl_std=("hpwl", "std"),
        cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        cost_best=("cost", "min"),
        time_mean=("time_ms", "mean"),
        accept_mean=("accept_rate", "mean"),
        p_rot=("p_rot", "mean"), p_swap=("p_swap", "mean"), p_di=("p_di", "mean"),
    )
    agg.to_csv(os.path.join(OUT, "summary.csv"))

    lines = []
    lines.append("# Result tables (auto-generated by scripts/analyze.py)\n")
    n_illegal = int((df["legal"].astype(str) != "legal").sum()) if "legal" in df else 0
    lines.append(f"- runs: {len(df)}, instances: {df['instance'].nunique()}, "
                 f"algorithms: {df['algo'].nunique()}, seeds per cell: "
                 f"{int(df.groupby(['instance', 'algo'], observed=True).size().max())}")
    lines.append(f"- illegal layouts reported: {n_illegal}\n")

    lines.append("## Table 1. Dead space (%) after the search\n")
    lines.append("| instance | " + " | ".join(ALGO_LABEL[a] for a in ALGO_ORDER) + " |")
    lines.append("|---|" + "---|" * len(ALGO_ORDER))
    for inst in agg.index.get_level_values(0).unique():
        cells = []
        for algo in ALGO_ORDER:
            if (inst, algo) in agg.index:
                r = agg.loc[(inst, algo)]
                cells.append(f"{r.ws_mean:.2f} ± {r.ws_std:.2f}")
            else:
                cells.append("-")
        lines.append(f"| {inst} | " + " | ".join(cells) + " |")

    lines.append("\n## Table 2. Normalised cost\n")
    lines.append("| instance | " + " | ".join(ALGO_LABEL[a] for a in ALGO_ORDER) + " |")
    lines.append("|---|" + "---|" * len(ALGO_ORDER))
    for inst in agg.index.get_level_values(0).unique():
        cells = []
        for algo in ALGO_ORDER:
            if (inst, algo) in agg.index:
                r = agg.loc[(inst, algo)]
                cells.append(f"{r.cost_mean:.4f} ± {r.cost_std:.4f}")
            else:
                cells.append("-")
        lines.append(f"| {inst} | " + " | ".join(cells) + " |")

    lines.append("\n## Table 3. Area and HPWL\n")
    lines.append("| instance | algorithm | area | HPWL | runtime (s) | accept rate |")
    lines.append("|---|---|---|---|---|---|")
    for inst in agg.index.get_level_values(0).unique():
        for algo in ALGO_ORDER:
            if (inst, algo) not in agg.index:
                continue
            r = agg.loc[(inst, algo)]
            lines.append(f"| {inst} | {ALGO_LABEL[algo]} | {r.area_mean:.0f} | "
                         f"{r.hpwl_mean:.0f} | {r.time_mean / 1000:.2f} | "
                         f"{r.accept_mean:.3f} |")

    with open(os.path.join(OUT, "REPORT_TABLES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return agg


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    df = load()
    agg = write_tables(df)
    paired = paired_analysis(df)
    grouped_boxplot(df, "ws_pct", "dead space (%)", "fig_deadspace_box.png",
                    "Dead space over 20 random seeds")
    grouped_boxplot(df, "cost", "normalised cost", "fig_cost_box.png",
                    "Normalised cost over 20 random seeds")
    plot_convergence()
    plot_operator_probs()
    plot_runtime(df)
    plot_improvement(agg)

    print(f"runs={len(df)}  instances={df['instance'].nunique()}")
    base = agg.xs("baseline", level=1)
    for algo in ALGO_ORDER[1:]:
        if algo not in set(agg.index.get_level_values(1)):
            continue
        cur = agg.xs(algo, level=1)
        dws = ((cur["ws_mean"] - base["ws_mean"]) / base["ws_mean"] * 100).mean()
        dc = ((cur["cost_mean"] - base["cost_mean"]) / base["cost_mean"] * 100).mean()
        print(f"{ALGO_LABEL[algo]:>20s}: mean dead-space change {dws:+.2f}%  "
              f"mean cost change {dc:+.2f}%")
    if not paired.empty:
        print("\nseed-matched cost difference vs baseline "
              "(mean [95% CI], wins/20):")
        for algo in ALGO_ORDER[1:]:
            sub = paired[paired["algo"] == algo]
            if sub.empty:
                continue
            sig = (sub["cost_sig"] == "yes").sum()
            wins = sub["cost_wins"].sum()
            print(f"  {ALGO_LABEL[algo]:>20s}: "
                  f"{sub['cost_diff_mean'].mean():+.4f} "
                  f"[{sub['cost_ci_lo'].mean():+.4f}, {sub['cost_ci_hi'].mean():+.4f}]  "
                  f"significant on {sig}/{len(sub)} instances, "
                  f"wins {wins}/{len(sub) * 20}")
    print(f"figures + tables -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
