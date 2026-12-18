#!/usr/bin/env python3
"""Batch driver for the four floorplanning experiment groups.

Runs every (instance, algorithm, seed) combination with the shared configuration
in config/default.conf and merges the per-run CSV rows into results/raw/runs.csv.

Usage:
    python scripts/run_experiments.py                 # full suite, 20 seeds
    python scripts/run_experiments.py --seeds 5       # quick check
    python scripts/run_experiments.py --workers 16    # parallelism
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
RAW = os.path.join(ROOT, "results", "raw")
PARTS = os.path.join(ROOT, "results", "raw", "parts")
TRACES = os.path.join(ROOT, "results", "raw", "traces")
PLACEMENTS = os.path.join(ROOT, "results", "raw", "placements")

ALGOS = ["baseline", "static", "adaptive", "eps0"]

INSTANCES = [
    # name, path, family, split
    ("apte", "data/mcnc/apte.block", "MCNC", "tune"),
    ("xerox", "data/mcnc/xerox.block", "MCNC", "tune"),
    ("hp", "data/mcnc/hp.block", "MCNC", "tune"),
    ("ami33", "data/mcnc/ami33.block", "MCNC", "test"),
    ("ami49", "data/mcnc/ami49.block", "MCNC", "test"),
    ("n10", "data/gsrc/n10.hardblocks", "GSRC", "test"),
    ("n30", "data/gsrc/n30.hardblocks", "GSRC", "test"),
    ("n50", "data/gsrc/n50.hardblocks", "GSRC", "test"),
    ("n100", "data/gsrc/n100.hardblocks", "GSRC", "tune"),
    ("n200", "data/gsrc/n200.hardblocks", "GSRC", "test"),
    ("n300", "data/gsrc/n300.hardblocks", "GSRC", "test"),
    ("ariane", "data/modern/ariane.hardblocks", "MODERN", "test"),
    ("blackparrot", "data/modern/blackparrot.hardblocks", "MODERN", "test"),
    ("mempool", "data/modern/mempool.hardblocks", "MODERN", "test"),
    ("nvdla", "data/modern/nvdla.hardblocks", "MODERN", "test"),
]


def read_static_probs() -> str:
    """Read the tuned static probabilities written by tune_static.py."""
    path = os.path.join(ROOT, "config", "static_probs.conf")
    if not os.path.exists(path):
        return "0.34,0.33,0.33"
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("static_probs"):
                return line.split("=", 1)[1].strip()
    return "0.34,0.33,0.33"


def run_one(task) -> tuple[str, int, str]:
    name, path, algo, seed, probs, extra = task
    tag = f"{name}_{algo}_s{seed}"
    part = os.path.join(PARTS, tag + ".csv")
    cmd = [
        BIN,
        "--instance", path,
        "--name", name,
        "--algo", algo,
        "--seed", str(seed),
        "--config", CONFIG,
        "--probs", probs,
        "--out-csv", part,
        "--quiet",
        "--check",
    ]
    if seed == 1:
        cmd += ["--trace", os.path.join(TRACES, tag + ".csv"),
                "--trace-stride", "1000",
                "--placement", os.path.join(PLACEMENTS, tag + ".txt")]
    cmd += extra
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return tag, proc.returncode, proc.stderr.strip()
    return tag, 0, f"{time.time() - t0:.1f}s"


def merge_parts(out_path: str) -> int:
    rows, header = [], None
    for fn in sorted(os.listdir(PARTS)):
        if not fn.endswith(".csv"):
            continue
        with open(os.path.join(PARTS, fn), newline="", encoding="utf-8") as f:
            rd = csv.reader(f)
            for i, row in enumerate(rd):
                if i == 0:
                    if header is None:
                        header = row
                    continue
                rows.append(row)
    if header is None:
        return 0
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
    return len(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20, help="number of random seeds")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--algos", default="all")
    ap.add_argument("--instances", default="all")
    ap.add_argument("--trace-stride", default="0")
    ap.add_argument("--extra", default="", help="extra CLI flags passed to the binary")
    args = ap.parse_args()

    if not os.path.exists(BIN):
        print(f"error: {BIN} not found; run build.bat / build.sh first", file=sys.stderr)
        return 1

    for d in (RAW, PARTS, TRACES, PLACEMENTS):
        os.makedirs(d, exist_ok=True)
    # fresh run: drop stale partial rows so the merged CSV is consistent
    for fn in os.listdir(PARTS):
        os.remove(os.path.join(PARTS, fn))

    algos = ALGOS if args.algos == "all" else args.algos.split(",")
    insts = INSTANCES if args.instances == "all" else [
        i for i in INSTANCES if i[0] in args.instances.split(",")
    ]
    probs = read_static_probs()
    extra = args.extra.split() if args.extra else []
    if args.trace_stride != "0":
        extra += ["--trace-stride", args.trace_stride]

    tasks = []
    for name, path, family, split in insts:
        for algo in algos:
            for seed in range(1, args.seeds + 1):
                tasks.append((name, path, algo, seed, probs, extra))

    print(f"running {len(tasks)} runs on {args.workers} workers "
          f"(static probs = {probs})")
    t0 = time.time()
    failures = 0
    with cf.ProcessPoolExecutor(max_workers=args.workers) as ex:
        for i, (tag, rc, msg) in enumerate(ex.map(run_one, tasks), 1):
            if rc != 0:
                failures += 1
                print(f"  [FAIL] {tag}: {msg}", file=sys.stderr)
            elif i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} done ({time.time() - t0:.0f}s)")

    out = os.path.join(RAW, "runs.csv")
    n = merge_parts(out)
    print(f"merged {n} rows -> {out} ({time.time() - t0:.0f}s total)")
    if failures:
        print(f"{failures} run(s) failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
