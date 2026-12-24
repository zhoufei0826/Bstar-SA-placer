#!/bin/bash
# Build the official DREAMPlace (https://github.com/limbo018/DREAMPlace) in the
# user-space WSL environment created by setup_env.sh.  No root is used.
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/build_dreamplace.sh
#
# Record the commit before building:  git -C $EDA_ROOT/src/DREAMPlace rev-parse HEAD
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
SRC=$ROOT/src/DREAMPlace
BUILD=$ROOT/build/DREAMPlace
INST=$ROOT/install/DREAMPlace
CUDA_ARCH=${CUDA_ARCH:-8.9}
JOBS=${JOBS:-20}
mkdir -p "$BUILD" "$INST"
cd "$BUILD" || exit 1
echo "== source $(git -C "$SRC" rev-parse HEAD) ($(git -C "$SRC" log -1 --format=%cI))"
echo "== g++ $(g++ --version | head -1)"
echo "== nvcc $($CUDA_HOME/bin/nvcc --version | grep release)"
echo "== cmake $(cmake --version | head -1)"
echo "== torch $($ROOT/env/bin/python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))')"
if [ ! -f Makefile ] || [ ! -f .configured ] || [ "${RECONFIGURE:-0}" = 1 ]; then
  # never keep generated files of a failed configure (make would re-run cmake
  # without the flags below and pick whatever python comes first in PATH)
  rm -rf CMakeCache.txt CMakeFiles Makefile cmake_install.cmake .configured
  # Keep the upstream defaults for ALGORITHMS / SOLVERS: although this build
  # has no Gurobi/CPLEX/lpSolve, switching them off also skips the LEMON
  # subdirectory, and the legalization / detailed-placement ops include its
  # headers unconditionally (lemon/config.h: No such file).  The slow part of
  # the solver probes -- thousands of find_library() names over PATH-derived
  # prefixes -- is avoided by env.sh dropping the /mnt entries from PATH.
  # FLEX_INCLUDE_DIR must carry the :PATH type, otherwise find_path ignores it.
  cmake "$SRC" -DCMAKE_INSTALL_PREFIX="$INST" -DPython_EXECUTABLE:FILEPATH="$ROOT/env/bin/python" \
        -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_ABI="${CXX_ABI:-0}" \
        -DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCH" \
        -DFLEX_INCLUDE_DIR:PATH="$ROOT/sysroot/usr/include" \
        -DCUDA_HOST_COMPILER:FILEPATH="$CC" > cmake.log 2>&1
  rc=$?
  grep -E 'CUDA|Torch|TORCH|Boost|BISON|FLEX|HeteroSTA|CMake Error|Configuring|Generating|compiler' cmake.log | head -40
  # FindCUDA only passes -ccbin when CUDA_HOST_COMPILER is set; otherwise nvcc
  # takes whatever "gcc" comes first in PATH (13.3 here, rejected by CUDA 11.8).
  grep -q '^CUDA_HOST_COMPILER:FILEPATH=.*gcc-11$' CMakeCache.txt || { echo "CUDA_HOST_COMPILER not recorded"; exit 1; }
  if [ $rc -ne 0 ] || grep -q 'CMake Error\|Generate step failed' cmake.log; then
    echo "CMAKE FAILED rc=$rc"; tail -40 cmake.log; exit 1
  fi
  touch .configured
fi
make -j"$JOBS" > make.log 2>&1
rc=$?
grep -E 'error|Error' make.log | grep -v 'Werror' | head -40
if [ $rc -ne 0 ]; then echo "MAKE FAILED rc=$rc"; grep -n -B3 -A8 -E ' error|Error ' make.log | tail -60; exit 1; fi
make install > install.log 2>&1 || { echo "INSTALL FAILED"; tail -20 install.log; exit 1; }
echo "== built ops: $(ls "$INST/dreamplace/ops" | wc -l) op dirs"
find "$INST/dreamplace/ops" -name '*_cpp*.so' | wc -l | xargs echo "== extension modules:"
echo "== install size: $(du -sh "$INST" | cut -f1)"
echo "DREAMPLACE_BUILD_OK"
