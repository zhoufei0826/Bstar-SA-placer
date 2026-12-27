#!/bin/bash
# Batch 3 (c): the Route B screening sets that README section 3.7 cites
# (n200/n300 ablation table, rankFrac comparison, eval-to-target traces).
# The original specs are reused verbatim (they point at ranker_model_small.txt,
# which has been retrained on the corrected logs); only outdir/parts change.
set -e
cd /mnt/d/zcode-workspace/EDA/Bstar-SA-placer
PY=~/eda_official/env_admp/bin/python
for name in hybrid combo fam2 main12; do
  echo "=== route_b/$name ==="
  mkdir -p "results/a0fix/route_b/$name"
  $PY - "$name" <<'EOF'
import json, sys
name = sys.argv[1]
s = json.load(open(f'results/route_b/spec_{name}.json'))
s['outdir'] = f'results/a0fix/route_b/{name}'
s['parts'] = f'results/a0fix/route_b/{name}/parts'
s['workers'] = 4
json.dump(s, open(f'results/a0fix/route_b/{name}/spec_{name}.json', 'w'), indent=1)
EOF
  $PY scripts/run_route_b.py --spec "results/a0fix/route_b/$name/spec_$name.json" 2>&1 | tail -8
done

echo "=== fold model training stats (for README section 2.10) ==="
for pair in "ranker_seed1_15.txt:1-15:16-30" "ranker_seed16_30.txt:16-30:1-15"; do
  m=${pair%%:*}; rest=${pair#*:}; tr=${rest%%:*}; va=${rest#*:}
  $PY scripts/train_ranker.py --logs-dir results/route_b/logs_a0fix --out-model "results/a0fix/models/$m" \
    --train-seeds "$tr" --val-seeds "$va" --max-iter 50 --max-leaf-nodes 15 --max-depth 4 --lr 0.08 --drop-global \
    > "results/a0fix/models/train_$m.log" 2>&1
  echo "--- $m"; cat "results/a0fix/models/train_$m.log"
done
echo "ALL BATCH3C DONE"
