"""Benchmark loader + input writers for the official-tool comparison.

The loader is a line-by-line Python port of ``src/instance.cpp`` so that module
sizes, terminal coordinates and nets are exactly what ``floorplan.exe`` sees.
Nothing here re-implements the evaluator: every placement produced by an
external tool is scored by ``floorplan.exe --eval-placement``.

Geometry conventions (``src/cost.cpp`` and ``--outline-util`` in ``src/main.cpp``):

* a module pin is the module centre;
* terminals are rescaled to the current bounding box (``termMode == 0``):
  ``(tx * W / refW, ty * H / refH)``.  A fixed-outline run uses the square
  ``side = sqrt((1 + util) * A0)``, so the tool sees terminal ``t`` at
  ``(tx * side / refW, ty * side / refH)`` -- possibly outside the die, which is
  exactly how MCNC terminals behave in the evaluator (many of them lie outside
  the ``Outline`` line);
* ``A0`` is the sum of module areas as loaded by the C++ loader.

Module sizes: ``sizes="cpp"`` (default) reproduces the C++ loader exactly.  That
includes reading the digits of a GSRC module name as a coordinate, so a block
called ``sb23`` is at least 23 wide.  ``sizes="true"`` uses the polygon bounding
boxes instead.
"""
from __future__ import annotations

import math
import os
import random
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

_NUM = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_PAIR = re.compile(r"\(\s*(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)\s*\)")


# ------------------------------------------------------------------ parsing --
def _numbers(s: str) -> List[float]:
    """strtod scan over the whole string, as ``numbers()`` in instance.cpp."""
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "-+" or "0" <= c <= "9" or c == ".":
            m = _NUM.match(s, i)
            if m:
                out.append(float(m.group()))
                i = m.end()
                continue
        i += 1
    return out


def _atof(tok: str) -> float:
    m = _NUM.match(tok)
    return float(m.group()) if m else 0.0


def _read_lines(path: str) -> List[str]:
    with open(path, encoding="utf-8", errors="ignore") as f:
        return [ln.strip() for ln in f]


@dataclass
class Module:
    name: str
    w: float
    h: float


@dataclass
class Terminal:
    name: str
    x: float
    y: float


@dataclass
class Design:
    name: str
    mods: List[Module]
    terms: List[Terminal]
    nets: List[List[int]]  # pin < n: module index, pin >= n: terminal index
    refW: float
    refH: float
    a0: float = 0.0

    @property
    def n(self) -> int:
        return len(self.mods)

    @property
    def m(self) -> int:
        return len(self.terms)

    def side(self, util: float) -> float:
        """Fixed-outline side length, same formula as --outline-util."""
        return math.sqrt((1.0 + util) * self.a0)

    def terminal_at(self, t: Terminal, W: float, H: float) -> Tuple[float, float]:
        """Terminal position after the termMode=0 rescaling to a W x H box."""
        sx = W / self.refW if self.refW > 0 else 1.0
        sy = H / self.refH if self.refH > 0 else 1.0
        return t.x * sx, t.y * sy


def _load_nets(path: str, n: int, mod_id: Dict[str, int],
               term_id: Dict[str, int]) -> List[List[int]]:
    nets: List[List[int]] = []
    pending = -1
    cur: List[int] = []
    for raw in _read_lines(path):
        if not raw:
            continue
        low = raw.lower()
        if low.startswith("numnets") or low.startswith("numpins"):
            continue
        if low.startswith("netdegree"):
            c = raw.find(":")
            # std::atoi skips leading blanks; keep the same behaviour
            pending = int(_atof(raw[c + 1:].lstrip()) if c >= 0 else 0)
            cur = []
            continue
        if pending < 0:
            continue
        if raw in mod_id:
            cur.append(mod_id[raw])
        elif raw in term_id:
            cur.append(n + term_id[raw])
        if len(cur) == pending:
            if len(cur) >= 2:
                nets.append(list(cur))
            pending = -1
            cur = []
    return nets


def load(path: str, name: str = "", sizes: str = "cpp") -> Design:
    """Load an MCNC *.block or GSRC *.hardblocks benchmark."""
    name = name or os.path.splitext(os.path.basename(path))[0]
    d = os.path.dirname(path)
    stem = os.path.splitext(os.path.basename(path))[0]
    mods, terms = [], []
    mod_id: Dict[str, int] = {}
    term_id: Dict[str, int] = {}
    refW = refH = 0.0
    is_gsrc = path.lower().endswith(".hardblocks")
    for raw in _read_lines(path):
        if not raw:
            continue
        low = raw.lower()
        if is_gsrc:
            if (low.startswith("numhardrectilinearblocks")
                    or low.startswith("numhardblocks")
                    or low.startswith("numsoftrectangularblocks")
                    or low.startswith("numterminals")):
                continue
        else:
            if low.startswith("outline"):
                nums = _numbers(raw)
                if len(nums) >= 2:
                    refW, refH = nums[0], nums[1]
                continue
            if low.startswith("numblocks") or low.startswith("numterminals"):
                continue
        tk = raw.split()
        if len(tk) == 4 and tk[1] == "terminal" and not is_gsrc:
            term_id[tk[0]] = len(terms)
            terms.append(Terminal(tk[0], _atof(tk[2]), _atof(tk[3])))
        elif is_gsrc and len(tk) >= 2 and tk[1] == "terminal":
            term_id[tk[0]] = len(terms)
            terms.append(Terminal(tk[0], 0.0, 0.0))
        elif (not is_gsrc and len(tk) >= 3) or (is_gsrc and len(tk) >= 2):
            if is_gsrc:
                if sizes == "true":
                    pts = _PAIR.findall(raw)
                    if len(pts) < 3:
                        continue
                    xs = [float(a) for a, _ in pts]
                    ys = [float(b) for _, b in pts]
                else:
                    nums = _numbers(raw)
                    if len(nums) < 4:
                        continue
                    xs, ys = nums[0::2], nums[1::2]
                w, h = max(xs) - min(xs), max(ys) - min(ys)
            else:
                w, h = _atof(tk[1]), _atof(tk[2])
            mod_id[tk[0]] = len(mods)
            mods.append(Module(tk[0], w, h))
    if is_gsrc:
        pl = os.path.join(d, stem + ".pl")
        mx = my = 0.0
        if os.path.exists(pl):
            for raw in _read_lines(pl):
                tk = raw.split()
                if len(tk) == 3 and tk[0] in term_id:
                    t = terms[term_id[tk[0]]]
                    t.x, t.y = _atof(tk[1]), _atof(tk[2])
                    mx = max(mx, t.x)
                    my = max(my, t.y)
        refW = mx if mx > 0 else 0.0
        refH = my if my > 0 else 0.0
    nets = _load_nets(os.path.join(d, stem + ".nets"), len(mods), mod_id, term_id)
    design = Design(name, mods, terms, nets, refW, refH)
    design.a0 = sum(m.w * m.h for m in mods)
    if design.refW <= 0.0 or design.refH <= 0.0:
        s = math.sqrt(design.a0 if design.a0 > 0 else 1.0)
        design.refW = design.refH = s
    return design


# ----------------------------------------------------------------- geometry --
@dataclass
class Floorplan:
    """Die, rows, terminals and initial positions handed to an external tool."""
    design: Design
    util: Optional[float]          # None => free-outline probe (see side_scale)
    side_scale: float              # die area = side_scale * A0 (1 + util when util set)
    die_w: int                     # DBU
    die_h: int                     # DBU
    scale: int                     # DBU per benchmark unit
    row_h: int                     # DBU
    site_w: int                    # DBU
    term_x: List[int] = field(default_factory=list)  # DBU
    term_y: List[int] = field(default_factory=list)
    init_x: Optional[List[int]] = None  # module lower-left, DBU (None => UNPLACED)
    init_y: Optional[List[int]] = None

    @property
    def rows(self) -> int:
        return self.die_h // self.row_h

    @property
    def tag(self) -> str:
        if self.util is None:
            return "free%.2f" % self.side_scale
        return "u%02d" % int(round(self.util * 100))


def build(design: Design, util: Optional[float] = None, scale: int = 1000,
          side_scale: Optional[float] = None, target_rows: int = 256,
          init: str = "unplaced", seed: int = 1,
          scale_terminals: bool = True) -> Floorplan:
    """Compute the die / rows / terminal positions for one run.

    The die is floored to the integer-DBU grid, so it is never larger than the
    outline used by the evaluator (an external layout that fits the die can
    never be charged the outline penalty).  ``scale_terminals=False`` keeps the
    raw benchmark terminal coordinates; that copy only serves to cross-check
    the conversion against ``floorplan.exe --term-mode fixed``.
    """
    if util is None:
        factor = side_scale if side_scale is not None else 1.0 + 0.5
    else:
        factor = 1.0 + util
    side = math.sqrt(factor * design.a0)
    fp = Floorplan(design, util, factor, 0, 0, scale, 0, 0)
    die_w = int(math.floor(side * scale + 1e-9))
    max_mod = max(max(m.w, m.h) for m in design.mods)
    if max_mod * scale > die_w:
        raise ValueError("module larger than the die")
    k = max(1, int(die_w // scale // target_rows))
    row_h = k * scale
    fp.die_w = die_w
    fp.row_h = row_h
    fp.site_w = scale
    fp.die_h = (die_w // row_h) * row_h
    fp.term_x, fp.term_y = [], []
    # terminals are rescaled to the outline side (not to the row-snapped die)
    for t in design.terms:
        x, y = design.terminal_at(t, side, side) if scale_terminals else (t.x, t.y)
        fp.term_x.append(int(round(x * scale)))
        fp.term_y.append(int(round(y * scale)))
    if init == "random":
        rng = random.Random(seed)
        fp.init_x, fp.init_y = [], []
        for m in design.mods:
            w, h = int(round(m.w * scale)), int(round(m.h * scale))
            x = rng.randint(0, max(0, die_w - w))
            y = rng.randint(0, max(0, fp.die_h - h))
            fp.init_x.append(x)
            fp.init_y.append(y)
    return fp


# -------------------------------------------------------------------- LEF/DEF --
_ORIENT_ROT = {"W", "E", "FW", "FE"}  # orientations that swap width and height


def write_lef_def(fp: Floorplan, out_dir: str, design_name: str,
                  pin_half: int = 50) -> Tuple[str, str]:
    """Write one LEF/DEF pair for an external tool.

    LEF/DEF semantics differ from the benchmark format in two places:

    * a cell pin belongs to exactly one net, but a benchmark module has one
      (centre) pin per net it takes part in.  Every module therefore gets its
      own macro with one centred pin ``P<j>`` per net it is connected to;
    * the same holds for terminals, so a terminal used by several nets gets
      one DEF pin per net.
    """
    d = fp.design
    os.makedirs(out_dir, exist_ok=True)
    lef = os.path.join(out_dir, design_name + ".lef")
    df = os.path.join(out_dir, design_name + ".def")
    # nets of each module and the pin index of every (module, net) occurrence
    mod_nets: List[List[int]] = [[] for _ in d.mods]
    for k, net in enumerate(d.nets):
        for p in net:
            if p < d.n and k not in mod_nets[p]:
                mod_nets[p].append(k)
    mod_pin = [{k: j for j, k in enumerate(nl)} for nl in mod_nets]
    term_use: Dict[int, int] = {}
    for net in d.nets:
        for p in net:
            if p >= d.n:
                term_use[p - d.n] = term_use.get(p - d.n, 0) + 1
    term_pin: Dict[Tuple[int, int], str] = {}
    for k, net in enumerate(d.nets):
        for p in net:
            if p >= d.n:
                ti = p - d.n
                if (ti, k) not in term_pin:
                    nm = d.terms[ti].name if term_use[ti] == 1 else "%s__n%d" % (d.terms[ti].name, k)
                    term_pin[(ti, k)] = nm

    def um(dbu: float) -> str:
        """DBU -> LEF microns (LEF geometry is scaled by DATABASE MICRONS)."""
        t = ("%.3f" % (dbu / float(fp.scale))).rstrip("0").rstrip(".")
        return "0" if t in ("", "-0") else t

    w = lambda f, s="": f.write(s + "\n")
    with open(lef, "w", encoding="utf-8", newline="\n") as f:
        w(f, "VERSION 5.8 ;")
        w(f, 'BUSBITCHARS "[]" ;')
        w(f, 'DIVIDERCHAR "/" ;')
        w(f, "UNITS")
        w(f, "  DATABASE MICRONS %d ;" % fp.scale)
        w(f, "END UNITS")
        w(f)
        w(f, "MANUFACTURINGGRID %s ;" % um(1))
        w(f)
        w(f, "SITE unit")
        w(f, "  CLASS CORE ;")
        w(f, "  SYMMETRY Y ;")
        w(f, "  SIZE %s BY %s ;" % (um(fp.site_w), um(fp.row_h)))
        w(f, "END unit")
        w(f)
        # layer names: the standalone RePlAce names the first routing layer
        # "metal1" internally and derives each module's bounding box from the
        # OBS geometry on that layer, so the OBS must cover the whole macro on
        # the first routing layer.  Other tools ignore the names.
        for layer, direction in (("metal1", "HORIZONTAL"), ("metal2", "VERTICAL")):
            w(f, "LAYER %s" % layer)
            w(f, "  TYPE ROUTING ;")
            w(f, "  DIRECTION %s ;" % direction)
            w(f, "  PITCH %s ;" % um(2 * fp.scale))
            w(f, "  WIDTH %s ;" % um(fp.scale // 10))
            w(f, "  SPACING %s ;" % um(fp.scale // 10))
            w(f, "END %s" % layer)
        w(f)
        for i, m in enumerate(d.mods):
            mw = int(round(m.w * fp.scale))
            mh = int(round(m.h * fp.scale))
            # every pin is centred on the centre of the macro (centre-of-box)
            cx0, cx1 = mw // 2 - pin_half, mw - mw // 2 + pin_half
            cy0, cy1 = mh // 2 - pin_half, mh - mh // 2 + pin_half
            w(f, "MACRO %s" % macro_name(m.name))
            w(f, "  CLASS BLOCK ;")
            w(f, "  ORIGIN 0 0 ;")
            w(f, "  SIZE %s BY %s ;" % (um(mw), um(mh)))
            w(f, "  SYMMETRY X Y ;")
            w(f, "  SITE unit ;")
            for j in range(len(mod_nets[i])):
                w(f, "  PIN P%d" % j)
                w(f, "    DIRECTION INOUT ;")
                w(f, "    USE SIGNAL ;")
                w(f, "    PORT")
                w(f, "      LAYER metal1 ;")
                w(f, "      RECT ( %s %s ) ( %s %s ) ;" % (um(cx0), um(cy0), um(cx1), um(cy1)))
                w(f, "    END")
                w(f, "  END P%d" % j)
            w(f, "  OBS")
            w(f, "    LAYER metal1 ;")
            w(f, "    RECT ( 0 0 ) ( %s %s ) ;" % (um(mw), um(mh)))
            w(f, "  END")
            w(f, "END %s" % macro_name(m.name))
            w(f)
        w(f, "END LIBRARY")
    with open(df, "w", encoding="utf-8", newline="\n") as f:
        w(f, "VERSION 5.8 ;")
        w(f, "DESIGN %s ;" % design_name)
        w(f, "UNITS DISTANCE MICRONS %d ;" % fp.scale)
        w(f, "DIEAREA ( 0 0 ) ( %d %d ) ;" % (fp.die_w, fp.die_h))
        w(f)
        nsites = fp.die_w // fp.site_w
        for r in range(fp.rows):
            w(f, "ROW ROW_%d unit 0 %d N DO %d BY 1 STEP %d 0 ;"
              % (r, r * fp.row_h, nsites, fp.site_w))
        w(f)
        w(f, "TRACKS X 0 DO %d STEP %d LAYER metal1 ;" % (fp.die_w // (2 * fp.scale) + 1, 2 * fp.scale))
        w(f, "TRACKS Y 0 DO %d STEP %d LAYER metal2 ;" % (fp.die_h // (2 * fp.scale) + 1, 2 * fp.scale))
        w(f)
        w(f, "COMPONENTS %d ;" % d.n)
        for i, m in enumerate(d.mods):
            if fp.init_x is None:
                w(f, "- %s %s + UNPLACED ;" % (m.name, macro_name(m.name)))
            else:
                w(f, "- %s %s + PLACED ( %d %d ) N ;"
                  % (m.name, macro_name(m.name), fp.init_x[i], fp.init_y[i]))
        w(f, "END COMPONENTS")
        w(f)
        w(f, "PINS %d ;" % len(term_pin))
        for (ti, k), nm in sorted(term_pin.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            w(f, "- %s + NET net_%d + DIRECTION INPUT + USE SIGNAL" % (nm, k))
            w(f, "  + LAYER metal1 ( %d %d ) ( %d %d )" % (-pin_half, -pin_half, pin_half, pin_half))
            w(f, "  + FIXED ( %d %d ) N ;" % (fp.term_x[ti], fp.term_y[ti]))
        w(f, "END PINS")
        w(f)
        w(f, "NETS %d ;" % len(d.nets))
        for k, net in enumerate(d.nets):
            items = []
            for p in net:
                if p < d.n:
                    items.append("( %s P%d )" % (d.mods[p].name, mod_pin[p][k]))
                else:
                    items.append("( PIN %s )" % term_pin[(p - d.n, k)])
            w(f, "- net_%d" % k)
            w(f, "  " + " ".join(items) + " + USE SIGNAL ;")
        w(f, "END NETS")
        w(f)
        w(f, "END DESIGN")
    return lef, df


def macro_name(module_name: str) -> str:
    """LEF macro of a module (instances and macros live in different
    namespaces, the prefix only keeps the files readable)."""
    return "MOD_" + module_name


# ----------------------------------------------------------------- Bookshelf --
def write_bookshelf(fp: Floorplan, out_dir: str, design_name: str,
                    ref_def: bool = False) -> str:
    """Write the bookshelf files AutoDMP consumes, in the layout of the
    official ``scripts/generate_bookshelf.tcl`` output:

    * ``.aux`` referencing nodes/nets/wts/pl/scl;
    * nets as ``NetDegree : <k> <name>`` plus one pin line per pin whose
      offsets are relative to the node centre (our pins sit at the centre, so
      the offset is 0 0);
    * ``.pl`` positions are lower-left corners (the convention DREAMPlace
      reads/writes), movable nodes unplaced (``random_center_init_flag`` is on)
      and terminals ``/FIXED``;
    * ``.scl`` rows spanning the whole die.

    ``ref_def`` additionally writes ``<design>.lef``/``<design>.ref.def`` and
    ``<design>.macros`` (halo 0 + macro list) for the tuner's final
    ``dp_to_def`` step.
    """
    d = fp.design
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, design_name)
    npins = sum(len(net) for net in d.nets)

    def put(ext, text):
        with open(base + ext, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    put(".aux", "RowBasedPlacement : %s.nodes %s.nets %s.wts %s.pl %s.scl\n"
        % (design_name, design_name, design_name, design_name, design_name))
    lines = ["UCLA nodes 1.0", "NumNodes : %d" % (d.n + d.m),
             "NumTerminals : %d" % d.m]
    for m in d.mods:
        lines.append("%s %d %d" % (m.name, round(m.w * fp.scale), round(m.h * fp.scale)))
    for t in d.terms:
        lines.append("%s 0 0 terminal" % t.name)
    put(".nodes", "\n".join(lines) + "\n")
    lines = ["UCLA nets 1.0", "NumNets : %d" % len(d.nets), "NumPins : %d" % npins]
    for k, net in enumerate(d.nets):
        lines.append("NetDegree : %d net_%d" % (len(net), k))
        for p in net:
            name = d.mods[p].name if p < d.n else d.terms[p - d.n].name
            lines.append("  %s %s : 0 0" % (name, "O" if p >= d.n else "I"))
    put(".nets", "\n".join(lines) + "\n")
    put(".wts", "UCLA wts 1.0\n")
    lines = ["UCLA pl 1.0"]
    for i, m in enumerate(d.mods):
        if fp.init_x is not None:
            lines.append("%s %d %d : N" % (m.name, fp.init_x[i], fp.init_y[i]))
    for i, t in enumerate(d.terms):
        lines.append("%s %d %d : N /FIXED" % (t.name, fp.term_x[i], fp.term_y[i]))
    put(".pl", "\n".join(lines) + "\n")
    lines = ["UCLA scl 1.0", "NumRows : %d" % fp.rows]
    for r in range(fp.rows):
        lines += ["CoreRow Horizontal",
                  "  Coordinate : %d" % (r * fp.row_h),
                  "  Height : %d" % fp.row_h,
                  "  Sitewidth : %d" % fp.site_w,
                  "  Sitespacing : 0",
                  "  Siteorient : 1",
                  "  Sitesymmetry : 1",
                  "  SubrowOrigin : 0",
                  "  NumSites : %d" % (fp.die_w // fp.site_w),
                  "End"]
    put(".scl", "\n".join(lines) + "\n")
    if ref_def:
        write_lef_def(fp, out_dir, design_name)
        put(".macros", "0\n%s\n" % " ".join(m.name for m in d.mods))
    return base + ".aux"


# --------------------------------------------------------- placement export --
def export_placement(fp: Floorplan, xs: Sequence[float], ys: Sequence[float],
                     rot: Sequence[int], path: str) -> None:
    """Write the repository's ``name w h x y rot`` layout in benchmark units.

    ``xs``/``ys`` are module lower-left corners in DBU; ``rot[i] = 1`` swaps
    width and height (orientation E/W/FE/FW).
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# name w h x y rot\n")
        for i, m in enumerate(fp.design.mods):
            w, h = m.w, m.h
            if rot[i]:
                w, h = h, w
            f.write("%s %.6f %.6f %.6f %.6f %d\n"
                    % (m.name, w, h, xs[i] / fp.scale, ys[i] / fp.scale, 1 if rot[i] else 0))


def parse_def_components(path: str) -> Dict[str, Tuple[int, int, str]]:
    """Return {instance: (x, y, orientation)} from a DEF COMPONENTS block."""
    out: Dict[str, Tuple[int, int, str]] = {}
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    m = re.search(r"COMPONENTS\s+\d+\s*;(.*?)END COMPONENTS", text, re.S)
    if not m:
        raise ValueError("no COMPONENTS block in %s" % path)
    for stmt in m.group(1).split(";"):
        tk = stmt.split()
        if len(tk) < 2 or tk[0] != "-":
            continue
        name, orient, pos = tk[1], "N", None
        for j, t in enumerate(tk):
            if t in ("PLACED", "FIXED", "COVER") and j + 1 < len(tk) and tk[j + 1] == "(":
                pos = (int(tk[j + 2]), int(tk[j + 3]))
                if j + 5 < len(tk):
                    orient = tk[j + 5]
        if pos is None:
            raise ValueError("component %s is not placed in %s" % (name, path))
        out[name] = (pos[0], pos[1], orient)
    return out


def parse_bookshelf_pl(path: str) -> Dict[str, Tuple[int, int, str]]:
    out: Dict[str, Tuple[int, int, str]] = {}
    for raw in _read_lines(path):
        tk = raw.split()
        if len(tk) < 3 or tk[0].startswith("#") or tk[0].startswith("UCLA"):
            continue
        orient = "N"
        if ":" in tk:
            orient = tk[tk.index(":") + 1]
        out[tk[0]] = (int(float(tk[1])), int(float(tk[2])), orient)
    return out


def rot_of(orient: str) -> int:
    return 1 if orient.upper() in _ORIENT_ROT else 0


SKYLINE_ORDERS = ("y", "x", "ydesc")


def skyline_pack(mods, desired_x, desired_y, W, order="y"):
    """Skyline packer, verbatim from the analytical-reimplementation study
    (``scripts/external_sota.py``).  Kept local so the official-tool scoring
    chain does not import that module -- it pulls in torch at module level,
    which broke scoring whenever the shared venv's torch was mid-reinstall."""
    n = len(mods)
    W = max(W, max((w for w, h in mods), default=W))
    if order == "y":
        idx = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
    elif order == "ydesc":
        idx = sorted(range(n), key=lambda i: (-desired_y[i], desired_x[i]))
    elif order == "x":
        idx = sorted(range(n), key=lambda i: (desired_x[i], desired_y[i]))
    else:
        idx = sorted(range(n), key=lambda i: (desired_y[i], desired_x[i]))
    segs = [[0.0, W, 0.0]]
    x = [0.0] * n
    y = [0.0] * n
    for i in idx:
        wi, hi = mods[i]
        cands = {0.0, max(0.0, min(W - wi, desired_x[i] - 0.5 * wi))}
        for s in segs:
            cands.add(s[0])
            if s[1] - wi >= 0:
                cands.add(max(0.0, min(W - wi, s[1] - wi)))
        best = None
        for xc in cands:
            if xc < -1e-9 or xc + wi > W + 1e-6:
                continue
            yc = 0.0
            for s in segs:
                if s[1] > xc + 1e-9 and s[0] < xc + wi - 1e-9:
                    if s[2] > yc:
                        yc = s[2]
            score = (yc, abs(xc - (desired_x[i] - 0.5 * wi)))
            if best is None or score < best[0]:
                best = (score, xc, yc)
        if best is None:
            xc = 0.0
            yc = max(s[2] for s in segs)
        else:
            _, xc, yc = best
        x[i], y[i] = xc, yc
        x0, x1 = xc, xc + wi
        new = []
        for s in segs:
            if s[1] <= x0 + 1e-9 or s[0] >= x1 - 1e-9:
                new.append(s)
            else:
                if s[0] < x0 - 1e-9:
                    new.append([s[0], x0, s[2]])
                if s[1] > x1 + 1e-9:
                    new.append([x1, s[1], s[2]])
        new.append([x0, x1, yc + hi])
        new.sort(key=lambda s: s[0])
        merged = []
        for s in new:
            if merged and abs(merged[-1][2] - s[2]) < 1e-9 and abs(merged[-1][1] - s[0]) < 1e-7:
                merged[-1][1] = s[1]
            else:
                merged.append(s)
        segs = merged
    return x, y


def legalize_skyline(fp: Floorplan, xs: Sequence[float], ys: Sequence[float],
                     rot: Sequence[int], order: str) -> Tuple[List[int], List[int]]:
    """Re-pack a (possibly overlapping) layout with the skyline legalizer of the
    analytical-reimplementation study, keeping the module order implied by the
    layout centres.  Returns lower-left corners in DBU.  RePlAce (OpenROAD
    ``global_placement``) and the standalone RePlAce do not legalize multi-row
    macros, so this is the documented legalization step for their
    global-placement results."""
    mods, cx, cy = [], [], []
    for i, m in enumerate(fp.design.mods):
        w, h = m.w, m.h
        if rot[i]:
            w, h = h, w
        mods.append((w, h))
        cx.append((xs[i] + w * fp.scale * 0.5) / fp.scale)
        cy.append((ys[i] + h * fp.scale * 0.5) / fp.scale)
    x, y = skyline_pack(mods, cx, cy, fp.die_w / float(fp.scale), order=order)
    return [int(round(v * fp.scale)) for v in x], [int(round(v * fp.scale)) for v in y]


def from_def(fp: Floorplan, def_path: str, placement_path: str) -> None:
    comps = parse_def_components(def_path)
    d = fp.design
    xs = [0] * d.n
    ys = [0] * d.n
    rot = [0] * d.n
    for i, m in enumerate(d.mods):
        if m.name not in comps:
            raise ValueError("%s missing from %s" % (m.name, def_path))
        x, y, o = comps[m.name]
        # DEF stores the lower-left corner of the instance after orientation
        xs[i], ys[i], rot[i] = x, y, rot_of(o)
    export_placement(fp, xs, ys, rot, placement_path)


def from_bookshelf_pl(fp: Floorplan, pl_path: str, placement_path: str) -> None:
    """Export a DREAMPlace/AutoDMP ``.pl`` result.

    The tool's ``write_pl`` emits lower-left corners of the oriented cells
    (movable) or of the original fixed nodes -- the same convention as DEF
    COMPONENTS, so no centre adjustment is needed.
    """
    pos = parse_bookshelf_pl(pl_path)
    d = fp.design
    xs = [0] * d.n
    ys = [0] * d.n
    rot = [0] * d.n
    for i, m in enumerate(d.mods):
        x, y, o = pos[m.name]
        xs[i], ys[i], rot[i] = x, y, rot_of(o)
    export_placement(fp, xs, ys, rot, placement_path)
