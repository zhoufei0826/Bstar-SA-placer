#!/usr/bin/env python3
"""Analyze Route B learned compaction on the modern-design benchmark group.

Reads:
  results/modern/<method>.csv                 base 20-seed modern results
  results/modern/route_b/<method>.csv         Route B full-budget 20-seed results
  results/modern/route_b/<method>_b50/_b25.csv  reduced-budget results
  results/modern/route_b_s30/<method>.csv     Route B seeds 21-30
  results/modern/s30/<method>.csv             key methods seeds 21-30
  results/modern/route_b/traces/<variant>/b100/*.csv  post-compaction traces

Writes to results/modern/summary/:
  modern_full_table.md / modern_full_summary.csv
  modern_paired_<ref>.csv
  modern_learned_vs_random.md
  modern_budget_saturation.md / modern_budget_summary.csv
  modern_s30_table.md / modern_s30_summary.csv
  modern_eval_to_target.md / modern_eval_to_target.csv
  modern_full_cost_bar.png / modern_budget_curves.png / modern_s30_boxplot.png
"""
from __future__ import annotations

import glob
import os
import warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import friedmanchisquare, rankdata, studentized_range, wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODERN = os.path.join(ROOT, "results", "modern")
RB = os.path.join(MODERN, "route_b")
OUT = os.path.join(MODERN, "summary")
INST = ["ariane", "blackparrot", "mempool", "nvdla"]

BASE_METHODS = ["baseline", "static_ref", "static_post", "static_swap", "hybrid_swap",
                "adaptive_official", "adaptive_best2", "eps0", "parquet", "sp"]
ROUTE_B_METHODS = ["learn_insert", "learn_swap", "random_insert",
                   "guided_insert", "online_insert"]
KEY30 = ["static_ref", "static_swap", "hybrid_swap",
         "learn_insert", "learn_swap", "random_insert", "parquet", "sp"]
BUDGET_METHODS = ["static_swap", "learn_insert", "learn_swap", "random_insert"]

LABEL = {
    "baseline": "Baseline SA",
    "static_ref": "Static-tuned SA",
    "static_post": "Static + insertion comp.",
    "static_swap": "Static + swap comp.",
    "hybrid_swap": "Hybrid + swap comp.",
    "adaptive_official": "Adaptive (official)",
    "adaptive_best2": "Adaptive best2",
    "eps0": "Ablation (eps=0)",
    "parquet": "Parquet-style fast-SA",
    "sp": "Sequence-Pair SA",
    "learn_insert": "Learn insert (Route B)",
    "learn_swap": "Learn swap (Route B)",
    "random_insert": "Random insert",
    "guided_insert": "Guided insert",
    "online_insert": "Online SGD insert",
}


def read_csv(path):
    if not os.path.exists(path):
        return None
    d = pd.read_csv(path)
    for c in ("cost", "whitespace", "hpwl", "area", "seed", "time_ms", "post_evals", "post_gain"):
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def load_full():
    frames = []
    for m in BASE_METHODS:
        d = read_csv(os.path.join(MODERN, m + ".csv"))
        if d is not None:
            d["method"] = m
            frames.append(d)
    for m in ROUTE_B_METHODS:
        d = read_csv(os.path.join(RB, m + ".csv"))
        if d is not None:
            d["method"] = m
            frames.append(d)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["ws_pct"] = df["whitespace"] * 100.0
    return df.dropna(subset=["cost", "seed"])


def load_s30():
    frames = []
    for m in KEY30:
        base = os.path.join(MODERN, m + ".csv")
        if m in ("learn_insert", "learn_swap", "random_insert"):
            base = os.path.join(RB, m + ".csv")
        d = read_csv(base)
        if d is not None:
            d = d[d["seed"] <= 20].copy()
            d["method"] = m
            frames.append(d)
        ext = os.path.join(MODERN, "s30", m + ".csv")
        if m in ("learn_insert", "learn_swap", "random_insert"):
            ext = os.path.join(MODERN, "route_b_s30", m + ".csv")
        e = read_csv(ext)
        if e is not None:
            e = e[e["seed"] >= 21].copy()
            e["method"] = m
            frames.append(e)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["ws_pct"] = df["whitespace"] * 100.0
    df = df.drop_duplicates(subset=["method", "instance", "seed"])
    return df.dropna(subset=["cost", "seed"])


def load_budget(frac):
    frames = []
    suffix = "" if abs(frac - 1.0) < 1e-9 else f"_b{int(round(frac * 100))}"
    for m in BUDGET_METHODS:
        d = read_csv(os.path.join(RB, m + suffix + ".csv"))
        if d is not None:
            d["method"] = m
            d["budget_frac"] = frac
            frames.append(d)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["ws_pct"] = df["whitespace"] * 100.0
    return df.dropna(subset=["cost", "seed"])


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * float(p[idx]))
        val = max(val, prev)
        adj[idx] = val
        prev = val
    return adj


def wilcoxon_p(d):
    d = np.asarray(d, dtype=float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 1.0
    try:
        return float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)
    except Exception:
        return 1.0


def rank_biserial(d):
    d = np.asarray(d, dtype=float)
    d = d[np.abs(d) > 1e-15]
    if len(d) == 0:
        return 0.0
    r = rankdata(np.abs(d))
    pos = float(r[d > 0].sum())
    neg = float(r[d < 0].sum())
    return (pos - neg) / (pos + neg) if (pos + neg) > 0 else 0.0


def paired_stats(df, a, b):
    rows = []
    d_all = []
    rel_all = []
    for inst in INST:
        sub = df[df["instance"] == inst]
        xa = sub[sub["method"] == a].set_index("seed")["cost"]
        xb = sub[sub["method"] == b].set_index("seed")["cost"]
        common = sorted(set(xa.index) & set(xb.index))
        if len(common) < 3:
            continue
        va = xa.loc[common].to_numpy(float)
        vb = xb.loc[common].to_numpy(float)
        d = va - vb
        rel = d / np.maximum(np.abs(vb), 1e-12)
        d_all.extend(d.tolist())
        rel_all.extend(rel.tolist())
        rows.append({"instance": inst, "n": len(common), "mean_diff": float(np.mean(d)),
                     "median_rel": float(np.median(rel)), "wins": int((d < 0).sum()),
                     "losses": int((d > 0).sum()), "p": wilcoxon_p(d)})
    per = pd.DataFrame(rows)
    if per.empty:
        return per, {}
    per["p_holm"] = holm(per["p"].to_numpy())
    per["significant"] = per["p_holm"] < 0.05
    d_all = np.asarray(d_all, float)
    rel_all = np.asarray(rel_all, float)
    se = float(np.std(d_all, ddof=1) / np.sqrt(len(d_all))) if len(d_all) > 1 else np.nan
    mean = float(np.mean(d_all)) if len(d_all) else np.nan
    sd = float(np.std(d_all, ddof=1)) if len(d_all) > 1 else np.nan
    summary = {
        "n_pairs": int(len(d_all)),
        "mean_diff": mean,
        "ci95_lo": mean - 1.96 * se if np.isfinite(se) else np.nan,
        "ci95_hi": mean + 1.96 * se if np.isfinite(se) else np.nan,
        "median_rel": float(np.median(rel_all)) if len(rel_all) else np.nan,
        "wins": int((d_all < 0).sum()),
        "losses": int((d_all > 0).sum()),
        "global_p": wilcoxon_p(d_all),
        "dz": mean / sd if sd and np.isfinite(sd) and sd > 0 else np.nan,
        "rank_biserial": rank_biserial(d_all),
        "sig_instances_holm": int(per["significant"].sum()),
        "n_instances": len(per),
    }
    return per, summary


def friedman_nemenyi(df, methods):
    mat = []
    for inst in INST:
        vals = []
        ok = True
        for m in methods:
            s = df[(df["instance"] == inst) & (df["method"] == m)]["cost"]
            if len(s) == 0:
                ok = False
                break
            vals.append(s.mean())
        if ok:
            mat.append(vals)
    mat = np.asarray(mat, float).T if mat else np.empty((0, 0))
    if mat.size == 0 or mat.shape[1] < 2:
        return None, None
    stat, p = friedmanchisquare(*[mat[i, :] for i in range(mat.shape[0])])
    ranks = np.zeros_like(mat)
    for j in range(mat.shape[1]):
        ranks[:, j] = rankdata(mat[:, j])
    mean_ranks = ranks.mean(axis=1)
    k, n = mat.shape
    q = studentized_range.ppf(0.95, k, np.inf) / np.sqrt(2)
    cd = float(q * np.sqrt(k * (k + 1) / (6.0 * n)))
    fr = pd.DataFrame({"method": methods, "mean_rank": mean_ranks,
                       "mean_cost": mat.mean(axis=1)}).sort_values("mean_rank").reset_index(drop=True)
    pairs = []
    for i in range(k):
        for j in range(i + 1, k):
            diff = abs(mean_ranks[i] - mean_ranks[j])
            pairs.append({"method_a": methods[i], "method_b": methods[j],
                          "rank_diff": float(diff), "cd": cd,
                          "significant": bool(diff > cd)})
    return fr, {"chi2": float(stat), "p": float(p), "cd": cd, "k": k, "n": n}


def write_full_table(df, methods):
    agg = df.groupby(["method", "instance"], observed=True).agg(
        n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
        ws_mean=("ws_pct", "mean"), hpwl_mean=("hpwl", "mean"),
        time_mean=("time_ms", "mean")).reset_index()
    agg.to_csv(os.path.join(OUT, "modern_full_summary.csv"), index=False)
    lines = ["# Modern-design full-budget results (20 seeds, including Route B)\n",
             "| method | " + " | ".join(INST) + " | overall | ws (%) | HPWL | time (s) |",
             "|---|" + "---|" * (len(INST) + 4)]
    order = agg.groupby("method")["cost_mean"].mean().sort_values().index.tolist()
    for m in order:
        sub = agg[agg["method"] == m]
        cells = []
        for inst in INST:
            r = sub[sub["instance"] == inst]
            cells.append(f"{r.cost_mean.iloc[0]:.4f}" if len(r) else "-")
        lines.append(f"| {LABEL.get(m, m)} | " + " | ".join(cells) +
                     f" | {sub.cost_mean.mean():.4f} | {sub.ws_mean.mean():.2f} | "
                     f"{sub.hpwl_mean.mean():.0f} | {sub.time_mean.mean()/1000:.1f} |")
    with open(os.path.join(OUT, "modern_full_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return agg, order


def write_paired(df, methods, ref, tag):
    rows, sums = [], []
    for m in methods:
        if m == ref:
            continue
        per, s = paired_stats(df, m, ref)
        if per.empty:
            continue
        per["method"] = m
        per["ref"] = ref
        rows.append(per)
        sums.append({"method": m, "ref": ref, **s})
    if not rows:
        return
    pd.concat(rows, ignore_index=True).to_csv(
        os.path.join(OUT, f"modern_paired_{tag}.csv"), index=False)
    pd.DataFrame(sums).to_csv(
        os.path.join(OUT, f"modern_paired_{tag}_summary.csv"), index=False)
    return pd.DataFrame(sums)


def analyze_eval_to_target():
    rows = []
    static_dir = os.path.join(RB, "traces", "static_swap", "b100")
    if not os.path.isdir(static_dir):
        print("[skip] eval-to-target: no static traces")
        return
    for variant in ["learn_insert", "learn_swap", "random_insert"]:
        vdir = os.path.join(RB, "traces", variant, "b100")
        if not os.path.isdir(vdir):
            continue
        for sf in sorted(glob.glob(os.path.join(static_dir, "*.csv"))):
            base = os.path.basename(sf)
            inst, seed_part = base[:-4].split("_s")
            seed = int(seed_part)
            lf = os.path.join(vdir, f"{inst}_s{seed}.csv")
            if not os.path.exists(lf):
                continue
            ds = pd.read_csv(sf)
            dl = pd.read_csv(lf)
            ev_s = ds["post_evals"].to_numpy(float)
            c_s = ds["cost"].to_numpy(float)
            ev_l = dl["post_evals"].to_numpy(float)
            c_l = dl["cost"].to_numpy(float)
            target = c_s[-1]
            budget = max(ev_s[-1], ev_l[-1])
            idx_l = np.where(c_l <= target + 1e-12)[0]
            idx_s = np.where(c_s <= target + 1e-12)[0]
            reached = len(idx_l) > 0
            t_l = float(ev_l[idx_l[0]]) if reached else np.nan
            t_s = float(ev_s[idx_s[0]]) if len(idx_s) else np.nan
            sa_best = max(c_s[0], c_l[0])

            def auc(ev, c):
                gain = sa_best - c
                xs = np.concatenate([[0.0], ev, [budget]])
                ys = np.concatenate([[gain[0]], gain, [gain[-1]]])
                return float(getattr(np, "trapezoid", np.trapz)(ys, xs))

            rows.append({
                "variant": variant, "instance": inst, "seed": seed,
                "static_final": float(target), "learn_final": float(c_l[-1]),
                "reached_static_final": bool(reached),
                "static_evals_to_target": t_s, "learn_evals_to_target": t_l,
                "speedup": (t_s / t_l) if reached and t_l > 0 else np.nan,
                "auc_static": auc(ev_s, c_s), "auc_learn": auc(ev_l, c_l),
            })
    if not rows:
        print("[skip] eval-to-target: no paired traces")
        return
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "modern_eval_to_target.csv"), index=False)
    lines = ["# Eval-to-target on modern designs (post-compaction traces, seeds 1-20)\n",
             "| variant | instance | n | reached | mean static final | mean learn final | "
             "mean speedup | AUC static | AUC learn |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for variant in df["variant"].unique():
        sub = df[df["variant"] == variant]
        for inst in INST + ["ALL"]:
            s = sub if inst == "ALL" else sub[sub["instance"] == inst]
            if s.empty:
                continue
            lines.append(
                f"| {variant} | {inst} | {len(s)} | {s.reached_static_final.mean()*100:.0f}% | "
                f"{s.static_final.mean():.4f} | {s.learn_final.mean():.4f} | "
                f"{s.speedup.mean():.2f}× | {s.auc_static.mean():.0f} | {s.auc_learn.mean():.0f} |")
    with open(os.path.join(OUT, "modern_eval_to_target.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[ok] eval-to-target: {len(df)} paired traces")
    for variant in df["variant"].unique():
        s = df[df["variant"] == variant]
        print(f"  {variant}: reached={s.reached_static_final.mean()*100:.0f}% "
              f"speedup={s.speedup.mean():.2f}x auc {s.auc_static.mean():.0f}->{s.auc_learn.mean():.0f}")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    warnings.filterwarnings("ignore", category=RuntimeWarning)

    # ---- full-budget table (20 seeds) ----
    df = load_full()
    if not df.empty:
        methods = [m for m in BASE_METHODS + ROUTE_B_METHODS if m in set(df["method"])]
        # require complete 4-instance x 20-seed cells
        counts = df.groupby(["method", "instance"], observed=True).size().unstack()
        complete = [m for m in methods if m in counts.index and counts.shape[1] == len(INST)
                    and (counts.loc[m] == 20).all()]
        df = df[df["method"].isin(complete)]
        agg, order = write_full_table(df, complete)
        print(f"[full] methods={len(complete)} rows={len(df)}")
        print(agg.groupby("method")["cost_mean"].mean().sort_values().round(4).to_string())

        s_ref = write_paired(df, complete, "static_ref", "vs_static_ref")
        s_swap = write_paired(df, complete, "static_swap", "vs_static_swap")
        if s_ref is not None:
            print("\nvs static_ref:")
            print(s_ref[["method", "mean_diff", "ci95_lo", "ci95_hi", "dz", "wins", "losses",
                         "global_p", "sig_instances_holm"]].to_string(index=False))
        if s_swap is not None:
            print("\nvs static_swap:")
            print(s_swap[["method", "mean_diff", "ci95_lo", "ci95_hi", "dz", "wins", "losses",
                          "global_p", "sig_instances_holm"]].to_string(index=False))

        # learned vs random insert
        lines = ["# Learned vs random insert on modern designs (20 seeds)\n",
                 "| comparison | mean diff | 95% CI | dz | rank-biserial | wins/losses | p |",
                 "|---|---:|---|---:|---:|---:|---:|"]
        for a in ["learn_insert", "learn_swap"]:
            if a not in complete or "random_insert" not in complete:
                continue
            per, s = paired_stats(df, a, "random_insert")
            lines.append(f"| {a} vs random_insert | {s['mean_diff']:+.5f} | "
                         f"[{s['ci95_lo']:+.5f}, {s['ci95_hi']:+.5f}] | {s['dz']:+.3f} | "
                         f"{s['rank_biserial']:+.3f} | {s['wins']}/{s['losses']} | "
                         f"{s['global_p']:.3g} |")
        with open(os.path.join(OUT, "modern_learned_vs_random.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        # Friedman for full set
        fr, info = friedman_nemenyi(df, complete)
        if fr is not None:
            fr.to_csv(os.path.join(OUT, "modern_full_friedman.csv"), index=False)
            print(f"\nFriedman chi2={info['chi2']:.2f} p={info['p']:.2e} CD={info['cd']:.2f}")

        # full cost bar
        try:
            means = agg.groupby("method")["cost_mean"].mean().sort_values()
            fig, ax = plt.subplots(figsize=(9, 4))
            ax.bar([LABEL.get(m, m) for m in means.index], means.values)
            ax.set_ylabel("mean cost")
            ax.set_title("Modern-design benchmarks: full-budget mean cost")
            ax.tick_params(axis="x", rotation=55, labelsize=8)
            ax.grid(alpha=0.3, axis="y")
            fig.tight_layout()
            fig.savefig(os.path.join(OUT, "modern_full_cost_bar.png"), dpi=150, bbox_inches="tight")
            plt.close(fig)
        except Exception as e:
            print("[warn] full bar:", e)

    # ---- budget saturation ----
    bud_rows = []
    for frac in (1.0, 0.5, 0.25):
        bd = load_budget(frac)
        if bd.empty:
            print(f"[skip] budget frac {frac}: no data")
            continue
        for m in BUDGET_METHODS:
            sub = bd[bd["method"] == m]
            if sub.empty:
                continue
            per_inst = sub.groupby("instance")["cost"].mean()
            bud_rows.append({
                "budget_frac": frac, "method": m,
                "cost_mean": sub["cost"].mean(),
                "time_mean_s": sub["time_ms"].mean() / 1000.0,
                "post_evals_mean": sub["post_evals"].mean(),
                **{inst: per_inst.get(inst, np.nan) for inst in INST},
            })
        # paired vs static_swap at this budget
        base = bd[bd["method"] == "static_swap"]
        if base.empty:
            continue
        for m in BUDGET_METHODS:
            if m == "static_swap":
                continue
            per, s = paired_stats(bd, m, "static_swap")
            if per.empty:
                continue
            print(f"[budget {frac}] {m} vs static_swap: {s['mean_diff']:+.5f} "
                  f"({s['wins']}/{s['losses']}, p={s['global_p']:.3g})")
    if bud_rows:
        bdf = pd.DataFrame(bud_rows)
        bdf.to_csv(os.path.join(OUT, "modern_budget_summary.csv"), index=False)
        lines = ["# Budget-saturation results on modern designs (20 seeds)\n",
                 "| budget | method | mean cost | time (s) | " + " | ".join(INST) + " |",
                 "|---|---|---:|---:|" + "---|" * len(INST)]
        for _, r in bdf.sort_values(["budget_frac", "cost_mean"]).iterrows():
            lines.append(f"| {r.budget_frac:.2f}E | {LABEL.get(r.method, r.method)} | "
                         f"{r.cost_mean:.4f} | {r.time_mean_s:.1f} | " +
                         " | ".join(f"{r[inst]:.4f}" for inst in INST) + " |")
        # paired summary
        lines.append("\n## Paired deltas vs static_swap at each budget\n")
        lines.append("| budget | method | mean diff | wins/losses | p |")
        lines.append("|---|---|---:|---:|---:|")
        for frac in (1.0, 0.5, 0.25):
            bd = load_budget(frac)
            if bd.empty:
                continue
            for m in BUDGET_METHODS:
                if m == "static_swap":
                    continue
                per, s = paired_stats(bd, m, "static_swap")
                if per.empty:
                    continue
                lines.append(f"| {frac:.2f}E | {LABEL.get(m, m)} | {s['mean_diff']:+.5f} | "
                             f"{s['wins']}/{s['losses']} | {s['global_p']:.3g} |")
        with open(os.path.join(OUT, "modern_budget_saturation.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        try:
            fig, ax = plt.subplots(figsize=(6.5, 4))
            for m in BUDGET_METHODS:
                sub = bdf[bdf["method"] == m].sort_values("budget_frac")
                if sub.empty:
                    continue
                ax.plot(sub["budget_frac"], sub["cost_mean"], marker="o", label=LABEL.get(m, m))
            ax.set_xlabel("evaluation budget fraction")
            ax.set_ylabel("mean cost")
            ax.set_title("Modern designs: cost vs budget fraction")
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
            fig.tight_layout()
            fig.savefig(os.path.join(OUT, "modern_budget_curves.png"), dpi=150, bbox_inches="tight")
            plt.close(fig)
        except Exception as e:
            print("[warn] budget curves:", e)

    # ---- 30-seed key comparison ----
    d30 = load_s30()
    if not d30.empty:
        counts = d30.groupby(["method", "instance"], observed=True).size().unstack()
        complete = [m for m in KEY30 if m in counts.index and counts.shape[1] == len(INST)
                    and (counts.loc[m] == 30).all()]
        print(f"\n[30-seed] complete methods: {complete}")
        d30 = d30[d30["method"].isin(complete)]
        if complete:
            agg30 = d30.groupby(["method", "instance"], observed=True).agg(
                n=("seed", "count"), cost_mean=("cost", "mean"), cost_std=("cost", "std"),
                ws_mean=("ws_pct", "mean"), time_mean=("time_ms", "mean")).reset_index()
            agg30.to_csv(os.path.join(OUT, "modern_s30_summary.csv"), index=False)
            lines = ["# Modern-design key comparison (30 seeds, 4 instances)\n",
                     "| method | " + " | ".join(INST) + " | overall | ws (%) | time (s) |",
                     "|---|" + "---|" * (len(INST) + 3)]
            order30 = agg30.groupby("method")["cost_mean"].mean().sort_values().index.tolist()
            for m in order30:
                sub = agg30[agg30["method"] == m]
                cells = []
                for inst in INST:
                    r = sub[sub["instance"] == inst]
                    cells.append(f"{r.cost_mean.iloc[0]:.4f}" if len(r) else "-")
                lines.append(f"| {LABEL.get(m, m)} | " + " | ".join(cells) +
                             f" | {sub.cost_mean.mean():.4f} | {sub.ws_mean.mean():.2f} | "
                             f"{sub.time_mean.mean()/1000:.1f} |")
            with open(os.path.join(OUT, "modern_s30_table.md"), "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            for ref in ("static_ref", "static_swap"):
                if ref not in complete:
                    continue
                s = write_paired(d30, complete, ref, f"s30_vs_{ref}")
                if s is not None:
                    print(f"\n30-seed vs {ref}:")
                    print(s[["method", "mean_diff", "ci95_lo", "ci95_hi", "dz", "wins", "losses",
                             "global_p", "sig_instances_holm"]].to_string(index=False))
            fr, info = friedman_nemenyi(d30, complete)
            if fr is not None:
                fr.to_csv(os.path.join(OUT, "modern_s30_friedman.csv"), index=False)
                print(f"\n30-seed Friedman chi2={info['chi2']:.2f} p={info['p']:.2e} CD={info['cd']:.2f}")
            try:
                fig, ax = plt.subplots(figsize=(10, 4.2))
                data = [d30[d30["method"] == m]["cost"].to_numpy() for m in complete]
                ax.boxplot(data, tick_labels=[LABEL.get(m, m) for m in complete], showfliers=False)
                ax.set_ylabel("normalized cost")
                ax.tick_params(axis="x", rotation=55, labelsize=8)
                ax.set_title("Modern designs: 30-seed cost distribution")
                ax.grid(alpha=0.3, axis="y")
                fig.tight_layout()
                fig.savefig(os.path.join(OUT, "modern_s30_boxplot.png"), dpi=150, bbox_inches="tight")
                plt.close(fig)
            except Exception as e:
                print("[warn] s30 boxplot:", e)

    analyze_eval_to_target()
    print(f"\nsummary -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
