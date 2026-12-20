#!/usr/bin/env python3
"""Analyze the P0 method-line gap experiments (Route B).

Covers:
  1. Route B x hybrid_swap (clean 2-fold seed cross-fitting, 11 instances x 30 seeds)
     + hybrid_random_insert insert-first control;
  2. budget/scale-adaptive candidate-family selection (--ranker-families auto):
     modern designs x 3 budgets, n500/n1000 stress, optional 11-instance check;
  3. Route B fixed-outline (util 0.5/0.6/0.7/0.8, static_swap vs clean learn_insert).

Outputs: results/route_b/p0_gaps/summary/P0_GAPS_REPORT.md and CSV tables.
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAPS = os.path.join(ROOT, "results", "route_b", "p0_gaps")
OUT = os.path.join(GAPS, "summary")
INST_ORDER = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
MODERN = ["ariane", "blackparrot", "mempool", "nvdla"]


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


def wp(diff):
    d = np.asarray(diff, dtype=float)
    if len(d) == 0 or np.abs(d).sum() <= 1e-15:
        return 1.0
    try:
        return float(wilcoxon(d).pvalue)
    except ValueError:
        return 1.0


def compare(base, var, base_name, var_name, title, by_inst=True):
    m = base.merge(var, on=["instance", "seed"], suffixes=("_b", "_v"))
    if m.empty:
        return f"## {title}\n\n(no paired rows)\n", m
    m["diff"] = m["cost_v"] - m["cost_b"]
    wins = int((m["diff"] < -1e-12).sum())
    losses = int((m["diff"] > 1e-12).sum())
    ties = len(m) - wins - losses
    lines = [f"## {title}: `{var_name}` vs `{base_name}`\n",
             f"- pairs={len(m)} mean_base={m.cost_b.mean():.6f} mean_var={m.cost_v.mean():.6f} "
             f"delta={m['diff'].mean():+.6f} median={m['diff'].median():+.6f} "
             f"wins/losses/ties={wins}/{losses}/{ties} wilcoxon_p={wp(m['diff']):.4g}"]
    if "time_ms" in m:
        lines.append(f"- mean time_ms: base={m.time_ms_b.mean():.0f} var={m.time_ms_v.mean():.0f}")
    if by_inst:
        lines += ["", "| instance | n | base | variant | delta | wins | losses | p | Holm p |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        rows, pvals = [], []
        for inst in INST_ORDER + [x for x in MODERN if x in set(m.instance)]:
            s = m[m.instance == inst]
            if s.empty:
                continue
            p = wp(s["diff"])
            pvals.append(p)
            rows.append((inst, len(s), s.cost_b.mean(), s.cost_v.mean(), s["diff"].mean(),
                         int((s["diff"] < -1e-12).sum()), int((s["diff"] > 1e-12).sum()), p))
        for (inst, n, cb, cv, d, w, l, p), pa in zip(rows, holm(pvals)):
            lines.append(f"| {inst} | {n} | {cb:.6f} | {cv:.6f} | {d:+.6f} | {w} | {l} | "
                         f"{p:.3g} | {pa:.3g} |")
    lines.append("")
    return "\n".join(lines), m


def load_30(name):
    frames = []
    p20 = os.path.join(ROOT, "results/main11/raw/variants", name + ".csv")
    p21 = os.path.join(ROOT, "results/p0/main30", name + ".csv")
    if os.path.exists(p20):
        d = pd.read_csv(p20)
        frames.append(d[d.seed <= 20])
    if os.path.exists(p21):
        d = pd.read_csv(p21)
        frames.append(d[d.seed >= 21])
    if not frames:
        return pd.DataFrame()
    d = pd.concat(frames, ignore_index=True)
    return d[d.instance.isin(INST_ORDER) & (d.seed <= 30)].copy()


def load_clean_learn():
    p = os.path.join(ROOT, "results/route_b/clean/learn_insert.csv")
    return pd.read_csv(p)


def load_clean_random():
    p = os.path.join(ROOT, "results/route_b/clean/random_insert.csv")
    return pd.read_csv(p)


def section_hybrid(out):
    out.append("# 1. Route B x hybrid_swap (clean folds, 11 instances x 30 seeds)\n")
    a = os.path.join(GAPS, "hybrid", "hybrid_learn_A.csv")
    b = os.path.join(GAPS, "hybrid", "hybrid_learn_B.csv")
    if not (os.path.exists(a) and os.path.exists(b)):
        out.append("(hybrid results not available yet)\n")
        return
    hl = pd.concat([pd.read_csv(a), pd.read_csv(b)], ignore_index=True)
    hl = hl.sort_values(["instance", "seed"]).reset_index(drop=True)
    hl.to_csv(os.path.join(GAPS, "hybrid", "hybrid_learn_insert.csv"), index=False)
    for inst in INST_ORDER:
        seeds = sorted(hl.loc[hl.instance == inst, "seed"].astype(int).tolist())
        assert seeds == list(range(1, 31)), f"hybrid_learn bad seeds for {inst}: {seeds}"
    assert (hl["legal"] == "legal").all(), "illegal hybrid_learn runs"

    hs = load_30("hybrid_swap")
    ss = load_30("static_swap")
    li = load_clean_learn()
    ri = load_clean_random()
    hr_path = os.path.join(GAPS, "hybrid", "hybrid_random.csv")
    hr = pd.read_csv(hr_path) if os.path.exists(hr_path) else pd.DataFrame()

    out.append("| method | mean cost | delta vs hybrid_swap | delta vs static_swap |\n"
               "|---|---:|---:|---:|")
    base = hs.cost.mean()
    for name, d in [("hybrid_swap", hs), ("hybrid_learn_insert (clean)", hl),
                    ("hybrid_random_insert", hr), ("static_swap", ss),
                    ("static_learn_insert (clean)", li)]:
        if d.empty:
            continue
        out.append(f"| {name} | {d.cost.mean():.6f} | {d.cost.mean()-base:+.6f} | "
                   f"{d.cost.mean()-ss.cost.mean():+.6f} |")
    out.append("")

    for base_df, var_df, bn, vn in [
            (hs, hl, "hybrid_swap", "hybrid_learn_insert"),
            (ss, hl, "static_swap", "hybrid_learn_insert"),
            (li, hl, "static_learn_insert", "hybrid_learn_insert"),
            (hs, hr, "hybrid_swap", "hybrid_random_insert"),
            (hr, hl, "hybrid_random_insert", "hybrid_learn_insert")]:
        if var_df.empty or base_df.empty:
            continue
        text, m = compare(base_df, var_df, bn, vn, f"{vn} vs {bn}")
        out.append(text)
        m.to_csv(os.path.join(OUT, f"paired_{vn}_vs_{bn}.csv"), index=False)


def section_auto(out):
    out.append("# 2. Budget/scale-adaptive candidate-family selection (auto)\n")
    # modern
    ma = os.path.join(GAPS, "modern_auto")
    if os.path.isdir(ma):
        out.append("## Modern designs (zero-shot ranker, 20 seeds, 3 budgets)\n")
        out.append("| budget | method | mean cost | delta vs static_swap | wins/losses | p | families used |\n"
                   "|---|---|---:|---:|---:|---:|---|")
        for frac, suf in [(1.0, ""), (0.5, "_b50"), (0.25, "_b25")]:
            auto_p = os.path.join(ma, f"learn_auto{suf}.csv")
            if not os.path.exists(auto_p):
                continue
            auto = pd.read_csv(auto_p)
            static = pd.read_csv(os.path.join(ROOT, "results/modern/route_b", f"static_swap{suf}.csv"))
            li = pd.read_csv(os.path.join(ROOT, "results/modern/route_b", f"learn_insert{suf}.csv"))
            ls = pd.read_csv(os.path.join(ROOT, "results/modern/route_b", f"learn_swap{suf}.csv"))
            ri = pd.read_csv(os.path.join(ROOT, "results/modern/route_b", f"random_insert{suf}.csv"))
            fams = sorted(auto["ranker_families"].dropna().astype(int).unique().tolist()) \
                if "ranker_families" in auto else []
            for name, d, ref in [("static_swap", static, static), ("learn_insert", li, static),
                                 ("learn_swap", ls, static), ("random_insert", ri, static),
                                 ("learn_auto", auto, static)]:
                m = ref.merge(d, on=["instance", "seed"], suffixes=("_b", "_v"))
                diff = m.cost_v - m.cost_b
                w = int((diff < -1e-12).sum()); l = int((diff > 1e-12).sum())
                out.append(f"| {frac:.2f}E | {name} | {d.cost.mean():.6f} | "
                           f"{diff.mean():+.6f} | {w}/{l} | {wp(diff):.3g} | "
                           f"{fams if name == 'learn_auto' else '-'} |")
        out.append("")
        # direct auto vs learn_insert / learn_swap
        for frac, suf in [(1.0, ""), (0.5, "_b50"), (0.25, "_b25")]:
            auto_p = os.path.join(ma, f"learn_auto{suf}.csv")
            if not os.path.exists(auto_p):
                continue
            auto = pd.read_csv(auto_p)
            for ref_name in ("learn_insert", "learn_swap"):
                ref = pd.read_csv(os.path.join(ROOT, "results/modern/route_b", f"{ref_name}{suf}.csv"))
                text, m = compare(ref, auto, ref_name, "learn_auto",
                                  f"modern {frac:.2f}E learn_auto vs {ref_name}", by_inst=False)
                out.append(text)
    # large n500/n1000
    al = os.path.join(GAPS, "auto_large", "learn_auto.csv")
    if os.path.exists(al):
        auto = pd.read_csv(al)
        out.append("## Synthetic large n500/n1000 (200k stress budget, 4 seeds)\n")
        out.append("| instance | method | mean cost | delta vs static_swap | families used |\n"
                   "|---|---|---:|---:|---|")
        for inst in ["n500", "n1000"]:
            st = pd.read_csv(os.path.join(ROOT, "results/route_b/large/static_swap.csv"))
            lw = pd.read_csv(os.path.join(ROOT, "results/route_b/large/learn_swap_only.csv"))
            li = pd.read_csv(os.path.join(ROOT, "results/route_b/large/learn_insert.csv"))
            for name, d in [("static_swap", st), ("learn_swap_only", lw),
                            ("learn_insert", li), ("learn_auto", auto)]:
                s = d[d.instance == inst]
                if s.empty:
                    continue
                fams = sorted(s["ranker_families"].dropna().astype(int).unique().tolist()) \
                    if "ranker_families" in s else []
                out.append(f"| {inst} | {name} | {s.cost.mean():.6f} | "
                           f"{s.cost.mean() - st[st.instance == inst].cost.mean():+.6f} | "
                           f"{fams if name == 'learn_auto' else '-'} |")
        out.append("")
    # optional 11-instance auto check
    auto11 = os.path.join(GAPS, "auto11", "learn_auto.csv")
    if os.path.exists(auto11):
        a = pd.read_csv(auto11)
        li = load_clean_learn()
        text, m = compare(li, a, "static_learn_insert", "learn_auto",
                          "11-instance clean auto vs learn_insert")
        out.append(text)


def section_fixed(out):
    out.append("# 3. Route B fixed-outline (util 0.5/0.6/0.7/0.8)\n")
    fo = os.path.join(GAPS, "fixed_outline")
    if not os.path.isdir(fo):
        out.append("(fixed-outline results not available yet)\n")
        return
    frames = []
    for u, tag in [(0.5, "u50"), (0.6, "u60"), (0.7, "u70"), (0.8, "u80")]:
        ps = os.path.join(fo, f"{tag}_static_swap.csv")
        pa = os.path.join(fo, f"{tag}_learn_A.csv")
        pb = os.path.join(fo, f"{tag}_learn_B.csv")
        if os.path.exists(ps):
            d = pd.read_csv(ps); d["util"] = u; d["method"] = "static_swap"; frames.append(d)
        parts = []
        if os.path.exists(pa):
            parts.append(pd.read_csv(pa))
        if os.path.exists(pb):
            parts.append(pd.read_csv(pb))
        if parts:
            d = pd.concat(parts, ignore_index=True)
            d["util"] = u; d["method"] = "learn_insert"; frames.append(d)
    if not frames:
        out.append("(fixed-outline results not available yet)\n")
        return
    df = pd.concat(frames, ignore_index=True)
    for c in ("cost", "whitespace", "area", "width", "height", "seed", "util"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["total_area"] = df["area"] * (1.0 - df["whitespace"])
    df["side"] = np.sqrt((1.0 + df["util"]) * df["total_area"])
    eps = 1e-6
    df["feasible"] = (df["width"] <= df["side"] + eps) & (df["height"] <= df["side"] + eps)
    df["overflow"] = (np.maximum(0.0, df["width"] - df["side"]) / df["side"] +
                      np.maximum(0.0, df["height"] - df["side"]) / df["side"])
    agg = df.groupby(["util", "method"]).agg(
        n=("seed", "count"), cost=("cost", "mean"), ws=("whitespace", "mean"),
        feas=("feasible", "mean"), overflow=("overflow", "mean")).reset_index()
    agg.to_csv(os.path.join(OUT, "fixed_outline_summary.csv"), index=False)
    out.append("| util | method | n | cost | ws (%) | feasible | overflow |\n"
               "|---|---|---:|---:|---:|---:|---:|")
    for _, r in agg.sort_values(["util", "method"]).iterrows():
        out.append(f"| {r.util:.2f} | {r.method} | {int(r.n)} | {r.cost:.4f} | "
                   f"{r.ws*100:.2f} | {r.feas*100:.1f}% | {r.overflow:.4f} |")
    out.append("")
    rows = []
    for u in sorted(df["util"].unique()):
        s = df[df.util == u]
        a = s[s.method == "static_swap"].set_index(["instance", "seed"])["cost"]
        b = s[s.method == "learn_insert"].set_index(["instance", "seed"])["cost"]
        common = a.index.intersection(b.index)
        diff = (b.loc[common] - a.loc[common]).to_numpy()
        rows.append({"util": u, "n": len(diff), "mean_diff": diff.mean(),
                     "wins": int((diff < -1e-12).sum()), "losses": int((diff > 1e-12).sum()),
                     "p": wp(diff)})
        # feasibility diff
        fa = s[s.method == "static_swap"].set_index(["instance", "seed"])["feasible"]
        fb = s[s.method == "learn_insert"].set_index(["instance", "seed"])["feasible"]
        common2 = fa.index.intersection(fb.index)
        out.append(f"- util={u:.2f}: paired n={len(diff)} delta={diff.mean():+.6f} "
                   f"wins/losses={int((diff < -1e-12).sum())}/{int((diff > 1e-12).sum())} "
                   f"p={wp(diff):.3g}; feasible static={fa.loc[common2].mean()*100:.1f}% "
                   f"learn={fb.loc[common2].mean()*100:.1f}%")
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "fixed_outline_paired.csv"), index=False)
    out.append("")


def section_large(out):
    out.append("# 4. Real large design ariane_x4 (532 hard macros, zero-shot)\n")
    lr = os.path.join(GAPS, "large_real")
    if not os.path.isdir(lr):
        out.append("(large-real results not available yet)\n")
        return
    out.append("| budget | method | n | mean cost | delta vs static_swap | wins/losses | p | families used | time(s) |\n"
               "|---|---|---:|---:|---:|---:|---:|---|---:|")
    for tag, frac in [("full", "1.00E"), ("b25", "0.25E")]:
        stp = os.path.join(lr, f"{tag}_static_swap.csv")
        if not os.path.exists(stp):
            continue
        st = pd.read_csv(stp)
        for name in ["static_swap", "learn_insert", "learn_swap", "learn_auto"]:
            p = os.path.join(lr, f"{tag}_{name}.csv")
            if not os.path.exists(p):
                continue
            d = pd.read_csv(p)
            m = st.merge(d, on=["instance", "seed"], suffixes=("_b", "_v"))
            diff = m.cost_v - m.cost_b
            fams = sorted(d["ranker_families"].dropna().astype(int).unique().tolist()) \
                if "ranker_families" in d else []
            out.append(f"| {frac} | {name} | {len(d)} | {d.cost.mean():.6f} | "
                       f"{diff.mean():+.6f} | {int((diff < -1e-12).sum())}/{int((diff > 1e-12).sum())} | "
                       f"{wp(diff):.3g} | {fams if 'learn' in name else '-'} | "
                       f"{d.time_ms.mean()/1000:.1f} |")
    out.append("")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    out = ["# P0 method-line gap experiments (Route B)\n"]
    section_hybrid(out)
    section_auto(out)
    section_fixed(out)
    section_large(out)
    text = "\n".join(out) + "\n"
    with open(os.path.join(OUT, "P0_GAPS_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
