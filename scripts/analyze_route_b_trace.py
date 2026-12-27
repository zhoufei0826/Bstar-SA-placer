#!/usr/bin/env python3
"""Compute eval-to-target metrics from --post-trace CSVs."""
from __future__ import annotations

import argparse
import glob
import os

import numpy as np
import pandas as pd


def load(path):
    df = pd.read_csv(path)
    return df["post_evals"].values.astype(float), df["cost"].values.astype(float)


def first_eval_at_cost(ev, cost, target):
    idx = np.where(cost <= target + 1e-12)[0]
    if len(idx) == 0:
        return None
    return float(ev[idx[0]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="results/route_b/main12/traces")
    ap.add_argument("--learn-prefix", default="learn_insert")
    ap.add_argument("--static-prefix", default="static_trace")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rows = []
    for f in sorted(glob.glob(os.path.join(a.dir, f"{a.learn_prefix}_*.csv"))):
        base = os.path.basename(f)
        rest = base[len(a.learn_prefix) + 1:-4]  # n200_s1
        inst, seed = rest.split("_s")
        sf = os.path.join(a.dir, f"{a.static_prefix}_{inst}_s{seed}.csv")
        if not os.path.exists(sf):
            continue
        ev_l, c_l = load(f)
        ev_s, c_s = load(sf)
        target = c_s[-1]
        budget = max(ev_l[-1], ev_s[-1])
        t_l = first_eval_at_cost(ev_l, c_l, target)
        # static time-to-own-final
        t_s = first_eval_at_cost(ev_s, c_s, target)
        if t_l is None or t_s is None:
            continue
        # AUC of gain (sa_best - cost) over [0,budget]
        sa_best = max(c_l[0], c_s[0])
        def auc(ev, c):
            # step function; integrate gain over [0,budget]
            gain = sa_best - c
            xs = np.concatenate([[0.0], ev, [budget]])
            ys = np.concatenate([[gain[0]], gain, [gain[-1]]])
            return float(getattr(np, "trapezoid", np.trapz)(ys, xs))
        rows.append({
            "instance": inst, "seed": int(seed),
            "static_final": target, "learn_final": c_l[-1],
            "static_evals_to_target": t_s, "learn_evals_to_target": t_l,
            "speedup": t_s / max(1.0, t_l),
            "auc_static": auc(ev_s, c_s), "auc_learn": auc(ev_l, c_l),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        print("no paired traces found")
        return
    print(df.to_string(index=False))
    print("\nsummary:")
    print(df.groupby("instance")[["static_final", "learn_final", "static_evals_to_target",
                                  "learn_evals_to_target", "speedup", "auc_static", "auc_learn"]].mean())
    if a.out:
        df.to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
