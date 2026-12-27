#!/usr/bin/env python3
"""Compare official-tool layouts with our solver under one evaluation standard.

All external numbers come from ``floorplan.exe --eval-placement`` (the scripts
``run_dreamplace.py`` / ``run_replace.py`` / ``run_autodmp.py`` write the CSVs);
only the tables are produced here.  Runs on the Windows Python (pandas/scipy).

Reads
  results/external_sota_official/runs_<tool>_<variant>.csv
  results/p0/fixed_outline/u{50..80}_static.csv              (static SA, no compaction, 30 seeds)
  results/route_b/p0_gaps/fixed_outline/u{50..80}_{static_swap,learn_B}.csv  (10 seeds)
  results/main11/raw/variants/{static_swap,hybrid_swap}.csv   (free outline, seeds 1-20)
  results/p0/main30/{static_swap,hybrid_swap}.csv             (free outline, seeds 21-30)
  results/route_b/clean/learn_insert.csv                      (free outline, 30 seeds)
Writes
  results/external_sota_official/OFFICIAL_REPORT.md, official_vs_ours_fixed.csv,
  official_runs_scored.csv

The official-tool runs were made before the GSRC loader fix (2026-12-26):
``bench.py``'s ``sizes="cpp"`` path is a port of the pre-fix ``loadGsrs``, so the
external layouts on n50/n100/n200/n300 and their ``--eval-placement`` scores
belong to the inflated pre-fix instances.  Do not regenerate OFFICIAL_REPORT.md
until the tools have been re-run on the corrected benchmarks (``bench.py``'s
``cpp`` path must follow the fixed loader first); otherwise the post-fix "ours"
rows read from results/ would be compared with pre-fix external rows.
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "results", "external_sota_official")
INST = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
UTILS = [0.5, 0.6, 0.7, 0.8]


def wp(d):
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d).pvalue)
    except Exception:
        return 1.0


def load_official():
    frames = []
    skip = {"smoke", "gpucheck", "cpucheck"}
    for p in sorted(glob.glob(os.path.join(OUT, "runs_*.csv"))):
        base = os.path.splitext(os.path.basename(p))[0]
        parts = base.split("_")
        tool, variant = parts[1], "_".join(parts[2:])
        if variant in skip:
            continue
        d = pd.read_csv(p)
        d["tool"], d["variant"] = tool, variant
        d["method"] = tool if variant == "default" else "%s[%s]" % (tool, variant)
        frames.append(d)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost_fixed", "cost_free", "hpwl", "raw_cost_fixed", "width", "height",
              "tool_wall_s", "util", "seed", "area", "whitespace"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["scored"] = df["cost_fixed"].notna() if "cost_fixed" in df else pd.Series(True, index=df.index)
    return df[df["instance"].isin(INST)].copy()


def load_ours_fixed():
    frames = []
    for u in UTILS:
        tag = "u%d" % int(u * 100)
        p = os.path.join(ROOT, "results/p0/fixed_outline", tag + "_static.csv")
        if os.path.exists(p):
            d = pd.read_csv(p)
            d["method"] = "static"  # static-tuned SA WITHOUT compaction
            d["util"] = u
            frames.append(d)
        for name, m in [("static_swap", "static_swap"), ("learn_B", "learn_insert")]:
            p = os.path.join(ROOT, "results/route_b/p0_gaps/fixed_outline", tag + "_" + name + ".csv")
            if os.path.exists(p):
                d = pd.read_csv(p)
                d["method"] = m
                d["util"] = u
                frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["total_area"] = df["area"] * (1.0 - df["whitespace"])
    df["side"] = np.sqrt((1.0 + df["util"]) * df["total_area"])
    df["feasible"] = (df["width"] <= df["side"] + 1e-6) & (df["height"] <= df["side"] + 1e-6)
    return df[df["instance"].isin(INST)].copy()


def load_ours_free():
    frames = []
    for m in ("static_swap", "hybrid_swap"):
        a = pd.read_csv(os.path.join(ROOT, "results/main11/raw/variants", m + ".csv"))
        a = a[a.seed <= 20].copy()
        a["method"] = m
        b = pd.read_csv(os.path.join(ROOT, "results/p0/main30", m + ".csv"))
        b = b[b.seed >= 21].copy()
        b["method"] = m
        frames += [a, b]
    d = pd.read_csv(os.path.join(ROOT, "results/route_b/clean/learn_insert.csv"))
    d["method"] = "learn_insert"
    frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    return df[df["instance"].isin(INST)].copy()


def mean_inst(d, col):
    """Mean over instances of the per-instance mean over seeds."""
    return d.groupby("instance")[col].mean().mean()


def main() -> int:
    off = load_official()
    ours_fixed = load_ours_fixed()
    ours_free = load_ours_free()
    L = ["# Official external SOTA under the unified evaluation\n",
         "Every external layout was produced by the **official tool** (versions and commands in "
         "`ENVIRONMENT.md` and the README section) and scored by `bin/floorplan.exe "
         "--eval-placement` exactly like our own runs (fixed outline: `HPWL/HPWL0 + 10*overflow`, "
         "die side `sqrt((1+util)*A0)`; free outline: `0.5*A/A0 + 0.5*HPWL/HPWL0`).  The external "
         "tools optimise their own objectives (HPWL / density / PPA proxies) inside the given die "
         "and do not share our evaluation budget, so only cost, legality and feasibility are "
         "compared here; runtime is reported separately.\n"]
    if off.empty:
        L.append("_No official runs found._\n")
    else:
        ok = off[off["scored"] & off["legal"].astype(str).eq("legal")
                 & off["feasible"].astype(str).eq("True")].copy()
        # ---- fixed outline, per util / method ----
        L += ["## Fixed outline (11 instances, mean of per-instance seed means)\n",
              "| util | method | runs | scored | legal | feasible | mean cost | tool time (s) | vs static_swap | vs learn_insert |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        rows = []
        for u in UTILS:
            sub = off[(off["util"] - u).abs() < 1e-6]
            for m, e in sub.groupby("method"):
                c = e.groupby("instance")["cost_fixed"].mean().dropna()
                sc = e[e["scored"]]
                leg = (sc["legal"].astype(str) == "legal").mean() * 100 if len(sc) else 0.0
                feas = sc["feasible"].astype(str).eq("True").mean() * 100 if len(sc) else 0.0
                tm = e["tool_wall_s"].mean()
                cells = []
                for ref in ("static_swap", "learn_insert"):
                    o = ours_fixed[(ours_fixed["util"] == u) & (ours_fixed["method"] == ref)]
                    if not len(o):
                        cells.append("-")
                        continue
                    oc = o.groupby("instance")["cost"].mean()
                    common = c.index.intersection(oc.index)
                    if not len(common):
                        cells.append("-")
                        continue
                    d = c.loc[common].to_numpy() - oc.loc[common].to_numpy()
                    cells.append("%+.4f (%d/%d, p=%.3g)" % (d.mean(), (d < 0).sum(),
                                                            (d > 0).sum(), wp(d)))
                    rows.append({"util": u, "method": m, "ref": ref,
                                 "mean_diff": float(d.mean()), "wins": int((d < 0).sum()),
                                 "losses": int((d > 0).sum()), "p": wp(d),
                                 "cost": float(c.mean()), "feasible_pct": feas,
                                 "legal_pct": leg, "time_s": tm})
                L.append("| %.2f | %s | %d | %d | %.1f%% | %.1f%% | %.4f | %.2f | %s | %s |"
                         % (u, m, len(e), int(e["scored"].sum()), leg, feas, c.mean(), tm,
                            cells[0], cells[1]))
            for ref, label in [("static", "our static SA, no compaction (30 seeds)"),
                               ("static_swap", "our static_swap (10 seeds)"),
                               ("learn_insert", "our learn_insert (fixed, Route B; 10 seeds)")]:
                o = ours_fixed[(ours_fixed["util"] == u) & (ours_fixed["method"] == ref)]
                if len(o):
                    L.append("| %.2f | **%s** | %d | %d | %.1f%% | %.1f%% | %.4f | %.2f | - | - |"
                             % (u, label, len(o), len(o),
                                (o["legal"].astype(str) == "legal").mean() * 100,
                                o["feasible"].mean() * 100, mean_inst(o, "cost"),
                                o["time_ms"].mean() / 1000.0))
        L.append("")
        if rows:
            pd.DataFrame(rows).to_csv(os.path.join(OUT, "official_vs_ours_fixed.csv"), index=False)
        off.to_csv(os.path.join(OUT, "official_runs_scored.csv"), index=False)
        # ---- per instance ----
        L += ["## Per-instance fixed-outline cost (mean over seeds, all runs incl. failures)\n",
              "| instance | " + " | ".join(m for m in sorted(off["method"].unique()))
              + " | static_swap |", "|---|" + "---:|" * (off["method"].nunique() + 1)]
        for inst in INST:
            cells = []
            for m in sorted(off["method"].unique()):
                e = off[(off["instance"] == inst) & (off["method"] == m)]
                v = e["cost_fixed"].dropna()
                cells.append("%.3f (%d)" % (v.mean(), len(v)) if len(v) else "-")
            o = ours_fixed[(ours_fixed["instance"] == inst) & (ours_fixed["method"] == "static_swap")]
            ocost = o.groupby("util")["cost"].mean().mean() if len(o) else float("nan")
            L.append("| %s | %s | %.3f |" % (inst, " | ".join(cells), ocost))
        L.append("")
        # ---- free outline of the same layouts ----
        L += ["## Free-outline cost of the same layouts (alpha = 0.5)\n",
              "| util (die) | method | mean free cost | vs static_swap | vs learn_insert |",
              "|---|---|---:|---:|---:|"]
        of = ours_free.groupby(["method", "instance"])["cost"].mean()
        for u in UTILS:
            sub = off[(off["util"] - u).abs() < 1e-6]
            for m, e in sub.groupby("method"):
                c = e.groupby("instance")["cost_free"].mean().dropna()
                cells = []
                for ref in ("static_swap", "learn_insert"):
                    if ref not in of.index.get_level_values(0):
                        cells.append("-")
                        continue
                    oc = of[ref]
                    common = c.index.intersection(oc.index)
                    if not len(common):
                        cells.append("-")
                        continue
                    cells.append("%+.4f" % (c.loc[common].to_numpy() - oc.loc[common].to_numpy()).mean())
                L.append("| %.2f | %s | %.4f | %s | %s |" % (u, m, c.mean(), cells[0], cells[1]))
        for m in ("static_swap", "hybrid_swap", "learn_insert"):
            if m in of.index.get_level_values(0):
                L.append("| - | **our %s** | %.4f | - | - |" % (m, of[m].mean()))
        L.append("")
        # ---- runtime ----
        L += ["## Runtime (per run, tool time as measured by the runner)\n",
              "| method | mean | median | max |", "|---|---:|---:|---:|"]
        for m, e in off.groupby("method"):
            t = e["tool_wall_s"].dropna()
            if len(t):
                L.append("| %s | %.2f s | %.2f s | %.2f s |" % (m, t.mean(), t.median(), t.max()))
        L.append("")
        # ---- failures ----
        bad = off[~off["scored"] | (off["legal"].astype(str) != "legal")
                  | off["feasible"].astype(str).ne("True")]
        if len(bad):
            L += ["## Runs that failed, were illegal or did not fit the outline\n",
                  "| method | instance | util | seed | legal | feasible | note |",
                  "|---|---|---|---:|---|---|---|"]
            for _, r in bad.iterrows():
                note = str(r.get("error", ""))
                if not note and str(r.get("dp_nan", "")) not in ("", "nan"):
                    note = "GP objective diverged (Obj NaN)"
                L.append("| %s | %s | %s | %s | %s | %s | %s |"
                         % (r["method"], r["instance"], r["util"], r["seed"],
                            r.get("legal", ""), r.get("feasible", ""), note[:80]))
            L.append("")
    with open(os.path.join(OUT, "OFFICIAL_REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
