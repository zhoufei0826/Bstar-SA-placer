#!/usr/bin/env python3
"""Regenerate the seed-1 SA traces and best placements of the 11-instance main table.

`results/main11/raw/{traces,placements}/` (44 = 11 instances x 4 canonical groups)
were collected before the GSRC loader fix, so the n50-n300 files describe layouts
on the inflated pre-fix geometry.  Every run is deterministic for a given seed, so
the files are simply re-collected with the fixed binary; the resulting cost of
each run must equal the seed-1 row of the merged `main11/raw/runs.csv`, which is
what this script checks before installing anything.

Usage:  python scripts/rerun_main11_seed1.py [--workers 4]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")
RAW = os.path.join(ROOT, "results", "main11", "raw")
STAGE = os.path.join(ROOT, "results", "a0fix", "main11_seed1")

INSTANCES = [
    ("apte", "data/mcnc/apte.block"), ("xerox", "data/mcnc/xerox.block"),
    ("hp", "data/mcnc/hp.block"), ("ami33", "data/mcnc/ami33.block"),
    ("ami49", "data/mcnc/ami49.block"),
    ("n10", "data/gsrc/n10.hardblocks"), ("n30", "data/gsrc/n30.hardblocks"),
    ("n50", "data/gsrc/n50.hardblocks"), ("n100", "data/gsrc/n100.hardblocks"),
    ("n200", "data/gsrc/n200.hardblocks"), ("n300", "data/gsrc/n300.hardblocks"),
]
ALGOS = ["baseline", "static", "adaptive", "eps0"]
SEED = 1


def run_one(task):
    inst, path, algo = task
    os.makedirs(os.path.join(STAGE, "traces"), exist_ok=True)
    os.makedirs(os.path.join(STAGE, "placements"), exist_ok=True)
    os.makedirs(os.path.join(STAGE, "parts"), exist_ok=True)
    part = os.path.join(STAGE, "parts", f"{inst}_{algo}_s{SEED}.csv")
    trace = os.path.join(STAGE, "traces", f"{inst}_{algo}_s{SEED}.csv")
    place = os.path.join(STAGE, "placements", f"{inst}_{algo}_s{SEED}.txt")
    # the binary appends to an existing --out-csv file: start from empty files
    for f in (part, trace, place):
        if os.path.exists(f):
            os.remove(f)
    # the canonical `static` group is static SA with the tuned probabilities
    probs = ["--probs", "0.20,0.60,0.20"] if algo == "static" else []
    cmd = [BIN, "--instance", path, "--name", inst, "--algo", algo, "--seed", str(SEED),
           "--config", CONFIG, *probs, "--out-csv", part,
           "--trace", trace, "--trace-stride", "1000",
           "--placement", place, "--quiet", "--check"]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return task, p.returncode, p.stderr.strip(), time.time() - t0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if not os.path.exists(BIN):
        print(f"error: {BIN} not found", file=sys.stderr)
        return 1
    os.makedirs(STAGE, exist_ok=True)
    tasks = [(n, p, algo) for n, p in INSTANCES for algo in ALGOS]
    t0 = time.time()
    failed = 0
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i, (task, rc, err, dt) in enumerate(ex.map(run_one, tasks), 1):
            if rc != 0:
                failed += 1
                print(f"  [FAIL] {task}: {err}", file=sys.stderr)
            if i % 11 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} ({time.time() - t0:.0f}s)", flush=True)
    if failed:
        print(f"{failed} run(s) failed; nothing installed", file=sys.stderr)
        return 1

    # the re-collected costs must reproduce the merged main-table rows
    ref = {}
    with open(os.path.join(RAW, "runs.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["instance"] in dict(INSTANCES) and int(row["seed"]) == SEED:
                ref[(row["instance"], row["algo"])] = float(row["cost"])
    bad = []
    for n, _p, algo in tasks:
        with open(os.path.join(STAGE, "parts", f"{n}_{algo}_s{SEED}.csv"), newline="",
                  encoding="utf-8") as f:
            row = next(csv.DictReader(f))
        got, want = float(row["cost"]), ref[(n, algo)]
        flag = "" if abs(got - want) < 1e-9 else "  <-- MISMATCH"
        if flag:
            bad.append((n, algo))
        with open(os.path.join(STAGE, "traces", f"{n}_{algo}_s{SEED}.csv"), encoding="utf-8") as f:
            n_trace = sum(1 for _ in f) - 1
        if n_trace < 10 or not os.path.getsize(os.path.join(STAGE, "placements", f"{n}_{algo}_s{SEED}.txt")):
            flag = "  <-- EMPTY TRACE/PLACEMENT"
            bad.append((n, algo))
        print(f"  {n:6s} {algo:9s} cost {got:.6f} main table {want:.6f}; trace rows {n_trace}{flag}")
    if bad:
        print(f"{len(bad)} run(s) differ from the main table; nothing installed", file=sys.stderr)
        return 1
    for sub in ("traces", "placements"):
        src, dst = os.path.join(STAGE, sub), os.path.join(RAW, sub)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        print(f"installed {len(os.listdir(dst))} files -> {os.path.relpath(dst, ROOT)}")
    shutil.rmtree(os.path.join(STAGE, "parts"), ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
