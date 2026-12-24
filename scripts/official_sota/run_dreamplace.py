#!/usr/bin/env python3
"""Run the official DREAMPlace on converted benchmarks and score every layout
with ``floorplan.exe --eval-placement``.

Inside the WSL env (``source ~/eda_official/bin/env.sh``):

    python scripts/official_sota/run_dreamplace.py --work-dir ~/eda_official/work/dp \
        --out-dir $BSTAR_REPO/results/external_sota_official

DREAMPlace is run with its own default parameters (dreamplace/params.json);
only the inputs, the seed and the result directory are set.  In the current
master ``macro_place_flag`` and ``use_bb`` default to "auto", which turns the
two-stage macro flow on when movable macros are detected.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import pipeline as P  # noqa: E402

LOG_PATTERNS = {
    # EvalMetrics line after the final stage (legalization by default, since
    # detailed_place_flag defaults to 0 in master)
    "dp_hpwl_last": r"iteration\s+\d+,\s+wHPWL\s+([0-9.E+-]+)",
    "dp_overflow_last": r"overflow\s+([0-9.E+-]+)",
    "dp_time_last": r"placement takes\s+([0-9.]+)\s+seconds",
    "macro_place_flag": r"macro_place_flag\s*[:=]\s*'?([A-Za-z0-9]+)",
    "use_bb": r"use_bb\s*[:=]\s*'?([A-Za-z0-9]+)",
    # Obj NaN lines: the density-weight update diverged (observed on the small
    # macro-only MCNC designs with the default bin grid)
    "dp_nan": r"(Obj NAN)",
    "dp_bins": r"num_bins_x \((\d+)\) < max_num_bins",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool-root", default=None, help="DREAMPlace install dir")
    ap.add_argument("--instances", default="main11")
    ap.add_argument("--utils", default="0.5,0.6,0.7,0.8")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--sizes", default="cpp", choices=["cpp", "true"])
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--variant", default="default")
    ap.add_argument("--overrides", default="{}", help="JSON object of extra DREAMPlace params")
    ap.add_argument("--gpu", type=int, default=1)
    ap.add_argument("--init", default="unplaced", choices=["unplaced", "random"])
    a = ap.parse_args()

    root = os.environ.get("EDA_ROOT", os.path.expanduser("~/eda_official"))
    tool_root = a.tool_root or os.path.join(root, "install", "DREAMPlace")
    python = os.path.join(root, "env", "bin", "python")
    overrides = __import__("json").loads(a.overrides)
    insts = P.parse_list(a.instances)
    utils = [None] if not a.utils else [float(x) for x in a.utils.split(",") if x.strip()]
    seeds = P.parse_seeds(a.seeds)
    pl_dir = os.path.join(a.out_dir, "placements")
    runs_csv = os.path.join(a.out_dir, "runs_dreamplace_%s.csv" % a.variant)
    parts = os.path.join(a.out_dir, "parts")
    done = set()
    if os.path.exists(runs_csv):
        import csv
        with open(runs_csv, newline="") as f:
            done = {(r["instance"], r["tag"], int(r["seed"])) for r in csv.DictReader(f) if r.get("rc") == "0"}
    def tag_of(inst, util):
        return "free" if util is None else "u%02d" % int(round(util * 100))

    tasks = [(i, u, s) for i in insts for u in utils for s in seeds
             if (i, tag_of(i, u), s) not in done]
    print("dreamplace variant=%s: %d runs" % (a.variant, len(tasks)), flush=True)
    for k, (inst, util, seed) in enumerate(tasks, 1):
        design = P.load_design(inst, a.sizes)
        fp = bench.build(design, util, init=a.init, seed=seed)
        tag = "%s_%s_s%d" % (inst, fp.tag, seed)
        rd = os.path.join(a.work_dir, a.variant, tag)
        lef, df = bench.write_lef_def(fp, rd, tag)
        cfg = {"lef_input": lef, "def_input": df, "gpu": a.gpu, "random_seed": seed,
               "result_dir": os.path.join(rd, "result"), "plot_flag": 0}
        cfg.update(overrides)
        cfg_path = os.path.join(rd, tag + ".json")
        P.write_json(cfg_path, cfg)
        t0 = __import__("time").time()
        wall, rc = P.run_tool([python, os.path.join(tool_root, "dreamplace", "Placer.py"), cfg_path],
                              cwd=tool_root, log_path=os.path.join(rd, "dreamplace.log"),
                              env={"CUDA_VISIBLE_DEVICES": "0"})
        row = {"tool": "dreamplace", "variant": a.variant, "instance": inst,
               "util": "" if util is None else "%.2f" % util, "tag": fp.tag, "seed": seed,
               "die_w": fp.die_w, "die_h": fp.die_h, "tool_wall_s": round(wall, 3), "rc": rc}
        row.update(P.grep_patterns(os.path.join(rd, "dreamplace.log"), LOG_PATTERNS))
        out_def = os.path.join(cfg["result_dir"], tag, tag + ".gp.def")
        try:
            if rc != 0 or not os.path.exists(out_def):
                raise RuntimeError("no result DEF (rc=%d)" % rc)
            placement = os.path.join(pl_dir, "dreamplace_%s_%s.txt" % (a.variant, tag))
            bench.from_def(fp, out_def, placement)
            row.update(P.score(inst, design, placement, "dreamplace_%s" % a.variant, seed, parts, util))
            row["placement"] = os.path.relpath(placement, a.out_dir)
        except Exception as ex:  # keep going; the row records the failure
            row["error"] = str(ex)[:200]
        P.append_csv(runs_csv, [row])
        print("  [%d/%d] %s rc=%s wall=%.1fs %s" % (k, len(tasks), tag, rc, wall,
              ("cost_fixed=%.4f feasible=%s" % (row["cost_fixed"], row["feasible"])) if "cost_fixed" in row else row.get("error", "")), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
