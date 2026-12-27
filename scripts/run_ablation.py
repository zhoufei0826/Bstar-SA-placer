#!/usr/bin/env python3
"""Component ablation runner: swap / insert / rotate / full, with raw per-run CSVs.

Base algorithm: static-tuned SA (0.20/0.60/0.20), 11 instances x seeds x 6 modes
(none, swap-only, insert-only, rotate-only, insert+rotate, full).  All modes use
the same post-annealing budget (0.4 * evaluation budget).

Outputs:
    results/ablation/raw/<mode>.csv   (one row per run, with legal flag)
    results/ablation/raw/parts/...    (scratch, ignored by git)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")
RAW = os.path.join(ROOT, "results", "ablation", "raw")
PARTS = os.path.join(RAW, "parts")

INSTANCES = [
    ("apte", "data/mcnc/apte.block"),
    ("xerox", "data/mcnc/xerox.block"),
    ("hp", "data/mcnc/hp.block"),
    ("ami33", "data/mcnc/ami33.block"),
    ("ami49", "data/mcnc/ami49.block"),
    ("n10", "data/gsrc/n10.hardblocks"),
    ("n30", "data/gsrc/n30.hardblocks"),
    ("n50", "data/gsrc/n50.hardblocks"),
    ("n100", "data/gsrc/n100.hardblocks"),
    ("n200", "data/gsrc/n200.hardblocks"),
    ("n300", "data/gsrc/n300.hardblocks"),
]
MODES = [
    ("none", "none"),
    ("swap-only", "swap-only"),
    ("insert-only", "insert-only"),
    ("rotate-only", "rotate-only"),
    ("insert+rotate", "insert,rotate"),
    ("full", "full"),
]


def run_one(task):
    mode, comp, inst, path, seed = task
    tag = f"{mode}_{inst}_s{seed}"
    part = os.path.join(PARTS, mode, tag + ".csv")
    os.makedirs(os.path.dirname(part), exist_ok=True)
    if os.path.exists(part):
        os.remove(part)
    cmd = [
        BIN, "--instance", path, "--name", inst, "--algo", "static",
        "--seed", str(seed), "--config", CONFIG,
        "--probs", "0.20,0.60,0.20",
        "--post-components", comp,
        "--post-frac", "0.4", "--post-mode", "1", "--post-swap-frac", "1.0",
        "--out-csv", part, "--quiet", "--check",
    ]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return tag, proc.returncode, proc.stderr.strip(), time.time() - t0
    return tag, 0, f"{time.time() - t0:.1f}s", time.time() - t0


def merge_mode(mode: str) -> int:
    d = os.path.join(PARTS, mode)
    rows, header = [], None
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".csv"):
            continue
        with open(os.path.join(d, fn), newline="", encoding="utf-8") as f:
            rd = csv.reader(f)
            for i, row in enumerate(rd):
                if i == 0:
                    if header is None:
                        header = row
                    continue
                rows.append(row)
    if header is None:
        return 0
    rows.sort(key=lambda r: (r[0], int(r[2])))
    out = os.path.join(RAW, f"{mode}.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
    return len(rows)


def main() -> int:
    global RAW, PARTS
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--instances", default="",
                    help="comma-separated instance filter (default: all)")
    ap.add_argument("--raw-dir", default="",
                    help="override the raw output directory")
    a = ap.parse_args()

    if not os.path.exists(BIN):
        print(f"error: {BIN} not found", file=sys.stderr)
        return 1
    if a.raw_dir:
        RAW = a.raw_dir
        PARTS = os.path.join(RAW, "parts")
    inst_list = ([x for x in INSTANCES if x[0] in set(a.instances.split(","))]
                 if a.instances else INSTANCES)
    os.makedirs(PARTS, exist_ok=True)
    for mode, _ in MODES:
        d = os.path.join(PARTS, mode)
        os.makedirs(d, exist_ok=True)
        for fn in os.listdir(d):
            os.remove(os.path.join(d, fn))

    tasks = []
    for mode, comp in MODES:
        for name, path in inst_list:
            for seed in range(1, a.seeds + 1):
                tasks.append((mode, comp, name, path, seed))

    print(f"running {len(tasks)} ablation runs on {a.workers} workers", flush=True)
    t0 = time.time()
    failures = 0
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i, (tag, rc, msg, _dt) in enumerate(ex.map(run_one, tasks), 1):
            if rc != 0:
                failures += 1
                print(f"  [FAIL] {tag}: {msg}", file=sys.stderr, flush=True)
            elif i % 50 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} done ({time.time() - t0:.0f}s)", flush=True)

    for mode, _ in MODES:
        n = merge_mode(mode)
        print(f"merged {n} rows -> {os.path.join(RAW, mode + '.csv')}", flush=True)
    if failures:
        print(f"{failures} run(s) failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
