# Real large-design benchmark (`ariane_x4`)

Converted from the TILOS-AI-Institute/MacroPlacement repository
(`CodeElements/SimulatedAnnealingGWTW/test/ariane_X4_xflip_yflip/`):

- `ariane_X4` (Ariane 133 replicated 4× with flip, NanGate45 netlist).
- Source files: `netlist.pb.txt` (Circuit Training text proto, 50,902,339 bytes),
  `initial.plc`.
- Conversion command (same rules as `data/modern/README.md`):

```bash
python scripts/convert_macroplacement.py \
  --netlist <path>/netlist.pb.txt --plc <path>/initial.plc \
  --name ariane_x4 --out-dir data/large --max-net-degree 100
```

## Instance statistics

| Instance | Hard macros | Soft terminals | Ports | Nets | Pins | Canvas area | Macro util |
|---|---:|---:|---:|---:|---:|---:|---:|
| ariane_x4 | 532 | 371 | 16 | 2081 | 15580 | 399,635.9 | 75.3% |

- Standard budget `E = 100000 + 2000*n` = **1,164,000** evaluations; post-compaction
  budget (0.4E) = 465,600.
- Reduced-budget stress setting: `--evals 291000` (0.25E) → post budget 116,400.
- `--check` passes (no overlaps, inside bounding box).
- `ariane_x4` is unseen by the Route B ranker (`ranker_model_small.txt` trained only on
  MCNC/GSRC 9 instances), so it is an instance-level zero-shot test.
