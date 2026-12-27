#!/usr/bin/env python3
"""Merge the batch-2 a0fix sets (P0 alpha sweep, hybrid ablation, compaction
sensitivity, component-ablation raw, modern_auto) into the original trees.

GSRC n50/n100/n200/n300 rows are replaced; modern_auto is replaced entirely.
"""
from __future__ import annotations

import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_a0fix import GSRC4, ROOT, merge  # noqa: E402

A = os.path.join(ROOT, "results", "a0fix")
R = os.path.join(ROOT, "results")


def merge_dir(rel_orig, rel_new, names=None):
    odir, ndir = os.path.join(R, rel_orig), os.path.join(A, rel_new)
    files = names or sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ndir, "*.csv")))
    for n in files:
        merge(os.path.join(odir, n + ".csv"), os.path.join(ndir, n + ".csv"), GSRC4)


def main():
    merge_dir("p0/alpha", "p0/alpha")
    merge_dir("p0/hybrid_ablation", "p0/hybrid_ablation")
    merge_dir("p0/compaction_sensitivity", "p0/compaction_sensitivity")
    merge_dir("ablation/raw", "ablation/raw")
    # modern designs: every instance was affected, replace all rows
    modern = ["ariane", "blackparrot", "mempool", "nvdla"]
    odir = os.path.join(R, "route_b", "p0_gaps", "modern_auto")
    ndir = os.path.join(A, "route_b", "p0_gaps", "modern_auto")
    for n in ["learn_auto", "learn_auto_b50", "learn_auto_b25"]:
        merge(os.path.join(odir, n + ".csv"), os.path.join(ndir, n + ".csv"), modern)


if __name__ == "__main__":
    main()
