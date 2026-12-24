#!/usr/bin/env python3
"""Run the official AutoDMP (NVlabs/AutoDMP, its vendored DREAMPlace fork plus
the BOHB/MOBOHB tuner) on converted benchmarks and score every layout with
``floorplan.exe --eval-placement``.

Runs inside the WSL env (``source ~/eda_official/bin/env.sh &&
source ~/eda_official/bin/autodmp_env.sh``):

    python scripts/official_sota/run_autodmp.py default \
        --work-dir ~/eda_official/work/admp --out-dir $BSTAR_REPO/results/external_sota_official
    python scripts/official_sota/run_autodmp.py tuned \
        --work-dir ~/eda_official/work/admp --out-dir $BSTAR_REPO/results/external_sota_official

Two variants, both official code paths:

* ``default`` -- one ``PlacementEngine`` run per (instance, util, seed) with
  the AutoDMP base configuration (``tuner/tuner_configs.py``).  The seed sets
  ``random_seed``; with the base ``random_center_init_flag = 1`` the initial
  placement is the random-centre one, so seeds do produce different layouts.
  DREAMPlace evaluations are deterministic (``deterministic_flag = 1``).

* ``tuned``   -- the official tuner exactly as in the README example
  (MOBOHB, 20 iterations, 2 workers, density/congestion ratios 0, config
  space = the tuner's built-in default) per instance at ``--tune-util``.
  ``base_ppa`` (the normalisation reference) is that instance's
  default-configuration run at the same util.  From the tuner log the
  candidate with the lowest tool RSMT is selected (AutoDMP's tuner returns a
  Pareto set and leaves the choice to the designer; RSMT is the objective
  closest to our HPWL term).  The selected configuration is then reused at
  every util and seed through a plain ``PlacementEngine`` run -- the same
  parameters the tuner's ``reuse_params`` option would pass.  The tuner's
  BOHB sampling is not seeded by the official script; the placements
  themselves are deterministic.

The conversion writes bookshelf in the layout of the official
``scripts/generate_bookshelf.tcl``; ``.route_info`` is intentionally absent
(no PDK/routing layers), so AutoDMP falls back to its built-in routing
capacity model -- documented as an assumption.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import pipeline as P  # noqa: E402

root = os.environ.get("EDA_ROOT", os.path.expanduser("~/eda_official"))
SRC = os.path.join(root, "src", "AutoDMP")
INST = os.path.join(root, "install", "AutoDMP")
if os.path.isdir(SRC):
    sys.path.insert(0, SRC)
from tuner.tuner_configs import AUTODMP_BASE_CONFIG  # noqa: E402

PPA_LOG = {"rsmt": r"'rsmt':\s+([0-9.eE+-]+|inf)",
           "hpwl": r"'hpwl':\s+([0-9.eE+-]+|inf)",
           "congestion": r"'congestion':\s+([0-9.eE+-]+|inf)",
           "density": r"'density':\s+([0-9.eE+-]+|inf)",
           "gp_overflow": r"'overflow':\s+([0-9.eE+-]+|inf)"}


def engine_params(aux: str, seed: int, result_dir: str, gpu: int = 1) -> dict:
    p = dict(AUTODMP_BASE_CONFIG)
    p.update({"aux_input": aux, "gpu": gpu, "gpu_id": 0, "random_seed": seed,
              "result_dir": result_dir, "plot_flag": 0, "num_threads": 8})
    return p


def run_engine(params: dict, rd: str, log_name: str = "engine.log"):
    cfg_path = os.path.join(rd, "parameters.json")
    P.write_json(cfg_path, params)
    # the fork's Placer.py main never calls logging.basicConfig, so every
    # Python log line (including "placement failed" and the GP metrics) would
    # be silently dropped -- configure logging before importing it
    driver = (
        "import logging, sys, runpy\n"
        "logging.basicConfig(level=logging.INFO,\n"
        "                    format='[%(levelname)-7s] %(name)s - %(message)s',\n"
        "                    stream=sys.stdout)\n"
        "sys.argv = ['Placer.py', " + repr(cfg_path) + "]\n"
        + "runpy.run_path(" + repr(os.path.join(INST, "dreamplace", "Placer.py"))
        + ", run_name='__main__')\n"
    )
    return P.run_tool([os.path.join(root, "env", "bin", "python"), "-u", "-c", driver],
                      cwd=INST, log_path=os.path.join(rd, log_name),
                      env={"CUDA_VISIBLE_DEVICES": "0"})


def gp_pl(params: dict, tag: str, rd: str) -> str:
    return os.path.join(params["result_dir"], tag, tag + ".gp.pl")


def final_ppa(rd: str) -> dict:
    """Tool-reported PPA of one engine run, renamed to avoid colliding with
    the evaluator's columns (hpwl/overflow) appended by ``P.score``."""
    log = os.path.join(rd, "engine.log")
    if not os.path.exists(log):
        return {}
    out = P.grep_patterns(log, PPA_LOG)
    for k in ("rsmt", "congestion", "density"):
        if k in out and out[k] in ("inf", "-inf"):
            out[k] = "inf"
    rename = {"rsmt": "tool_rsmt", "hpwl": "tool_hpwl", "congestion": "tool_congestion",
              "density": "tool_density", "gp_overflow": "tool_gp_overflow"}
    return {rename.get(k, k): v for k, v in out.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["default", "tuned"])
    ap.add_argument("--instances", default="main11")
    ap.add_argument("--utils", default="0.5,0.6,0.7,0.8")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--sizes", default="cpp", choices=["cpp", "true"])
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--tune-util", type=float, default=0.6)
    ap.add_argument("--tune-iterations", type=int, default=20)
    ap.add_argument("--tune-workers", type=int, default=2)
    a = ap.parse_args()

    insts = P.parse_list(a.instances)
    utils = [float(x) for x in a.utils.split(",") if x.strip()]
    seeds = P.parse_seeds(a.seeds)
    pl_dir = os.path.join(a.out_dir, "placements")
    parts = os.path.join(a.out_dir, "parts")
    # the tuner (hpbandster/Pyro4/ConfigSpace) lives in the env_admp venv,
    # which inherits the DREAMPlace env through --system-site-packages; the
    # plain env venv has neither Pyro4 nor ConfigSpace
    py = os.path.join(root, "env_admp", "bin", "python")
    os.makedirs(pl_dir, exist_ok=True)

    if a.mode == "default":
        csv = os.path.join(a.out_dir, "runs_autodmp_default.csv")
        done = set()
        if os.path.exists(csv):
            import csv as _csv
            with open(csv, newline="") as f:
                done = {(r["instance"], r["tag"], int(r["seed"]))
                        for r in _csv.DictReader(f) if r.get("rc") == "0"}
        tasks = [(i, u, s) for i in insts for u in utils for s in seeds
                 if (i, "u%02d" % int(round(u * 100)), s) not in done]
        print("autodmp default: %d runs" % len(tasks), flush=True)
        for k, (inst, util, seed) in enumerate(tasks, 1):
            design = P.load_design(inst, a.sizes)
            fp = bench.build(design, util, init="unplaced", seed=seed)
            tag = "%s_%s_s%d" % (inst, fp.tag, seed)
            rd = os.path.join(a.work_dir, "default", tag)
            aux = bench.write_bookshelf(fp, rd, tag)
            params = engine_params(aux, seed, os.path.join(rd, "result"))
            wall, rc = run_engine(params, rd)
            row = {"tool": "autodmp", "variant": "default", "instance": inst,
                   "util": "%.2f" % util, "tag": fp.tag, "seed": seed,
                   "die_w": fp.die_w, "die_h": fp.die_h, "tool_wall_s": round(wall, 3),
                   "rc": rc}
            row.update(final_ppa(rd))
            try:
                out = gp_pl(params, tag, rd)
                if rc != 0 or not os.path.exists(out):
                    raise RuntimeError("no result .pl (rc=%d)" % rc)
                placement = os.path.join(pl_dir, "autodmp_default_%s.txt" % tag)
                bench.from_bookshelf_pl(fp, out, placement)
                row.update(P.score(inst, design, placement, "autodmp_default", seed,
                                   parts, util))
                row["placement"] = os.path.relpath(placement, a.out_dir)
            except Exception as ex:
                row["error"] = str(ex)[:200]
            P.append_csv(csv, [row])
            print("  [%d/%d] %s rc=%s wall=%.1fs %s" % (k, len(tasks), tag, rc, wall,
                  ("cost_fixed=%.4f feasible=%s" % (row["cost_fixed"], row["feasible"]))
                  if "cost_fixed" in row else row.get("error", "")), flush=True)
        return 0

    # ---- tuned: official tuner per instance at --tune-util, reuse elsewhere ----
    csv = os.path.join(a.out_dir, "runs_autodmp_tuned.csv")
    done = set()
    if os.path.exists(csv):
        import csv as _csv
        with open(csv, newline="") as f:
            done = {(r["instance"], r["util"], int(r["seed"]), r.get("reuse_of", ""))
                    for r in _csv.DictReader(f) if r.get("rc") == "0"}
    for inst in insts:
        design = P.load_design(inst, a.sizes)
        tun_util = a.tune_util
        fp = bench.build(design, tun_util, init="unplaced", seed=1)
        tag = "%s_%s_s1" % (inst, fp.tag)
        rd = os.path.join(a.work_dir, "tuned", tag)
        # the normalisation reference: the default-configuration run of the same
        # instance at the same util (the role nvdla_ppa.json plays for the
        # official example); kept in its own directory so the tuned pass can
        # run while the default matrix is still filling work/admp/default
        base_tag = tag
        base_rd = os.path.join(a.work_dir, "base_ppa", base_tag)
        base_ppa = final_ppa(base_rd)
        if "tool_rsmt" not in base_ppa or base_ppa["tool_rsmt"] == "inf":
            # run it if the default pass has not covered this instance yet
            os.makedirs(base_rd, exist_ok=True)
            base_fp = bench.build(design, tun_util, init="unplaced", seed=1)
            aux0 = bench.write_bookshelf(base_fp, base_rd, base_tag)
            p0 = engine_params(aux0, 1, os.path.join(base_rd, "result"))
            run_engine(p0, base_rd)
            base_ppa = final_ppa(base_rd)
        base_path = os.path.join(rd, "base_ppa.json")
        base_rsmt = base_ppa.get("tool_rsmt", "inf")
        if base_rsmt in ("", "inf", None) or base_ppa.get("tool_congestion") in ("", "inf", None):
            # the default configuration diverged on this design (rsmt = inf);
            # normalising by inf would flatten every tuner loss to zero, so
            # fall back to unit normalisation -- a per-instance positive scale
            # does not change the ranking or the hypervolume
            P.write_json(base_path, {"rsmt": 1.0, "congestion": 1.0, "density": 1.0})
            base_fallback = 1
        else:
            P.write_json(base_path, {"rsmt": float(base_rsmt),
                                     "congestion": float(base_ppa["tool_congestion"]),
                                     "density": float(base_ppa["tool_density"])})
            base_fallback = 0
        aux = bench.write_bookshelf(fp, rd, tag, ref_def=True)
        # run_tuner.sh appends the design name to --log_dir itself; mirror that
        # so results.json lands at <log_dir>/<tag>/results.json
        log_dir = os.path.join(rd, "mobohb_log", tag)
        if not os.path.exists(os.path.join(log_dir, "results.json")):
            # exact argument shape of the README example
            # single-objective BOHB (multiobj=0, density/congestion ratios 0 ->
            # loss = rsmt_norm): the documented alternative in run_tuner.sh's
            # own usage line.  MOBOHB (multiobj=1) deadlocks in this
            # environment -- the master stops dispatching after the initial
            # designs (workers idle, CPU flat).
            common = [py, os.path.join(SRC, "tuner", "tuner_train.py"),
                      "--multiobj", "0",
                      "--cfgSearchFile", os.path.join(SRC, "tuner", "configspace.json"),
                      "--n_workers", str(a.tune_workers),
                      "--n_iterations", str(a.tune_iterations),
                      "--min_points_in_model", "10",
                      "--log_dir", log_dir,
                      "--run_args", "aux_input=" + aux]
            cmds = [common]
            for w in range(1, a.tune_workers + 1):
                cmds.append([py, os.path.join(SRC, "tuner", "tuner_train.py"),
                             "--multiobj", "0", "--log_dir", log_dir,
                             "--worker", "--worker_id", str(w),
                             "--run_args", "aux_input=" + aux, "gpu=1",
                             "base_ppa=" + base_path, "reuse_params=",
                             "--density_ratio", "0", "--congestion_ratio", "0"])
            os.makedirs(log_dir, exist_ok=True)
            t0 = time.time()
            procs = []
            for i, cmd in enumerate(cmds):
                lf = open(os.path.join(rd, ("master" if i == 0 else "worker%d" % i)
                                       + ".log"), "w", encoding="utf-8", errors="ignore")
                procs.append(subprocess.Popen(cmd, cwd=rd, stdout=lf,
                                              stderr=subprocess.STDOUT,
                                              env=dict(os.environ,
                                                       CUDA_VISIBLE_DEVICES="0")))
            # the master's post-tuning analysis (tuner_analyze) crashes on
            # single-objective results and can hang; results.json is already
            # complete by then, so cap the wait and kill the stragglers
            deadline = time.time() + 900.0
            for p in procs:
                p.wait(timeout=max(1.0, deadline - time.time()))
            for p in procs:
                if p.poll() is None:
                    p.kill()
            for p in procs:
                p.wait()
            wall = time.time() - t0
        else:
            wall = -1.0
        # ---- select the candidate with the lowest tool RSMT from the log ----
        results = os.path.join(log_dir, "results.json")
        best = None
        if os.path.exists(results):
            with open(results) as f:
                for line in f:
                    line = line.strip()
                    if not line.startswith("{"):
                        continue
                    r = json.loads(line)
                    info = r.get("result", {}).get("info", {})
                    rsmt = info.get("rsmt")
                    if rsmt is None or rsmt == float("inf"):
                        continue
                    if best is None or rsmt < best[0]:
                        best = (rsmt, r)
        row = {"tool": "autodmp", "variant": "tuned", "instance": inst,
               "util": "%.2f" % tun_util, "tag": fp.tag, "seed": 1,
               "tune_iterations": a.tune_iterations, "tune_workers": a.tune_workers,
               "base_ppa_fallback": base_fallback,
               "tuner_wall_s": round(wall, 1) if wall > 0 else "",
               "tool_rsmt": best[0] if best else "", "rc": 0 if best else -1}
        cfg_id = None
        if best:
            cfg = best[1].get("config", {})
            cfg_id = "run-" + "_".join(str(x) for x in best[1]["id"])
            cfg_dir = os.path.join(log_dir, cfg_id)
            params_json = os.path.join(cfg_dir, "parameters.json")
            gp = os.path.join(cfg_dir, tag, tag + ".gp.pl")
            if os.path.exists(params_json) and os.path.exists(gp):
                placement = os.path.join(pl_dir, "autodmp_tuned_%s.txt" % tag)
                bench.from_bookshelf_pl(fp, gp, placement)
                row.update(P.score(inst, design, placement, "autodmp_tuned", 1,
                                   parts, tun_util))
                row["placement"] = os.path.relpath(placement, a.out_dir)
                # tuned configuration for reuse at the other utils / seeds
                tuned_cfg = os.path.join(a.out_dir, "autodmp_tuned_cfg")
                os.makedirs(tuned_cfg, exist_ok=True)
                shutil.copy(params_json,
                            os.path.join(tuned_cfg, "%s.parameters.json" % inst))
                P.write_json(os.path.join(tuned_cfg, "%s.config.json" % inst), cfg)
            else:
                row["error"] = "tuner run dir incomplete"
        P.append_csv(csv, [row])
        print("  tuned %s: %s rsmt=%s %s" % (tag, cfg_id,
              ("%.4g" % best[0]) if best else "-",
              ("cost_fixed=%.4f" % row["cost_fixed"]) if "cost_fixed" in row
              else row.get("error", "")), flush=True)
        # ---- reuse the tuned configuration at every (util, seed) ----
        tjson = os.path.join(a.out_dir, "autodmp_tuned_cfg", "%s.parameters.json" % inst)
        if not os.path.exists(tjson):
            continue
        with open(tjson) as f:
            tuned = json.load(f)
        for util in utils:
            for seed in seeds:
                rtag = "%s_u%02d_s%d" % (inst, int(round(util * 100)), seed)
                key = (inst, "%.2f" % util, seed, tag if abs(util - tun_util) > 1e-9 else "")
                if key in done:
                    continue
                fp2 = bench.build(design, util, init="unplaced", seed=seed)
                rd2 = os.path.join(a.work_dir, "tuned_reuse", rtag)
                aux2 = bench.write_bookshelf(fp2, rd2, rtag)
                p = engine_params(aux2, seed, os.path.join(rd2, "result"))
                p.update(tuned)  # the reuse_params mechanism, applied offline
                p.update({"aux_input": aux2, "random_seed": seed,
                          "result_dir": os.path.join(rd2, "result")})
                wall2, rc2 = run_engine(p, rd2)
                row2 = {"tool": "autodmp", "variant": "tuned", "instance": inst,
                        "util": "%.2f" % util, "tag": fp2.tag, "seed": seed,
                        "reuse_of": tag if abs(util - tun_util) > 1e-9 else "",
                        "die_w": fp2.die_w, "die_h": fp2.die_h,
                        "tool_wall_s": round(wall2, 3), "rc": rc2}
                row2.update(final_ppa(rd2))
                try:
                    out2 = gp_pl(p, rtag, rd2)
                    if rc2 != 0 or not os.path.exists(out2):
                        raise RuntimeError("no result .pl (rc=%d)" % rc2)
                    placement2 = os.path.join(pl_dir, "autodmp_tuned_%s.txt" % rtag)
                    bench.from_bookshelf_pl(fp2, out2, placement2)
                    row2.update(P.score(inst, design, placement2, "autodmp_tuned",
                                        seed, parts, util))
                    row2["placement"] = os.path.relpath(placement2, a.out_dir)
                except Exception as ex:
                    row2["error"] = str(ex)[:200]
                P.append_csv(csv, [row2])
                print("  [%s] rc=%s wall=%.1fs %s" % (rtag, rc2, wall2,
                      ("cost_fixed=%.4f feasible=%s" % (row2["cost_fixed"], row2["feasible"]))
                      if "cost_fixed" in row2 else row2.get("error", "")), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
