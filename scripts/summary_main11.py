#!/usr/bin/env python3
"""Regenerate results/main11/summary/ and results/main11/README.md.

Sources are the same as analyze_p0.load_main30(): seeds 1-20 of the four
canonical groups come from results/main11/raw/runs.csv (`static` / `adaptive`
there are `static_ref` / `adaptive_official`), the other variants from
results/main11/raw/variants/, seeds 21-30 from results/p0/main30/, and the two
extra baselines from results/p0/sota/ (30 seeds in one file).

Outputs
    summary/variants_cost.csv            per (instance, variant) mean/std cost, ws, time
    summary/variants_vs_<ref>.csv        per-instance paired diff + 95% CI (seeds matched)
    summary/statistics/wilcoxon_holm_vs_<ref>.csv   per-instance Wilcoxon, Holm across instances
    summary/REPORT_TABLES.md             30-seed overall table
    README.md                            20-seed per-instance tables (seeds 1-20 only)
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "main11")
RAW = os.path.join(BASE, "raw")
OUT = os.path.join(BASE, "summary")
INST = ["apte", "xerox", "hp", "ami33", "ami49",
        "n10", "n30", "n50", "n100", "n200", "n300"]
CANON = {"baseline": "baseline", "static": "static_ref",
         "adaptive": "adaptive_official", "eps0": "eps0"}
VARIANTS = ["baseline", "static_ref", "static_post", "static_swap",
            "adaptive_official", "adaptive_best2", "adaptive_composite",
            "adaptive_restart", "adaptive_post", "adaptive_swap", "adaptive_hybrid",
            "adaptive_hybrid_post", "adaptive_hybrid_c1_post", "hybrid_swap", "eps0",
            "sp", "parquet"]
REFS = ["static_swap", "static_ref", "static_post", "baseline"]
GROUPS = [("baseline", "Baseline"), ("static_ref", "Static"),
          ("adaptive_official", "Adaptive"), ("eps0", "ε=0")]

os.makedirs(os.path.join(OUT, "statistics"), exist_ok=True)


def load() -> pd.DataFrame:
    parts = []
    runs = pd.read_csv(os.path.join(RAW, "runs.csv"))
    runs = runs[runs["seed"] <= 20]
    for algo, method in CANON.items():
        d = runs[runs["algo"] == algo].copy()
        d["variant"] = method
        parts.append(d)
    for name in VARIANTS:
        if name not in CANON.values():
            p = os.path.join(RAW, "variants", name + ".csv")
            if os.path.exists(p):
                d = pd.read_csv(p)
                d = d[d["seed"] <= 20].copy()
                d["variant"] = name
                parts.append(d)
        p30 = os.path.join(ROOT, "results", "p0", "main30", name + ".csv")
        if os.path.exists(p30):
            d = pd.read_csv(p30)
            d = d[d["seed"] >= 21].copy()
            d["variant"] = name
            parts.append(d)
        psota = os.path.join(ROOT, "results", "p0", "sota", name + ".csv")
        if os.path.exists(psota):
            d = pd.read_csv(psota).copy()
            d["variant"] = name
            parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    d = d[d["legal"] == "legal"].drop_duplicates(["variant", "instance", "seed"])
    return d


def paired_diff(data: pd.DataFrame, v: str, ref: str, inst: str) -> np.ndarray:
    """Per-seed cost differences v - ref on one instance (seeds matched by value)."""
    a = data[(data["variant"] == v) & (data["instance"] == inst)].sort_values("seed")
    b = data[(data["variant"] == ref) & (data["instance"] == inst)].sort_values("seed")
    m = a[["seed", "cost"]].merge(b[["seed", "cost"]], on="seed", suffixes=("_a", "_b"))
    return (m["cost_a"] - m["cost_b"]).to_numpy()


def paired_table(data: pd.DataFrame, ref: str) -> pd.DataFrame:
    rows = []
    for v in VARIANTS:
        if v == ref:
            continue
        for inst in INST:
            diff = paired_diff(data, v, ref, inst)
            n = len(diff)
            if n == 0:
                continue
            se = diff.std(ddof=1) / np.sqrt(n) if n > 1 else 0.0
            rows.append({"instance": inst, "variant": v, "ref": ref, "n": n,
                         "diff": diff.mean(), "se": se,
                         "lo": diff.mean() - 1.96 * se,
                         "hi": diff.mean() + 1.96 * se,
                         "sig": "yes" if abs(diff.mean()) > 1.96 * se else "no",
                         "wins": int((diff < 0).sum())})
    return pd.DataFrame(rows)


def wilcoxon_holm(data: pd.DataFrame, ref: str) -> pd.DataFrame:
    rows = []
    for v in VARIANTS:
        if v == ref:
            continue
        ps, ns = [], []
        for inst in INST:
            diff = paired_diff(data, v, ref, inst)
            if len(diff) < 5 or not np.any(np.abs(diff) > 1e-15):
                continue
            ps.append(float(stats.wilcoxon(diff).pvalue))
            ns.append(inst)
        adj = np.full(len(ps), np.nan)
        if ps:
            order = np.argsort(ps)
            running = 0.0
            for rank, idx in enumerate(order):
                running = max(running, (len(ps) - rank) * ps[idx])
                adj[idx] = min(1.0, running)
        rows.append({"variant": v, "ref": ref, "n_inst": len(ns),
                     "n_sig": int((adj < 0.05).sum()),
                     "sig_instances": ",".join(ns[i] for i in range(len(ns)) if adj[i] < 0.05)})
    return pd.DataFrame(rows)


def write_readme(d20: pd.DataFrame) -> None:
    def cell(v, inst, col):
        g = d20[(d20["variant"] == v) & (d20["instance"] == inst)][col]
        return float(g.mean())

    def star_diff(v, inst):
        diff = paired_diff(d20, v, "baseline", inst)
        se = diff.std(ddof=1) / np.sqrt(len(diff))
        sig = abs(diff.mean()) > 1.96 * se
        return f"{diff.mean():+.4f}{'*' if sig else ''}"

    L = ["# 11 实例主表实验结果（MCNC 5 + GSRC hard 6）", "",
         "## 1. 实验设置", "",
         "- 实例：MCNC `apte/xerox/hp/ami33/ami49` + GSRC `n10/n30/n50/n100/n200/n300`，共 **11 个**；",
         "- 规范四组：`baseline`、`static`（0.20/0.60/0.20）、`adaptive`（默认 reward=call）、`eps0`；",
         "- 改进变体：`static_post`、`static_swap`、`adaptive_best2`、`adaptive_composite`、`adaptive_restart`、",
         "  `adaptive_post`、`adaptive_swap`、`adaptive_hybrid`、`adaptive_hybrid_post`、`hybrid_swap`、",
         "  `adaptive_hybrid_c1_post`；`static_ref`/`adaptive_official` 由规范组直接派生；",
         "- 种子：1–20；配置：`config/default.conf`（α=0.5，预算 100000+2000·n，K=100，window=5000，ε=0.05）；",
         "- 所有运行均带 `--check`，布局合法；运行环境 WSL2 Ubuntu `g++ 13.3.0`；",
         "- GSRC 模块尺寸由 `loadGsrs` 只读取坐标对得到（模块名中的数字与顶点数不计入包围盒）；",
         "  n50/n100/n200/n300 的行在修正该加载器后重跑（`scripts/rerun_a0fix.py`），MCNC 与 n10/n30 不受影响。", ""]
    for title, col, fmt in [("## 2. 四组规范结果：空白率（%）", "whitespace", "{:.2f}"),
                            ("## 3. 四组规范结果：归一化代价", "cost", "{:.4f}")]:
        L += [title, "", "| 实例 | Baseline | Static | Adaptive | ε=0 |", "|---|---:|---:|---:|---:|"]
        for inst in INST:
            vals = []
            for v, _ in GROUPS:
                x = cell(v, inst, col)
                vals.append(fmt.format(x * 100 if col == "whitespace" else x))
            L.append(f"| {inst} | " + " | ".join(vals) + " |")
        L.append("")
    L += ["## 4. 配对代价差 vs Baseline（负值更好；`*` = 95% CI 不含 0）", "",
          "| 实例 | Static | Adaptive | ε=0 |", "|---|---:|---:|---:|"]
    for inst in INST:
        L.append(f"| {inst} | {star_diff('static_ref', inst)} | "
                 f"{star_diff('adaptive_official', inst)} | {star_diff('eps0', inst)} |")
    L.append("")
    vs_ref = paired_table(d20, "static_ref")
    order = sorted((v for v in VARIANTS if v not in ("sp", "parquet")),
                   key=lambda v: d20[d20["variant"] == v]["cost"].mean())
    ref_mean = d20[d20["variant"] == "static_ref"]["cost"].mean()
    L += ["## 5. 各变体总体归一化代价（11 实例等权平均，越小越好）", "",
          "| 变体 | 总体代价 | 相对 static_ref |", "|---|---:|---:|"]
    for v in order:
        m = d20[d20["variant"] == v]["cost"].mean()
        L.append(f"| {v} | {m:.4f} | {m - ref_mean:+.4f} |")
    L += ["", "## 6. 各变体 vs static_ref 的配对差（11 实例平均）", "",
          "| 变体 | 平均配对差 | 显著实例数/11 |", "|---|---:|---:|"]
    for v in order:
        t = vs_ref[vs_ref["variant"] == v]
        L.append(f"| {v} | {t['diff'].mean():+.5f} | {int((t['sig'] == 'yes').sum())}/{len(t)} |")
    L += ["", "## 7. 文件说明", "",
          "- `raw/runs.csv`：规范四组 11 实例 × 20 种子 = 880 行；",
          "- `raw/variants/*.csv`：13 个变体各 220 行（其中 static_ref/adaptive_official 由规范组派生）；",
          "- `raw/traces/`、`raw/placements/`：种子 1 的轨迹与最优布局（44 组），由修正后的二进制重新采集",
          "  （`python scripts/rerun_main11_seed1.py`，逐项校验与 `raw/runs.csv` 的种子 1 代价一致）；",
          "- `summary/`：`REPORT_TABLES.md`（30 种子总表）、`variants_cost.csv`、`paired_vs_baseline.csv`、",
          "  `variants_vs_*.csv`、`statistics/`。均由 `python scripts/summary_main11.py` 生成，本文件亦然。", "",
          "> 说明：本目录为新增的 11 实例实验结果，未覆盖仓库原有 `results/` 数据；",
          "> n10 数据由官方 GSRC `n10.blocks/nets/pl` 转换为仓库格式（转换脚本：`scripts/convert_gsrc.py`，",
          "> 可用 `python scripts/convert_gsrc.py --selftest` 做合成样例与 n10 往返自检）；",
          "> GSRC n50–n300 的全部行已按 `loadGsrs` 修正（2026-12-26）用修正后的二进制重跑并合并，",
          "> MCNC 与 n10/n30 不受该修正影响（重跑行与原行逐种子一致）。"]
    with open(os.path.join(BASE, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main() -> int:
    data = load()
    cost_rows = []
    for v in VARIANTS:
        for inst in INST:
            g = data[(data["variant"] == v) & (data["instance"] == inst)]
            if len(g) == 0:
                continue
            cost_rows.append({"instance": inst, "variant": v, "n": len(g),
                              "cost_mean": g["cost"].mean(),
                              "cost_std": g["cost"].std(ddof=1),
                              "ws_mean": g["whitespace"].mean(),
                              "time_mean": g["time_ms"].mean()})
    cost = pd.DataFrame(cost_rows)
    cost.to_csv(os.path.join(OUT, "variants_cost.csv"), index=False)

    for ref in REFS:
        t = paired_table(data, ref)
        t.to_csv(os.path.join(OUT, f"variants_vs_{ref}.csv"), index=False)
        wilcoxon_holm(data, ref).to_csv(
            os.path.join(OUT, "statistics", f"wilcoxon_holm_vs_{ref}.csv"), index=False)
    paired_table(data, "baseline").to_csv(os.path.join(OUT, "paired_vs_baseline.csv"), index=False)

    # 30-seed overall table
    sig = {}
    p = os.path.join(OUT, "statistics", "wilcoxon_holm_vs_static_swap.csv")
    if os.path.exists(p):
        d = pd.read_csv(p)
        sig = dict(zip(d["variant"], d["n_sig"].astype(str) + "/" + d["n_inst"].astype(str)))
    full = {v for v in VARIANTS
            if (cost[cost["variant"] == v]["n"] == 30).all() and (cost["variant"] == v).sum() == len(INST)}
    lines = ["| variant | mean cost | ws% | delta vs static_ref | delta vs static_swap "
             "| Holm-sig. instances vs static_swap |", "|---|---:|---:|---:|---:|---:|"]
    ref_mean = data[data["variant"] == "static_ref"]["cost"].mean()
    swap_mean = data[data["variant"] == "static_swap"]["cost"].mean()
    for v in VARIANTS:
        if v not in full:
            continue
        g = data[data["variant"] == v]
        lines.append(f"| `{v}` | {g['cost'].mean():.4f} | {g['whitespace'].mean() * 100:.2f}% "
                     f"| {g['cost'].mean() - ref_mean:+.5f} | {g['cost'].mean() - swap_mean:+.5f} "
                     f"| {sig.get(v, '-')} |")
    with open(os.path.join(OUT, "REPORT_TABLES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    write_readme(data[data["seed"] <= 20])
    print(f"\nsummary -> {OUT}; README -> {os.path.join(BASE, 'README.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
