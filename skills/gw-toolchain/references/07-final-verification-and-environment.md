# gw-toolchain: final verification and environment

The final comprehensive verification, the server-specific adjustments and the environment variables.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

## Final Comprehensive Verification

After all installations are complete, run this comprehensive verification:

```bash
echo "=========================================="
echo "  DFT Stack Installation Final Report"
echo "=========================================="
echo ""

# OneAPI
echo "1. OneAPI (Intel Compilers)"
source /opt/intel/oneapi/setvars.sh > /dev/null 2>&1
if command -v icpx >/dev/null 2>&1; then
    echo "   ✓ Intel C++ (icpx): $(icpx --version | head -n 1)"
else
    echo "   ✗ Intel C++ (icpx): NOT FOUND"
fi
if command -v ifx >/dev/null 2>&1; then
    echo "   ✓ Intel Fortran (ifx): $(ifx --version | head -n 1)"
else
    echo "   ✗ Intel Fortran (ifx): NOT FOUND"
fi
echo ""

# GCC
echo "2. GCC (Custom Build)"
export GCC_HOME=$HOME/software/gcc-14.1.0
if [ -f "$GCC_HOME/bin/gcc" ]; then
    echo "   ✓ GCC: $($GCC_HOME/bin/gcc --version | head -n 1)"
else
    echo "   ✗ GCC: NOT FOUND"
fi
echo ""

# Python Environment
echo "3. Python Environment"
if [ -f "$HOME/venv/bin/python" ]; then
    source ~/venv/bin/activate
    echo "   ✓ Python: $(python --version)"
    echo "   ✓ NumPy: $(python -c 'import numpy; print(numpy.__version__)' 2>/dev/null || echo 'N/A')"
    echo "   ✓ SciPy: $(python -c 'import scipy; print(scipy.__version__)' 2>/dev/null || echo 'N/A')"
    echo "   ✓ mpi4py: $(python -c 'import mpi4py; print(mpi4py.__version__)' 2>/dev/null || echo 'N/A')"
else
    echo "   ✗ Python venv: NOT FOUND"
fi
echo ""

# ELPA
echo "4. ELPA"
if [ -d "$HOME/software/elpa-build" ]; then
    echo "   ✓ ELPA installed at $HOME/software/elpa-build"
    if [ -L "$HOME/software/elpa-build/include/elpa" ]; then
        echo "   ✓ ELPA symlink exists"
    else
        echo "   ✗ ELPA symlink missing"
    fi
else
    echo "   ✗ ELPA: NOT FOUND"
fi
echo ""

# LibXC
echo "5. LibXC"
if [ -f "$HOME/software/libxc-6.2.2/share/cmake/Libxc/LibxcConfig.cmake" ]; then
    echo "   ✓ LibXC installed (CMake config found)"
else
    echo "   ✗ LibXC CMake config: NOT FOUND"
fi
echo ""

# LibRPA
echo "6. LibRPA"
if [ -d "$HOME/LibRPA/build_test" ]; then
    echo "   ✓ LibRPA build exists"
    if find $HOME/LibRPA/build_test/bin -type f -executable | grep -q .; then
        echo "   ✓ LibRPA executables found"
    else
        echo "   ✗ LibRPA executables: NOT FOUND"
    fi
else
    echo "   ✗ LibRPA: NOT FOUND"
fi
echo ""

# FHI-aims
echo "7. FHI-aims"
if [ -d "$HOME/FHI-aims" ]; then
    echo "   ✓ FHI-aims directory exists"
    if find $HOME/FHI-aims/build_test -type f -executable | grep -q .; then
        echo "   ✓ FHI-aims executables found"
    else
        echo "   ⚠ FHI-aims executables: Check build status"
    fi
else
    echo "   ✗ FHI-aims: NOT FOUND (requires license)"
fi
echo ""

# PYATB
echo "8. PYATB"
if python -c "import pyatb" 2>/dev/null; then
    echo "   ✓ PYATB installed: $(python -c 'import pyatb; print(pyatb.__version__)' 2>/dev/null || echo 'N/A')"
else
    echo "   ✗ PYATB: NOT INSTALLED"
fi
echo ""

# ABACUS
echo "9. ABACUS"
if [ -f "$HOME/abacus-develop/build_test/abacus" ]; then
    echo "   ✓ ABACUS executable exists"
    $HOME/abacus-develop/build_test/abacus --version 2>/dev/null | head -n 1 || echo "   (version info not available)"
elif command -v abacus >/dev/null 2>&1; then
    echo "   ✓ ABACUS in PATH: $(which abacus)"
else
    echo "   ✗ ABACUS: NOT FOUND"
fi
echo ""

# Environment Variables
echo "10. Environment Variables (.bashrc)"
if grep -q "oneapi/setvars.sh" ~/.bashrc 2>/dev/null; then
    echo "   ✓ OneAPI sourced"
else
    echo "   ✗ OneAPI not sourced in .bashrc"
fi
if grep -q "GCC_HOME" ~/.bashrc 2>/dev/null; then
    echo "   ✓ GCC_HOME set"
else
    echo "   ✗ GCC_HOME not set in .bashrc"
fi
if grep -q "venv/bin/activate" ~/.bashrc 2>/dev/null; then
    echo "   ✓ Python venv activated"
else
    echo "   ✗ Python venv not activated in .bashrc"
fi
echo ""

# Disk Usage
echo "11. Disk Usage"
echo "   Software directory:"
du -sh $HOME/software 2>/dev/null || echo "   Not found"
echo "   LibRPA directory:"
du -sh $HOME/LibRPA 2>/dev/null || echo "   Not found"
echo ""

echo "=========================================="
echo "  Installation report complete!"
echo "=========================================="
```

## Server-Specific Adjustments

### Architecture Detection

The skill automatically detects CPU architecture and sets appropriate optimization flags:

```bash
# Detect CPU vendor and model
CPU_INFO=$(lscpu | grep "Model name")

# Set optimization flags based on CPU
if echo "$CPU_INFO" | grep -q "Intel.*Xeon.*[Ss]kylake"; then
    CPU_FLAGS="-xCORE-AVX512"
elif echo "$CPU_INFO" | grep -q "Intel.*Xeon.*[Cc]ascadelake"; then
    CPU_FLAGS="-xCASCADELAKE"
elif echo "$CPU_INFO" | grep -q "AMD"; then
    CPU_FLAGS="-march=znver3 -O3"
else
    CPU_FLAGS="-march=native -O3"
fi
```

### OneAPI Version Handling

For different OneAPI versions (2024.x, 2025.x), compiler names differ:

| Version | Old Compiler | New Compiler |
|---------|--------------|--------------|
| 2023 and earlier | icpc, icc, ifort | - |
| 2024 and later | - | icpx, icx, ifx |
| MPI (old) | mpiicpc, mpiifort | - |
| MPI (new) | mpiicpx, mpiifx | - |

```bash
# Auto-detect and set compiler commands
ONEAPI_YEAR=$(ls /opt/intel/oneapi/ 2>/dev/null | grep -E "^[0-9]" | cut -d'.' -f1 | sort -V | tail -n 1)
if [ "$ONEAPI_YEAR" -ge 2024 ]; then
    CXX_COMP="icpx"
    C_COMP="icx"
    F_COMP="ifx"
    MPI_CXX_COMP="mpiicpx"
    MPI_F_COMP="mpiifx"
else
    CXX_COMP="icpc"
    C_COMP="icc"
    F_COMP="ifort"
    MPI_CXX_COMP="mpiicpc"
    MPI_F_COMP="mpiifort"
fi
```

## Environment Variables

Add these to `~/.bashrc`:

```bash
# OneAPI
source /opt/intel/oneapi/setvars.sh > /dev/null

# GCC (if custom installed)
export GCC_HOME=$HOME/software/gcc-14.1.0
export PATH=$GCC_HOME/bin:$PATH
export LD_LIBRARY_PATH=$GCC_HOME/lib:$GCC_HOME/lib64:$LD_LIBRARY_PATH

# Python virtual environment
source ~/venv/bin/activate

# MKL (if needed)
export MKL_HOME=/opt/intel/oneapi/mkl/latest
export LD_LIBRARY_PATH=$MKL_HOME/lib/intel64:$LD_LIBRARY_PATH
```
