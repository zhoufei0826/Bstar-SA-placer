#!/usr/bin/env python3
"""Supplementary a0fix stages: retrain ranker models on the corrected logs and
re-run the remaining affected result sets (hybrid Route B, refresh ablation,
50-seed extensions, modern s30, auto/large-real), staging into results/a0fix/.

Model strategy: the three ranker models are retrained into results/a0fix/models/
AND copied over the original paths (originals backed up as *.pre-a0fix) so the
original spec JSONs can be reused verbatim; only "outdir" is redirected.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
RUN_ROUTE_B = os.path.join(ROOT, "scripts", "run_route_b.py")
RUN_VARIANT = os.path.join(ROOT, "scripts", "run_variant.py")
TRAIN = os.path.join(ROOT, "scripts", "train_ranker.py")
LOGS = os.path.join(ROOT, "results", "route_b", "logs_a0fix")
MODELS = os.path.join(ROOT, "results", "a0fix", "models")
CLEAN11 = ["apte", "xerox", "hp", "ami33", "ami49",
           "n10", "n30", "n50", "n100", "n200", "n300"]
MODERN4 = ["ariane", "blackparrot", "mempool", "nvdla"]
STATIC = "--probs 0.20,0.60,0.20"
FULL_POST = "--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"
HYBRID = "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10"

MODEL_COPIES = [
    ("ranker_seed1_15.txt", os.path.join(ROOT, "results", "route_b", "clean", "ranker_seed1_15.txt")),
    ("ranker_seed16_30.txt", os.path.join(ROOT, "results", "route_b", "clean", "ranker_seed16_30.txt")),
    ("ranker_model_small.txt", os.path.join(ROOT, "results", "route_b", "ranker_model_small.txt")),
]


def train(out_model, train_seeds, val_seeds):
    cmd = [PY, TRAIN, "--logs-dir", LOGS, "--out-model", out_model,
           "--train-seeds", train_seeds, "--val-seeds", val_seeds,
           "--max-iter", "50", "--max-leaf-nodes", "15", "--max-depth", "4",
           "--lr", "0.08", "--drop-global"]
    print(">>", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"train failed: {out_model}")


def stage_models(w):
    os.makedirs(MODELS, exist_ok=True)
    train(os.path.join(MODELS, "ranker_seed1_15.txt"), "1-15", "16-30")
    train(os.path.join(MODELS, "ranker_seed16_30.txt"), "16-30", "1-15")
    train(os.path.join(MODELS, "ranker_model_small.txt"), "1-20", "21-30")
    for name, orig in MODEL_COPIES:
        if not os.path.exists(orig + ".pre-a0fix"):
            shutil.copy2(orig, orig + ".pre-a0fix")
        shutil.copy2(os.path.join(MODELS, name), orig)
        print("model ->", orig, flush=True)


def run_spec(orig_spec, outdir):
    spec = json.load(open(orig_spec))
    spec["outdir"] = outdir
    spec["parts"] = outdir.rstrip("/") + "/parts"
    os.makedirs(outdir, exist_ok=True)
    sp = os.path.join(ROOT, outdir, "spec.json")
    json.dump(spec, open(sp, "w"), indent=1)
    r = subprocess.run([PY, RUN_ROUTE_B, "--spec", sp], cwd=ROOT)
    if r.returncode != 0:
        print(f"SPEC RUN FAILED: {outdir} rc={r.returncode}", file=sys.stderr, flush=True)
    return r.returncode


def stage_p0gaps_hybrid(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p0_gaps", "spec_hybrid.json"),
                    "results/a0fix/route_b/p0_gaps/hybrid")


def stage_p0gaps_auto_large(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p0_gaps", "spec_auto_large.json"),
                    "results/a0fix/route_b/p0_gaps/auto_large")


def stage_p0gaps_large_real(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p0_gaps", "spec_large_real.json"),
                    "results/a0fix/route_b/p0_gaps/large_real")


def stage_refresh_small(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p1_gaps", "spec_refresh_small.json"),
                    "results/a0fix/route_b/p1_gaps/refresh_small")


def stage_refresh_modern(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p1_gaps", "spec_refresh_modern.json"),
                    "results/a0fix/route_b/p1_gaps/refresh_modern")


def stage_s50_main(w):
    spec_path = os.path.join(ROOT, "results", "route_b", "p1_gaps", "spec_s50_main.json")
    spec = json.load(open(spec_path))
    have = {r["name"] for r in spec["runs"]}
    if "static_swap" not in have:
        spec["runs"].append({"name": "static_swap", "algo": "static",
                             "instances": CLEAN11, "seeds": list(range(31, 51)),
                             "extra": f"{STATIC} {FULL_POST}"})
    if "hybrid_swap" not in have:
        spec["runs"].append({"name": "hybrid_swap", "algo": "adaptive",
                             "instances": CLEAN11, "seeds": list(range(31, 51)),
                             "extra": f"{HYBRID} {FULL_POST}"})
    spec["outdir"] = "results/a0fix/route_b/p1_gaps/s50_main"
    spec["parts"] = "results/a0fix/route_b/p1_gaps/s50_main/parts"
    os.makedirs(spec["outdir"], exist_ok=True)
    sp = os.path.join(ROOT, "results", "a0fix", "route_b", "p1_gaps", "spec_s50_main.json")
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    json.dump(spec, open(sp, "w"), indent=1)
    r = subprocess.run([PY, RUN_ROUTE_B, "--spec", sp], cwd=ROOT)
    return r.returncode


def stage_s50_modern(w):
    return run_spec(os.path.join(ROOT, "results", "route_b", "p1_gaps", "spec_s50_modern.json"),
                    "results/a0fix/route_b/p1_gaps/s50_modern")


def stage_modern_s30(w):
    methods = [("static_ref", "static", STATIC),
               ("adaptive_official", "adaptive", ""),
               ("parquet", "parquet", "--probs 0.25,0.50,0.25"),
               ("sp", "sp", "--probs 0.20,0.30,0.30,0.20"),
               ("static_swap", "static", f"{STATIC} {FULL_POST}")]
    rc = 0
    for name, algo, extra in methods:
        cmd = [PY, RUN_VARIANT, "--name", name, "--algo", algo, "--extra", extra,
               "--seeds", "21-30", "--instances", ",".join(MODERN4),
               "--out", f"results/a0fix/modern/s30/{name}.csv",
               "--parts", "results/a0fix/modern/s30/parts",
               "--workers", str(w)]
        print(">>", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            rc = r.returncode
    return rc


def stage_route_b_s30(w):
    cmd = [PY, os.path.join(ROOT, "scripts", "run_modern_route_b.py"),
           "--seeds", "21-30", "--workers", str(w),
           "--out-dir", "results/a0fix/modern/route_b_s30",
           "--parts", "results/a0fix/modern/route_b_s30/parts"]
    print(">>", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode


STAGES = {
    "models": stage_models,
    "p0gaps_hybrid": stage_p0gaps_hybrid,
    "p0gaps_auto_large": stage_p0gaps_auto_large,
    "p0gaps_large_real": stage_p0gaps_large_real,
    "refresh_small": stage_refresh_small,
    "refresh_modern": stage_refresh_modern,
    "s50_main": stage_s50_main,
    "s50_modern": stage_s50_modern,
    "modern_s30": stage_modern_s30,
    "route_b_s30": stage_route_b_s30,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    stages = list(STAGES) if a.stage == "all" else [a.stage]
    for s in stages:
        if s not in STAGES:
            print("unknown stage", s, file=sys.stderr)
            return 1
        print("=== stage", s, "===", flush=True)
        rc = STAGES[s](a.workers)
        print("=== stage", s, "rc =", rc, "===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
