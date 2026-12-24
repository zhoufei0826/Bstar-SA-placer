#!/bin/bash
# Python + native dependency for DREAMPlace's plotting module, which imports
# ``cairocffi`` unconditionally even when ``plot_flag = 0``.  No libcairo
# exists outside the conda qt environment installed for OpenROAD, so the
# cairo-specific libs of its dependency closure are symlinked into
# $EDA_ROOT/cairo_only/lib (generic runtime libs such as libstdc++ are left to
# the system; env.sh puts cairo_only/lib on LD_LIBRARY_PATH).
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/setup_cairo.sh
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
pip install --no-cache-dir --retries 5 --timeout 60 cairocffi 2>&1 | tail -2
O=$ROOT/openroad_env/lib
C=$ROOT/cairo_only/lib
rm -rf "$ROOT/cairo_only"; mkdir -p "$C"
skip='libstdc++|libgcc_s|libm\.so|libc\.so|libpthread|libdl\.so|librt\.so|ld-linux|libz\.so'
for l in $(ldd "$O/libcairo.so.2" | awk '$3 ~ /^\//{print $3}' | sort -u); do
  b=$(basename "$l")
  echo "$b" | grep -qE "$skip" && continue
  ln -sfn "$l" "$C/$b"
done
echo "cairo_only: $(ls "$C" | wc -l) libs"
python -c "import cairocffi; print('cairocffi OK', cairocffi.__version__)"
echo "CAIRO_SETUP_DONE"
