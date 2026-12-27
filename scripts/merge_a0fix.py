#!/usr/bin/env python3
"""Merge the a0fix (loader-corrected) rows back into the original result trees.

Only rows whose instance was affected by the loadGsrs bug are replaced:
GSRC n50/n100/n200/n300 everywhere, and ALL rows for the modern/large sets
(every instance there was affected).  Route B sets that were re-run verbatim
from their spec for every instance (fixed outline, large) are replaced as a
whole, so every learned row comes from the retrained models.  Original files
are overwritten in place; git history keeps the pre-fix versions.
"""
from __future__ import annotations

import os
import shutil
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GSRC4 = ["n50", "n100", "n200", "n300"]


def merge(orig_path, new_path, instances):
    old = pd.read_csv(orig_path, dtype=str, keep_default_na=False)
    new = pd.read_csv(new_path, dtype=str, keep_default_na=False)
    n_before = len(old)
    old = old[~old["instance"].isin(instances)]
    new = new[new["instance"].isin(instances)]
    # conform new rows to the original column order
    for c in old.columns:
        if c not in new.columns:
            new[c] = ""
    new = new[old.columns]
    out = pd.concat([old, new], ignore_index=True)
    # keep the first (pre-fix) backup; re-running must not overwrite it
    if not os.path.exists(orig_path + ".pre-a0fix"):
        shutil.copy2(orig_path, orig_path + ".pre-a0fix")
    out.to_csv(orig_path, index=False)
    print(f"{orig_path}: {n_before} -> {len(out)} rows "
          f"(-{n_before - len(old)} removed, +{len(new)} added)")


def replace_all(orig_path, new_path, max_seed=None):
    """Replace a file by the staged re-run of its original spec (sets that were
    re-run verbatim for every instance, e.g. the Route B fixed-outline and
    large-instance sets); `max_seed` selects the seeds the original spec used."""
    old = pd.read_csv(orig_path, dtype=str, keep_default_na=False)
    new = pd.read_csv(new_path, dtype=str, keep_default_na=False)
    if max_seed is not None:
        new = new[new["seed"].astype(int) <= max_seed]
    for c in old.columns:
        if c not in new.columns:
            new[c] = ""
    new = new[old.columns]
    if not os.path.exists(orig_path + ".pre-a0fix"):
        shutil.copy2(orig_path, orig_path + ".pre-a0fix")
    new.to_csv(orig_path, index=False)
    print(f"{orig_path}: {len(old)} -> {len(new)} rows (all replaced)")


def main():
    a = os.path.join(ROOT, "results", "a0fix")
    # 1. main11 canonical groups (runs.csv holds all four groups)
    runs = os.path.join(ROOT, "results", "main11", "raw", "runs.csv")
    old = pd.read_csv(runs, dtype=str, keep_default_na=False)
    parts = []
    for g in ["baseline", "static", "adaptive", "eps0"]:
        d = pd.read_csv(os.path.join(a, "main11", g + ".csv"),
                        dtype=str, keep_default_na=False)
        d["algo"] = d["algo"].replace({"static": "static", "adaptive": "adaptive"})
        parts.append(d)
    new_all = pd.concat(parts, ignore_index=True)
    old = old[~old["instance"].isin(GSRC4)]
    new_gs = new_all[new_all["instance"].isin(GSRC4)]
    for c in old.columns:
        if c not in new_gs.columns:
            new_gs[c] = ""
    out = pd.concat([old, new_gs[old.columns]], ignore_index=True)
    if not os.path.exists(runs + ".pre-a0fix"):
        shutil.copy2(runs, runs + ".pre-a0fix")
    out.to_csv(runs, index=False)
    print(f"{runs}: {len(old) + len(new_gs)} rows")
    # 2. main11 variants
    for name in ["static_post", "static_swap", "adaptive_best2",
                 "adaptive_composite", "adaptive_restart", "adaptive_post",
                 "adaptive_swap", "adaptive_hybrid", "adaptive_hybrid_post",
                 "hybrid_swap", "adaptive_hybrid_c1_post"]:
        merge(os.path.join(ROOT, "results", "main11", "raw", "variants", name + ".csv"),
              os.path.join(a, "main11", name + ".csv"), GSRC4)
    # 3. p0 fixed outline
    for u in ["u50", "u60", "u70", "u80"]:
        for g in ["baseline", "static", "adaptive", "eps0"]:
            merge(os.path.join(ROOT, "results", "p0", "fixed_outline", f"{u}_{g}.csv"),
                  os.path.join(a, "p0_fixed_outline", f"{u}_{g}.csv"), GSRC4)
    # 4. p0 main30
    for name in ["static_post", "static_swap", "adaptive_best2",
                 "adaptive_composite", "adaptive_restart", "adaptive_post",
                 "adaptive_swap", "adaptive_hybrid", "adaptive_hybrid_post",
                 "hybrid_swap", "adaptive_hybrid_c1_post",
                 "baseline", "eps0", "static_ref", "adaptive_official"]:
        p = os.path.join(ROOT, "results", "p0", "main30", name + ".csv")
        if os.path.exists(p):
            merge(p, os.path.join(a, "p0_main30", name + ".csv"), GSRC4)
    # 5. route_b clean
    merge(os.path.join(ROOT, "results", "route_b", "clean", "learn_insert.csv"),
          os.path.join(a, "route_b", "clean", "learn_insert.csv"), GSRC4)
    # 6. route_b p0 gaps (fixed outline): re-run verbatim from the original spec,
    #    11 instances x seeds 1-10, learned rows evaluated with the retrained fold-B model
    for u in ["u50", "u60", "u70", "u80"]:
        for m in ["static_swap", "learn_B"]:
            replace_all(os.path.join(ROOT, "results", "route_b", "p0_gaps",
                                     "fixed_outline", f"{u}_{m}.csv"),
                        os.path.join(a, "route_b", "p0_gaps", "fixed_outline",
                                     f"{u}_{m}.csv"), max_seed=10)
    # 7. modern (all instances affected)
    for name in ["baseline", "static_ref", "adaptive_official", "adaptive_best2",
                 "eps0", "static_post", "static_swap", "hybrid_swap",
                 "parquet", "sp"]:
        merge(os.path.join(ROOT, "results", "modern", name + ".csv"),
              os.path.join(a, "modern", name + ".csv"),
              ["ariane", "blackparrot", "mempool", "nvdla"])
    # 8. route_b large (re-run verbatim from spec_large.json; every instance affected)
    for name in ["static_swap", "learn_insert", "learn_swap_only"]:
        replace_all(os.path.join(ROOT, "results", "route_b", "large", name + ".csv"),
                    os.path.join(a, "route_b", "large", name + ".csv"))


if __name__ == "__main__":
    main()
