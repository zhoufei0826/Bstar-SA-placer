#!/bin/bash
# Fetch the official prebuilt OpenROAD binary without root.
#
# The RePlAce README says the supported way to run RePlAce is the integrated
# OpenROAD app (`global_placement`), with the standalone tree kept as legacy
# code.  OpenROAD's own releases moved to https://vaultlink.precisioninno.com/
# in 2026; the newest release that is still downloadable without an account is
# the GitHub release of Precision-Innovations/OpenROAD (Dec 2024):
#   openroad_2.0-17598-ga008522d8_amd64-ubuntu-22.04.deb
# The .deb is extracted into $EDA_ROOT/openroad and the runtime libraries that
# Ubuntu 24.04 does not have (Qt 5.15, libpython3.10, tclreadline) come from a
# conda-forge prefix.
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/get_openroad.sh
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
CONDA=$HOME/miniconda3/bin/conda
VER=2.0-17598-ga008522d8
DEB=openroad_${VER}_amd64-ubuntu-22.04.deb
URL=https://github.com/Precision-Innovations/OpenROAD/releases/download/2024-12-14/$DEB
OR=$ROOT/openroad
mkdir -p "$OR" "$ROOT/dl"
if [ ! -x "$OR/usr/bin/openroad" ]; then
  [ -f "$ROOT/dl/$DEB" ] || curl -s -L -m 1800 --retry 5 -o "$ROOT/dl/$DEB" "$URL" || { echo "download failed"; exit 1; }
  dpkg-deb -x "$ROOT/dl/$DEB" "$OR"
fi
echo "== openroad $VER: $(ls -la "$OR/usr/bin/openroad" | awk '{print $5}') bytes"
# runtime libraries missing on the host
if [ ! -x "$ROOT/openroad_env/bin/python" ]; then
  $CONDA create -y -p "$ROOT/openroad_env" -c conda-forge "python=3.10" "qt-main=5.15" 2>&1 | tail -3
fi
ORLIB="$ROOT/openroad_env/lib"
find "$OR/opt" -name 'libortools*.so*' | head -3
cat > "$ROOT/bin/openroad_env.sh" <<EOS
# source this to run the prebuilt OpenROAD ($VER)
export OPENROAD=\$EDA_ROOT/openroad/usr/bin/openroad
export PATH=\$EDA_ROOT/openroad/usr/bin:\$PATH
export OR_ENV_LIB=\$EDA_ROOT/openroad_env/lib
export LD_LIBRARY_PATH=\$OR_ENV_LIB:\$(dirname \$(find \$EDA_ROOT/openroad/opt -name 'libortools.so*' | head -1)):\$EDA_ROOT/sysroot/usr/lib/x86_64-linux-gnu:\$LD_LIBRARY_PATH
export TCL_LIBRARY=\$EDA_ROOT/sysroot/usr/share/tcl8.6
EOS
source "$ROOT/bin/openroad_env.sh"
echo "== unresolved libraries:"
ldd "$OPENROAD" | grep 'not found' || echo "   none"
"$OPENROAD" -version 2>&1 | head -2
"$OPENROAD" -no_init -exit <<'TCL' 2>&1 | tail -8
puts "tcl=[info patchlevel] threads=[info exists tcl_version]"
puts "has global_placement=[namespace exists ::global_placement]"
namespace exists ::global_placement
TCL
