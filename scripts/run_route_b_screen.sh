#!/usr/bin/env bash
# Route B screen: n100/n200/n300 x seeds, compare static_swap vs ranker variants.
set -euo pipefail
cd "$(dirname "$0")/.."
SEEDS="${1:-1-4}"
INSTS="${2:-n100,n200,n300}"
OUTDIR="${3:-results/route_b/screen}"
WORKERS="${WORKERS:-16}"
mkdir -p "$OUTDIR" results/route_b/parts
BASE="--probs 0.20,0.60,0.20 --post-frac 0.4 --post-mode 1 --post-swap-frac 1.0 --post-components full"
MODEL="results/route_b/ranker_model.txt"
RANK="--ranker-families 1 --ranker-top-frac 0.1 --ranker-refresh-min 500"

run() {
  local name="$1" extra="$2"
  echo ">> $name"
  python3 scripts/run_variant.py --name "$name" --algo static \
    --extra "$extra" --seeds "$SEEDS" --instances "$INSTS" \
    --out "$OUTDIR/$name.csv" --workers "$WORKERS" \
    --parts "results/route_b/parts" | tail -1
}

run static_swap "$BASE"
run random "$BASE --post-ranker random $RANK"
run guided "$BASE --post-ranker guided $RANK"
run learn "$BASE --post-ranker learn --ranker-model $MODEL $RANK"
run online "$BASE --post-ranker online --ranker-lr 0.05 $RANK"
