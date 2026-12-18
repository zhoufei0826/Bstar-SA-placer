#!/usr/bin/env bash
# Build with the system g++ (C++17).  Equivalent to build.bat / make.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p bin
CXX="${CXX:-g++}"
FLAGS="-O2 -std=c++17 -Wall -Wextra -Iinclude -static-libgcc -static-libstdc++"
CORE="src/instance.cpp src/btree.cpp src/cost.cpp src/sa.cpp src/ranker.cpp src/parquet_sa.cpp src/sp_sa.cpp"
echo "[1/2] building bin/floorplan.exe"
$CXX $FLAGS $CORE src/main.cpp -o bin/floorplan.exe
echo "[2/2] building bin/test_floorplan.exe"
$CXX $FLAGS $CORE tests/test_floorplan.cpp -o bin/test_floorplan.exe
echo "done."
