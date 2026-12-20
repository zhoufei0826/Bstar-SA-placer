#!/usr/bin/env python3
"""50-seed key-pair confirmation (11 instances + modern designs).

Combines seeds 1-30 (existing clean/main30/modern results) with seeds 31-50
(results/route_b/p1_gaps/s50_main and s50_modern), and reports paired
Wilcoxon/Holm, 95% CI, dz and rank-biserial effect sizes.

For seeds 31-50 on the 11 instances, both clean fold models never saw the seed
(fold A trained seeds 1-15, fold B seeds 16-30); we use fold A consistently.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata, wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "route_b", "p1_gaps")
OUT = os.path.join(BASE, "s50_summary")
INST11 = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
MODERN = ["ariane", "blackparrot", "mempool", "nvdla"]


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty(len(p))
    prev = 0.0
    for rank, idx in enumerate(order):
        v = min(1.0, (len(p) - rank) * p[idx])
        prev = max(prev, v)
        adj[idx] = prev
    return adj


def wp(d):
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)
    except Exception:
        return 1.0


def rank_biserial(d):
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 0.0
    r = rankdata(np.abs(d))
    pos = float(r[d > 0].sum())
    neg = float(r[d < 0].sum())
    return (pos - neg) / (pos + neg) if pos + neg > 0 else 0.0


def load_11():
    frames = []
    p = os.path.join(ROOT, "results/main11/raw/variants/static_swap.csv")
    d = pd.read_csv(p); d = d[d.seed <= 20]; d["method"] = "static_swap"; frames.append(d)
    p = os.path.join(ROOT, "results/p0/main30/static_swap.csv")
    d = pd.read_csv(p); d = d[d.seed >= 21]; d["method"] = "static_swap"; frames.append(d)
    p = os.path.join(ROOT, "results/main11/raw/variants/hybrid_swap.csv")
    d = pd.read_csv(p); d = d[d.seed <= 20]; d["method"] = "hybrid_swap"; frames.append(d)
    p = os.path.join(ROOT, "results/p0/main30/hybrid_swap.csv")
    d = pd.read_csv(p); d = d[d.seed >= 21]; d["method"] = "hybrid_swap"; frames.append(d)
    for m in ("learn_insert", "random_insert"):
        p = os.path.join(ROOT, "results/route_b/clean", m + ".csv")
        d = pd.read_csv(p); d["method"] = m; frames.append(d)
    for m in ("static_swap", "hybrid_swap", "learn_insert", "random_insert"):
        p = os.path.join(BASE, "s50_main", m + ".csv")
        d = pd.read_csv(p); d["method"] = m; frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df = df[df.instance.isin(INST11) & (df.seed >= 1) & (df.seed <= 50)].copy()
    df = df.drop_duplicates(subset=["method", "instance", "seed"])
    return df


def load_modern():
    frames = []
    for m in ("static_swap", "hybrid_swap"):
        p = os.path.join(ROOT, "results/modern", m + ".csv")
        d = pd.read_csv(p); d = d[d.seed <= 20]; d["method"] = m; frames.append(d)
        p = os.path.join(ROOT, "results/modern/s30", m + ".csv")
        d = pd.read_csv(p); d = d[d.seed >= 21]; d["method"] = m; frames.append(d)
    for m in ("learn_insert", "random_insert"):
        p = os.path.join(ROOT, "results/modern/route_b", m + ".csv")
        d = pd.read_csv(p); d = d[d.seed <= 20]; d["method"] = m; frames.append(d)
        p = os.path.join(ROOT, "results/modern/route_b_s30", m + ".csv")
        d = pd.read_csv(p); d = d[d.seed >= 21]; d["method"] = m; frames.append(d)
    for m in ("static_swap", "hybrid_swap", "learn_insert", "random_insert"):
        p = os.path.join(BASE, "s50_modern", m + ".csv")
        d = pd.read_csv(p); d["method"] = m; frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df = df[df.instance.isin(MODERN) & (df.seed >= 1) & (df.seed <= 50)].copy()
    df = df.drop_duplicates(subset=["method", "instance", "seed"])
    return df


def paired(df, var, base, inst_order):
    rows = []
    dall = []
    for inst in inst_order:
        sub = df[df.instance == inst]
        a = sub[sub.method == var].set_index("seed")["cost"]
        b = sub[sub.method == base].set_index("seed")["cost"]
        common = sorted(set(a.index) & set(b.index))
        if len(common) < 3:
            continue
        va = a.loc[common].to_numpy(float)
        vb = b.loc[common].to_numpy(float)
        d = va - vb
        dall.extend(d.tolist())
        rows.append({"instance": inst, "n": len(common), "base": vb.mean(),
                     "variant": va.mean(), "mean_diff": d.mean(),
                     "wins": int((d < -1e-12).sum()), "losses": int((d > 1e-12).sum()),
                     "p": wp(d)})
    per = pd.DataFrame(rows)
    if per.empty:
        return per, {}
    per["p_holm"] = holm(per["p"].to_numpy())
    d = np.asarray(dall, float)
    n = len(d)
    mean = float(d.mean())
    sd = float(d.std(ddof=1)) if n > 1 else np.nan
    se = sd / np.sqrt(n) if n > 1 else np.nan
    summary = {
        "comparison": f"{var} vs {base}", "n_pairs": n, "mean_diff": mean,
        "ci95_lo": mean - 1.96 * se, "ci95_hi": mean + 1.96 * se,
        "wins": int((d < -1e-12).sum()), "losses": int((d > 1e-12).sum()),
        "ties": int((np.abs(d) <= 1e-12).sum()),
        "p": wp(d), "dz": mean / sd if sd and sd > 0 else np.nan,
        "rank_biserial": rank_biserial(d),
        "sig_instances_holm": int((per["p_holm"] < 0.05).sum()),
    }
    return per, summary


def analyze(df, inst_order, title, prefix):
    lines = [f"## {title}\n",
             "| comparison | n | mean diff | 95% CI | wins/losses/ties | p | dz | rank-biserial | Holm-sig inst |",
             "|---|---:|---:|---|---:|---:|---:|---:|---:|"]
    summ = []
    for var, base in [("learn_insert", "static_swap"), ("random_insert", "static_swap"),
                      ("learn_insert", "random_insert"), ("hybrid_swap", "static_swap"),
                      ("learn_insert", "hybrid_swap")]:
        per, s = paired(df, var, base, inst_order)
        if not s:
            continue
        summ.append(s)
        per.to_csv(os.path.join(OUT, f"{prefix}_{var}_vs_{base}_per_instance.csv"), index=False)
        lines.append(f"| {s['comparison']} | {s['n_pairs']} | {s['mean_diff']:+.6f} | "
                     f"[{s['ci95_lo']:+.6f}, {s['ci95_hi']:+.6f}] | "
                     f"{s['wins']}/{s['losses']}/{s['ties']} | {s['p']:.3g} | "
                     f"{s['dz']:+.3f} | {s['rank_biserial']:+.3f} | {s['sig_instances_holm']} |")
    lines.append("")
    # mean cost table
    lines += ["| method | mean cost |\n|---|---:|"]
    for m in ("static_swap", "hybrid_swap", "random_insert", "learn_insert"):
        s = df[df.method == m]
        if len(s):
            lines.append(f"| {m} | {s.cost.mean():.6f} |")
    lines.append("")
    return "\n".join(lines), pd.DataFrame(summ)


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    out = ["# 50-seed key-pair confirmation (Route B)\n",
           "Seeds 1-30 are the existing clean/main30/modern results; seeds 31-50 are new "
           "(`p1_gaps/s50_main`, `p1_gaps/s50_modern`). For 11-instance seeds 31-50, both clean "
           "fold models never saw the seed; fold A (`ranker_seed1_15.txt`) is used consistently.\n"]
    d11 = load_11()
    dmod = load_modern()
    for inst in INST11:
        for m in ("static_swap", "hybrid_swap", "learn_insert", "random_insert"):
            s = sorted(d11[(d11.instance == inst) & (d11.method == m)].seed.astype(int))
            assert s == list(range(1, 51)), f"main {m} {inst}: {len(s)} seeds"
    for inst in MODERN:
        for m in ("static_swap", "hybrid_swap", "learn_insert", "random_insert"):
            s = sorted(dmod[(dmod.instance == inst) & (dmod.method == m)].seed.astype(int))
            assert s == list(range(1, 51)), f"modern {m} {inst}: {len(s)} seeds"
    assert (d11.legal == "legal").all() and (dmod.legal == "legal").all()
    t1, s1 = analyze(d11, INST11, "11 instances (MCNC + GSRC), 50 seeds", "main")
    out.append(t1)
    s1.to_csv(os.path.join(OUT, "s50_main_summary.csv"), index=False)
    t2, s2 = analyze(dmod, MODERN, "Modern designs (ariane, blackparrot, mempool, nvdla), 50 seeds", "modern")
    out.append(t2)
    s2.to_csv(os.path.join(OUT, "s50_modern_summary.csv"), index=False)
    text = "\n".join(out) + "\n"
    with open(os.path.join(OUT, "S50_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
