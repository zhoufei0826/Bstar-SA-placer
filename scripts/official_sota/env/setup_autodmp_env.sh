#!/bin/bash
# Python dependencies of AutoDMP (tuner + vendored hpbandster), without a second
# copy of PyTorch: a venv that inherits the DREAMPlace env (setup_env.sh) plus a
# minimal conda-forge prefix that only provides pygmo (not on PyPI).
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/setup_autodmp_env.sh
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
CONDA=$HOME/miniconda3/bin/conda
VENV=$ROOT/env_admp
PYGMO=$ROOT/pygmo_env
if [ ! -x "$VENV/bin/python" ]; then
  "$ROOT/env/bin/python" -m venv --system-site-packages "$VENV"
fi
PIP="$VENV/bin/pip --no-cache-dir --retries 10 --timeout 60"
echo "numpy==1.26.4" > "$ROOT/constraints.txt"
for i in 1 2 3; do
  $PIP install -c "$ROOT/constraints.txt" "ConfigSpace==0.6.1" "statsmodels" "pyDOE2" "Pyro4" "netifaces" \
      "pandas<2.2" "scikit-learn<1.6" "xgboost<2.1" "shap<0.46" "matplotlib<3.10" 2>&1 | tail -2 && break
  # ConfigSpace pinned to 0.6.1: the 2023 tuner code predates ConfigSpace 1.x,
  # whose numpy-typed values break the vendored hpbandster's json logging and
  # Pyro4/serpent transport in both directions.
  sleep 5
done
if [ ! -d "$PYGMO/lib" ]; then
  for i in 1 2 3; do
    CONDA_PKGS_DIRS=$ROOT/conda_pkgs_tmp $CONDA create -y -p "$PYGMO" -c conda-forge "python=3.9" "pygmo" 2>&1 | tail -3 && break
    sleep 5
  done
  CONDA_PKGS_DIRS=$ROOT/conda_pkgs_tmp $CONDA clean -a -y >/dev/null 2>&1
  rm -rf "$ROOT/conda_pkgs_tmp"
fi
# The conda prefix must not go onto PYTHONPATH/LD_LIBRARY_PATH as a whole: its
# numpy 2.x and older libstdc++ shadow the ones torch and the DREAMPlace ops
# were built against.  Expose only the pygmo modules and those native libs of
# their dependency closure that the system does not provide.
ONLY=$ROOT/pygmo_only
rm -rf "$ONLY"
mkdir -p "$ONLY/lib"
SP=$(ls -d "$PYGMO"/lib/python3*/site-packages | head -1)
for p in "$SP"/pygmo*; do ln -s "$p" "$ONLY/$(basename "$p")"; done
n=0
for l in $(LD_LIBRARY_PATH="$PYGMO/lib" ldd "$SP"/pygmo/core*.so | awk '$3 ~ "^'"$PYGMO"'/"{print $3}' | sort -u); do
  son=$(objdump -p "$l" | awk '/SONAME/{print $2}')
  ldconfig -p | grep -q -F " ${son:-x} " || { ln -s "$l" "$ONLY/lib/$(basename "$l")"; n=$((n+1)); }
done
echo "pygmo_only: $(ls "$ONLY" | grep -c pygmo) module links, $n lib links"
cat > "$ROOT/bin/autodmp_env.sh" <<EOS
# source this (after env.sh) to run AutoDMP.  The install tree must precede the
# source tree: both contain a dreamplace/ package, but only the installed one
# has the compiled ops (*.so).  \$AUTODMP_SRC stays on the path for the
# "tuner.*" imports of the tuner scripts.  env_admp/bin comes first so that a
# bare "python" is the tuner venv (Pyro4/ConfigSpace); it inherits the
# DREAMPlace env's torch and the compiled ops via --system-site-packages.
export EDA_ROOT=\${EDA_ROOT:-\$HOME/eda_official}
export AUTODMP_SRC=\$EDA_ROOT/src/AutoDMP
export AUTODMP_INSTALL=\$EDA_ROOT/install/AutoDMP
export PATH=\$EDA_ROOT/env_admp/bin:\$PATH
export PYTHONPATH=\$EDA_ROOT/pygmo_only:\$AUTODMP_INSTALL:\$AUTODMP_SRC:\$AUTODMP_SRC/tuner:\${PYTHONPATH:-}
export LD_LIBRARY_PATH=\$EDA_ROOT/pygmo_only/lib:\$LD_LIBRARY_PATH
EOS
source "$ROOT/bin/autodmp_env.sh"
"$VENV/bin/python" - <<'PY'
import importlib
for m in ["torch", "numpy", "ConfigSpace", "statsmodels", "pyDOE2", "Pyro4", "netifaces", "pandas",
          "sklearn", "xgboost", "shap", "pygmo"]:
    try:
        mod = importlib.import_module(m)
        print("%-12s OK %s" % (m, getattr(mod, "__version__", "")))
    except Exception as ex:
        print("%-12s FAIL %s: %s" % (m, type(ex).__name__, str(ex)[:120]))
from pygmo import hypervolume
print("pygmo hypervolume:", hypervolume([[1.0, 1.0], [2.0, 0.5]]).refpoint(2.0))
PY
du -sh "$VENV" "$PYGMO" 2>/dev/null
echo "AUTODMP_ENV_DONE"
