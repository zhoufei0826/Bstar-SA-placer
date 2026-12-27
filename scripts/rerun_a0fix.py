#!/usr/bin/env python3
"""Re-run our method's results for the instances affected by the loadGsrs fix.

The loader bug (name digits / vertex count entering the bbox) inflated A0 for
GSRC n50-n300, synthetic n500/n1000 and the modern designs.  This script
re-runs every affected (instance, method, seed) cell of our method's result
sets into results/a0fix/ (the original trees stay untouched; a merge step
replaces the affected rows afterwards).

Stages (run with --stage NAME, or --stage all):
    main11_canonical  4 canonical groups, GSRC n50-n300, seeds 1-20
    main11_variants   11 variants, GSRC n50-n300, seeds 1-20
    p0_fixed          fixed outline u50-u80 x 4 groups, GSRC n50-n300, seeds 1-30
    p0_main30         14 methods, GSRC n50-n300, seeds 21-30
    route_b_logs      candidate logs for ranker training (9 instances, seeds 1-30)
    route_b_train     retrain the three ranker models on the new logs and install them
    route_b_clean     clean/spec_clean.json verbatim (all 11 instances) + the
                      single-model learn_insert run (fold B, seeds 1-30)
    route_b_p0gaps    p0_gaps/spec_fixed_outline.json verbatim (util 0.5-0.8, seeds 1-10)
    modern            10 methods x 4 modern designs, seeds 1-20
    large             spec_large.json verbatim (n500/n1000/ariane_x4, seeds 1-4)

Route B sets are always re-run from their original spec JSON with only outdir/parts
redirected, so the model file, seeds and flags are exactly those of the original
experiment (the models are retrained first and copied over their original paths).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
RUN_VARIANT = os.path.join(ROOT, "scripts", "run_variant.py")
RUN_ROUTE_B = os.path.join(ROOT, "scripts", "run_route_b.py")
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")

GSRC4 = "n50,n100,n200,n300"
TRAIN9 = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100"]
CLEAN11 = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
PROBS = "0.20,0.60,0.20"
STATIC = f"--probs {PROBS}"
FULL_POST = "--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"
HYBRID = "--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10"
RANKER_FLAGS = ("--post-ranker learn --ranker-model {model} --ranker-families 2 "
                "--ranker-top-frac 0.05 --ranker-refresh-min 1 --ranker-rank-frac 0.25 "
                "--ranker-insert-top 100")

VARIANTS = [
    ("static_post", "static", f"{STATIC} --post-frac 0.2 --post-mode 1"),
    ("static_swap", "static", f"{STATIC} --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0"),
    ("adaptive_best2", "adaptive", "--reward best2"),
    ("adaptive_composite", "adaptive", "--reward best2 --composite 1"),
    ("adaptive_restart", "adaptive", "--reward best2 --restart-frac 0.10 --reheat-frac 0.2 --kick 16"),
    ("adaptive_post", "adaptive", "--reward best2 --post-frac 0.2 --post-mode 1"),
    ("adaptive_swap", "adaptive", "--reward best2 --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0"),
    ("adaptive_hybrid", "adaptive", f"{HYBRID}"),
    ("adaptive_hybrid_post", "adaptive", f"{HYBRID} --post-frac 0.2 --post-mode 1"),
    ("hybrid_swap", "adaptive", f"{HYBRID} --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0"),
    ("adaptive_hybrid_c1_post", "adaptive", f"{HYBRID} --composite 1 --post-frac 0.2 --post-mode 1"),
]
MAIN30_METHODS = VARIANTS + [
    ("baseline", "baseline", ""),
    ("eps0", "eps0", ""),
    ("static_ref", "static", STATIC),
    ("adaptive_official", "adaptive", ""),
]
MODERN_METHODS = [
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
LOG_INSTS = [
    ("apte", "data/mcnc/apte.block"), ("xerox", "data/mcnc/xerox.block"),
    ("hp", "data/mcnc/hp.block"), ("ami33", "data/mcnc/ami33.block"),
    ("ami49", "data/mcnc/ami49.block"), ("n10", "data/gsrc/n10.hardblocks"),
    ("n30", "data/gsrc/n30.hardblocks"), ("n50", "data/gsrc/n50.hardblocks"),
    ("n100", "data/gsrc/n100.hardblocks"),
]

parts_dir = os.path.join(ROOT, "results", "a0fix", "parts")


def run_variant(name, algo, extra, seeds, instances, out, workers):
    cmd = [PY, RUN_VARIANT, "--name", name, "--algo", algo, "--extra", extra,
           "--seeds", seeds, "--instances", instances, "--out", out,
           "--parts", parts_dir, "--workers", str(workers)]
    print(">>", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        print(f"STAGE RUN FAILED: {name} rc={r.returncode}", file=sys.stderr, flush=True)
    return r.returncode


def stage_main11_canonical(w):
    for group, algo, extra in [("baseline", "baseline", ""), ("static", "static", STATIC),
                               ("adaptive", "adaptive", ""), ("eps0", "eps0", "")]:
        run_variant(group, algo, extra, "1-20", GSRC4,
                    "results/a0fix/main11/%s.csv" % group, w)


def stage_main11_variants(w):
    for name, algo, extra in VARIANTS:
        run_variant(name, algo, extra, "1-20", GSRC4,
                    "results/a0fix/main11/%s.csv" % name, w)


def stage_p0_fixed(w):
    for util, tag in [(0.5, "u50"), (0.6, "u60"), (0.7, "u70"), (0.8, "u80")]:
        for group, algo, extra in [("baseline", "baseline", ""), ("static", "static", STATIC),
                                   ("adaptive", "adaptive", ""), ("eps0", "eps0", "")]:
            run_variant("%s_%s" % (tag, group), algo,
                        ("%s " % extra if extra else "") + "--outline-util %s" % util,
                        "1-30", GSRC4,
                        "results/a0fix/p0_fixed_outline/%s_%s.csv" % (tag, group), w)


def stage_p0_main30(w):
    for name, algo, extra in MAIN30_METHODS:
        run_variant(name, algo, extra, "21-30", GSRC4,
                    "results/a0fix/p0_main30/%s.csv" % name, w)


def stage_route_b_logs(w):
    out = os.path.join(ROOT, "results", "route_b", "logs_a0fix")
    os.makedirs(out, exist_ok=True)
    log_cfg = f"{STATIC} {FULL_POST} --log-candidates %s --log-max 100000 --log-families 7"
    jobs = []
    for name, path in LOG_INSTS:
        for seed in range(1, 31):
            log = os.path.join(out, "%s_s%d.csv" % (name, seed))
            if os.path.exists(log):
                continue
            cmd = [BIN, "--instance", path, "--name", name, "--algo", "static",
                   "--seed", str(seed), "--config", CONFIG,
                   "--probs", PROBS, "--post-frac", "0.4", "--post-mode", "1",
                   "--post-swap-frac", "1.0", "--post-components", "full",
                   "--log-candidates", log, "--log-max", "100000",
                   "--log-families", "7", "--check", "--quiet"]
            jobs.append((name, seed, cmd))
    print("route_b_logs: %d logs to collect" % len(jobs), flush=True)
    t0 = time.time()
    running = []
    for i, (name, seed, cmd) in enumerate(jobs, 1):
        while len(running) >= max(1, w):
            done = [ent for ent in running if ent[1].poll() is not None]
            for ent in done:
                running.remove(ent)
            if len(running) >= max(1, w):
                time.sleep(1)
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        running.append(((name, seed), p))
        if i % 15 == 0 or i == len(jobs):
            print("  %d/%d (%.0fs)" % (i, len(jobs), time.time() - t0), flush=True)
    for _, p in running:
        p.wait()
    n = len([f for f in os.listdir(out) if f.endswith(".csv")])
    print("route_b_logs done: %d logs (%.0fs)" % (n, time.time() - t0), flush=True)


def stage_route_b_train(w):
    """Retrain the three ranker models on the corrected logs and install them
    over their original paths (originals kept as *.pre-a0fix)."""
    model_dir = os.path.join(ROOT, "results", "a0fix", "models")
    os.makedirs(model_dir, exist_ok=True)
    logs = os.path.join(ROOT, "results", "route_b", "logs_a0fix")
    targets = [
        ("ranker_seed1_15.txt", "1-15", "16-30",
         os.path.join(ROOT, "results", "route_b", "clean", "ranker_seed1_15.txt")),
        ("ranker_seed16_30.txt", "16-30", "1-15",
         os.path.join(ROOT, "results", "route_b", "clean", "ranker_seed16_30.txt")),
        ("ranker_model_small.txt", "1-20", "21-30",
         os.path.join(ROOT, "results", "route_b", "ranker_model_small.txt")),
    ]
    for model_name, train_seeds, val_seeds, orig in targets:
        model = os.path.join(model_dir, model_name)
        cmd = [PY, os.path.join(ROOT, "scripts", "train_ranker.py"),
               "--logs-dir", logs, "--out-model", model,
               "--train-seeds", train_seeds, "--val-seeds", val_seeds,
               "--max-iter", "50", "--max-leaf-nodes", "15", "--max-depth", "4",
               "--lr", "0.08", "--drop-global"]
        print(">>", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            print("route_b_train FAILED for", model_name, file=sys.stderr, flush=True)
            return r.returncode
        if not os.path.exists(orig + ".pre-a0fix"):
            shutil.copy2(orig, orig + ".pre-a0fix")
        shutil.copy2(model, orig)
    return 0


def run_spec(orig_spec, outdir, workers=None):
    """Run an original run_route_b.py spec verbatim (only outdir/parts redirected)."""
    spec = json.load(open(os.path.join(ROOT, orig_spec)))
    spec["outdir"] = outdir
    spec["parts"] = outdir.rstrip("/") + "/parts"
    if workers:
        spec["workers"] = workers
    os.makedirs(os.path.join(ROOT, outdir), exist_ok=True)
    sp = os.path.join(ROOT, outdir, "spec.json")
    json.dump(spec, open(sp, "w"), indent=1)
    r = subprocess.run([PY, RUN_ROUTE_B, "--spec", sp], cwd=ROOT)
    if r.returncode != 0:
        print(f"SPEC RUN FAILED: {orig_spec} rc={r.returncode}", file=sys.stderr, flush=True)
    return r.returncode


def stage_route_b_clean(w):
    model = os.path.join(ROOT, "results", "route_b", "clean", "ranker_seed16_30.txt")
    if not os.path.exists(model):
        print("ranker model missing; run route_b_train first", file=sys.stderr, flush=True)
        return 1
    rc = run_spec(os.path.join("results", "route_b", "clean", "spec_clean.json"),
                  "results/a0fix/route_b/clean2", w)
    # the single-model (fold B) learn_insert run of the clean directory, 30 seeds
    spec = {"outdir": "results/a0fix/route_b/clean", "parts": "results/a0fix/route_b/parts",
            "workers": w,
            "runs": [{"name": "learn_insert", "algo": "static", "instances": CLEAN11,
                      "seeds": list(range(1, 31)),
                      "extra": f"{STATIC} {FULL_POST} " + RANKER_FLAGS.format(model=model)}]}
    sp = os.path.join(ROOT, "results", "a0fix", "route_b", "spec_clean_single.json")
    json.dump(spec, open(sp, "w"), indent=1)
    r = subprocess.run([PY, RUN_ROUTE_B, "--spec", sp], cwd=ROOT)
    return rc or r.returncode


def stage_route_b_p0gaps(w):
    return run_spec(os.path.join("results", "route_b", "p0_gaps", "spec_fixed_outline.json"),
                    "results/a0fix/route_b/p0_gaps/fixed_outline", w)


def stage_modern(w):
    for name, algo, extra in MODERN_METHODS:
        run_variant(name, algo, extra, "1-20", "ariane,blackparrot,mempool,nvdla",
                    "results/a0fix/modern/%s.csv" % name, w)


def stage_large(w):
    return run_spec(os.path.join("results", "route_b", "spec_large.json"),
                    "results/a0fix/route_b/large", w)


STAGES = {
    "main11_canonical": stage_main11_canonical,
    "main11_variants": stage_main11_variants,
    "p0_fixed": stage_p0_fixed,
    "p0_main30": stage_p0_main30,
    "route_b_logs": stage_route_b_logs,
    "route_b_train": stage_route_b_train,
    "route_b_clean": stage_route_b_clean,
    "route_b_p0gaps": stage_route_b_p0gaps,
    "modern": stage_modern,
    "large": stage_large,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    stages = list(STAGES) if a.stage == "all" else [a.stage]
    os.makedirs(parts_dir, exist_ok=True)
    for s in stages:
        if s not in STAGES:
            print("unknown stage", s, file=sys.stderr)
            return 1
        print("=== stage", s, "===" , flush=True)
        rc = STAGES[s](a.workers)
        print("=== stage", s, "rc =", rc, "===", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
