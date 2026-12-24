#!/usr/bin/env python3
"""DREAMPlace part of the conversion validation.

Runs the official DREAMPlace on a copy of a converted benchmark whose
terminals keep their raw benchmark coordinates (``scale_terminals=False``),
reads the HPWL that DREAMPlace itself reports for its final detailed-placement
state, exports the layout from the tool's DEF and scores it with
``floorplan.exe --eval-placement --term-mode fixed``.  If nets, centre pins
and terminal positions were handed over correctly the two agree up to DBU
rounding.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import pipeline as P  # noqa: E402

DP_HPWL_PATTERNS = {
    # NonLinearPlace logs one EvalMetrics line after global placement and one
    # after each of legalization / detailed placement; the last line matches
    # the state written to <design>.gp.def / .dp.def.
    "dp_hpwl_last": r"iteration\s+\d+,\s+wHPWL\s+([0-9.E+-]+)",
    "dp_stage": r"running (detailed placement|legalization|global placement)\s*$",
    "dp_overflow_last": r"overflow\s+([0-9.E+-]+)",
}


def dreamplace_part(insts, work, util, sizes="cpp"):
    """Run DREAMPlace on unscaled-terminal copies; return dict rows."""
    root = os.environ.get("EDA_ROOT", os.path.expanduser("~/eda_official"))
    python = os.path.join(root, "env", "bin", "python")
    tool_root = os.path.join(root, "install", "DREAMPlace")
    rows = []
    for inst in insts:
        design = P.load_design(inst, sizes)
        fp = bench.build(design, util, scale_terminals=False)
        rd = os.path.join(work, "dreamplace", inst)
        lef, df = bench.write_lef_def(fp, rd, inst)
        cfg = {"lef_input": lef, "def_input": df, "gpu": 1, "random_seed": 1,
               "result_dir": os.path.join(rd, "result"), "plot_flag": 0}
        cfg_path = os.path.join(rd, inst + ".json")
        P.write_json(cfg_path, cfg)
        wall, rc = P.run_tool(
            [python, os.path.join(tool_root, "dreamplace", "Placer.py"), cfg_path],
            cwd=tool_root, log_path=os.path.join(rd, "dreamplace.log"),
            env={"CUDA_VISIBLE_DEVICES": "0"})
        row = {"instance": inst, "n": design.n, "nets": len(design.nets),
               "tool_wall_s": round(wall, 3), "rc": rc}
        result = os.path.join(rd, "result", inst)
        out_def = None
        for suffix in (".dp.def", ".lg.def", ".gp.def"):
            cand = os.path.join(result, inst + suffix)
            if os.path.exists(cand):
                out_def = cand
                break
        if rc != 0 or out_def is None:
            log = os.path.join(rd, "dreamplace.log")
            tail = [l.strip() for l in open(log, encoding="utf-8", errors="ignore")
                    if "ERROR" in l or "Error" in l][:2]
            row.update({"note": "no result DEF (rc=%d); %s" % (rc, "; ".join(tail)[:120])})
            rows.append(row)
            continue
        row["stage"] = os.path.basename(out_def).rsplit(".", 2)[-2]
        metrics = P.grep_patterns(os.path.join(rd, "dreamplace.log"), DP_HPWL_PATTERNS)
        if "dp_hpwl_last" not in metrics:
            row.update({"note": "tool HPWL not found in log"})
            rows.append(row)
            continue
        # DREAMPlace rescales the design to microns ("scale coordinate system by
        # 0.001" for site_width = 1000 DBU); its HPWL is therefore already in
        # benchmark units -- no DBU division.
        row["tool_hpwl"] = float(metrics["dp_hpwl_last"])
        row["tool_overflow"] = metrics.get("dp_overflow_last", "")
        placement = os.path.join(rd, inst + ".fixed.txt")
        bench.from_def(fp, out_def, placement)
        ev = P.evaluate(inst, placement, "check", 1, os.path.join(rd, "eval_fixed.csv"),
                        None, term_mode="fixed")
        row.update({"scale": 1.0, "eval_hpwl": float(ev["hpwl"]),
                    "legal": ev["legal"], "note": ""})
        rows.append(row)
    return rows


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", default="n100,apte,ami49")
    ap.add_argument("--util", type=float, default=0.5)
    ap.add_argument("--sizes", default="cpp")
    ap.add_argument("--work-dir", required=True)
    a = ap.parse_args()
    rows = dreamplace_part(P.parse_list(a.instances), a.work_dir, a.util, a.sizes)
    print("%-8s %5s %6s %18s %18s %11s  %s" % ("instance", "n", "nets", "tool HPWL",
                                               "evaluator HPWL", "rel.diff", "note"))
    for r in rows:
        if "tool_hpwl" not in r:
            print("%-8s %5d %6d %18s %18s %11s  %s" % (r["instance"], r["n"], r["nets"],
                  "-", "-", "-", r.get("note", "")))
            continue
        th = r["tool_hpwl"] / r["scale"]
        rel = abs(th - r["eval_hpwl"]) / r["eval_hpwl"]
        print("%-8s %5d %6d %18.3f %18.3f %11.2e  %s" % (r["instance"], r["n"], r["nets"],
                                                         th, r["eval_hpwl"], rel, r.get("note", "")))
