#!/bin/bash
# Batch 3 (b): sets the README cites that the first two batches did not cover.
#   1. Route B clean 2-fold cross-fitting (learn_A / learn_B / random_insert), GSRC n50-n300
#   2. fixed-outline util 0.10 / 0.25, GSRC n50-n300 x 4 groups x 20 seeds
#   3. ranker ablation: diag logs -> feature/size ablation -> downstream on n200/n300
# Everything is staged under results/a0fix/ and merged afterwards.
set -e
cd /mnt/d/zcode-workspace/EDA/Bstar-SA-placer
PY=~/eda_official/env_admp/bin/python
W=6
G4=n50,n100,n200,n300
STATIC="--probs 0.20,0.60,0.20"

echo "=== 1. clean 2-fold (GSRC4) ==="
mkdir -p results/a0fix/route_b/clean2
$PY - <<'EOF'
import json
s = json.load(open('results/route_b/clean/spec_clean.json'))
s['outdir'] = 'results/a0fix/route_b/clean2'
s['parts'] = 'results/a0fix/route_b/clean2/parts'
s['workers'] = 6
for r in s['runs']:
    r['instances'] = ["n50", "n100", "n200", "n300"]
json.dump(s, open('results/a0fix/route_b/clean2/spec_clean_gsrc4.json', 'w'), indent=1)
EOF
$PY scripts/run_route_b.py --spec results/a0fix/route_b/clean2/spec_clean_gsrc4.json 2>&1 | tail -4

echo "=== 2. fixed outline u10 / u25 (GSRC4) ==="
for pair in 0.10:u10 0.25:u25; do
  u=${pair%%:*}; tag=${pair##*:}
  for algo in baseline static adaptive eps0; do
    if [ "$algo" = static ]; then extra="$STATIC --outline-util $u"; else extra="--outline-util $u"; fi
    $PY scripts/run_variant.py --name "fo_${tag}_${algo}" --algo "$algo" --extra "$extra" --seeds 1-20 \
      --instances $G4 --out "results/a0fix/fixed_outline/${tag}_${algo}.csv" \
      --parts results/a0fix/fixed_outline/parts --workers $W >/dev/null
    echo "  $tag $algo done"
  done
done

echo "=== 3. ranker ablation ==="
mkdir -p results/a0fix/route_b/p1_gaps
bash scripts/collect_diag.sh results/a0fix/route_b/p1_gaps/logs_test \
  "n200:data/gsrc/n200.hardblocks n300:data/gsrc/n300.hardblocks" "1 2 3 4"
$PY scripts/ablate_ranker.py --logs results/route_b/logs_a0fix \
  --diag results/a0fix/route_b/p1_gaps/logs_test \
  --out results/a0fix/route_b/p1_gaps/ranker_ablation 2>&1 | tail -16
$PY - <<'EOF'
import json
s = json.load(open('results/route_b/p1_gaps/ranker_ablation/spec_downstream.json'))
s['outdir'] = 'results/a0fix/route_b/p1_gaps/ranker_ablation/downstream'
s['parts'] = 'results/a0fix/route_b/p1_gaps/ranker_ablation/downstream/parts'
s['workers'] = 6
for r in s['runs']:
    r['extra'] = r['extra'].replace(
        'results/route_b/p1_gaps/ranker_ablation/models/',
        'results/a0fix/route_b/p1_gaps/ranker_ablation/models/')
json.dump(s, open('results/a0fix/route_b/p1_gaps/ranker_ablation/spec_downstream.json', 'w'), indent=1)
EOF
$PY scripts/run_route_b.py --spec results/a0fix/route_b/p1_gaps/ranker_ablation/spec_downstream.json 2>&1 | tail -13
echo "ALL BATCH3B DONE"
