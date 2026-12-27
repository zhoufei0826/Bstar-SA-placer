#!/bin/bash
# Batch 3 (d): the unaffected-instance cells of the clean 2-fold set were
# evaluated with the pre-fix fold models; re-run them with the retrained ones so
# the whole clean table deploys the same model (learn_A / learn_B only --
# random_insert uses no model and its instances did not change).
set -e
cd /mnt/d/zcode-workspace/EDA/Bstar-SA-placer
PY=~/eda_official/env_admp/bin/python
mkdir -p results/a0fix/route_b/clean2_small
$PY - <<'EOF'
import json
s = json.load(open('results/route_b/clean/spec_clean.json'))
s['outdir'] = 'results/a0fix/route_b/clean2_small'
s['parts'] = 'results/a0fix/route_b/clean2_small/parts'
s['workers'] = 4
s['runs'] = [r for r in s['runs'] if r['name'] in ('learn_A', 'learn_B')]
for r in s['runs']:
    r['instances'] = ["apte", "xerox", "hp", "ami33", "ami49", "n10", "n30"]
json.dump(s, open('results/a0fix/route_b/clean2_small/spec_clean_small.json', 'w'), indent=1)
EOF
$PY scripts/run_route_b.py --spec results/a0fix/route_b/clean2_small/spec_clean_small.json 2>&1 | tail -4
echo "ALL BATCH3D DONE"
