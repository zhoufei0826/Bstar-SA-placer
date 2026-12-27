#!/usr/bin/env python3
"""Merge the supplementary a0fix sets (ranker-dependent Route B results) back
into the original result trees.  All rows are replaced for these sets because
the ranker models were retrained on the corrected logs (whole-set regeneration).
"""
from __future__ import annotations

import os
import shutil
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "results", "a0fix")


def merge_all(orig_path, new_path):
    old = pd.read_csv(orig_path, dtype=str, keep_default_na=False)
    new = pd.read_csv(new_path, dtype=str, keep_default_na=False)
    for c in old.columns:
        if c not in new.columns:
            new[c] = ""
    out = pd.concat([old[~old["instance"].isin(new["instance"].unique())],
                     new[old.columns]], ignore_index=True)
    shutil.copy2(orig_path, orig_path + ".pre-a0fix")
    out.to_csv(orig_path, index=False)
    print(f"{orig_path}: {len(out)} rows (+{len(new)} replaced)")


def main():
    R = os.path.join(ROOT, "results")
    pairs = [
        # p0_gaps hybrid Route B
        (f"{R}/route_b/p0_gaps/hybrid/hybrid_learn_A.csv", f"{A}/route_b/p0_gaps/hybrid/hybrid_learn_A.csv"),
        (f"{R}/route_b/p0_gaps/hybrid/hybrid_learn_B.csv", f"{A}/route_b/p0_gaps/hybrid/hybrid_learn_B.csv"),
        (f"{R}/route_b/p0_gaps/hybrid/hybrid_random.csv", f"{A}/route_b/p0_gaps/hybrid/hybrid_random.csv"),
        # refresh ablations
        *[(f"{R}/route_b/p1_gaps/refresh_small/refresh{k}.csv",
           f"{A}/route_b/p1_gaps/refresh_small/refresh{k}.csv") for k in [1, 10, 50, 100, 1000]],
        *[(f"{R}/route_b/p1_gaps/refresh_modern/refresh{k}.csv",
           f"{A}/route_b/p1_gaps/refresh_modern/refresh{k}.csv") for k in [1, 10, 50, 100, 1000]],
        # 50-seed extensions
        *[(f"{R}/route_b/p1_gaps/s50_main/{m}.csv",
           f"{A}/route_b/p1_gaps/s50_main/{m}.csv")
          for m in ["learn_insert", "random_insert", "static_swap", "hybrid_swap"]],
        *[(f"{R}/route_b/p1_gaps/s50_modern/{m}.csv",
           f"{A}/route_b/p1_gaps/s50_modern/{m}.csv")
          for m in ["static_swap", "hybrid_swap", "learn_insert", "random_insert"]],
        # modern seeds 21-30
        *[(f"{R}/modern/s30/{m}.csv", f"{A}/modern/s30/{m}.csv")
          for m in ["static_ref", "adaptive_official", "parquet", "sp", "static_swap"]],
        *[(f"{R}/modern/route_b_s30/{m}.csv", f"{A}/modern/route_b_s30/{m}.csv")
          for m in ["learn_insert", "learn_swap", "random_insert"]],
        # auto/large-real
        (f"{R}/route_b/p0_gaps/auto_large/learn_auto.csv",
         f"{A}/route_b/p0_gaps/auto_large/learn_auto.csv"),
        *[(f"{R}/route_b/p0_gaps/large_real/{m}.csv",
           f"{A}/route_b/p0_gaps/large_real/{m}.csv")
          for m in ["full_static_swap", "full_learn_insert", "full_learn_swap",
                    "full_learn_auto", "b25_static_swap", "b25_learn_insert",
                    "b25_learn_swap", "b25_learn_auto"]],
    ]
    for orig, new in pairs:
        if os.path.exists(orig) and os.path.exists(new):
            merge_all(orig, new)
        else:
            print("SKIP missing:", orig if not os.path.exists(orig) else new)


if __name__ == "__main__":
    main()
