#!/usr/bin/env python3
"""Analyze Route B experiment CSVs: paired comparison vs a baseline."""
from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p[idx])
        prev = max(prev, val)
        adj[idx] = prev
    return adj


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--baseline", default="static_swap")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.dir, "*.csv")))
    frames = {os.path.basename(f)[:-4]: pd.read_csv(f) for f in files}
    if a.baseline not in frames:
        raise SystemExit(f"baseline {a.baseline} not in {list(frames)}")
    base = frames[a.baseline]
    lines = []
    lines.append(f"# Route B analysis ({a.dir})\n")
    lines.append(f"Baseline: `{a.baseline}`\n")
    rows = []
    for name, df in sorted(frames.items()):
        if name == a.baseline:
            continue
        m = base.merge(df, on=["instance", "seed"], suffixes=("_b", "_v"))
        if m.empty:
            continue
        m["diff"] = m["cost_v"] - m["cost_b"]
        overall = m["diff"].mean()
        overall_p = 1.0
        try:
            if m["diff"].abs().sum() > 0:
                overall_p = wilcoxon(m["diff"]).pvalue
        except Exception:
            pass
        wins = int((m["diff"] < -1e-12).sum())
        losses = int((m["diff"] > 1e-12).sum())
        rows.append((name, m["cost_v"].mean(), m["cost_b"].mean(), overall,
                     wins, losses, overall_p,
                     m["post_gain_v"].mean() if "post_gain_v" in m else float("nan"),
                     m["post_evals_v"].mean() if "post_evals_v" in m else float("nan"),
                     m["time_ms_v"].mean() if "time_ms_v" in m else float("nan"), len(m)))
        lines.append(f"## {name}\n")
        lines.append(f"- pairs={len(m)} mean_cost={m['cost_v'].mean():.6f} "
                     f"delta_vs_base={overall:+.6f} wins/losses={wins}/{losses} "
                     f"wilcoxon_p={overall_p:.4g}")
        pg = m["post_gain_v"].mean() if "post_gain_v" in m else float("nan")
        pe = m["post_evals_v"].mean() if "post_evals_v" in m else float("nan")
        tm = m["time_ms_v"].mean() if "time_ms_v" in m else float("nan")
        lines.append(f"- mean post_gain={pg:.5f} post_evals={pe:.0f} time_ms={tm:.0f}")
        lines.append("")
        lines.append("| instance | n | base | variant | delta | wins | losses | p |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        inst_rows = []
        pvals = []
        for inst in sorted(m["instance"].unique()):
            s = m[m["instance"] == inst]
            p = 1.0
            try:
                if s["diff"].abs().sum() > 0:
                    p = wilcoxon(s["diff"]).pvalue
            except Exception:
                pass
            pvals.append(p)
            inst_rows.append((inst, len(s), s["cost_b"].mean(), s["cost_v"].mean(),
                              s["diff"].mean(), int((s["diff"] < -1e-12).sum()),
                              int((s["diff"] > 1e-12).sum()), p))
        adj = holm(pvals) if pvals else []
        for (inst, n, cb, cv, d, w, l, p), pa in zip(inst_rows, adj):
            lines.append(f"| {inst} | {n} | {cb:.6f} | {cv:.6f} | {d:+.6f} | {w} | {l} | {p:.3g} (Holm {pa:.3g}) |")
        lines.append("")
    # summary table
    lines.append("## Summary\n")
    lines.append("| variant | mean cost | delta | wins | losses | p |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]:.6f} | {r[3]:+.6f} | {r[4]} | {r[5]} | {r[6]:.3g} |")
    text = "\n".join(lines) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
