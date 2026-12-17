#!/usr/bin/env python3
"""One-click driver for the P0 experiment suite.

Stages (run with --stage NAME, or --stage all):
    main30           14 methods, seeds 21-30 (seeds 1-20 reused from main11)
    sota             Parquet-style fast-SA and Sequence-Pair SA, seeds 1-30
    fixed_outline    util 0.5/0.6/0.7/0.8 x 4 canonical groups, seeds 1-30
    alpha            alpha = 0/0.25/0.5/0.75/1.0 x 4 methods, seeds 1-20
    hybrid_ablation  7 prior/band/adapt-start configurations, seeds 1-30
    compaction       post-frac / swap-frac sensitivity, seeds 1-20
    ablation_raw     component ablation raw CSVs (6 modes), seeds 1-30

All outputs go under results/p0/ (and results/ablation/raw for ablation_raw).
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
RUN_ABLATION = os.path.join(ROOT, "scripts", "run_ablation.py")

STATIC = "--probs 0.20,0.60,0.20"
HYBRID = ("--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10")
FULL_POST = "--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"
INS_POST = "--post-frac 0.2 --post-mode 1"


def run_variant(name, algo, extra, seeds, out, workers):
    cmd = [PY, RUN_VARIANT, "--name", name, "--algo", algo,
           "--extra", extra, "--seeds", str(seeds),
           "--out", out, "--workers", str(workers)]
    print(">>", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"variant {name} failed (rc={r.returncode})")


def stage_main30(w):
    methods = [
        ("baseline", "baseline", ""),
        ("static_ref", "static", STATIC),
        ("adaptive_official", "adaptive", ""),
        ("eps0", "eps0", ""),
        ("adaptive_best2", "adaptive", "--reward best2"),
        ("adaptive_composite", "adaptive", "--reward best2 --composite 1"),
        ("adaptive_restart", "adaptive",
         "--reward best2 --restart-frac 0.10 --reheat-frac 0.2 --kick 16"),
        ("adaptive_post", "adaptive", f"--reward best2 {INS_POST}"),
        ("adaptive_swap", "adaptive", f"--reward best2 {FULL_POST}"),
        ("adaptive_hybrid", "adaptive", HYBRID),
        ("adaptive_hybrid_post", "adaptive", f"{HYBRID} {INS_POST}"),
        ("static_post", "static", f"{STATIC} {INS_POST}"),
        ("static_swap", "static", f"{STATIC} {FULL_POST}"),
        ("hybrid_swap", "adaptive", f"{HYBRID} {FULL_POST}"),
    ]
    for name, algo, extra in methods:
        run_variant(name, algo, extra, "21-30",
                    f"results/p0/main30/{name}.csv", w)


def stage_sota(w):
    run_variant("parquet", "parquet", "--probs 0.25,0.50,0.25", "1-30",
                "results/p0/sota/parquet.csv", w)
    run_variant("sp", "sp", "--probs 0.20,0.30,0.30,0.20", "1-30",
                "results/p0/sota/sp.csv", w)


def stage_fixed_outline(w):
    for util, tag in [(0.5, "u50"), (0.6, "u60"), (0.7, "u70"), (0.8, "u80")]:
        run_variant(f"{tag}_baseline", "baseline",
                    f"--outline-util {util}", "1-30",
                    f"results/p0/fixed_outline/{tag}_baseline.csv", w)
        run_variant(f"{tag}_static", "static",
                    f"{STATIC} --outline-util {util}", "1-30",
                    f"results/p0/fixed_outline/{tag}_static.csv", w)
        run_variant(f"{tag}_adaptive", "adaptive",
                    f"--outline-util {util}", "1-30",
                    f"results/p0/fixed_outline/{tag}_adaptive.csv", w)
        run_variant(f"{tag}_eps0", "eps0",
                    f"--outline-util {util}", "1-30",
                    f"results/p0/fixed_outline/{tag}_eps0.csv", w)


def stage_alpha(w):
    alphas = [(0.0, "a000"), (0.25, "a025"), (0.5, "a050"),
              (0.75, "a075"), (1.0, "a100")]
    for a, tag in alphas:
        run_variant(f"{tag}_baseline", "baseline", f"--alpha {a}", "1-20",
                    f"results/p0/alpha/{tag}_baseline.csv", w)
        run_variant(f"{tag}_static_ref", "static",
                    f"{STATIC} --alpha {a}", "1-20",
                    f"results/p0/alpha/{tag}_static_ref.csv", w)
        run_variant(f"{tag}_static_swap", "static",
                    f"{STATIC} --alpha {a} {FULL_POST}", "1-20",
                    f"results/p0/alpha/{tag}_static_swap.csv", w)
        run_variant(f"{tag}_hybrid_swap", "adaptive",
                    f"{HYBRID} --alpha {a} {FULL_POST}", "1-20",
                    f"results/p0/alpha/{tag}_hybrid_swap.csv", w)


def stage_hybrid_ablation(w):
    configs = [
        ("static_ref", "static", STATIC),
        ("adaptive_best2", "adaptive", "--reward best2"),
        ("prior", "adaptive", f"--reward best2 --prior 0.20,0.60,0.20"),
        ("prior_band", "adaptive",
         "--reward best2 --prior 0.20,0.60,0.20 --band 0.10"),
        ("late", "adaptive", "--reward best2 --adapt-start 0.4"),
        ("late_prior", "adaptive",
         "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4"),
        ("hybrid", "adaptive", HYBRID),
    ]
    for name, algo, extra in configs:
        run_variant(name, algo, extra, "1-30",
                    f"results/p0/hybrid_ablation/{name}.csv", w)


def stage_compaction(w):
    configs = [
        ("pf10", f"{STATIC} --post-frac 0.1 --post-mode 1 --post-swap-frac 1.0 --post-components full"),
        ("pf20", f"{STATIC} --post-frac 0.2 --post-mode 1 --post-swap-frac 1.0 --post-components full"),
        ("pf30", f"{STATIC} --post-frac 0.3 --post-mode 1 --post-swap-frac 1.0 --post-components full"),
        ("pf40", f"{STATIC} {FULL_POST}"),
        ("pf60", f"{STATIC} --post-frac 0.6 --post-mode 1 --post-swap-frac 1.0 --post-components full"),
        ("sf00", f"{STATIC} --post-frac 0.4 --post-mode 1 --post-swap-frac 0.0 --post-components full"),
        ("sf25", f"{STATIC} --post-frac 0.4 --post-mode 1 --post-swap-frac 0.25 --post-components full"),
        ("sf50", f"{STATIC} --post-frac 0.4 --post-mode 1 --post-swap-frac 0.50 --post-components full"),
        ("sf75", f"{STATIC} --post-frac 0.4 --post-mode 1 --post-swap-frac 0.75 --post-components full"),
        ("rg40", f"{STATIC} --post-frac 0.4 --post-mode 0"),
    ]
    for name, extra in configs:
        run_variant(name, "static", extra, "1-20",
                    f"results/p0/compaction_sensitivity/{name}.csv", w)


def stage_ablation_raw(w):
    cmd = [PY, RUN_ABLATION, "--seeds", "30", "--workers", str(w)]
    print(">>", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"ablation raw failed (rc={r.returncode})")


STAGES = {
    "main30": stage_main30,
    "sota": stage_sota,
    "fixed_outline": stage_fixed_outline,
    "alpha": stage_alpha,
    "hybrid_ablation": stage_hybrid_ablation,
    "compaction": stage_compaction,
    "ablation_raw": stage_ablation_raw,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all",
                    help="one of: " + ", ".join(list(STAGES) + ["all"]))
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    a = ap.parse_args()
    stages = list(STAGES) if a.stage == "all" else [a.stage]
    if any(s not in STAGES for s in stages):
        print("unknown stage", file=sys.stderr)
        return 1
    t0 = time.time()
    for s in stages:
        print(f"\n===== stage {s} ({time.strftime('%H:%M:%S')}) =====", flush=True)
        STAGES[s](a.workers)
    print(f"\nall done in {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
