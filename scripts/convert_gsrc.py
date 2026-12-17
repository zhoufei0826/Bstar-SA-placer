#!/usr/bin/env python3
"""Convert a UCSC/GSRC bookshelf instance to the repository's format.

Input (UCSC/GSRC):
    <name>.blocks   NumHardRectilinearBlocks / hardrectilinear / terminal lines
    <name>.nets     NumNets / NetDegree blocks
    <name>.pl       placement lines:  name x y [orient]

Output (repository format, consumed by src/instance.cpp):
    <name>.hardblocks   same content as .blocks (headers + block/terminal lines)
    <name>.nets         same content as .nets
    <name>.pl           terminal coordinates only:  name x y

The loader ignores module lines in .pl, but the official GSRC .pl files often
contain both modules and pads; this script filters to the terminals declared in
.blocks so the converted file matches the n10/n30/... files in data/gsrc/.

Usage:
    python scripts/convert_gsrc.py --blocks in.blocks --nets in.nets \
        --pl in.pl --name n10 --out-dir data/gsrc
    python scripts/convert_gsrc.py --selftest
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile


def parse_blocks(path: str):
    """Return (block_lines, module_names, terminal_names)."""
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f]
    modules, terminals = [], []
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        toks = s.split()
        if len(toks) >= 2 and toks[1] == "terminal":
            terminals.append(toks[0])
        elif len(toks) >= 2 and toks[1].lower().startswith("hardrectilinear"):
            modules.append(toks[0])
    return lines, modules, terminals


def convert(blocks: str, nets: str, pl: str, name: str, out_dir: str,
            quiet: bool = False):
    os.makedirs(out_dir, exist_ok=True)
    block_lines, modules, terminals = parse_blocks(blocks)
    if not modules:
        raise ValueError(f"no hardrectilinear blocks found in {blocks}")
    term_set = set(terminals)

    out_hb = os.path.join(out_dir, name + ".hardblocks")
    with open(out_hb, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(block_lines) + "\n")

    out_nets = os.path.join(out_dir, name + ".nets")
    if os.path.abspath(nets) != os.path.abspath(out_nets):
        shutil.copyfile(nets, out_nets)

    out_pl = os.path.join(out_dir, name + ".pl")
    seen = set()
    rows = []
    with open(pl, encoding="utf-8") as f:
        for ln in f:
            toks = ln.split()
            if len(toks) < 3:
                continue
            nm = toks[0]
            if nm in term_set:
                try:
                    x = float(toks[1])
                    y = float(toks[2])
                except ValueError:
                    continue
                rows.append((nm, x, y))
                seen.add(nm)
    with open(out_pl, "w", encoding="utf-8", newline="\n") as f:
        for nm, x, y in rows:
            f.write(f"{nm}\t{x:g}\t{y:g}\n")

    missing = sorted(term_set - seen)
    if not quiet:
        print(f"modules={len(modules)} terminals={len(terminals)} "
              f"pl_rows={len(rows)} missing_pl={len(missing)}")
        print(f"wrote {out_hb}, {out_nets}, {out_pl}")
    if missing and not quiet:
        print("warning: terminals without .pl coordinates:",
              ", ".join(missing[:8]), "..." if len(missing) > 8 else "")
    return {"modules": len(modules), "terminals": len(terminals),
            "pl_rows": len(rows), "missing_pl": missing}


def selftest() -> int:
    ok = True
    # 1) synthetic UCSC instance: .pl contains both modules and pads
    with tempfile.TemporaryDirectory() as td:
        blocks = os.path.join(td, "toy.blocks")
        nets = os.path.join(td, "toy.nets")
        pl = os.path.join(td, "toy.pl")
        with open(blocks, "w", encoding="utf-8") as f:
            f.write("NumHardRectilinearBlocks : 2\nNumTerminals : 2\n\n"
                    "b0 hardrectilinear 4 (0, 0) (0, 10) (20, 10) (20, 0)\n"
                    "b1 hardrectilinear 4 (0, 0) (0, 15) (10, 15) (10, 0)\n"
                    "p0 terminal\np1 terminal\n")
        with open(nets, "w", encoding="utf-8") as f:
            f.write("NumNets : 1\nNumPins : 3\nNetDegree : 3\nb0\nb1\np0\n")
        with open(pl, "w", encoding="utf-8") as f:
            f.write("b0 0 0\nb1 20 0\np0 0 20\np1 20 20\n")
        info = convert(blocks, nets, pl, "toy", td, quiet=True)
        out_pl = open(os.path.join(td, "toy.pl"), encoding="utf-8").read().splitlines()
        cond = (info["modules"] == 2 and info["terminals"] == 2 and
                info["pl_rows"] == 2 and len(out_pl) == 2 and
                out_pl[0].split()[0] == "p0" and out_pl[1].split()[0] == "p1")
        print("synthetic conversion:", "OK" if cond else "FAIL")
        ok &= cond

    # 2) round-trip the repository's n10 (treat existing files as UCSC input)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_dir = os.path.join(root, "data", "gsrc")
    b = os.path.join(src_dir, "n10.hardblocks")
    n = os.path.join(src_dir, "n10.nets")
    p = os.path.join(src_dir, "n10.pl")
    if os.path.exists(b) and os.path.exists(n) and os.path.exists(p):
        with tempfile.TemporaryDirectory() as td:
            info = convert(b, n, p, "n10", td, quiet=True)
            same = True
            for ext in (".hardblocks", ".nets", ".pl"):
                a = open(os.path.join(src_dir, "n10" + ext), encoding="utf-8").read().splitlines()
                c = open(os.path.join(td, "n10" + ext), encoding="utf-8").read().splitlines()
                # .pl is normalized (tabs/float formatting); compare parsed rows
                if ext == ".pl":
                    a = [ln.split() for ln in a if ln.strip()]
                    c = [ln.split() for ln in c if ln.strip()]
                    same &= (len(a) == len(c) and
                             all(x[0] == y[0] and float(x[1]) == float(y[1]) and
                                 float(x[2]) == float(y[2]) for x, y in zip(a, c)))
                else:
                    same &= (a == c)
            print("n10 round-trip:", "OK" if same else "FAIL")
            ok &= same
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks")
    ap.add_argument("--nets")
    ap.add_argument("--pl")
    ap.add_argument("--name")
    ap.add_argument("--out-dir", default="data/gsrc")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not all([a.blocks, a.nets, a.pl, a.name]):
        ap.error("--blocks/--nets/--pl/--name are required unless --selftest")
    convert(a.blocks, a.nets, a.pl, a.name, a.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
