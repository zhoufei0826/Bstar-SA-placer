#!/usr/bin/env python3
"""Summarize the fixed-outline experiments on GSRC 6 instances.

Reads  results/fixed_outline/raw/fixed_outline_u10_runs.csv and ..._u25_runs.csv
        (6 instances x util 0.10/0.25 x 4 groups x 20 seeds)
Writes results/fixed_outline/summary/fixed_outline_summary.{md,csv}

Fixed-outline cost is `HPWL/HPWL0 + 10*(overflow_x + overflow_y)` with a square
outline of side sqrt((1 + util) * A0); a run is feasible when W and H both fit.
This is the repository copy of reproduction/analyze_fixed_outline.py.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "fixed_outline", "raw")
OUT = os.path.join(ROOT, "results", "fixed_outline", "summary")

INST_ORDER = ["n10", "n30", "n50", "n100", "n200", "n300"]
ALGOS = ["baseline", "static", "adaptive", "eps0"]
UTILS = [0.10, 0.25]


def util_tag(u: float) -> str:
    return f"u{int(round(u * 100)):02d}"


def load(util: float) -> pd.DataFrame:
    df = pd.read_csv(os.path.join(RAW, f"fixed_outline_{util_tag(util)}_runs.csv"))
    for c in ["area", "width", "height", "whitespace", "hpwl", "cost", "time_ms"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ws_pct"] = df["whitespace"] * 100.0
    total_area = df["area"] * (1.0 - df["whitespace"])
    df["outline_side"] = np.sqrt((1.0 + util) * total_area)
    df["overflow"] = (
        np.maximum(0.0, df["width"] - df["outline_side"]) / df["outline_side"]
        + np.maximum(0.0, df["height"] - df["outline_side"]) / df["outline_side"]
    )
    df["feasible"] = (df["width"] <= df["outline_side"] + 1e-6) & (
        df["height"] <= df["outline_side"] + 1e-6
    )
    return df


def paired_vs_baseline(df: pd.DataFrame, inst: str, algo: str):
    a = df[(df["instance"] == inst) & (df["algo"] == algo)].set_index("seed")["cost"]
    b = df[(df["instance"] == inst) & (df["algo"] == "baseline")].set_index("seed")["cost"]
    common = sorted(set(a.index) & set(b.index))
    d = (a.loc[common] - b.loc[common]).to_numpy(dtype=float)
    n = len(d)
    if n < 3:
        return None
    mean = float(np.mean(d))
    se = float(np.std(d, ddof=1) / np.sqrt(n))
    lo, hi = mean - 1.96 * se, mean + 1.96 * se
    return {
        "n": n, "mean": mean, "se": se, "lo": lo, "hi": hi,
        "sig": "yes" if (lo > 0 or hi < 0) else "no",
        "wins": int((d < 0).sum()),
    }


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    lines = ["# 固定轮廓实验结果（GSRC 6 实例 × util 0.10/0.25 × 4 组 × 20 种子）\n"]
    summary_rows = []
    for u in UTILS:
        df = load(u)
        lines.append(f"\n## utilization = {u:.2f}（outline side = sqrt((1+{u:.2f})·Σ模块面积)）\n")
        lines.append("### 平均指标\n")
        lines.append("| 实例 | 算法 | cost | 空白率(%) | HPWL | 宽×高 | 可行率 | 平均溢出 |")
        lines.append("|---|---|---:|---:|---:|---|---:|---:|")
        for inst in INST_ORDER:
            for algo in ALGOS:
                sub = df[(df["instance"] == inst) & (df["algo"] == algo)]
                if sub.empty:
                    continue
                r = sub.mean(numeric_only=True)
                lines.append(
                    f"| {inst} | {algo} | {r['cost']:.4f} | {r['ws_pct']:.2f} | "
                    f"{r['hpwl']:.0f} | {r['width']:.0f}×{r['height']:.0f} | "
                    f"{sub['feasible'].mean()*100:.0f}% | {r['overflow']:.4f} |"
                )
                summary_rows.append({
                    "util": u, "instance": inst, "algo": algo,
                    "cost_mean": r["cost"], "ws_pct_mean": r["ws_pct"],
                    "hpwl_mean": r["hpwl"], "width_mean": r["width"],
                    "height_mean": r["height"], "feasible_rate": sub["feasible"].mean(),
                    "overflow_mean": r["overflow"],
                })

        lines.append("\n### 配对代价差 vs baseline（负值更好；`*` = 95% CI 不含 0）\n")
        lines.append("| 实例 | static | adaptive | eps=0 |")
        lines.append("|---|---:|---:|---:|")
        for inst in INST_ORDER:
            cells = []
            for algo in ALGOS[1:]:
                st = paired_vs_baseline(df, inst, algo)
                if st is None:
                    cells.append("-")
                else:
                    star = "*" if st["sig"] == "yes" else ""
                    cells.append(f"{st['mean']:+.4f}{star}")
            lines.append(f"| {inst} | " + " | ".join(cells) + " |")

        lines.append("\n### 总体（6 实例等权）\n")
        for algo in ALGOS:
            sub = df[df["algo"] == algo]
            lines.append(
                f"- {algo}: cost={sub['cost'].mean():.4f}, 空白率={sub['ws_pct'].mean():.2f}%, "
                f"可行率={sub['feasible'].mean()*100:.1f}%, 平均溢出={sub['overflow'].mean():.4f}"
            )

    pd.DataFrame(summary_rows).to_csv(os.path.join(OUT, "fixed_outline_summary.csv"), index=False)
    with open(os.path.join(OUT, "fixed_outline_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {OUT}/fixed_outline_summary.md and .csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
