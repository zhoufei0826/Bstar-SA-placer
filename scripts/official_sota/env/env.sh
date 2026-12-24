# Source this (inside WSL) to build / run the official tools.
# Created by the setup scripts in this directory; everything lives under
# $EDA_ROOT, nothing needs root.
export EDA_ROOT=${EDA_ROOT:-$HOME/eda_official}
_gw=$(ip route 2>/dev/null | awk '/default/{print $3}')
# nvcc 11.8 supports GCC <= 11: use the user-space g++-11, not the system g++-12/13
export PATH=$EDA_ROOT/env/bin:$EDA_ROOT/cuda118/bin:$EDA_ROOT/sysroot/usr/bin:$EDA_ROOT/gxx11/root/usr/bin:$PATH
# WSL interop appends the Windows PATH (/mnt/...).  No step of the flow needs a
# Windows executable, and CMake's find_library() (DREAMPlace probes ~3000
# Gurobi/CPLEX library names) turns every PATH entry ending in /bin into a
# search prefix; on the 9P mounts that alone costs minutes.  Drop them.
_mnt=$(printf '%s\n' "$PATH" | tr ':' '\n' | grep -c '^/mnt/')
export PATH=$(printf '%s\n' "$PATH" | tr ':' '\n' | grep -v '^/mnt/' | paste -sd:)
export LD_LIBRARY_PATH=$EDA_ROOT/sysroot/usr/lib/x86_64-linux-gnu:$EDA_ROOT/cuda118/lib:$EDA_ROOT/cairo_only/lib:${LD_LIBRARY_PATH:-}
export CUDA_HOME=$EDA_ROOT/cuda118
export CUDA_PATH=$CUDA_HOME
export BOOST_ROOT=$EDA_ROOT/sysroot/usr
export BOOST_INCLUDEDIR=$EDA_ROOT/sysroot/usr/include
export BOOST_LIBRARYDIR=$EDA_ROOT/sysroot/usr/lib/x86_64-linux-gnu
export TCL_LIBRARY=$EDA_ROOT/sysroot/usr/share/tcltk/tcl8.6
# bison looks for its m4sugar data files at the build-time /usr/share path
export BISON_PKGDATADIR=$EDA_ROOT/sysroot/usr/share/bison
# swig reports its build-time library path (CMake's FindSWIG uses it); point it
# at the sysroot copy or SWIG_DIR resolves to the non-existent system path
export SWIG_LIB=$EDA_ROOT/sysroot/usr/share/swig4.0
export CC=$EDA_ROOT/gxx11/root/usr/bin/gcc-11
export CXX=$EDA_ROOT/gxx11/root/usr/bin/g++-11
[ -n "$_gw" ] && export http_proxy=http://$_gw:7897 https_proxy=http://$_gw:7897
unset _gw _mnt
