#!/usr/bin/env python3
"""Analyze the component ablation (swap-only / insert-only / rotate-only / insert+rotate / full)."""
from __future__ import annotations

import os
import shutil
import warnings

import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare, rankdata, studentized_range, wilcoxon

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(ROOT, "project")
REPO = os.path.join(os.path.dirname(ROOT), "Bstar-SA-placer", "project")
MAIN11 = os.path.join(REPO, "results", "main11")
RAW = os.path.join(PROJ, "results", "raw", "ablation")
OUT = os.path.join(PROJ, "results", "summary", "ablation")
REPO_OUT = os.path.join(REPO, "results", "ablation")

INST = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
LEVELS = [
    ("none", "No compaction", None),
    ("swap-only", "Swap only", "swap-only"),
    ("insert-only", "Insertion only", "insert-only"),
    ("rotate-only", "Orientation only", "rotate-only"),
    ("insert+rotate", "Insertion + orientation", "insert+rotate"),
    ("full", "Full (swap + insert + orient.)", "full"),
]


def load_levels():
    data = {}
    for key, _label, fname in LEVELS:
        if fname is None:
            p = os.path.join(MAIN11, "raw", "variants", "static_ref.csv")
        else:
            p = os.path.join(RAW, fname + ".csv")
        d = pd.read_csv(p)[["instance", "seed", "cost", "whitespace", "hpwl", "post_evals", "post_gain"]].copy()
        for c in ("cost", "whitespace", "hpwl", "post_evals", "post_gain"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
        data[key] = d
    return data


def holm(pvals):
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * float(pvals[idx]))
        val = max(val, prev)
        adj[idx] = val
        prev = val
    return adj


def paired(data, a, b):
    da = data[a].set_index(["instance", "seed"])["cost"]
    db = data[b].set_index(["instance", "seed"])["cost"]
    common = da.index.intersection(db.index)
    rows, rel_all = [], []
    for inst in INST:
        idx = [x for x in common if x[0] == inst]
        x = np.array([da.loc[i] for i in idx], dtype=float)
        y = np.array([db.loc[i] for i in idx], dtype=float)
        d = x - y
        rel = np.where(np.abs(y) > 0, d / y, 0.0)
        rel_all.extend(rel.tolist())
        if np.allclose(d, 0.0):
            p = 1.0
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    p = float(wilcoxon(x, y, alternative="two-sided").pvalue)
                except ValueError:
                    p = 1.0
        rows.append({"instance": inst, "p_raw": p, "median_rel": float(np.median(rel)),
                     "wins": int((d < 0).sum()), "losses": int((d > 0).sum())})
    ph = holm(np.array([r["p_raw"] for r in rows]))
    for r, v in zip(rows, ph):
        r["p_holm"] = float(v)
        r["significant"] = bool(v < 0.05)
    rel_all = np.array(rel_all, dtype=float)
    if np.allclose(rel_all, 0.0):
        p_global = 1.0
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                p_global = float(wilcoxon(rel_all, alternative="two-sided").pvalue)
            except ValueError:
                p_global = 1.0
    return rows, p_global, rel_all


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    data = load_levels()

    # overall summary
    rows = []
    for key, label, _fname in LEVELS:
        d = data[key]
        rows.append({
            "level": key, "label": label,
            "cost_mean": d["cost"].mean(),
            "ws_pct_mean": d["whitespace"].mean() * 100.0,
            "hpwl_mean": d["hpwl"].mean(),
            "post_gain_mean": d["post_gain"].mean(),
            "post_evals_mean": d["post_evals"].mean(),
        })
    sdf = pd.DataFrame(rows)
    sdf.to_csv(os.path.join(OUT, "ablation_summary.csv"), index=False)

    # per-instance mean cost
    per = []
    for inst in INST:
        row = {"instance": inst}
        for key, _label, _fname in LEVELS:
            row[key] = data[key][data[key]["instance"] == inst]["cost"].mean()
        per.append(row)
    pdf = pd.DataFrame(per)
    pdf.to_csv(os.path.join(OUT, "ablation_per_instance.csv"), index=False)

    # paired vs none and vs full
    pair_rows, pair_summary = [], []
    for key, label, _fname in LEVELS:
        if key == "none":
            continue
        for ref in ("none", "full"):
            if key == ref:
                continue
            rows_i, p_global, rel_all = paired(data, key, ref)
            for r in rows_i:
                pair_rows.append({"level": key, "ref": ref, **r})
            pair_summary.append({
                "level": key, "ref": ref,
                "median_rel": float(np.median(rel_all)),
                "wins": int((rel_all < 0).sum()),
                "losses": int((rel_all > 0).sum()),
                "global_p": p_global,
                "sig_instances_holm": int(sum(r["significant"] for r in rows_i)),
            })
    pair_df = pd.DataFrame(pair_rows)
    pair_df.to_csv(os.path.join(OUT, "ablation_paired_per_instance.csv"), index=False)
    psdf = pd.DataFrame(pair_summary)
    psdf["global_p_holm"] = holm(psdf["global_p"].to_numpy())
    psdf.to_csv(os.path.join(OUT, "ablation_paired.csv"), index=False)

    # Friedman / Nemenyi across 6 levels
    mat = np.array([[data[key][data[key]["instance"] == inst]["cost"].mean() for inst in INST]
                    for key, _label, _fname in LEVELS])
    stat, p_f = friedmanchisquare(*[mat[j, :] for j in range(mat.shape[0])])
    ranks = np.zeros((mat.shape[0], len(INST)))
    for i in range(len(INST)):
        ranks[:, i] = rankdata(mat[:, i])
    mean_ranks = ranks.mean(axis=1)
    k, n = mat.shape
    q = studentized_range.ppf(0.95, k, np.inf) / np.sqrt(2)
    cd = q * np.sqrt(k * (k + 1) / (6.0 * n))
    fr = []
    for j, (key, label, _fname) in enumerate(LEVELS):
        fr.append({"level": key, "label": label, "mean_rank": mean_ranks[j], "mean_cost": float(mat[j].mean())})
    frdf = pd.DataFrame(fr).sort_values("mean_rank").reset_index(drop=True)
    frdf.to_csv(os.path.join(OUT, "ablation_friedman.csv"), index=False)
    nrows = []
    for i in range(k):
        for j in range(i + 1, k):
            diff = abs(mean_ranks[i] - mean_ranks[j])
            nrows.append({"level_a": LEVELS[i][0], "level_b": LEVELS[j][0],
                          "rank_diff": diff, "critical_difference": cd,
                          "significant": bool(diff > cd)})
    ndf = pd.DataFrame(nrows)
    ndf.to_csv(os.path.join(OUT, "ablation_nemenyi_pairs.csv"), index=False)

    # CD plot
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        order = np.argsort(mean_ranks)
        fig, ax = plt.subplots(figsize=(9.0, 0.55 * k + 1.2))
        ypos = np.arange(k)[::-1]
        for y, idx in zip(ypos, order):
            ax.plot(mean_ranks[idx], y, "o", color="#55A868", markersize=7)
            ax.text(mean_ranks[idx] + 0.06, y, f"{LEVELS[idx][1]} ({mean_ranks[idx]:.2f})",
                    va="center", fontsize=8)
        ax.set_yticks([])
        ax.set_xlabel("average rank (lower = better)")
        ax.set_xlim(0.5, k + 1.0)
        ax.plot([0.5, 0.5 + cd], [k - 0.5, k - 0.5], color="black", lw=2)
        ax.text(0.5 + cd + 0.05, k - 0.5, f"CD = {cd:.2f}", ha="left", va="center", fontsize=8)
        ax.set_ylim(-0.5, k - 0.1)
        ax.set_title(f"Friedman p = {p_f:.3e}; Nemenyi CD = {cd:.2f} (alpha=0.05)", fontsize=10)
        ax.grid(axis="x", alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "ablation_cd.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    except Exception as exc:  # pragma: no cover
        print("warning: CD plot failed:", exc)

    # Markdown
    lines = [
        "# 组件消融（static SA + 0.4E 压缩预算，11 实例 × 20 种子）",
        "",
        "## 总体结果",
        "",
        "| 层级 | 平均 cost | 空白率(%) | HPWL | 平均 post_gain | 平均 post_evals |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in sdf.iterrows():
        lines.append(f"| {r['label']} | {r['cost_mean']:.4f} | {r['ws_pct_mean']:.2f} | "
                     f"{r['hpwl_mean']:.0f} | {r['post_gain_mean']:.6f} | {r['post_evals_mean']:.0f} |")
    lines += [
        "",
        "## 逐实例平均 cost",
        "",
        "| 实例 | " + " | ".join(label for _k, label, _f in LEVELS) + " |",
        "|---" + "|---" * len(LEVELS) + "|",
    ]
    for _, r in pdf.iterrows():
        lines.append(f"| {r['instance']} | " + " | ".join(f"{r[k]:.4f}" for k, _l, _f in LEVELS) + " |")
    lines += [
        "",
        "## 配对检验 vs 无压缩（Wilcoxon + Holm）",
        "",
        "| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |",
        "|---|---:|---:|---:|---:|",
    ]
    for _, r in psdf[psdf["ref"] == "none"].iterrows():
        lines.append(f"| {r['level']} | {r['median_rel']:+.5f} | {int(r['wins'])}/{int(r['losses'])} | "
                     f"{r['global_p_holm']:.3e} | {int(r['sig_instances_holm'])}/11 |")
    lines += [
        "",
        "## 配对检验 vs full（Wilcoxon + Holm）",
        "",
        "| 层级 | 中位相对差 | 胜/负 | 全局 p（Holm） | 显著实例 |",
        "|---|---:|---:|---:|---:|",
    ]
    for _, r in psdf[psdf["ref"] == "full"].iterrows():
        lines.append(f"| {r['level']} | {r['median_rel']:+.5f} | {int(r['wins'])}/{int(r['losses'])} | "
                     f"{r['global_p_holm']:.3e} | {int(r['sig_instances_holm'])}/11 |")
    lines += [
        "",
        "## Friedman / Nemenyi（6 个层级）",
        "",
        f"- Friedman: chi2 = {stat:.4f}, p = {p_f:.3e}",
        f"- Nemenyi CD = {cd:.4f}（k={k}, N={n}, q={q:.4f}）",
        "",
        "| 排名 | 层级 | 平均秩 | 平均 cost |",
        "|---:|---|---:|---:|",
    ]
    for r, row in frdf.iterrows():
        lines.append(f"| {r+1} | {row['label']} | {row['mean_rank']:.3f} | {row['mean_cost']:.4f} |")
    lines += [
        "",
        "| 显著配对（Nemenyi） | 秩差 |",
        "|---|---:|",
    ]
    for _, r in ndf[ndf["significant"]].sort_values("rank_diff", ascending=False).iterrows():
        lines.append(f"| {r['level_a']} vs {r['level_b']} | {r['rank_diff']:.2f} |")
    lines += [
        "",
        "## 文件",
        "",
        "- `ablation_summary.csv`、`ablation_per_instance.csv`",
        "- `ablation_paired.csv`、`ablation_paired_per_instance.csv`",
        "- `ablation_friedman.csv`、`ablation_nemenyi_pairs.csv`、`ablation_cd.png`",
        "",
        "> 说明：所有模式使用相同的 0.4E 后处理预算；`insert+rotate` 为无 swap 的插入+朝向；",
        "> `full` 为 swap + 插入 + 朝向（与 `static_swap` 相同）。",
    ]
    with open(os.path.join(OUT, "ABLATION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    os.makedirs(REPO_OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        shutil.copy2(os.path.join(OUT, fn), os.path.join(REPO_OUT, fn))
    print(f"wrote ablation analysis -> {OUT} and {REPO_OUT}")
    print(f"Friedman chi2={stat:.4f}, p={p_f:.3e}, CD={cd:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
