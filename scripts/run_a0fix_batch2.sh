#!/bin/bash
set -e
cd /mnt/d/zcode-workspace/EDA/Bstar-SA-placer
PY=~/eda_official/env_admp/bin/python
G4=n50,n100,n200,n300
STATIC="--probs 0.20,0.60,0.20"
HYBRID="--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10"
FULL_POST="--post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"
INS_POST="--post-frac 0.2 --post-mode 1"

echo "=== alpha ==="
for pair in 0.0:a000 0.25:a025 0.5:a050 0.75:a075 1.0:a100; do
  a=${pair%%:*}; tag=${pair##*:}
  $PY scripts/run_variant.py --name "${tag}_baseline" --algo baseline --extra "--alpha $a" --seeds 1-20 --instances $G4 --out "results/a0fix/p0/alpha/${tag}_baseline.csv" --parts results/a0fix/p0/alpha/parts --workers 14 >/dev/null
  $PY scripts/run_variant.py --name "${tag}_static_ref" --algo static --extra "$STATIC --alpha $a" --seeds 1-20 --instances $G4 --out "results/a0fix/p0/alpha/${tag}_static_ref.csv" --parts results/a0fix/p0/alpha/parts --workers 14 >/dev/null
  $PY scripts/run_variant.py --name "${tag}_static_swap" --algo static --extra "$STATIC --alpha $a $FULL_POST" --seeds 1-20 --instances $G4 --out "results/a0fix/p0/alpha/${tag}_static_swap.csv" --parts results/a0fix/p0/alpha/parts --workers 14 >/dev/null
  $PY scripts/run_variant.py --name "${tag}_hybrid_swap" --algo adaptive --extra "$HYBRID --alpha $a $FULL_POST" --seeds 1-20 --instances $G4 --out "results/a0fix/p0/alpha/${tag}_hybrid_swap.csv" --parts results/a0fix/p0/alpha/parts --workers 14 >/dev/null
  echo "alpha $tag done"
done

echo "=== hybrid_ablation ==="
while IFS='|' read -r name algo extra; do
  $PY scripts/run_variant.py --name "$name" --algo "$algo" --extra "$extra" --seeds 1-30 --instances $G4 --out "results/a0fix/p0/hybrid_ablation/${name}.csv" --parts results/a0fix/p0/hybrid_ablation/parts --workers 14 >/dev/null
  echo "hybrid_ablation $name done"
done <<'EOF'
static_ref|static|--probs 0.20,0.60,0.20
adaptive_best2|adaptive|--reward best2
prior|adaptive|--reward best2 --prior 0.20,0.60,0.20
prior_band|adaptive|--reward best2 --prior 0.20,0.60,0.20 --band 0.10
late|adaptive|--reward best2 --adapt-start 0.4
late_prior|adaptive|--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4
hybrid|adaptive|--reward best2 --prior 0.20,0.60,0.20 --adapt-start 0.4 --band 0.10
EOF

echo "=== compaction_sensitivity ==="
while IFS='|' read -r name extra; do
  $PY scripts/run_variant.py --name "$name" --algo static --extra "$extra" --seeds 1-20 --instances $G4 --out "results/a0fix/p0/compaction_sensitivity/${name}.csv" --parts results/a0fix/p0/compaction_sensitivity/parts --workers 14 >/dev/null
  echo "compaction $name done"
done <<'EOF'
pf10|--probs 0.20,0.60,0.20 --post-frac 0.1 --post-mode 1 --post-swap-frac 1.0 --post-components full
pf20|--probs 0.20,0.60,0.20 --post-frac 0.2 --post-mode 1 --post-swap-frac 1.0 --post-components full
pf30|--probs 0.20,0.60,0.20 --post-frac 0.3 --post-mode 1 --post-swap-frac 1.0 --post-components full
pf40|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full
pf60|--probs 0.20,0.60,0.20 --post-frac 0.6 --post-mode 1 --post-swap-frac 1.0 --post-components full
sf00|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 0.0 --post-components full
sf25|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 0.25 --post-components full
sf50|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 0.50 --post-components full
sf75|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 0.75 --post-components full
rg40|--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 0
EOF

echo "=== ablation raw ==="
$PY scripts/run_ablation.py --seeds 30 --instances $G4 --raw-dir results/a0fix/ablation/raw 2>&1 | tail -2

echo "=== modern_auto ==="
$PY scripts/run_modern_route_b.py --variants learn_auto --budgets 1.0,0.5,0.25 --seeds 1-20 --workers 14 --out-dir results/a0fix/route_b/p0_gaps/modern_auto --parts results/a0fix/route_b/p0_gaps/modern_auto/parts 2>&1 | tail -3

echo "ALL BATCH2 DONE"
