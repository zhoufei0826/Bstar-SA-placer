#!/usr/bin/env python3
"""Generate synthetic large GSRC-style instances (n500, n1000) by resampling
module dimensions, net-degree distribution, and terminal counts from n300."""
from __future__ import annotations

import argparse
import os
import random
import re

import numpy as np


def read_n300(root: str):
    ws, hs = [], []
    for line in open(os.path.join(root, "data/gsrc/n300.hardblocks")):
        m = re.match(r"sb\d+ hardrectilinear 4 \(0, 0\) \(0, (\d+)\) \((\d+), \d+\)", line)
        if m:
            hs.append(int(m.group(1))); ws.append(int(m.group(2)))
    degs = []
    pins_mod = pins_term = 0
    for line in open(os.path.join(root, "data/gsrc/n300.nets")):
        if line.startswith("NetDegree"):
            degs.append(int(line.split(":")[1]))
        elif line.startswith("p"):
            pins_term += 1
        elif line.startswith("sb"):
            pins_mod += 1
    xs, ys = [], []
    for line in open(os.path.join(root, "data/gsrc/n300.pl")):
        p = line.split()
        if len(p) == 3:
            xs.append(int(p[1])); ys.append(int(p[2]))
    return ws, hs, degs, pins_mod, pins_term, max(xs), max(ys)


def gen(n: int, out_dir: str, root: str, seed: int = 12345):
    rng = random.Random(seed + n)
    ws, hs, degs, pins_mod, pins_term, xmax, ymax = read_n300(root)
    n_term = int(round(len(degs) * 0 + 569 / 300 * n))
    n_nets_target = int(round(len(degs) / 300 * n))
    # modules
    mods = [(rng.choice(ws), rng.choice(hs)) for _ in range(n)]
    blocks_path = os.path.join(out_dir, f"n{n}.hardblocks")
    with open(blocks_path, "w", encoding="utf-8") as f:
        f.write(f"NumHardRectilinearBlocks : {n}\n")
        f.write(f"NumTerminals : {n_term}\n\n")
        for i, (w, h) in enumerate(mods):
            f.write(f"sb{i} hardrectilinear 4 (0, 0) (0, {h}) ({w}, {h}) ({w}, 0)\n")
    # terminals
    pl_path = os.path.join(out_dir, f"n{n}.pl")
    with open(pl_path, "w", encoding="utf-8") as f:
        for i in range(1, n_term + 1):
            f.write(f"p{i}\t{rng.randint(0, xmax)}\t{rng.randint(0, ymax)}\n")
    # nets: sample degrees from n300 empirical distribution, sample pins with
    # replacement but deduplicate inside each net
    all_pins = [f"sb{i}" for i in range(n)] + [f"p{i}" for i in range(1, n_term + 1)]
    nets = []
    total_pins = 0
    while len(nets) < n_nets_target:
        d = rng.choice(degs)
        if total_pins + d > int(round(4358 / 300 * n)) and len(nets) > n_nets_target // 2:
            break
        pins = set()
        tries = 0
        while len(pins) < d and tries < d * 10:
            pins.add(rng.choice(all_pins))
            tries += 1
        if len(pins) < 2:
            continue
        nets.append(sorted(pins))
        total_pins += len(pins)
    nets_path = os.path.join(out_dir, f"n{n}.nets")
    with open(nets_path, "w", encoding="utf-8") as f:
        f.write(f"NumNets : {len(nets)}\n")
        f.write(f"NumPins : {total_pins}\n")
        for pins in nets:
            f.write(f"NetDegree : {len(pins)}\n")
            for p in pins:
                f.write(p + "\n")
    print(f"n{n}: modules={n} terminals={n_term} nets={len(nets)} pins={total_pins} -> {out_dir}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="data/synthetic")
    ap.add_argument("--sizes", default="500,1000")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.root, a.out), exist_ok=True)
    for s in a.sizes.split(","):
        gen(int(s), os.path.join(a.root, a.out), a.root)


if __name__ == "__main__":
    main()
