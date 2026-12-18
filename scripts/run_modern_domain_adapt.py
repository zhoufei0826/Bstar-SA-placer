#!/usr/bin/env python3
"""Lightweight leave-one-design-out domain adaptation for Route B on modern designs.

1. Collect candidate logs (insert family) on each modern design for seeds 1-3.
2. For each held-out design, train a ranker on the other three designs
   (HistGradientBoosting, 37 local/pair features, exported to C++ text trees).
3. Evaluate the adapted ranker on the held-out design (learn_insert, seeds 1-10)
   and compare with the zero-shot ranker and static_swap.

Outputs:
  results/modern/route_b_da/models/without_<design>.txt
  results/modern/route_b_da/adapted_<design>.csv
  results/modern/route_b_da/DA_REPORT.md
Intermediate logs/folds/parts are ignored by .gitignore.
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

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "floorplan.exe")
CONFIG = os.path.join(ROOT, "config", "default.conf")
PY = sys.executable
OUT = os.path.join(ROOT, "results", "modern", "route_b_da")
LOGS = os.path.join(OUT, "logs")
FOLDS = os.path.join(OUT, "folds")
MODELS = os.path.join(OUT, "models")
PARTS = os.path.join(OUT, "_parts")

INSTANCES = {
    "ariane": "data/modern/ariane.hardblocks",
    "blackparrot": "data/modern/blackparrot.hardblocks",
    "mempool": "data/modern/mempool.hardblocks",
    "nvdla": "data/modern/nvdla.hardblocks",
}
BASE = ("--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 "
        "--post-swap-frac 1.0 --post-components full")
LEARN_INSERT = (BASE + " --post-ranker learn --ranker-families 2 "
                "--ranker-top-frac 0.05 --ranker-refresh-min 1 "
                "--ranker-rank-frac 0.25 --ranker-insert-top 100")


def run_collect(design, seed, max_log, insert_top):
    d = os.path.join(LOGS, design)
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, f"{design}_s{seed}.csv")
    if os.path.exists(log):
        os.remove(log)
    cmd = [BIN, "--instance", INSTANCES[design], "--name", design, "--algo", "static",
           "--seed", str(seed), "--config", CONFIG, "--probs", "0.20,0.60,0.20",
           "--post-frac", "0.4", "--post-mode", "1", "--post-swap-frac", "1.0",
           "--post-components", "none", "--log-candidates", log,
           "--log-max", str(max_log), "--log-families", "2",
           "--ranker-insert-top", str(insert_top), "--quiet", "--check"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        return design, seed, r.stderr.strip()
    return design, seed, ""


def train_model(design):
    fold = os.path.join(FOLDS, "without_" + design)
    if os.path.exists(fold):
        shutil.rmtree(fold)
    os.makedirs(fold, exist_ok=True)
    for other in INSTANCES:
        if other == design:
            continue
        srcdir = os.path.join(LOGS, other)
        if not os.path.isdir(srcdir):
            continue
        for fn in sorted(os.listdir(srcdir)):
            if fn.endswith(".csv"):
                shutil.copy2(os.path.join(srcdir, fn), os.path.join(fold, fn))
    model = os.path.join(MODELS, f"without_{design}.txt")
    os.makedirs(MODELS, exist_ok=True)
    cmd = [PY, os.path.join(ROOT, "scripts", "train_ranker.py"),
           "--logs-dir", fold, "--out-model", model,
           "--train-seeds", "1-2", "--val-seeds", "3",
           "--max-iter", "50", "--max-leaf-nodes", "15", "--max-depth", "4",
           "--lr", "0.08", "--drop-global", "--final-all-seeds"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"train failed for {design}: {r.stderr[-500:]}")
    print(r.stdout.strip(), flush=True)
    return model


def run_eval(design, model, seed):
    os.makedirs(PARTS, exist_ok=True)
    tag = f"adapted_{design}_s{seed}"
    part = os.path.join(PARTS, tag + ".csv")
    if os.path.exists(part):
        os.remove(part)
    cmd = [BIN, "--instance", INSTANCES[design], "--name", design, "--algo", "static",
           "--seed", str(seed), "--config", CONFIG,
           "--out-csv", part, "--quiet", "--check"] + LEARN_INSERT.split() + [
               "--ranker-model", model]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        return design, seed, r.stderr.strip()
    return design, seed, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect-seeds", default="1-3")
    ap.add_argument("--eval-seeds", default="1-10")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--max-log", type=int, default=60000)
    ap.add_argument("--insert-top", type=int, default=30)
    a = ap.parse_args()
    cs = list(range(int(a.collect_seeds.split("-")[0]),
                    int(a.collect_seeds.split("-")[1]) + 1))
    es = list(range(int(a.eval_seeds.split("-")[0]),
                    int(a.eval_seeds.split("-")[1]) + 1))
    os.makedirs(LOGS, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)

    print(f"[1/3] collecting logs: {len(INSTANCES)*len(cs)} runs", flush=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for design, seed, err in ex.map(
                lambda t: run_collect(*t, a.max_log, a.insert_top),
                [(d, s) for d in INSTANCES for s in cs]):
            if err:
                print(f"[FAIL] collect {design} s{seed}: {err}", file=sys.stderr)
    print(f"  logs done ({time.time()-t0:.0f}s)", flush=True)

    print("[2/3] training leave-one-design-out models", flush=True)
    models = {}
    for held in INSTANCES:
        print(f"  training without {held} ...", flush=True)
        models[held] = train_model(held)

    print("[3/3] evaluating adapted models on held-out designs", flush=True)
    t0 = time.time()
    rows = {}
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for design, seed, err in ex.map(
                lambda t: run_eval(*t),
                [(d, models[d], s) for d in INSTANCES for s in es]):
            if err:
                print(f"[FAIL] eval {design} s{seed}: {err}", file=sys.stderr)
    for d in INSTANCES:
        frames = []
        for s in es:
            p = os.path.join(PARTS, f"adapted_{d}_s{s}.csv")
            if os.path.exists(p):
                frames.append(pd.read_csv(p))
        if frames:
            df = pd.concat(frames, ignore_index=True)
            df.to_csv(os.path.join(OUT, f"adapted_{d}.csv"), index=False)
            rows[d] = df
    print(f"  evaluation done ({time.time()-t0:.0f}s)", flush=True)

    # ---- comparison ----
    zs = pd.read_csv(os.path.join(ROOT, "results", "modern", "route_b", "learn_insert.csv"))
    sw = pd.read_csv(os.path.join(ROOT, "results", "modern", "route_b", "static_swap.csv"))
    lines = ["# Leave-one-design-out domain adaptation (Route B, modern designs)\n",
             "Adapted model: trained on candidate logs of the other three modern designs "
             "(seeds 1-3, insert candidates), evaluated on the held-out design (seeds "
             f"{es[0]}-{es[-1]}).\n",
             "| held-out | static_swap | zero-shot learn_insert | adapted learn_insert | "
             "adapted vs zero-shot | adapted vs static_swap |",
             "|---|---:|---:|---:|---:|---:|"]
    for d in INSTANCES:
        if d not in rows:
            continue
        ad = rows[d]
        z = zs[(zs.instance == d) & (zs.seed.isin(es))].set_index("seed")["cost"]
        s = sw[(sw.instance == d) & (sw.seed.isin(es))].set_index("seed")["cost"]
        a_ = ad.set_index("seed")["cost"]
        common = sorted(set(z.index) & set(s.index) & set(a_.index))
        if len(common) < 3:
            continue
        za = a_.loc[common].to_numpy() - z.loc[common].to_numpy()
        sa = a_.loc[common].to_numpy() - s.loc[common].to_numpy()
        pz = float(wilcoxon(za).pvalue) if np.any(np.abs(za) > 1e-15) else 1.0
        ps = float(wilcoxon(sa).pvalue) if np.any(np.abs(sa) > 1e-15) else 1.0
        lines.append(f"| {d} | {s.loc[common].mean():.4f} | {z.loc[common].mean():.4f} | "
                     f"{a_.loc[common].mean():.4f} | {za.mean():+.5f} (p={pz:.3g}) | "
                     f"{sa.mean():+.5f} (p={ps:.3g}) |")
    with open(os.path.join(OUT, "DA_REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
