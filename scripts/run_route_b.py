#!/usr/bin/env python3
"""Generic parallel runner for Route B experiments.

Reads a JSON spec:
{
  "outdir": "results/route_b/screen",
  "parts": "results/route_b/parts",
  "workers": 16,
  "runs": [
    {"name": "static_swap", "instances": ["n200"], "seeds": [1,2],
     "extra": "--probs 0.20,0.60,0.20 --post-frac 0.4 ..."}
  ]
}
All runs' tasks share one worker pool, so small and large instances overlap.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import json
import os
import shlex
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")
INSTANCES = {
    "apte": "data/mcnc/apte.block",
    "xerox": "data/mcnc/xerox.block",
    "hp": "data/mcnc/hp.block",
    "ami33": "data/mcnc/ami33.block",
    "ami49": "data/mcnc/ami49.block",
    "n10": "data/gsrc/n10.hardblocks",
    "n30": "data/gsrc/n30.hardblocks",
    "n50": "data/gsrc/n50.hardblocks",
    "n100": "data/gsrc/n100.hardblocks",
    "n200": "data/gsrc/n200.hardblocks",
    "n300": "data/gsrc/n300.hardblocks",
    "n500": "data/synthetic/n500.hardblocks",
    "n1000": "data/synthetic/n1000.hardblocks",
    "ariane_x4": "data/large/ariane_x4.hardblocks",
    "ariane": "data/modern/ariane.hardblocks",
    "blackparrot": "data/modern/blackparrot.hardblocks",
    "mempool": "data/modern/mempool.hardblocks",
    "nvdla": "data/modern/nvdla.hardblocks",
}


def run_task(task):
    name, inst, path, seed, algo, extra, parts, trace_dir = task
    tag = f"{name}_{inst}_s{seed}"
    part = os.path.join(parts, tag + ".csv")
    if os.path.exists(part):
        os.remove(part)
    cmd = [BIN, "--instance", path, "--name", inst, "--algo", algo,
           "--seed", str(seed), "--config", CONFIG, "--out-csv", part,
           "--quiet", "--check"] + extra
    if trace_dir:
        cmd += ["--post-trace", os.path.join(trace_dir, tag + ".csv")]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return tag, proc.returncode, proc.stderr.strip()
    return tag, 0, f"{time.time() - t0:.1f}s"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    outdir = os.path.join(ROOT, spec.get("outdir", "results/route_b/out"))
    parts = os.path.join(ROOT, spec.get("parts", "results/route_b/parts"))
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(parts, exist_ok=True)
    trace_dir = ""
    if spec.get("post_trace", False):
        trace_dir = os.path.join(outdir, "traces")
        os.makedirs(trace_dir, exist_ok=True)
    tasks = []
    order = []
    for run in spec["runs"]:
        name = run["name"]
        order.append(name)
        algo = run.get("algo", "static")
        extra = shlex.split(run.get("extra", ""))
        for inst in run["instances"]:
            path = os.path.join(ROOT, INSTANCES[inst])
            if not os.path.exists(path):
                raise SystemExit(f"missing instance {inst}: {path}")
            for seed in run["seeds"]:
                tasks.append((name, inst, path, int(seed), algo, extra, parts, trace_dir))
    print(f"{len(tasks)} tasks / {len(order)} runs, workers={spec.get('workers', 16)}", flush=True)
    rows_by_run = {n: [] for n in order}
    header = None
    failures = 0
    t0 = time.time()
    with cf.ProcessPoolExecutor(max_workers=int(spec.get("workers", 16))) as ex:
        for i, (tag, rc, msg) in enumerate(ex.map(run_task, tasks), 1):
            name = tag.split("_", 1)[0] if False else None
            # recover run name from tag prefix (names contain underscores, so match by longest)
            for n in sorted(order, key=len, reverse=True):
                if tag.startswith(n + "_"):
                    name = n
                    break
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
                    rows_by_run[name].append(row)
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} ({time.time() - t0:.0f}s)", flush=True)
    if header is None:
        print("no output rows", file=sys.stderr)
        return 1
    for name in order:
        out = os.path.join(outdir, name + ".csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(header)
            wr.writerows(rows_by_run[name])
        print(f"wrote {len(rows_by_run[name])} rows -> {out}", flush=True)
    if failures:
        print(f"{failures} failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
