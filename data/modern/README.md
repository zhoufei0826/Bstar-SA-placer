# Modern-design benchmark group

Four open-source SoC/accelerator designs converted from the NanGate45 macro-placement
netlists in the [TILOS-AI-Institute/MacroPlacement](https://github.com/TILOS-AI-Institute/MacroPlacement)
repository (Circuit Training text-proto format).

| Instance | Source design | Source path in MacroPlacement |
|---|---|---|
| `ariane` | Ariane 133 (CVA6 RISC-V core) | `CodeElements/SimulatedAnnealingGWTW/test/ariane133_ng45/` |
| `blackparrot` | BlackParrot quad-core (`bp_ng45`) | `CodeElements/SimulatedAnnealingGWTW/test/bp_ng45/` |
| `mempool` | MemPool group (`mempool_group_ng45`) | `CodeElements/SimulatedAnnealingGWTW/test/mempool_group_ng45/` |
| `nvdla` | NVDLA partition C (`NV_NVDLA_partition_c`) | `Flows/NanGate45/nvdla/netlist/output_CT_Grouping/` |

## Conversion rules

`scripts/convert_macroplacement.py` converts `netlist.pb.txt` (+ `initial.plc` for canvas
metadata) into the repository's `.hardblocks` / `.nets` / `.pl` format:

- **Hard macros** (`type = MACRO`) become movable modules with their `width` and `height`.
- **Standard-cell clusters** (`type = macro`, a.k.a. soft macros) become fixed terminals at
  their initial `x, y` coordinates. They preserve macro-to-cluster connectivity without
  inflating the number of movable modules.
- **Ports** (`type = PORT`) are kept only if they appear in a kept net; for these four
  NanGate45 netlists all ports belong to global/port-only nets, so no port terminals remain.
- **Nets** are the connected components of pin `input` links, projected onto hard macros and
  soft-macro terminals. Nets without any hard macro are dropped (they are constant with
  respect to macro placement).
- **Global/high-fanout nets** with degree > 100 are dropped (one clock/reset-like net per
  design; e.g. 124/217/324/54 hard macros plus hundreds of ports).
- The original `initial.plc` header supplies the canvas width/height/area; the hard-macro
  utilization is `sum(macro area) / canvas area`.

## Instance statistics

| Instance | Hard macros | Soft terminals | Nets | Pins | Macro area | Canvas area | Macro util |
|---|---:|---:|---:|---:|---:|---:|---:|
| ariane | 133 | 107 | 578 | 3921 | 1,018,355.7 | 1,506,097.6 | 67.6% |
| blackparrot | 220 | 203 | 8961 | 22321 | 3,917,822.5 | 7,726,707.8 | 50.7% |
| mempool | 324 | 311 | 15116 | 30852 | 3,078,071.1 | 12,972,571.8 | 23.7% |
| nvdla | 128 | 219 | 4056 | 12331 | 2,325,682.7 | 3,107,980.7 | 74.8% |

Each instance also has:

- `<name>_meta.json` — counts, canvas size, utilization, dropped-net statistics;
- `<name>_mapping.json` — short names (`m0..`, `t0..`) back to the original netlist names.

## Reproduce

```bash
python scripts/convert_macroplacement.py \
  --netlist <path>/netlist.pb.txt --plc <path>/initial.plc \
  --name ariane --out-dir data/modern --max-net-degree 100
```

The converted files load directly with the main solver:

```bash
./bin/floorplan.exe --instance data/modern/ariane.hardblocks --name ariane \
  --algo static --seed 1 --config config/default.conf --check
```

## Notes

- The netlist is a cell-level netlist; projecting onto hard macros with soft-macro terminals
  is a macro-only floorplanning view. It is not identical to the full Circuit Training proxy
  cost (which also includes soft-macro area/density/congestion), but it gives a consistent,
  reproducible hard-macro placement problem for the solver.
- The standard evaluation budget `100000 + 2000*n` is used unchanged; `n` is the number of
  hard macros (128–324).
- All four instances pass `--check` (no overlaps, inside bounding box).
