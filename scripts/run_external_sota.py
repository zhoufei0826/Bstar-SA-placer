#!/usr/bin/env python3
"""Run external-SOTA-style analytical placement baselines under the unified benchmark.

For each instance / outline utilization / seed:
  1. generate a legal placement with replace_style / dreamplace_style / autodmp_style;
  2. evaluate it with floorplan.exe --eval-placement (exact same cost + legality as our solver)
     in both fixed-outline mode (--outline-util) and free-outline mode (alpha=0.5).

Outputs:
  results/external_sota/placements/*.txt
  results/external_sota/runs.csv
  results/external_sota/timings.csv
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
sys.path.insert(0, os.path.join(ROOT, "scripts"))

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
    "ariane": "data/modern/ariane.hardblocks",
    "blackparrot": "data/modern/blackparrot.hardblocks",
    "mempool": "data/modern/mempool.hardblocks",
    "nvdla": "data/modern/nvdla.hardblocks",
}
MAIN11 = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
MODERN = ["ariane", "blackparrot", "mempool", "nvdla"]


def get_normalizer(inst):
    path = os.path.join(ROOT, INSTANCES[inst])
    out = subprocess.check_output(
        [BIN, "--instance", path, "--name", inst, "--print-normalizer"],
        cwd=ROOT, text=True).strip().split(",")
    return {"name": out[0], "n": int(out[1]), "area0": float(out[2]),
            "hpwl0": float(out[3]), "refW": float(out[4]), "refH": float(out[5]),
            "totalArea": float(out[6])}


def run_one(task):
    os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    import external_sota as es
    import torch
    torch.set_num_threads(1)
    method, inst, util, seed, hpwl0, out_dir = task
    path = os.path.join(ROOT, INSTANCES[inst])
    t0 = time.time()
    info = es.parse_instance(path, inst)
    x, y, w, h, note = es.run_method(info, method, util, seed=seed, hpwl0=hpwl0)
    dt = time.time() - t0
    pl_dir = os.path.join(out_dir, "placements")
    os.makedirs(pl_dir, exist_ok=True)
    pl_path = os.path.join(pl_dir, f"{method}_{inst}_u{int(util*100)}_s{seed}.txt")
    with open(pl_path, "w", encoding="utf-8") as f:
        f.write("# name w h x y rot\n")
        for i, (nm, _, _) in enumerate(info["mods"]):
            f.write(f"{nm} {w[i]:.6f} {h[i]:.6f} {x[i]:.6f} {y[i]:.6f} 0\n")
    # evaluate with exact C++ checker: fixed-outline and free-outline
    part_dir = os.path.join(out_dir, "parts")
    os.makedirs(part_dir, exist_ok=True)
    part = os.path.join(part_dir, f"{method}_{inst}_u{int(util*100)}_s{seed}.csv")
    if os.path.exists(part):
        os.remove(part)
    for tag, extra in [("u", ["--outline-util", str(util)]), ("free", [])]:
        algo = f"{method}_u{int(util*100)}" if tag == "u" else f"{method}_free"
        cmd = [BIN, "--instance", path, "--name", inst, "--eval-placement", pl_path,
               "--eval-algo", algo, "--eval-seed", str(seed), "--config", CONFIG,
               "--out-csv", part, "--quiet"] + extra
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            return f"{method}_{inst}_u{int(util*100)}_s{seed}", False, r.stderr.strip(), dt, note
    return f"{method}_{inst}_u{int(util*100)}_s{seed}", True, "", dt, note


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", default="replace_style,dreamplace_style,autodmp_style")
    ap.add_argument("--instances", default="main11")
    ap.add_argument("--utils", default="0.5,0.6,0.7,0.8")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out-dir", default="results/external_sota")
    a = ap.parse_args()
    if a.instances == "main11":
        insts = MAIN11
    elif a.instances == "modern":
        insts = MODERN
    elif a.instances == "all":
        insts = MAIN11 + MODERN
    else:
        insts = [x.strip() for x in a.instances.split(",") if x.strip()]
    methods = [x.strip() for x in a.methods.split(",") if x.strip()]
    utils = [float(x) for x in a.utils.split(",") if x.strip()]
    seeds = []
    for part in a.seeds.split(","):
        if "-" in part:
            x, y = part.split("-")
            seeds.extend(range(int(x), int(y) + 1))
        else:
            seeds.append(int(part))
    out_dir = os.path.join(ROOT, a.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    norms = {inst: get_normalizer(inst) for inst in insts}
    tasks = []
    for m in methods:
        for inst in insts:
            for u in utils:
                for s in seeds:
                    tasks.append((m, inst, u, s, norms[inst]["hpwl0"], out_dir))
    print(f"{len(tasks)} tasks / {len(methods)} methods x {len(insts)} instances x "
          f"{len(utils)} utils x {len(seeds)} seeds", flush=True)
    failures = 0
    rows = []
    timings = []
    header = None
    t0 = time.time()
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for i, (tag, ok, msg, dt, note) in enumerate(ex.map(run_one, tasks), 1):
            if not ok:
                failures += 1
                print(f"[FAIL] {tag}: {msg}", file=sys.stderr, flush=True)
                continue
            # parse tag: method_inst_uXX_sY
            pre, seed_s = tag.rsplit("_s", 1)
            m_inst, util_s = pre.rsplit("_u", 1)
            seed = int(seed_s)
            util = int(util_s) / 100.0
            m = next(x for x in sorted(methods, key=len, reverse=True)
                     if m_inst.startswith(x + "_"))
            inst = m_inst[len(m) + 1:]
            part = os.path.join(out_dir, "parts", tag + ".csv")
            with open(part, newline="", encoding="utf-8") as f:
                rd = csv.reader(f)
                for j, row in enumerate(rd):
                    if j == 0:
                        if header is None:
                            header = row + ["method", "outline_util", "gen_time_s"]
                        continue
                    rows.append(row + [m, f"{util:.2f}", f"{dt:.3f}"])
            timings.append({"method": m, "instance": inst, "outline_util": util,
                            "seed": seed, "gen_time_s": dt, "note": note})
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} ({time.time()-t0:.0f}s)", flush=True)
    if header is None:
        print("no rows", file=sys.stderr)
        return 1
    with open(os.path.join(out_dir, "runs.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        wr.writerows(rows)
    with open(os.path.join(out_dir, "timings.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=["method", "instance", "outline_util", "seed",
                                           "gen_time_s", "note"])
        wr.writeheader()
        wr.writerows(timings)
    print(f"wrote {len(rows)} rows -> {out_dir}/runs.csv; failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
