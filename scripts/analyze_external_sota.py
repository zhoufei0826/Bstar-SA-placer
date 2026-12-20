#!/usr/bin/env python3
"""Compare external-SOTA-style analytical placements with our solver under the
same cost/legality standard.

Reads:
  results/external_sota/runs.csv          (from scripts/run_external_sota.py)
  results/p0/fixed_outline/u{50..80}_static.csv
  results/route_b/p0_gaps/fixed_outline/u{50..80}_{static_swap,learn_B}.csv
  results/main11/raw/variants/{static_swap,hybrid_swap}.csv
  results/p0/main30/{static_swap,hybrid_swap}.csv
  results/route_b/clean/learn_insert.csv

Writes results/external_sota/REPORT.md + CSV summaries.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(ROOT, "results", "external_sota")
INST = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
UTILS = [(0.5, "u50"), (0.6, "u60"), (0.7, "u70"), (0.8, "u80")]


def wp(d):
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d).pvalue)
    except Exception:
        return 1.0


def load_ours_fixed():
    frames = []
    for u, tag in UTILS:
        p = os.path.join(ROOT, "results/p0/fixed_outline", f"{tag}_static.csv")
        if os.path.exists(p):
            d = pd.read_csv(p); d["method"] = "static_swap_p0"; d["util"] = u; frames.append(d)
        for name, m in [("static_swap", "static_swap_rb"), ("learn_B", "learn_insert_rb")]:
            p = os.path.join(ROOT, "results/route_b/p0_gaps/fixed_outline", f"{tag}_{name}.csv")
            if os.path.exists(p):
                d = pd.read_csv(p); d["method"] = m; d["util"] = u; frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["total_area"] = df["area"] * (1.0 - df["whitespace"])
    df["side"] = np.sqrt((1.0 + df["util"]) * df["total_area"])
    df["feasible"] = (df["width"] <= df["side"] + 1e-6) & (df["height"] <= df["side"] + 1e-6)
    return df


def load_ours_free():
    frames = []
    for m in ("static_swap", "hybrid_swap"):
        a = pd.read_csv(os.path.join(ROOT, "results/main11/raw/variants", m + ".csv"))
        a = a[a.seed <= 20].copy(); a["method"] = m
        b = pd.read_csv(os.path.join(ROOT, "results/p0/main30", m + ".csv"))
        b = b[b.seed >= 21].copy(); b["method"] = m
        frames += [a, b]
    d = pd.read_csv(os.path.join(ROOT, "results/route_b/clean/learn_insert.csv"))
    d["method"] = "learn_insert"; frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    return df[df.instance.isin(INST)]


def main() -> int:
    runs = pd.read_csv(os.path.join(EXT, "runs.csv"))
    runs = runs[runs["legal"] == "legal"].copy()
    runs["method"] = runs["method"].astype(str)
    runs["outline_util"] = runs["outline_util"].astype(float)
    runs["is_free"] = runs["algo"].str.endswith("_free")
    # external fixed-outline
    fixed = runs[~runs["is_free"]].copy()
    fixed["total_area"] = fixed["area"] * (1.0 - fixed["whitespace"])
    fixed["side"] = np.sqrt((1.0 + fixed["outline_util"]) * fixed["total_area"])
    fixed["feasible"] = (fixed["width"] <= fixed["side"] + 1e-6) & (fixed["height"] <= fixed["side"] + 1e-6)
    fixed["cost"] = fixed["cost"].astype(float)
    fixed["gen_time_s"] = fixed["gen_time_s"].astype(float)
    ext_fixed = fixed.groupby(["outline_util", "method", "instance"]).agg(
        cost=("cost", "mean"), feas=("feasible", "mean"),
        time_s=("gen_time_s", "mean"), n=("seed", "count")).reset_index()

    ours_fixed = load_ours_fixed()
    ours_fixed_agg = ours_fixed.groupby(["util", "method", "instance"]).agg(
        cost=("cost", "mean"), feas=("feasible", "mean"), time_s=("time_ms", "mean")).reset_index()
    ours_fixed_agg["time_s"] = ours_fixed_agg["time_s"] / 1000.0

    lines = ["# External-SOTA-style comparison (unified cost / legality)\n",
             "External methods are reproducible analytical-placement reimplementations "
             "(RePlAce-style Nesterov WA+density, DREAMPlace-style Adam WA+density, "
             "AutoDMP-style per-design 8-config search); every placement is legalized and "
             "scored by `floorplan.exe --eval-placement` with the repository's exact "
             "cost and legality checker. Seeds 1-3 are external initializations; our "
             "results use 30 seeds (P0 static) or 10 seeds (Route B fixed-outline).\n"]
    # fixed outline summary
    lines += ["## Fixed-outline comparison (11 instances)\n",
              "| util | method | mean cost | feasible | time (s) | vs static_swap | vs learn_insert |",
              "|---|---|---:|---:|---:|---:|---:|"]
    paired_rows = []
    for u, _ in UTILS:
        sub_ext = ext_fixed[ext_fixed.outline_util == u]
        for m in ["replace_style", "dreamplace_style", "autodmp_style"]:
            e = sub_ext[sub_ext.method == m]
            if e.empty:
                continue
            c = e.cost.mean()
            feas = e.feas.mean() * 100
            tm = e.time_s.mean()
            # paired per-instance deltas vs our methods
            refs = {}
            for om in ["static_swap_p0", "learn_insert_rb"]:
                o = ours_fixed_agg[(ours_fixed_agg.util == u) & (ours_fixed_agg.method == om)]
                mm = e.merge(o, on="instance", suffixes=("_e", "_o"))
                d = mm.cost_e - mm.cost_o
                refs[om] = (d.mean(), wp(d))
                paired_rows.append({"util": u, "external": m, "reference": om,
                                    "mean_diff": d.mean(), "wins": int((d < 0).sum()),
                                    "losses": int((d > 0).sum()), "p": wp(d)})
            lines.append(f"| {u:.2f} | {m} | {c:.4f} | {feas:.1f}% | {tm:.2f} | "
                         f"{refs['static_swap_p0'][0]:+.4f} (p={refs['static_swap_p0'][1]:.3g}) | "
                         f"{refs['learn_insert_rb'][0]:+.4f} (p={refs['learn_insert_rb'][1]:.3g}) |")
        for om, label in [("static_swap_p0", "our static_swap (P0, 30 seeds)"),
                          ("learn_insert_rb", "our learn_insert (Route B, 10 seeds)")]:
            o = ours_fixed_agg[(ours_fixed_agg.util == u) & (ours_fixed_agg.method == om)]
            if not o.empty:
                lines.append(f"| {u:.2f} | {label} | {o.cost.mean():.4f} | "
                             f"{o.feas.mean()*100:.1f}% | {o.time_s.mean():.2f} | - | - |")
    lines.append("")
    pd.DataFrame(paired_rows).to_csv(os.path.join(EXT, "external_vs_ours_fixed.csv"), index=False)
    ext_fixed.to_csv(os.path.join(EXT, "external_fixed_summary.csv"), index=False)

    # free outline: external placements evaluated with free-outline cost
    free = runs[runs["is_free"]].copy()
    free["cost"] = free["cost"].astype(float)
    ext_free = free.groupby(["outline_util", "method", "instance"]).agg(
        cost=("cost", "mean")).reset_index()
    ours_free = load_ours_free()
    ours_free_agg = ours_free.groupby(["method", "instance"]).agg(cost=("cost", "mean")).reset_index()
    lines += ["## Free-outline cost of external placements (same placements, alpha=0.5)\n",
              "| gen util | method | mean free cost | vs static_swap | vs learn_insert |",
              "|---|---|---:|---:|---:|"]
    for u, _ in UTILS:
        for m in ["replace_style", "dreamplace_style", "autodmp_style"]:
            e = ext_free[(ext_free.outline_util == u) & (ext_free.method == m)]
            if e.empty:
                continue
            ds = []
            for om in ["static_swap", "learn_insert"]:
                o = ours_free_agg[ours_free_agg.method == om]
                mm = e.merge(o, on="instance", suffixes=("_e", "_o"))
                ds.append((mm.cost_e - mm.cost_o).mean())
            lines.append(f"| {u:.2f} | {m} | {e.cost.mean():.4f} | {ds[0]:+.4f} | {ds[1]:+.4f} |")
    for om in ["static_swap", "hybrid_swap", "learn_insert"]:
        o = ours_free_agg[ours_free_agg.method == om]
        lines.append(f"| - | our {om} | {o.cost.mean():.4f} | - | - |")
    lines.append("")
    ext_free.to_csv(os.path.join(EXT, "external_free_summary.csv"), index=False)

    # timing
    lines += ["## Generation runtime\n",
              "| method | mean placement-generation time (s) |\n|---|---:|"]
    for m in ["replace_style", "dreamplace_style", "autodmp_style"]:
        e = fixed[fixed.method == m]
        if not e.empty:
            lines.append(f"| {m} | {e.gen_time_s.mean():.2f} |")
    # modern designs comparison (free outline; util 0.5)
    mod_path = os.path.join(ROOT, "results/external_sota_modern/runs.csv")
    if os.path.exists(mod_path):
        mr = pd.read_csv(mod_path)
        mr = mr[mr["legal"] == "legal"].copy()
        mr["outline_util"] = mr["outline_util"].astype(float)
        mr["is_free"] = mr["algo"].str.endswith("_free")
        mfree = mr[mr["is_free"]]
        mf = mfree.groupby(["method", "instance"]).agg(cost=("cost", "mean")).reset_index()
        ours_m = {}
        for om in ("static_swap", "hybrid_swap", "learn_insert"):
            p = os.path.join(ROOT, "results/modern", "route_b" if om == "learn_insert" else "", om + ".csv")
            if not os.path.exists(p):
                p = os.path.join(ROOT, "results/modern", om + ".csv")
            if os.path.exists(p):
                od = pd.read_csv(p)
                ours_m[om] = od.groupby("instance")["cost"].mean()
        lines += ["## Modern designs: free-outline cost of external placements (util 0.5)",
                  "| method | mean free cost | vs static_swap | vs learn_insert |",
                  "|---|---:|---:|---:|"]
        for m in ["replace_style", "dreamplace_style", "autodmp_style"]:
            e = mf[mf.method == m]
            if e.empty:
                continue
            ds = []
            for om in ("static_swap", "learn_insert"):
                if om in ours_m:
                    mm = e.merge(ours_m[om].rename("o"), left_on="instance", right_index=True)
                    ds.append((mm.cost - mm.o).mean())
                else:
                    ds.append(float("nan"))
            lines.append(f"| {m} | {e.cost.mean():.4f} | {ds[0]:+.4f} | {ds[1]:+.4f} |")
        for om, s_ in ours_m.items():
            lines.append(f"| our {om} | {s_.mean():.4f} | - | - |")
        lines.append("")

    lines += ["",
              "Our solver runtimes for reference (30 seeds, 11 instances): "
              f"`static_swap` {ours_free[ours_free.method=='static_swap'].time_ms.mean()/1000:.2f}s, "
              f"`hybrid_swap` {ours_free[ours_free.method=='hybrid_swap'].time_ms.mean()/1000:.2f}s, "
              f"`learn_insert` {ours_free[ours_free.method=='learn_insert'].time_ms.mean()/1000:.2f}s "
              "per run (including the evaluation budget). External tools use their own fixed "
              "iteration counts and do not share our evaluation budget, so runtime is reported "
              "separately rather than used as a matched budget.\n"]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(EXT, "REPORT.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
