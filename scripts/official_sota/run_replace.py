#!/usr/bin/env python3
"""Run RePlAce on converted benchmarks and score every layout with
``floorplan.exe --eval-placement``.

Two engines, both official binaries:

* ``openroad``  : OpenROAD's integrated ``global_placement`` (the RePlAce
                  algorithm; the RePlAce README names this the supported route).
* ``standalone``: the legacy standalone RePlAce binary (branch ``standalone``).

Neither engine legalizes multi-row macros: the standalone README states that
its LEF/DEF interface does not generate a legalized placement, and OpenROAD's
``detailed_placement`` only aligns cells to rows (it reports zero displacement
on these macro-only designs while overlaps remain).  The global-placement
result is therefore legalized explicitly with the skyline packer of the
analytical-reimplementation study (``scripts/external_sota.py``), trying its
three module orders and keeping the one with the lowest exact fixed-outline
cost -- the same ``skyline_best`` treatment the reimplementations received.
The raw (overlapping) global-placement result is scored as well for reference.

RePlAce/OpenROAD global placement is deterministic and has no seed switch;
``--init random`` gives it different (seeded) initial coordinates.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import pipeline as P  # noqa: E402

OR_GP_TCL = """read_lef {lef}
read_def {def}
{pre_gp}global_placement{gp_args}
write_def -version 5.8 {out}
"""
SA_TCL = """replace_external rep
rep import_lef {lef}
rep import_def {def}
rep set_output {out_dir}
rep init_replace
rep place_cell_init_place
rep place_cell_nesterov_place
rep export_def {gp_def}
puts "nesterovPlace HPWL: [rep get_hpwl]"
exit
"""
OR_LOG = {"gp_hpwl": r"\[NesterovSolve\] Iter:\s+\d+ overflow:\s+[0-9.]+ HPWL:\s+([0-9]+)",
          "gp_overflow": r"Finished with Overflow:\s+([0-9.]+)",
          "gp_time": r"Nesterov.*took\s+([0-9.]+)\s+seconds"}
SA_LOG = {"gp_hpwl": r"nesterovPlace HPWL:\s+([0-9.]+)"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["openroad", "standalone"])
    ap.add_argument("--instances", default="main11")
    ap.add_argument("--utils", default="0.5,0.6,0.7,0.8")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--sizes", default="cpp", choices=["cpp", "true"])
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--variant", default="default")
    ap.add_argument("--gp-args", default="", help="extra arguments for global_placement")
    ap.add_argument("--init", default="unplaced", choices=["unplaced", "random"])
    ap.add_argument("--threads", default="8")
    ap.add_argument("--timeout", type=float, default=3600.0,
                    help="per-run cap in seconds; a timed-out run is recorded as rc=-1")
    a = ap.parse_args()

    root = os.environ.get("EDA_ROOT", os.path.expanduser("~/eda_official"))
    openroad = os.path.join(root, "openroad", "usr", "bin", "openroad")
    standalone = os.path.join(root, "build", "RePlAce", "replace")
    tool = "replace_" + a.engine
    method = "%s_%s" % (tool, a.variant)
    insts = P.parse_list(a.instances)
    utils = [float(x) for x in a.utils.split(",") if x.strip()]
    seeds = P.parse_seeds(a.seeds)
    pl_dir = os.path.join(a.out_dir, "placements")
    runs_csv = os.path.join(a.out_dir, "runs_%s_%s.csv" % (tool, a.variant))
    parts = os.path.join(a.out_dir, "parts")
    env = {"OMP_NUM_THREADS": a.threads}
    tasks = [(i, u, s) for i in insts for u in utils for s in seeds]
    for k, (inst, util, seed) in enumerate(tasks, 1):
        design = P.load_design(inst, a.sizes)
        fp = bench.build(design, util, init=a.init, seed=seed)
        tag = "%s_%s_s%d" % (inst, fp.tag, seed)
        rd = os.path.join(a.work_dir, "%s_%s" % (a.engine, a.variant), tag)
        lef, df = bench.write_lef_def(fp, rd, tag)
        gp_def = os.path.join(rd, tag + ".gp.def")
        row = {"tool": "replace", "variant": "%s_%s" % (a.engine, a.variant), "instance": inst,
               "util": "%.2f" % util, "tag": fp.tag, "seed": seed,
               "die_w": fp.die_w, "die_h": fp.die_h, "init": a.init}
        wall, rc = 0.0, -1
        try:
            if a.engine == "openroad":
                tcl_path = os.path.join(rd, tag + ".gp.tcl")
                pre = ""  # the default flow includes the quadratic initial placement
                open(tcl_path, "w").write(OR_GP_TCL.format(**{
                    "lef": lef, "def": df, "pre_gp": pre,
                    "gp_args": (" " + a.gp_args) if a.gp_args else "", "out": gp_def}))
                wall, rc = P.run_tool([openroad, "-no_init", "-exit", "-threads", a.threads, tcl_path],
                                      cwd=rd, log_path=os.path.join(rd, "replace.log"), env=env,
                                      timeout=a.timeout)
                row.update(P.grep_patterns(os.path.join(rd, "replace.log"), OR_LOG))
                if "gp_hpwl" not in row:
                    row.update(P.grep_patterns(os.path.join(rd, "replace.log"),
                                               {"gp_hpwl": r"HPWL:\s+([0-9.E+-]+)\s*\n"}))
            else:
                tcl_path = os.path.join(rd, tag + ".sa.tcl")
                open(tcl_path, "w").write(SA_TCL.format(**{
                    "lef": lef, "def": df, "out_dir": os.path.join(rd, "output"), "gp_def": gp_def}))
                t0 = time.time()
                with open(tcl_path) as fin, open(os.path.join(rd, "replace.log"), "w") as log:
                    try:
                        r = subprocess.run([standalone], cwd=rd, stdin=fin, stdout=log,
                                           stderr=subprocess.STDOUT, env=dict(os.environ, **env),
                                           timeout=a.timeout)
                        rc = r.returncode
                    except subprocess.TimeoutExpired:
                        rc = -1
                wall, rc = time.time() - t0, rc
                row.update(P.grep_patterns(os.path.join(rd, "replace.log"), SA_LOG))
            if rc != 0 or not os.path.exists(gp_def):
                raise RuntimeError("%s failed (rc=%d)" % (a.engine, rc))
            # ---- raw global-placement result (overlapping), for reference ----
            raw = os.path.join(pl_dir, "%s_%s_raw.txt" % (method, tag))
            bench.from_def(fp, gp_def, raw)
            comps = bench.parse_def_components(gp_def)
            xs = [comps[m.name][0] for m in design.mods]
            ys = [comps[m.name][1] for m in design.mods]
            rot = [bench.rot_of(comps[m.name][2]) for m in design.mods]
            rawrow = P.score(inst, design, raw, method + "_raw", seed, parts, util)
            row.update({"raw_legal": rawrow["legal"], "raw_cost_fixed": rawrow["cost_fixed"],
                        "raw_hpwl": rawrow["hpwl"]})
            # ---- explicit legalization: best of the three skyline orders ----
            best = None
            for order in bench.SKYLINE_ORDERS:
                lx, ly = bench.legalize_skyline(fp, xs, ys, rot, order)
                cand = os.path.join(pl_dir, "%s_%s_%s.txt" % (method, tag, order))
                bench.export_placement(fp, lx, ly, rot, cand)
                r = P.score(inst, design, cand, "%s_%s" % (method, order), seed, parts, util)
                if best is None or r["cost_fixed"] < best[1]["cost_fixed"]:
                    best = (order, r, cand)
            order, r, cand = best
            row.update(r)
            row.update({"legalizer": "skyline_best3", "legalizer_order": order,
                        "placement": os.path.relpath(cand, a.out_dir)})
        except Exception as ex:
            row["error"] = str(ex)[:200]
        row.update({"tool_wall_s": round(wall, 3), "rc": rc})
        P.append_csv(runs_csv, [row])
        print("  [%d/%d] %s rc=%s wall=%.1fs %s" % (k, len(tasks), tag, rc, wall,
              ("cost_fixed=%.4f feasible=%s raw=%s" % (row["cost_fixed"], row["feasible"], row.get("raw_legal")))
              if "cost_fixed" in row else row.get("error", "")), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
