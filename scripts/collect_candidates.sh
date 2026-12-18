#!/usr/bin/env bash
# Collect candidate feature/label logs for training the offline ranker.
# Usage: collect_candidates.sh OUT_DIR [SEEDS...]
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-results/route_b/logs}"
shift || true
SEEDS=("$@")
if [ ${#SEEDS[@]} -eq 0 ]; then SEEDS=(1 2 3); fi
mkdir -p "$OUT"
BIN=./bin/floorplan.exe
CFG=config/default.conf
PROBS="0.20,0.60,0.20"
INSTS=(
  "apte data/mcnc/apte.block"
  "xerox data/mcnc/xerox.block"
  "hp data/mcnc/hp.block"
  "ami33 data/mcnc/ami33.block"
  "ami49 data/mcnc/ami49.block"
  "n10 data/gsrc/n10.hardblocks"
  "n30 data/gsrc/n30.hardblocks"
  "n50 data/gsrc/n50.hardblocks"
  "n100 data/gsrc/n100.hardblocks"
)
JOBS=()
for spec in "${INSTS[@]}"; do
  read -r name path <<< "$spec"
  for seed in "${SEEDS[@]}"; do
    log="$OUT/${name}_s${seed}.csv"
    rm -f "$log"
    (
      "$BIN" --instance "$path" --name "$name" --algo static --seed "$seed" \
        --config "$CFG" --probs "$PROBS" --post-frac 0.4 --post-mode 1 \
        --post-swap-frac 1.0 --post-components full \
        --log-candidates "$log" --log-max 100000 --log-families 7 \
        --check --quiet
    ) &
    JOBS+=($!)
    if [ ${#JOBS[@]} -ge 10 ]; then
      wait "${JOBS[0]}"
      JOBS=("${JOBS[@]:1}")
    fi
  done
done
for j in "${JOBS[@]}"; do wait "$j"; done
echo "done: $(ls "$OUT"/*.csv | wc -l) logs in $OUT"
