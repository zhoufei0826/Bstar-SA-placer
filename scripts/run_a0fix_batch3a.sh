#!/bin/bash
# Batch 3 (a): Route B on the modern designs, regenerated on the corrected loader.
# Mirrors the README recipe; output is staged under results/a0fix/ and merged later.
set -e
cd /mnt/d/zcode-workspace/EDA/Bstar-SA-placer
PY=~/eda_official/env_admp/bin/python
OUT=results/a0fix/modern/route_b
echo "=== modern/route_b full budget (with post traces) ==="
$PY scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 1.0 --seeds 1-20 --workers 14 --traces --out-dir $OUT --parts $OUT/parts 2>&1 | tail -6
echo "=== modern/route_b reduced budgets ==="
$PY scripts/run_modern_route_b.py --variants static_swap,learn_insert,learn_swap,random_insert \
  --budgets 0.5,0.25 --seeds 1-20 --workers 14 --out-dir $OUT --parts $OUT/parts 2>&1 | tail -10
echo "ALL BATCH3A DONE"
