#!/usr/bin/env python3
"""Cross-check the LEF/DEF conversion against the exact evaluator.

Both numbers describe the same layout ``L``:

* the tool's own half-perimeter wirelength on a copy of the design in which
  the terminals keep their raw benchmark coordinates;
* ``floorplan.exe --eval-placement --term-mode fixed`` on ``L`` (fixed terminal
  coordinates, module centres as pins).

If nets, centre pins and terminal positions were handed over correctly the two
agree up to DBU rounding.  The scaled-terminal copies used in the real runs
differ only in the terminal coordinates, so this validates the netlist part of
the conversion.

    source ~/eda_official/bin/env.sh && source ~/eda_official/bin/openroad_env.sh
    python scripts/official_sota/validate_conversion.py --tool openroad --instances n100,apte,ami49
    python scripts/official_sota/validate_conversion.py --tool dreamplace --instances n100,apte,ami49
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import pipeline as P  # noqa: E402

OR_HPWL_PY = r"""
import sys
from openroad import Design, Tech
lef, df = sys.argv[1], sys.argv[2]
design = Design(Tech())
design.evalTclString("read_lef %s" % lef)
design.evalTclString("read_def %s" % df)
block = design.getBlock()


def bbox(net):
    xs, ys = [], []
    for it in net.getITerms():
        r = it.getBBox()
        xs.append((r.xMin() + r.xMax()) * 0.5)
        ys.append((r.yMin() + r.yMax()) * 0.5)
    for bt in net.getBTerms():
        r = bt.getBBox()
        xs.append((r.xMin() + r.xMax()) * 0.5)
        ys.append((r.yMin() + r.yMax()) * 0.5)
    return xs, ys


total, nets = 0.0, 0
for net in block.getNets():
    xs, ys = bbox(net)
    if len(xs) >= 2:
        total += max(xs) - min(xs) + max(ys) - min(ys)
        nets += 1
print("OR_HPWL %.6f %d" % (total, nets))
"""

OR_TCL = """read_lef {lef}
read_def {def}
global_placement{gp_args}
write_def -version 5.8 {out}
"""


def openroad_part(insts, work, util, sizes, gp_args=""):
    root = os.environ.get("EDA_ROOT", os.path.expanduser("~/eda_official"))
    openroad = os.path.join(root, "openroad", "usr", "bin", "openroad")
    os.makedirs(work, exist_ok=True)
    py = os.path.join(work, "or_hpwl.py")
    open(py, "w").write(OR_HPWL_PY)
    rows = []
    for inst in insts:
        design = P.load_design(inst, sizes)
        fp = bench.build(design, util, scale_terminals=False)
        rd = os.path.join(work, "openroad", inst)
        lef, df = bench.write_lef_def(fp, rd, inst)
        out = os.path.join(rd, inst + ".gp.def")
        tcl = os.path.join(rd, "gp.tcl")
        open(tcl, "w").write(OR_TCL.format(**{
            "lef": lef, "def": df, "out": out,
            "gp_args": (" " + gp_args) if gp_args else ""}))
        P.run_tool([openroad, "-no_init", "-exit", "-threads", "8", tcl], rd,
                   os.path.join(rd, "log"))
        row = {"instance": inst, "n": design.n, "nets": len(design.nets),
               "scale": fp.scale}
        if not os.path.exists(out):
            tail = [l.strip() for l in open(os.path.join(rd, "log"))
                    if "ERROR" in l or "Error" in l][:2]
            row.update({"note": "; ".join(tail)[:120]})
            rows.append(row)
            continue
        P.run_tool([openroad, "-python", "-exit", py, lef, out], rd,
                   os.path.join(rd, "py.log"))
        tool_hpwl, tool_nets = None, 0
        for line in open(os.path.join(rd, "py.log")):
            if line.startswith("OR_HPWL"):
                tool_hpwl, tool_nets = float(line.split()[1]), int(line.split()[2])
        placement = os.path.join(rd, inst + ".fixed.txt")
        bench.from_def(fp, out, placement)
        ev = P.evaluate(inst, placement, "check", 1, os.path.join(rd, "eval_fixed.csv"),
                        None, term_mode="fixed")
        row.update({"tool_hpwl": tool_hpwl, "tool_nets": tool_nets,
                    "eval_hpwl": float(ev["hpwl"]), "legal": ev["legal"], "note": ""})
        rows.append(row)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True, choices=["openroad", "dreamplace"])
    ap.add_argument("--instances", default="n100,apte,ami49")
    ap.add_argument("--util", type=float, default=0.5)
    ap.add_argument("--sizes", default="cpp")
    ap.add_argument("--gp-args", default="")
    ap.add_argument("--work-dir", required=True)
    a = ap.parse_args()
    insts = P.parse_list(a.instances)
    if a.tool == "openroad":
        rows = openroad_part(insts, a.work_dir, a.util, a.sizes, a.gp_args)
    else:
        from validate_dreamplace import dreamplace_part
        rows = dreamplace_part(insts, a.work_dir, a.util, a.sizes)
    print("%-8s %5s %6s %18s %18s %11s  %s" % ("instance", "n", "nets", "tool HPWL",
                                               "evaluator HPWL", "rel.diff", "note"))
    worst = 0.0
    for r in rows:
        if "tool_hpwl" not in r:
            print("%-8s %5d %6d %18s %18s %11s  %s" % (r["instance"], r["n"], r["nets"],
                  "-", "-", "-", r.get("note", "")))
            continue
        th = r["tool_hpwl"] / r["scale"]
        eh = r["eval_hpwl"]
        rel = abs(th - eh) / eh
        worst = max(worst, rel)
        print("%-8s %5d %6d %18.3f %18.3f %11.2e  %s" % (r["instance"], r["n"], r["nets"],
                                                         th, eh, rel, r.get("note", "")))
    print("worst relative difference: %.2e" % worst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
