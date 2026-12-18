#!/usr/bin/env bash
# Collect diagnostic candidate logs for arbitrary instances/seeds.
# Usage: collect_diag.sh OUT_DIR "n200:n200.hardblocks n300:n300.hardblocks" "1 2"
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-results/route_b/logs_test}"
SPEC="${2:-n200:data/gsrc/n200.hardblocks n300:data/gsrc/n300.hardblocks}"
SEEDS="${3:-1 2}"
mkdir -p "$OUT"
PIDS=()
for item in $SPEC; do
  name="${item%%:*}"
  path="${item#*:}"
  for seed in $SEEDS; do
    log="$OUT/${name}_s${seed}.csv"
    rm -f "$log"
    ./bin/floorplan.exe --instance "$path" --name "$name" --algo static --seed "$seed" \
      --config config/default.conf --probs 0.20,0.60,0.20 \
      --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full \
      --log-candidates "$log" --log-max 100000 --log-families 7 --check --quiet &
    PIDS+=($!)
  done
done
for p in "${PIDS[@]}"; do wait "$p"; done
echo "done: $(ls "$OUT"/*.csv | wc -l) logs"
