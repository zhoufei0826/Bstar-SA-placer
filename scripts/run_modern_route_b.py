#!/usr/bin/env python3
"""Run Route B learned compaction variants on the modern-design benchmark group.

Supports:
  * full-budget zero-shot runs of learn_insert / learn_swap / random_insert /
    guided_insert / static_swap (with optional post-trace);
  * reduced budgets (e.g. 0.5E, 0.25E) to test budget saturation;
  * arbitrary seed ranges (e.g. 1-20, 21-30).

Outputs:
  results/modern/route_b/<variant>.csv              (full budget)
  results/modern/route_b/<variant>_b50.csv / _b25.csv (reduced budget)
  results/modern/route_b/traces/<variant>/<inst>_s<seed>.csv (if --traces)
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

INSTANCES = {
    "ariane": ("data/modern/ariane.hardblocks", 133),
    "blackparrot": ("data/modern/blackparrot.hardblocks", 220),
    "mempool": ("data/modern/mempool.hardblocks", 324),
    "nvdla": ("data/modern/nvdla.hardblocks", 128),
}

BASE = ("--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 "
        "--post-swap-frac 1.0 --post-components full")
MODEL = "results/route_b/ranker_model_small.txt"

VARIANTS = {
    "static_swap": BASE,
    "learn_insert": (BASE + f" --post-ranker learn --ranker-model {MODEL} "
                     "--ranker-families 2 --ranker-top-frac 0.05 --ranker-refresh-min 1 "
                     "--ranker-rank-frac 0.25 --ranker-insert-top 100"),
    "learn_swap": (BASE + f" --post-ranker learn --ranker-model {MODEL} "
                   "--ranker-families 1 --ranker-top-frac 0.05 --ranker-refresh-min 1000 "
                   "--ranker-rank-frac 0.25"),
    "learn_auto": (BASE + f" --post-ranker learn --ranker-model {MODEL} "
                   "--ranker-families auto --ranker-top-frac 0.05 --ranker-refresh-min 1 "
                   "--ranker-rank-frac 0.25 --ranker-insert-top 100"),
    "random_insert": (BASE + " --post-ranker random --ranker-families 2 "
                      "--ranker-top-frac 0.05 --ranker-refresh-min 1 "
                      "--ranker-rank-frac 0.25 --ranker-insert-top 100"),
    "guided_insert": (BASE + " --post-ranker guided --ranker-families 2 "
                      "--ranker-top-frac 0.05 --ranker-refresh-min 1 "
                      "--ranker-rank-frac 0.25 --ranker-insert-top 100"),
    "online_insert": (BASE + " --post-ranker online --ranker-lr 0.05 --ranker-families 2 "
                      "--ranker-top-frac 0.05 --ranker-refresh-min 1 "
                      "--ranker-rank-frac 0.25 --ranker-insert-top 100"),
}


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
    variant, inst, seed, frac, evals, extra, parts, trace_dir = task
    tag = f"{variant}_{inst}_s{seed}_b{int(round(frac * 100))}"
    part = os.path.join(parts, tag + ".csv")
    if os.path.exists(part):
        os.remove(part)
    cmd = [BIN, "--instance", INSTANCES[inst][0], "--name", inst, "--algo", "static",
           "--seed", str(seed), "--config", CONFIG, "--evals", str(evals),
           "--out-csv", part, "--quiet", "--check"] + shlex.split(extra)
    if trace_dir:
        os.makedirs(trace_dir, exist_ok=True)
        cmd += ["--post-trace", os.path.join(trace_dir, f"{inst}_s{seed}.csv")]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return tag, proc.returncode, proc.stderr.strip(), 0.0
    return tag, 0, "", time.time() - t0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", default="learn_insert,learn_swap,random_insert")
    ap.add_argument("--budgets", default="1.0", help="comma list of budget fractions, e.g. 1.0,0.5,0.25")
    ap.add_argument("--seeds", default="1-20")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--out-dir", default="results/modern/route_b")
    ap.add_argument("--parts", default="results/modern/route_b/_parts")
    ap.add_argument("--traces", action="store_true", help="write post-trace files for each variant")
    a = ap.parse_args()

    variants = [v.strip() for v in a.variants.split(",") if v.strip()]
    for v in variants:
        if v not in VARIANTS:
            print(f"unknown variant {v}; choose from {list(VARIANTS)}", file=sys.stderr)
            return 1
    budgets = [float(x) for x in a.budgets.split(",") if x.strip()]
    seeds = parse_seeds(a.seeds)
    parts = os.path.join(ROOT, a.parts)
    os.makedirs(parts, exist_ok=True)
    out_dir = os.path.join(ROOT, a.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    tasks = []
    for v in variants:
        for frac in budgets:
            for inst, (_path, n) in INSTANCES.items():
                evals = int(round(frac * (100000 + 2000 * n)))
                trace_dir = ""
                if a.traces:
                    trace_dir = os.path.join(out_dir, "traces", v,
                                             "b" + str(int(round(frac * 100))))
                for seed in seeds:
                    tasks.append((v, inst, seed, frac, evals, VARIANTS[v], parts, trace_dir))

    print(f"{len(tasks)} tasks: variants={variants}, budgets={budgets}, seeds={seeds[0]}..{seeds[-1]}",
          flush=True)
    rows_by = {}
    header = None
    failures = 0
    t0 = time.time()
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i, (tag, rc, msg, dt) in enumerate(ex.map(run_one, tasks), 1):
            if rc != 0:
                failures += 1
                print(f"  [FAIL] {tag}: {msg}", file=sys.stderr, flush=True)
                continue
            # recover variant / budget from task order: tag prefix matches variant
            part = os.path.join(parts, tag + ".csv")
            v = next(x for x in sorted(variants, key=len, reverse=True)
                     if tag.startswith(x + "_"))
            frac = float(tag.rsplit("_b", 1)[1]) / 100.0
            key = (v, frac)
            with open(part, newline="", encoding="utf-8") as f:
                rd = csv.reader(f)
                for j, row in enumerate(rd):
                    if j == 0:
                        if header is None:
                            header = row + ["budget_frac"]
                        continue
                    rows_by.setdefault(key, []).append(row + [f"{frac:.2f}"])
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} ({time.time() - t0:.0f}s)", flush=True)

    if header is None:
        print("no rows produced", file=sys.stderr)
        return 1
    for (v, frac), rows in rows_by.items():
        suffix = "" if abs(frac - 1.0) < 1e-9 else f"_b{int(round(frac * 100))}"
        out = os.path.join(out_dir, v + suffix + ".csv")
        with open(out, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(header)
            wr.writerows(rows)
        print(f"wrote {len(rows)} rows -> {out}", flush=True)
    if failures:
        print(f"{failures} failures", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
