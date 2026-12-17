#!/usr/bin/env python3
"""Run one algorithm variant over every instance and seed.

Unlike run_experiments.py (which runs the four canonical groups), this driver
takes an arbitrary extra CLI flag string so that improved variants can be
measured with exactly the same instances, seeds and configuration.

Usage:
    python scripts/run_variant.py --name adapt_c1 --algo adaptive \
        --extra "--reward best2 --composite 1" \
        --out results/raw/variants/adapt_c1.csv \
        --seeds 1-30 --workers 14
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import os
import shlex
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")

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
    ("ariane", "data/modern/ariane.hardblocks"),
    ("blackparrot", "data/modern/blackparrot.hardblocks"),
    ("mempool", "data/modern/mempool.hardblocks"),
    ("nvdla", "data/modern/nvdla.hardblocks"),
]


def parse_seeds(s: str):
    out = []
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def run_one(task):
    variant, inst, path, algo, seed, extra, trace_dir, trace_frac, parts = task
    tag = f"{variant}_{inst}_{algo}_s{seed}"
    part = os.path.join(parts, tag + ".csv")
    if os.path.exists(part):
        os.remove(part)
    cmd = [BIN, "--instance", path, "--name", inst, "--algo", algo,
           "--seed", str(seed), "--config", CONFIG, "--out-csv", part,
           "--quiet", "--check"] + extra
    if trace_frac > 0 and trace_dir:
        os.makedirs(trace_dir, exist_ok=True)
        cmd += ["--trace", os.path.join(trace_dir, f"{inst}_{algo}_s{seed}.csv"),
                "--trace-frac", f"{trace_frac}"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return tag, proc.returncode, proc.stderr.strip()
    return tag, 0, f"{time.time() - t0:.1f}s"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="variant name used in file names")
    ap.add_argument("--algo", required=True)
    ap.add_argument("--extra", default="")
    ap.add_argument("--seeds", default="1-20", help="N or comma/range list, e.g. 1-30 or 21-30")
    ap.add_argument("--instances", default="all")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--out", required=True)
    ap.add_argument("--trace-dir", default="")
    ap.add_argument("--trace-frac", type=float, default=0.0)
    ap.add_argument("--parts", default="results/p0/_parts/variant")
    a = ap.parse_args()

    if not os.path.exists(BIN):
        print(f"error: {BIN} not found", file=sys.stderr)
        return 1
    extra = shlex.split(a.extra) if a.extra else []
    insts = INSTANCES if a.instances == "all" else [
        i for i in INSTANCES if i[0] in a.instances.split(",")
    ]
    seeds = parse_seeds(a.seeds)
    trace_dir = os.path.join(ROOT, a.trace_dir) if a.trace_dir else ""
    if trace_dir:
        os.makedirs(trace_dir, exist_ok=True)
    parts = os.path.join(ROOT, a.parts)
    os.makedirs(parts, exist_ok=True)

    tasks = []
    for name, path in insts:
        for seed in seeds:
            tasks.append((a.name, name, path, a.algo, seed, extra,
                          trace_dir, a.trace_frac, parts))
    print(f"{len(tasks)} runs for {a.name} ({a.algo}) on {len(insts)} instances, "
          f"seeds {seeds[0]}..{seeds[-1]}", flush=True)

    rows = []
    header = None
    failures = 0
    t0 = time.time()
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i, (tag, rc, msg) in enumerate(ex.map(run_one, tasks), 1):
            if rc != 0:
                failures += 1
                print(f"  [FAIL] {tag}: {msg}", file=sys.stderr, flush=True)
                continue
            part = os.path.join(parts, tag + ".csv")
            with open(part, newline="", encoding="utf-8") as f:
                rd = csv.reader(f)
                for j, row in enumerate(rd):
                    if j == 0:
                        if header is None:
                            header = row
                        continue
                    rows.append(row)
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} ({time.time() - t0:.0f}s)", flush=True)

    if header is None:
        print("no output rows", file=sys.stderr)
        return 1
    out = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
    print(f"wrote {len(rows)} rows -> {out}", flush=True)
    if failures:
        print(f"{failures} run(s) failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
