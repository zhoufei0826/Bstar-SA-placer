"""Shared bookkeeping for the official-tool runs (executed inside the WSL env).

Every external layout goes through exactly one scorer: ``bin/floorplan.exe
--eval-placement``.  This module only generates inputs, launches tools,
exports layouts and parses the scorer's CSV.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import subprocess
import sys
import time
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402

REPO = os.environ.get("BSTAR_REPO", "/mnt/d/zcode-workspace/EDA/Bstar-SA-placer")
BIN = os.path.join(REPO, "bin", "floorplan.exe")
CONFIG = os.path.join(REPO, "config", "default.conf")

MAIN11 = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30", "n50", "n100", "n200", "n300"]
MODERN = ["ariane", "blackparrot", "mempool", "nvdla"]
INSTANCE_PATH = {
    "apte": "data/mcnc/apte.block", "xerox": "data/mcnc/xerox.block",
    "hp": "data/mcnc/hp.block", "ami33": "data/mcnc/ami33.block",
    "ami49": "data/mcnc/ami49.block",
    "n10": "data/gsrc/n10.hardblocks", "n30": "data/gsrc/n30.hardblocks",
    "n50": "data/gsrc/n50.hardblocks", "n100": "data/gsrc/n100.hardblocks",
    "n200": "data/gsrc/n200.hardblocks", "n300": "data/gsrc/n300.hardblocks",
    "ariane": "data/modern/ariane.hardblocks",
    "blackparrot": "data/modern/blackparrot.hardblocks",
    "mempool": "data/modern/mempool.hardblocks",
    "nvdla": "data/modern/nvdla.hardblocks",
    "ariane_x4": "data/large/ariane_x4.hardblocks",
}

EVAL_COLUMNS = ["instance", "algo", "seed", "n_modules", "n_nets", "area", "width",
                "height", "whitespace", "hpwl", "cost", "legal"]


def parse_list(spec: str) -> List[str]:
    if spec == "main11":
        return MAIN11
    if spec == "modern":
        return MODERN
    return [x.strip() for x in spec.split(",") if x.strip()]


def parse_seeds(spec: str) -> List[int]:
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def load_design(inst: str, sizes: str = "cpp") -> bench.Design:
    return bench.load(os.path.join(REPO, INSTANCE_PATH[inst]), inst, sizes=sizes)


def evaluate(inst: str, placement: str, algo: str, seed: int, out_csv: str,
             util: Optional[float], term_mode: str = "") -> Dict[str, str]:
    """Score one layout with the repository's exact cost / legality checker."""
    out_csv = os.path.abspath(out_csv)
    if os.path.exists(out_csv):
        os.remove(out_csv)
    cmd = [BIN, "--instance", os.path.join(REPO, INSTANCE_PATH[inst]), "--name", inst,
           "--eval-placement", os.path.abspath(placement), "--eval-algo", algo,
           "--eval-seed", str(seed),
           "--config", CONFIG, "--out-csv", out_csv, "--quiet"]
    if util is not None:
        cmd += ["--outline-util", repr(util)]
    if term_mode:
        cmd += ["--term-mode", term_mode]
    r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("evaluator failed (%d): %s" % (r.returncode, r.stderr.strip()))
    with open(out_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 1:
        raise RuntimeError("unexpected evaluator output in %s" % out_csv)
    return rows[0]


def score(inst: str, design: bench.Design, placement: str, algo: str, seed: int,
          parts_dir: str, util: Optional[float]) -> Dict[str, object]:
    """Evaluate a layout in fixed-outline (if util) and free-outline mode."""
    os.makedirs(parts_dir, exist_ok=True)
    row: Dict[str, object] = {"instance": inst, "algo": algo, "seed": seed}
    if util is not None:
        fx = evaluate(inst, placement, algo, seed,
                      os.path.join(parts_dir, "%s_%s_s%d_fixed.csv" % (inst, algo, seed)), util)
        side = math.sqrt((1.0 + util) * design.a0)
        w, h = float(fx["width"]), float(fx["height"])
        row.update({
            "cost_fixed": float(fx["cost"]), "hpwl": float(fx["hpwl"]),
            "area": float(fx["area"]), "width": w, "height": h,
            "whitespace": float(fx["whitespace"]),
            "legal": fx["legal"],
            "feasible": (w <= side + 1e-6 and h <= side + 1e-6 and fx["legal"] == "legal"),
            "overflow": max(0.0, w - side) / side + max(0.0, h - side) / side,
        })
    fr = evaluate(inst, placement, algo, seed,
                  os.path.join(parts_dir, "%s_%s_s%d_free.csv" % (inst, algo, seed)), None)
    row["cost_free"] = float(fr["cost"])
    if util is None:
        w, h = float(fr["width"]), float(fr["height"])
        row.update({"cost": float(fr["cost"]), "hpwl": float(fr["hpwl"]),
                    "area": float(fr["area"]), "width": w, "height": h,
                    "whitespace": float(fr["whitespace"]), "legal": fr["legal"]})
    else:
        # the free-outline evaluation of the same layout must see the same geometry
        row["legal_free"] = fr["legal"]
    return row


def append_csv(path: str, rows: List[Dict[str, object]]) -> None:
    """Append rows under the file's canonical header.

    Rows gain/lose optional keys (dp_nan, raw_*, the scored columns, error),
    so every row must be written with the *full* header as fieldnames -- then
    missing keys become empty strings in the right positions.  Rows written
    with a shorter field list would be read shifted against the header.  When
    new keys appear, the header grows and the file is rewritten.
    """
    if not rows:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    header: List[str] = []
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            header = next(csv.reader(f), [])
    cols = list(header)
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    if header and cols != header:
        with open(path, newline="", encoding="utf-8") as f:
            old = [r for r in csv.reader(f) if r]
        old_rows = [dict(zip(header, r)) for r in old[1:]]
        with open(path, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            wr.writeheader()
            wr.writerows(old_rows)
            wr.writerows(rows)
        return
    with open(path, "a", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        if f.tell() == 0:
            wr.writeheader()
        wr.writerows(rows)


def run_tool(cmd: List[str], cwd: str, log_path: str, timeout: float = 3600.0,
             env: Optional[Dict[str, str]] = None) -> (float, float, int):
    """Run a tool, capture wall time and return-code; keep stdout+stderr in a log."""
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    e = dict(os.environ)
    if env:
        e.update(env)
    t0 = time.time()
    with open(log_path, "w", encoding="utf-8", errors="ignore") as log:
        p = subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, env=e, timeout=timeout)
    return time.time() - t0, p.returncode


def grep_patterns(path: str, patterns: Dict[str, str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    rx = {k: re.compile(v) for k, v in patterns.items()}
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            for k, r in rx.items():
                if k not in out or k.endswith("_last"):
                    m = r.search(line)
                    if m:
                        out[k] = m.group(1)
    return out


def write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)
