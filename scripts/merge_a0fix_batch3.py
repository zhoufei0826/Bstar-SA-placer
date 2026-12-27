#!/usr/bin/env python3
"""Merge the batch-3 a0fix sets into the original trees.

    route_b/clean        learn_A / learn_B / random_insert, GSRC n50-n300 rows
    fixed_outline        util 0.10 / 0.25 runs, GSRC n50-n300 rows (per algorithm)
    p1_gaps/ranker_*     whole ranker-ablation output (offline table, models, downstream)
    modern/route_b       whole Route B modern set (12 CSVs) and its post traces
"""
from __future__ import annotations

import os
import shutil
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_a0fix import GSRC4, ROOT, merge  # noqa: E402

A = os.path.join(ROOT, "results", "a0fix")
R = os.path.join(ROOT, "results")
MODERN4 = ["ariane", "blackparrot", "mempool", "nvdla"]


def merge_fixed_outline(tag: str) -> None:
    orig = os.path.join(R, "fixed_outline", "raw", f"fixed_outline_{tag}_runs.csv")
    old = pd.read_csv(orig, dtype=str, keep_default_na=False)
    parts = [old[~old["instance"].isin(GSRC4)]]
    for algo in ["baseline", "static", "adaptive", "eps0"]:
        new = pd.read_csv(os.path.join(A, "fixed_outline", f"{tag}_{algo}.csv"),
                          dtype=str, keep_default_na=False)
        assert set(new["instance"]) == set(GSRC4) and set(new["algo"]) == {algo}, (tag, algo)
        for c in old.columns:
            if c not in new.columns:
                new[c] = ""
        parts.append(new[old.columns])
    out = pd.concat(parts, ignore_index=True)
    out["_s"] = out["seed"].astype(int)
    out = out.sort_values(["instance", "algo", "_s"]).drop(columns="_s")
    if not os.path.exists(orig + ".pre-a0fix"):
        shutil.copy2(orig, orig + ".pre-a0fix")
    out.to_csv(orig, index=False)
    print(f"{orig}: {len(old)} -> {len(out)} rows")


def merge_tree(src: str, dst: str) -> None:
    """Copy every result file of a staged analysis tree over the original."""
    for base, _dirs, files in os.walk(src):
        if os.path.basename(base) == "parts":
            continue
        rel = os.path.relpath(base, src)
        for fn in files:
            if fn.endswith(".json"):
                continue
            d = os.path.join(dst, rel) if rel != "." else dst
            os.makedirs(d, exist_ok=True)
            shutil.copy2(os.path.join(base, fn), os.path.join(d, fn))
    print(f"copied {src} -> {dst}")


def main() -> None:
    for n in ["learn_A", "learn_B", "random_insert"]:
        p = os.path.join(A, "route_b", "clean2", n + ".csv")
        if os.path.exists(p):
            merge(os.path.join(R, "route_b", "clean", n + ".csv"), p, GSRC4)
        else:
            print("SKIP (missing):", p)

    for tag in ["u10", "u25"]:
        if os.path.exists(os.path.join(A, "fixed_outline", f"{tag}_eps0.csv")):
            merge_fixed_outline(tag)

    abl_src = os.path.join(A, "route_b", "p1_gaps", "ranker_ablation")
    if os.path.exists(os.path.join(abl_src, "ranker_ablation.csv")):
        merge_tree(abl_src, os.path.join(R, "route_b", "p1_gaps", "ranker_ablation"))

    rb = os.path.join(A, "modern", "route_b")
    for fn in sorted(os.listdir(rb)):
        if fn.endswith(".csv"):
            merge(os.path.join(R, "modern", "route_b", fn), os.path.join(rb, fn), MODERN4)
    tr_src, tr_dst = os.path.join(rb, "traces"), os.path.join(R, "modern", "route_b", "traces")
    if os.path.isdir(tr_src) and any(f.endswith(".csv") for _b, _d, fs in os.walk(tr_src) for f in fs):
        if os.path.isdir(tr_dst):
            shutil.rmtree(tr_dst)
        shutil.copytree(tr_src, tr_dst)
        print(f"traces replaced: {tr_dst}")

    # Route B screening sets cited by README section 3.7 (n200/n300 seeds 1-4):
    # whole directories, including the post traces of the archived main12 set.
    for name in ["hybrid", "combo", "fam2", "main12"]:
        src = os.path.join(A, "route_b", name)
        if not os.path.isdir(src) or not any(f.endswith(".csv") for f in os.listdir(src)):
            print("SKIP (missing):", src)
            continue
        merge_tree(src, os.path.join(R, "route_b", name))


if __name__ == "__main__":
    main()
