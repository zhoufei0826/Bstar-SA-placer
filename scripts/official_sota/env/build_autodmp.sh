#!/bin/bash
# Build the official AutoDMP (https://github.com/NVlabs/AutoDMP) -- a DREAMPlace
# fork (commit b8f87ee of limbo018/DREAMPlace) plus the BOHB tuner -- in the
# same user-space WSL environment as DREAMPlace.  No root is used.
#
#   source ~/eda_official/bin/env.sh
#   bash scripts/official_sota/env/build_autodmp.sh
#
# Record the commit before building:  git -C $EDA_ROOT/src/AutoDMP rev-parse HEAD
set -uo pipefail
ROOT=${EDA_ROOT:-$HOME/eda_official}
source "$ROOT/bin/env.sh"
SRC=$ROOT/src/AutoDMP
BUILD=$ROOT/build/AutoDMP
INST=$ROOT/install/AutoDMP
CUDA_ARCH=${CUDA_ARCH:-8.9}
JOBS=${JOBS:-20}
mkdir -p "$BUILD" "$INST"
cd "$BUILD" || exit 1
# The fork's ops/utility/src/torch.h still tests torch version macros under
# their pre-1.0 names (TORCH_MAJOR_VERSION, undefined in torch 2.x -> every
# branch falls through to the torch<=0.4 code: TENSOR.data<TYPE>() and no
# AT_PRIVATE_CASE_TYPE), so nothing compiles against torch 2.0.1.  DREAMPlace
# master ships the updated compatibility header with the same macro names --
# copy it over (diff is 37 lines; strictly a superset of the fork's file).
GUARD="$SRC/dreamplace/ops/utility/src/torch.h"
MASTER_TORCH_H="${MASTER_TORCH_H:-$ROOT/src/DREAMPlace/dreamplace/ops/utility/src/torch.h}"
if [ -f "$MASTER_TORCH_H" ] && ! grep -q 'TORCH_VERSION_MAJOR' "$GUARD"; then
  cp "$GUARD" "$GUARD.fork-orig"
  cp "$MASTER_TORCH_H" "$GUARD"
  echo "== patched $GUARD with the DREAMPlace master compatibility header"
fi
# torch/version.h must be included before the version-macro guards: some ops
# (pin_pos.cpp) include torch.h as their first torch header, so the
# TORCH_VERSION_* macros would otherwise be undefined and the whole file
# (incl. the DREAMPLACE_TENSOR_DATA_PTR macro) silently skipped.
grep -q 'include <torch/version.h>' "$GUARD" || \
  sed -i 's|^#define _DREAMPLACE_UTILITY_TORCH_H$|#define _DREAMPLACE_UTILITY_TORCH_H\n#include <torch/version.h>|' "$GUARD"
# CUDA 11.8's bundled CUB requires CUB_NS_QUALIFIER when CUB_NS_PREFIX/POSTFIX
# are defined (DREAMPlace master added exactly that line).
CUBH="$SRC/dreamplace/ops/utility/src/utils_cub.cuh"
grep -q 'CUB_NS_QUALIFIER' "$CUBH" || \
  sed -i 's|^#define CUB_NS_POSTFIX }$|#define CUB_NS_POSTFIX }\n#define CUB_NS_QUALIFIER DREAMPLACE_NAMESPACE::cub|' "$CUBH"
# the fork's cuda branch of independent_set_matching never links libcurand
# (master: EXTRA_LINK_LIBRARIES ${LINK_LIBS} ${CUDA_curand_LIBRARY}); with
# torch 2.x the symbol is no longer pulled in indirectly -> ImportError
ISML="$SRC/dreamplace/ops/independent_set_matching/CMakeLists.txt"
grep -q 'CUDA_curand_LIBRARY' "$ISML" || \
  sed -i '54s/${LINK_LIBS}$/${LINK_LIBS} ${CUDA_curand_LIBRARY}/' "$ISML"
# torch 2.0.1's multi-tensor Adam/SGD hits a known bug with multiple param
# groups (torch._foreach_addcdiv_ rejects a python list of scalars); the fork
# creates per-fence-region groups, so force the single-tensor path
# (mathematically identical updates).
NLP="$SRC/dreamplace/NonLinearPlace.py"
grep -q 'foreach=False' "$NLP" || \
  sed -i 's/torch\.optim\.Adam(self\.parameters(), lr=0)/torch.optim.Adam(self.parameters(), lr=0, foreach=False)/; s/torch\.optim\.SGD(self\.parameters(), lr=0)/torch.optim.SGD(self.parameters(), lr=0, foreach=False)/; s/self\.parameters(), lr=0, momentum=0\.9, nesterov=False/self.parameters(), lr=0, momentum=0.9, nesterov=False, foreach=False/; s/self\.parameters(), lr=0, momentum=0\.9, nesterov=True/self.parameters(), lr=0, momentum=0.9, nesterov=True, foreach=False/' "$NLP"
# the fork comments out the plot_flag gate on the final plot call (upstream
# master keeps it gated); with DRAWPLACE disabled the plot op then exits the
# process silently and the finished placement is discarded
python3 - "$NLP" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
bad = "        # if params.plot_flag:\n        self.plot(params, placedb, iteration, cur_pos)"
good = "        if params.plot_flag:\n            self.plot(params, placedb, iteration, cur_pos)"
if bad in s:
    open(p, "w").write(s.replace(bad, good))
    print("ungated final plot call fixed")
# the divergence branch of __call__ plots unconditionally; the plot op's
# no-CImg fallback terminates the process silently (rc=0, nothing written),
# so the divergence would never be reported -- gate it like the other sites
bad2 = '            self.plot(params, placedb, 9999, self.pos[0].data.clone().cpu().numpy())\n            return float("inf"), float("inf"), processed_metrics'
good2 = '            if params.plot_flag:\n                self.plot(params, placedb, 9999, self.pos[0].data.clone().cpu().numpy())\n            return float("inf"), float("inf"), processed_metrics'
if bad2 in s:
    open(p, "w").write(s.replace(bad2, good2))
    print("divergence-branch plot gated")
PY
# ConfigSpace >= 1.2 returns numpy scalars for integer categoricals; the
# vendored hpbandster's result logger cannot json-serialise them -> teach its
# json.dumps a numpy-aware default (idempotent).
HB="$SRC/hpbandster/core/result.py"
grep -q '_np_json_default' "$HB" || python3 - "$HB" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
s = s.replace("import json",
              "import json\n\n\ndef _np_json_default(o):\n"
              "    return o.item() if hasattr(o, 'item') else str(o)\n", 1)
s = s.replace("json.dumps([config_id, config, config_info])",
              "json.dumps([config_id, config, config_info], default=_np_json_default)")
s = s.replace("json.dumps([job.id, job.kwargs['config'], {}])",
              "json.dumps([job.id, job.kwargs['config'], {}], default=_np_json_default)")
s = s.replace("json.dumps([job.id, job.kwargs['budget'], job.timestamps, job.result, job.exception])",
              "json.dumps([job.id, job.kwargs['budget'], job.timestamps, job.result, job.exception], default=_np_json_default)")
open(p, "w").write(s)
print("hpbandster result.py patched")
PY
# Pyro4/serpent cannot serialise numpy/torch scalars either: normalise the
# config at the point it enters an iteration (covers the result logger and
# the master->worker dispatch) and the engine result the worker returns.
BI="$SRC/hpbandster/core/base_iteration.py"
grep -q "config = {k: (v.item()" "$BI" || python3 - "$BI" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
anchor = "            config, config_info = self.config_sampler(self.budgets[self.stage])"
s = s.replace(anchor, anchor + "\n\n            config = {k: (v.item() if hasattr(v, 'item') else v) for k, v in config.items()}", 1)
open(p, "w").write(s)
print("base_iteration config normalisation added")
PY
TW="$SRC/tuner/tuner_worker.py"
grep -q "result = {k: (v.item()" "$TW" || python3 - "$TW" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
anchor = "        result = self.placer.run()"
s = s.replace(anchor, anchor + "\n        result = {k: (v.item() if hasattr(v, 'item') else v) for k, v in result.items()}", 1)
open(p, "w").write(s)
print("worker result normalisation added")
PY
# Pyro4 dispatch: normalise every job.kwargs value at the dispatch boundary
# (ConfigSpace Configurations -> dicts, numpy scalars -> natives, primitives
# as-is, anything odd repr'd) -- the vendored file is tab-indented
DP="$SRC/hpbandster/core/dispatcher.py"
grep -q "_nat_serialise" "$DP" || python3 - "$DP" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
helper = ("def _nat_serialise(x):\n"
          "    if x is None or isinstance(x, (str, int, float, bool)):\n"
          "        return x\n"
          "    if hasattr(x, 'item'):\n"
          "        return x.item()\n"
          "    if isinstance(x, dict):\n"
          "        return {k: _nat_serialise(v) for k, v in x.items()}\n"
          "    if isinstance(x, (list, tuple, set)):\n"
          "        return type(x)(_nat_serialise(v) for v in x)\n"
          "    if hasattr(x, 'get_dictionary'):\n"
          "        return _nat_serialise(x.get_dictionary())\n"
          "    return repr(x)\n\n\n")
anchor = "\tdef job_runner(self):"
assert anchor in s
s = s.replace(anchor, helper + anchor, 1)
call = "worker.proxy.start_computation(self, job.id, **job.kwargs)"
assert call in s
s = s.replace(call, "\t\t\tjob.kwargs = {k: _nat_serialise(v) for k, v in job.kwargs.items()}\n" + call, 1)
open(p, "w").write(s)
print("dispatcher normalisation added")
PY
# ConfigSpace 0.6.1's Configuration.__eq__ does not accept a plain dict, but
# the dispatched config arrives back as one -> compare dictionaries in the
# sanity check (the vendored file is tab-indented)
BI2="$SRC/hpbandster/core/base_iteration.py"
grep -q "_a = d.config.get_dictionary()" "$BI2" || python3 - "$BI2" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = "\t\t\tassert d.config == config, 'Configurations differ!'"
new = ("\t\t\t_a = d.config.get_dictionary() if hasattr(d.config, 'get_dictionary') else d.config\n"
       "\t\t\t_b = config.get_dictionary() if hasattr(config, 'get_dictionary') else config\n"
       "\t\t\tassert _a == _b, 'Configurations differ!'")
assert old in s
s = s.replace(old, new, 1)
open(p, "w").write(s)
print("config comparison fixed")
PY
# update_cfg coerces fields with type(cur)(v); with ConfigSpace 0.6.x +
# Pyro4 the values arrive as strings, and int("0.22...") raises -- coerce
# through float first (the official-era np.float64 path truncated too)
grep -q "except ValueError:" "$TW" || python3 - "$TW" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = ("        if p in my_fields:\n"
       "            setattr(self, p, type(getattr(self, p))(v))\n"
       "        elif \"GP_\" in p:\n"
       "            p = p.replace(\"GP_\", \"\")\n"
       "            gp = self.global_place_stages[0]\n"
       "            if p in gp:\n"
       "                gp[p] = type(gp[p])(v)")
new = ("        if p in my_fields:\n"
       "            cur = getattr(self, p)\n"
       "            try:\n"
       "                setattr(self, p, type(cur)(v))\n"
       "            except ValueError:\n"
       "                setattr(self, p, type(cur)(float(v)))\n"
       "        elif \"GP_\" in p:\n"
       "            p = p.replace(\"GP_\", \"\")\n"
       "            gp = self.global_place_stages[0]\n"
       "            if p in gp:\n"
       "                try:\n"
       "                    gp[p] = type(gp[p])(v)\n"
       "                except ValueError:\n"
       "                    gp[p] = type(gp[p])(float(v))")
assert old in s
s = s.replace(old, new, 1)
open(p, "w").write(s)
print("update_cfg coercion added")
PY
echo "== source $(git -C "$SRC" rev-parse HEAD) ($(git -C "$SRC" log -1 --format=%cI))"
echo "== g++ $($CXX --version | head -1)"
echo "== nvcc $($CUDA_HOME/bin/nvcc --version | grep release)"
echo "== torch $($ROOT/env/bin/python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))')"
if [ ! -f Makefile ] || [ ! -f .configured ] || [ "${RECONFIGURE:-0}" = 1 ]; then
  rm -rf CMakeCache.txt CMakeFiles Makefile cmake_install.cmake .configured
  # same notes as build_dreamplace.sh: keep ALGORITHMS / SOLVERS at their
  # defaults (LEMON is needed by the legalization ops), typed FLEX_INCLUDE_DIR
  # this fork never links libcurand (master adds ${CUDA_curand_LIBRARY}
  # to independent_set_matching); with torch 2.x the symbol is no longer
  # pulled in indirectly, so link it via the linker flags
  cmake "$SRC" -DCMAKE_INSTALL_PREFIX="$INST" -DPython_EXECUTABLE:FILEPATH="$ROOT/env/bin/python" \
        -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_ABI="${CXX_ABI:-0}" \
        -DCUDA_ARCH_LIST="$CUDA_ARCH" \
        -DFLEX_INCLUDE_DIR:PATH="$ROOT/sysroot/usr/include" \
        -DCUDA_HOST_COMPILER:FILEPATH="$CC" \
        -DCMAKE_SHARED_LINKER_FLAGS="-L$CUDA_HOME/lib -lcurand" \
        -DCMAKE_MODULE_LINKER_FLAGS="-L$CUDA_HOME/lib -lcurand" \
        > cmake.log 2>&1
  rc=$?
  grep -E 'CUDA|Torch|TORCH|Boost|BISON|FLEX|CMake Error|Configuring|Generating|compiler' cmake.log | head -40
  # FindCUDA only passes -ccbin when CUDA_HOST_COMPILER is set (see build_dreamplace.sh)
  grep -q '^CUDA_HOST_COMPILER:FILEPATH=.*gcc-11$' CMakeCache.txt || { echo "CUDA_HOST_COMPILER not recorded"; exit 1; }
  if [ $rc -ne 0 ] || grep -q 'CMake Error\|Generate step failed' cmake.log; then
    echo "CMAKE FAILED rc=$rc"; tail -40 cmake.log; exit 1
  fi
  touch .configured
fi
make -j"$JOBS" > make.log 2>&1
rc=$?
grep -E ' error:|Error [0-9]|undefined reference' make.log | head -40
if [ $rc -ne 0 ]; then echo "MAKE FAILED rc=$rc"; exit 1; fi
make install > install.log 2>&1 || { echo "INSTALL FAILED"; tail -20 install.log; exit 1; }
echo "== extension modules: $(find "$INST/dreamplace/ops" -name '*_cpp*.so' | wc -l), install size: $(du -sh "$INST" | cut -f1)"
echo "AUTODMP_BUILD_OK"
