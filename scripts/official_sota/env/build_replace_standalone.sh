#!/bin/bash
# Build the standalone legacy RePlAce binary
# (https://github.com/The-OpenROAD-Project/RePlAce, branch "standalone").
# The README of the RePlAce repository points OpenROAD users to the integrated
# `global_placement` command (see get_openroad.sh); this script builds the
# standalone reference implementation instead.
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/build_replace_standalone.sh
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
SRC=$ROOT/src/RePlAce-standalone
BUILD=$ROOT/build/RePlAce
SYS=$ROOT/sysroot/usr
JOBS=${JOBS:-20}
mkdir -p "$BUILD"
cd "$BUILD" || exit 1
# Ubuntu ships jconfig.h in the multiarch include dir; jpeglib.h includes it
# unqualified, so mirror it next to jpeglib.h
[ -f "$SYS/include/jconfig.h" ] || cp "$SYS/include/x86_64-linux-gnu/jconfig.h" "$SYS/include/jconfig.h"
echo "== source $(git -C "$SRC" rev-parse HEAD) ($(git -C "$SRC" log -1 --format=%cI)) branch standalone"
if [ ! -f Makefile ] || [ "${RECONFIGURE:-0}" = 1 ]; then
  # every dependency lives in the sysroot, which is not in CMake's default
  # search prefixes, so each REQUIRED find_package gets its path preset
  cmake "$SRC" -DCMAKE_BUILD_TYPE=RELEASE \
        -DTCL_INCLUDE_PATH="$SYS/include/tcl8.6" \
        -DTCL_LIBRARY="$SYS/lib/x86_64-linux-gnu/libtcl8.6.so" \
        -DTCL_TCLSH="$SYS/bin/tclsh8.6" \
        -DTCL_LIB="$SYS/lib/x86_64-linux-gnu/libtcl8.6.so" \
        -DTCL_HEADER="$SYS/include/tcl8.6/tcl.h" \
        -DZLIB_INCLUDE_DIR="$SYS/include" \
        -DZLIB_LIBRARY="$SYS/lib/x86_64-linux-gnu/libz.so" \
        -DX11_X11_INCLUDE_PATH="$SYS/include" \
        -DX11_X11_LIB="$SYS/lib/x86_64-linux-gnu/libX11.so" \
        -DJPEG_INCLUDE_DIR="$SYS/include;$SYS/include/x86_64-linux-gnu" \
        -DJPEG_LIBRARY="$SYS/lib/x86_64-linux-gnu/libjpeg.so" \
        -DBOOST_ROOT="$SYS" \
        -DBOOST_INCLUDEDIR="$SYS/include" \
        -DBOOST_LIBRARYDIR="$SYS/lib/x86_64-linux-gnu" \
        -DCMAKE_CXX_FLAGS="-include limits" \
        > cmake.log 2>&1
  # (-include limits: the 2020 sources rely on transitive includes that
  # libstdc++ 11 no longer provides, std::numeric_limits in bin.cpp)
  rc=$?
  grep -E 'Found|error|Error|Configuring|Generating' cmake.log | head -40
  [ $rc -eq 0 ] || { echo "CMAKE FAILED rc=$rc"; tail -30 cmake.log; exit 1; }
fi
make -j"$JOBS" > make.log 2>&1
rc=$?
if [ $rc -ne 0 ]; then
  echo "MAKE FAILED rc=$rc"
  grep -n -E ' error:|Error [0-9]|undefined reference' make.log | head -40
  exit 1
fi
ls -la "$BUILD/replace" && echo "REPLACE_STANDALONE_BUILD_OK"
