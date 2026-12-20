#!/usr/bin/env python3
"""Aggregate downstream n200/n300 compaction results for ranker ablation models."""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "route_b", "p1_gaps")
ABL = os.path.join(BASE, "ranker_ablation")
DOWN = os.path.join(ABL, "downstream")


def main() -> int:
    files = sorted(glob.glob(os.path.join(DOWN, "*.csv")))
    if not files:
        print("no downstream results")
        return 1
    rows = []
    for p in files:
        d = pd.read_csv(p)
        tag = os.path.basename(p)[:-4]
        key = tag
        if key.startswith("feat_"):
            key = key[len("feat_"):]
        elif key.startswith("size_"):
            key = key[len("size_"):]
        rows.append({"tag": key, "downstream_file": tag, "n": len(d), "cost": d.cost.mean(),
                     "post_gain": d.post_gain.mean(),
                     "time_s": d.time_ms.mean() / 1000.0})
    df = pd.DataFrame(rows)
    # static_swap baseline on n200/n300 seeds 1-4
    st = pd.read_csv(os.path.join(ROOT, "results/main11/raw/variants/static_swap.csv"))
    st = st[st.instance.isin(["n200", "n300"]) & st.seed.isin([1, 2, 3, 4])]
    st_cost = st.cost.mean()
    full_cost = df.loc[df.tag == "full_local_37", "cost"]
    full_cost = float(full_cost.iloc[0]) if len(full_cost) else np.nan
    df["delta_vs_static"] = df.cost - st_cost
    df["delta_vs_full37"] = df.cost - full_cost
    df = df.sort_values("cost")
    df.to_csv(os.path.join(ABL, "RANKER_ABLATION_DOWNSTREAM.csv"), index=False)
    off = pd.read_csv(os.path.join(ABL, "ranker_ablation.csv"))
    off_cols = ["tag", "n_feats", "val_all_auc", "val_all_recall@5%",
                "diag_all_auc", "diag_all_recall@5%"]
    merged = off[off_cols].merge(df, on="tag", how="inner")
    lines = ["# Route B ranker ablation: downstream compaction on n200/n300 (seeds 1-4)\n",
             f"- static_swap baseline = {st_cost:.6f}; full_local_37 = {full_cost:.6f}\n",
             "| config | feats | val AUC | diag AUC | diag rec@5% | n200/n300 cost | delta vs static | delta vs full37 | time (s) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in merged.iterrows():
        lines.append(f"| {r.tag} | {int(r.n_feats)} | {r.val_all_auc:.3f} | "
                     f"{r.diag_all_auc:.3f} | {r['diag_all_recall@5%']:.3f} | "
                     f"{r.cost:.6f} | {r.delta_vs_static:+.6f} | {r.delta_vs_full37:+.6f} | "
                     f"{r.time_s:.1f} |")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(ABL, "RANKER_ABLATION_DOWNSTREAM.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
