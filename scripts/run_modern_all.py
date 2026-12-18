#!/usr/bin/env python3
"""Run the main algorithm comparison on the modern-design benchmark group.

Instances: ariane, blackparrot, mempool, nvdla (data/modern/*.hardblocks).
Methods: baseline, static_ref, adaptive_official, adaptive_best2, eps0,
         static_post, static_swap, hybrid_swap, parquet, sp.
Outputs: results/modern/<method>.csv.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
RUN_VARIANT = os.path.join(ROOT, "scripts", "run_variant.py")
INSTANCES = "ariane,blackparrot,mempool,nvdla"
STATIC = "--probs 0.20,0.60,0.20"
HYBRID = "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10"
FULL_POST = "--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"

METHODS = [
    ("baseline", "baseline", ""),
    ("static_ref", "static", STATIC),
    ("adaptive_official", "adaptive", ""),
    ("adaptive_best2", "adaptive", "--reward best2"),
    ("eps0", "eps0", ""),
    ("static_post", "static", f"{STATIC} --post-frac 0.2 --post-mode 1"),
    ("static_swap", "static", f"{STATIC} {FULL_POST}"),
    ("hybrid_swap", "adaptive", f"{HYBRID} {FULL_POST}"),
    ("parquet", "parquet", "--probs 0.25,0.50,0.25"),
    ("sp", "sp", "--probs 0.20,0.30,0.30,0.20"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1-20")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--methods", default="all")
    a = ap.parse_args()
    wanted = None if a.methods == "all" else set(a.methods.split(","))
    t0 = time.time()
    for name, algo, extra in METHODS:
        if wanted is not None and name not in wanted:
            continue
        out = f"results/modern/{name}.csv"
        cmd = [PY, RUN_VARIANT, "--name", name, "--algo", algo,
               "--extra", extra, "--seeds", a.seeds,
               "--instances", INSTANCES, "--out", out,
               "--workers", str(a.workers)]
        print(">>", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            print(f"[FAIL] {name} rc={r.returncode}", file=sys.stderr)
            return 1
    print(f"modern suite done in {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
