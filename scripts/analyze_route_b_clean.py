#!/usr/bin/env python3
"""Analyze the clean 2-fold seed-split Route B evaluation (11 instances x 30 seeds).

Clean protocol:
  fold A: ranker trained on the 9 training instances, seeds 1-15; evaluated on seeds 16-30.
  fold B: ranker trained on the 9 training instances, seeds 16-30; evaluated on seeds 1-15.
  Every (instance, seed) in the 11-instance x 30-seed table is therefore evaluated by a model
  that never saw that seed (and n200/n300 are never seen at the instance level).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN = os.path.join(ROOT, "results", "route_b", "clean")
INST_ORDER = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]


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


def load_static() -> pd.DataFrame:
    a = pd.read_csv(os.path.join(ROOT, "results/main11/raw/variants/static_swap.csv"))
    b = pd.read_csv(os.path.join(ROOT, "results/p0/main30/static_swap.csv"))
    st = pd.concat([a[["instance", "seed", "cost", "post_gain", "legal"]],
                    b[["instance", "seed", "cost", "post_gain", "legal"]]], ignore_index=True)
    st = st[st.seed <= 30].copy()
    return st


def compare(base: pd.DataFrame, var: pd.DataFrame, base_name: str, var_name: str, title: str):
    m = base.merge(var, on=["instance", "seed"], suffixes=("_b", "_v"))
    m["diff"] = m["cost_v"] - m["cost_b"]
    lines = [f"## {title}: `{var_name}` vs `{base_name}`\n"]
    p_all = 1.0
    if m["diff"].abs().sum() > 0:
        p_all = float(wilcoxon(m["diff"]).pvalue)
    wins = int((m["diff"] < -1e-12).sum())
    losses = int((m["diff"] > 1e-12).sum())
    ties = len(m) - wins - losses
    lines.append(f"- pairs={len(m)} mean_base={m.cost_b.mean():.6f} mean_var={m.cost_v.mean():.6f} "
                 f"delta={m['diff'].mean():+.6f} median={m['diff'].median():+.6f} "
                 f"wins/losses/ties={wins}/{losses}/{ties} wilcoxon_p={p_all:.4g}")
    for grp, names in [("n100+", ["n100", "n200", "n300"]),
                       ("small", ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50"]),
                       ("n200+n300", ["n200", "n300"])]:
        s = m[m.instance.isin(names)]
        if len(s):
            p = float(wilcoxon(s["diff"]).pvalue) if s["diff"].abs().sum() > 0 else 1.0
            lines.append(f"- {grp}: pairs={len(s)} delta={s['diff'].mean():+.6f} "
                         f"wins/losses={int((s['diff'] < -1e-12).sum())}/{int((s['diff'] > 1e-12).sum())} p={p:.4g}")
    lines.append("")
    lines.append("| instance | n | base | variant | delta | wins | losses | p | Holm p |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    pvals = []
    rows = []
    for inst in INST_ORDER:
        s = m[m.instance == inst]
        if s.empty:
            continue
        p = float(wilcoxon(s["diff"]).pvalue) if s["diff"].abs().sum() > 0 else 1.0
        pvals.append(p)
        rows.append((inst, len(s), s.cost_b.mean(), s.cost_v.mean(), s["diff"].mean(),
                     int((s["diff"] < -1e-12).sum()), int((s["diff"] > 1e-12).sum()), p))
    adj = holm(pvals)
    for (inst, n, cb, cv, d, w, l, p), pa in zip(rows, adj):
        lines.append(f"| {inst} | {n} | {cb:.6f} | {cv:.6f} | {d:+.6f} | {w} | {l} | {p:.3g} | {pa:.3g} |")
    lines.append("")
    return "\n".join(lines), m


def main() -> int:
    a = pd.read_csv(os.path.join(CLEAN, "learn_A.csv"))
    b = pd.read_csv(os.path.join(CLEAN, "learn_B.csv"))
    rnd = pd.read_csv(os.path.join(CLEAN, "random_insert.csv"))
    # assemble clean 30-seed learn table
    learn = pd.concat([a, b], ignore_index=True)
    learn = learn.sort_values(["instance", "seed"]).reset_index(drop=True)
    # validate coverage
    for inst in INST_ORDER:
        seeds = sorted(learn.loc[learn.instance == inst, "seed"].astype(int).tolist())
        assert seeds == list(range(1, 31)), f"bad seeds for {inst}: {seeds}"
    assert (learn["legal"] == "legal").all(), "illegal learn runs"
    assert (rnd["legal"] == "legal").all(), "illegal random runs"
    learn.to_csv(os.path.join(CLEAN, "learn_insert.csv"), index=False)

    st = load_static()
    st = st[st.instance.isin(INST_ORDER) & (st.seed <= 30)]
    for inst in INST_ORDER:
        assert sorted(st.loc[st.instance == inst, "seed"].astype(int).tolist()) == list(range(1, 31))

    out = ["# Clean Route B evaluation (2-fold seed cross-fitting, 11 instances x 30 seeds)\n",
           "Fold A: model trained on 9 instances seeds 1-15, tested on seeds 16-30. "
           "Fold B: model trained on 9 instances seeds 16-30, tested on seeds 1-15. "
           "Every seed is evaluated by a model that did not see that seed; n200/n300 are unseen instances.\n"]

    t1, _ = compare(st, learn, "static_swap", "learn_insert", "learn_insert vs static_swap")
    out.append(t1)
    t2, _ = compare(st, rnd, "static_swap", "random_insert", "random_insert vs static_swap")
    out.append(t2)
    t3, _ = compare(rnd, learn, "random_insert", "learn_insert", "learn_insert vs random_insert")
    out.append(t3)

    # summary table
    out.append("## Summary table\n")
    out.append("| method | mean cost | delta vs static_swap |")
    out.append("|---|---:|---:|")
    st_mean = st.cost.mean()
    out.append(f"| static_swap | {st_mean:.6f} | 0 |")
    out.append(f"| random_insert | {rnd.cost.mean():.6f} | {rnd.cost.mean() - st_mean:+.6f} |")
    out.append(f"| learn_insert (clean) | {learn.cost.mean():.6f} | {learn.cost.mean() - st_mean:+.6f} |")
    out.append("")

    text = "\n".join(out) + "\n"
    with open(os.path.join(CLEAN, "CLEAN_ANALYSIS.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
