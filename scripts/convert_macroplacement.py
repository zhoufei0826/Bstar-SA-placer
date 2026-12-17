#!/usr/bin/env python3
"""Convert a MacroPlacement (Circuit Training proto) netlist into the repository format.

Modern-design benchmark conversion:
  * hard macros (node type MACRO)          -> movable modules (m0..mN-1)
  * standard-cell clusters (type macro)    -> fixed terminals (t0..tM-1), initial x/y
  * ports (type PORT)                      -> fixed terminals, if they appear in kept nets
  * nets                                   -> connected components of pin `input` links
                                              projected onto hard macros / soft macros / ports
  * global/high-fanout nets (degree > D)   -> dropped (clock/reset-like nets)
  * nets without any hard macro            -> dropped (constant w.r.t. macro placement)

Outputs:
    <out-dir>/<name>.hardblocks
    <out-dir>/<name>.nets
    <out-dir>/<name>.pl
    <out-dir>/<name>_meta.json
    <out-dir>/<name>_mapping.json

Usage:
    python scripts/convert_macroplacement.py \
        --netlist <netlist.pb.txt> --plc <initial.plc> \
        --name ariane --out-dir data/modern --max-net-degree 100
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
import time


def parse_netlist(path: str):
    nodes = {}
    cur = None
    depth = 0
    innode = False
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not innode:
                if s == "node {":
                    innode = True
                    cur = {"name": None, "type": None, "width": None,
                           "height": None, "x": None, "y": None,
                           "macro_name": None, "inputs": [], "_key": None}
                    depth = 1
                continue
            if s.endswith("{"):
                depth += 1
            if s == "}":
                depth -= 1
            if depth > 0:
                if s.startswith("name:"):
                    cur["name"] = s.split('"')[1]
                elif s.startswith("input:"):
                    cur["inputs"].append(s.split('"')[1])
                elif s.startswith("key:"):
                    m = re.search(r'key: "([^"]+)"', s)
                    cur["_key"] = m.group(1) if m else None
                elif s.startswith("placeholder:"):
                    val = s.split('"')[1]
                    if cur["_key"] == "type":
                        cur["type"] = val
                    elif cur["_key"] == "macro_name":
                        cur["macro_name"] = val
                elif s.startswith("f:"):
                    try:
                        val = float(s.split(":")[1])
                    except ValueError:
                        val = None
                    if cur["_key"] in ("width", "height", "x", "y"):
                        cur[cur["_key"]] = val
            if depth == 0 and innode:
                innode = False
                if cur["name"] is not None:
                    nodes[cur["name"]] = cur
    return nodes


def parse_plc_header(path: str):
    meta = {}
    if not path or not os.path.exists(path):
        return meta
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("#"):
                continue
            m = re.match(r"#\s*Width\s*:\s*([0-9.]+)", line)
            if m:
                meta["canvas_w"] = float(m.group(1))
            m = re.match(r"#\s*Height\s*:\s*([0-9.]+)", line)
            if m:
                meta["canvas_h"] = float(m.group(1))
            m = re.match(r"#\s*Area\s*(?:\([^)]*\))?\s*:\s*([0-9.]+)", line)
            if m:
                meta["canvas_area"] = float(m.group(1))
    return meta


def convert(netlist: str, plc: str, name: str, out_dir: str,
            max_degree: int = 100, quiet: bool = False):
    t0 = time.time()
    nodes = parse_netlist(netlist)
    hard = sorted(n["name"] for n in nodes.values() if n["type"] == "MACRO")
    soft = sorted(n["name"] for n in nodes.values() if n["type"] == "macro")
    ports = sorted(n["name"] for n in nodes.values() if n["type"] == "PORT")
    hard_set, soft_set = set(hard), set(soft)
    if not hard:
        raise ValueError(f"no MACRO nodes found in {netlist}")

    # ---- union-find over pin `input` links -> nets ----
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for nm, n in nodes.items():
        find(nm)
        for x in n["inputs"]:
            union(nm, x)

    comp = collections.defaultdict(set)
    for nm in nodes:
        comp[find(nm)].add(nm)

    kept = []
    n_dropped_big = 0
    n_dropped_no_hard = 0
    for members in comp.values():
        hs, ss, ps = set(), set(), set()
        for m in members:
            n = nodes.get(m)
            if n is None:
                continue
            if n["type"] == "PORT":
                ps.add(m)
            elif n["type"] == "macro":
                ss.add(m)
            elif n["type"] in ("MACRO_PIN", "macro_pin"):
                mn = n["macro_name"]
                if mn in hard_set:
                    hs.add(mn)
                elif mn in soft_set:
                    ss.add(mn)
        deg = len(hs) + len(ss) + len(ps)
        if not hs:
            n_dropped_no_hard += 1
            continue
        if deg < 2:
            continue
        if deg > max_degree:
            n_dropped_big += 1
            continue
        kept.append((hs, ss, ps))

    # ---- assign short names ----
    used_hard = sorted(set().union(*[h for h, s, p in kept])) if kept else []
    used_soft = sorted(set().union(*[s for h, s, p in kept])) if kept else []
    used_ports = sorted(set().union(*[p for h, s, p in kept])) if kept else []
    mod_id = {nm: f"m{i}" for i, nm in enumerate(used_hard)}
    term_id = {}
    for i, nm in enumerate(used_soft + used_ports):
        term_id[nm] = f"t{i}"

    # terminal coordinates: soft macros and ports carry x/y attributes
    terms = []
    for nm in used_soft + used_ports:
        n = nodes[nm]
        if n["x"] is None or n["y"] is None:
            raise ValueError(f"terminal {nm} has no x/y")
        terms.append((term_id[nm], n["x"], n["y"], nm))

    # ---- write files ----
    os.makedirs(out_dir, exist_ok=True)
    hb_path = os.path.join(out_dir, name + ".hardblocks")
    with open(hb_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"NumHardRectilinearBlocks : {len(used_hard)}\n")
        f.write(f"NumTerminals : {len(terms)}\n\n")
        for nm in used_hard:
            n = nodes[nm]
            w, h = n["width"], n["height"]
            f.write(f"{mod_id[nm]} hardrectilinear 4 (0, 0) (0, {h:g}) "
                    f"({w:g}, {h:g}) ({w:g}, 0)\n")
        for tid, _x, _y, _nm in terms:
            f.write(f"{tid} terminal\n")

    nets_path = os.path.join(out_dir, name + ".nets")
    pin_lists = []
    total_pins = 0
    for hs, ss, ps in kept:
        pins = [mod_id[x] for x in sorted(hs)]
        pins += [term_id[x] for x in sorted(ss) + sorted(ps)]
        pins = list(dict.fromkeys(pins))
        pin_lists.append(pins)
        total_pins += len(pins)
    with open(nets_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"NumNets : {len(pin_lists)}\n")
        f.write(f"NumPins : {total_pins}\n")
        for pins in pin_lists:
            f.write(f"NetDegree : {len(pins)}\n")
            for p in pins:
                f.write(p + "\n")

    pl_path = os.path.join(out_dir, name + ".pl")
    with open(pl_path, "w", encoding="utf-8", newline="\n") as f:
        for tid, x, y, _nm in terms:
            f.write(f"{tid}\t{x:.6f}\t{y:.6f}\n")

    # ---- metadata / mapping ----
    meta = parse_plc_header(plc)
    macro_area = sum(nodes[nm]["width"] * nodes[nm]["height"] for nm in used_hard)
    canvas_area = meta.get("canvas_area")
    if not canvas_area and meta.get("canvas_w") and meta.get("canvas_h"):
        canvas_area = meta["canvas_w"] * meta["canvas_h"]
    meta.update({
        "name": name,
        "source_netlist": os.path.basename(netlist),
        "source_plc": os.path.basename(plc) if plc else None,
        "hard_macros": len(used_hard),
        "soft_macro_terminals": len(used_soft),
        "port_terminals": len(used_ports),
        "terminals": len(terms),
        "nets": len(pin_lists),
        "pins": total_pins,
        "max_net_degree_filter": max_degree,
        "dropped_high_degree_nets": n_dropped_big,
        "dropped_no_hard_nets": n_dropped_no_hard,
        "hard_macro_area": macro_area,
        "canvas_area": canvas_area,
        "hard_macro_utilization": (macro_area / canvas_area) if canvas_area else None,
        "parse_seconds": round(time.time() - t0, 2),
    })
    with open(os.path.join(out_dir, name + "_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    mapping = {
        "modules": {mod_id[nm]: nm for nm in used_hard},
        "terminals": {term_id[nm]: nm for nm in used_soft + used_ports},
    }
    with open(os.path.join(out_dir, name + "_mapping.json"), "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2)

    if not quiet:
        print(f"[{name}] hard={meta['hard_macros']} terms={meta['terminals']} "
              f"(soft={meta['soft_macro_terminals']} ports={meta['port_terminals']}) "
              f"nets={meta['nets']} pins={meta['pins']} "
              f"dropped_big={n_dropped_big} dropped_nohard={n_dropped_no_hard} "
              f"util={meta['hard_macro_utilization']:.3f} "
              f"time={meta['parse_seconds']}s")
        print(f"  -> {hb_path}, {nets_path}, {pl_path}")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--plc", default="")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out-dir", default="data/modern")
    ap.add_argument("--max-net-degree", type=int, default=100)
    a = ap.parse_args()
    convert(a.netlist, a.plc, a.name, a.out_dir, a.max_net_degree)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
