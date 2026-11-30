# gw-toolchain: ELPA and LibXC

Steps 5 and 6.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

### 5. Install ELPA (Required for ABACUS)

```bash
# Download ELPA
wget https://elpa.mpcdf.mpg.de/software/elpa-2025.01.001.tar.gz
tar -xzvf elpa-2025.01.001.tar.gz
cd elpa-2025.01.001
sh autogen.sh
cd ..
mkdir elpa-build && cd elpa-build

# Detect CPU architecture for optimization flags
CPU_FLAGS="-xCORE-AVX512"  # Default for Intel Xeon
if lscpu | grep -q "AMD"; then
    CPU_FLAGS="-march=znver3 -O3"  # AMD Zen3
fi

# Configure (auto-detect OneAPI paths)
ONEAPI_VERSION=$(ls /opt/intel/oneapi/ | grep -E "^[0-9]" | sort -V | tail -n 1)
MKL_HOME="/opt/intel/oneapi/mkl/$ONEAPI_VERSION"

../elpa-2025.01.001/configure \
    --prefix=$HOME/software/elpa-build \
    FC="mpiifx" FCFLAGS="-qopenmp -O3 $CPU_FLAGS" \
    CC="mpiicx" CFLAGS="-qopenmp -O3 $CPU_FLAGS" \
    --enable-openmp \
    LDFLAGS="-Wl,--copy-dt-needed-entries" \
    SCALAPACK_LDFLAGS="-L$MKL_HOME/lib/intel64 -lmkl_scalapack_lp64 -lmkl_intel_lp64 -lmkl_sequential -lmkl_core -lmkl_blacs_intelmpi_lp64 -lpthread -lm -Wl,-rpath,$MKL_HOME/lib/intel64" \
    --enable-runtime-threading-support-checks

make -j $(nproc)
make install

# Create symlink for ABACUS
ln -s $HOME/software/elpa-build/include/elpa_openmp-*/elpa $HOME/software/elpa-build/include/elpa
```

**Verification:**

```bash
echo "=== ELPA Installation Check ==="

# Check installation directory
ELPA_HOME=$HOME/software/elpa-build
if [ -d "$ELPA_HOME" ]; then
    echo "ELPA installed at: $ELPA_HOME"
    echo "  Include: $ELPA_HOME/include"
    echo "  Lib: $ELPA_HOME/lib"
    echo "  Bin: $ELPA_HOME/bin"
else
    echo "ELPA NOT FOUND at $ELPA_HOME"
fi

# Check ELPA symlink
if [ -L "$ELPA_HOME/include/elpa" ]; then
    echo "ELPA symlink: $ELPA_HOME/include/elpa -> $(readlink -f $ELPA_HOME/include/elpa)"
else
    echo "WARNING: ELPA symlink NOT FOUND at $ELPA_HOME/include/elpa"
fi

# Check ELPA libraries
echo -e "\nELPA Libraries:"
if [ -d "$ELPA_HOME/lib" ]; then
    find $ELPA_HOME/lib -name "libelpa*" -type f 2>/dev/null | head -n 10
fi

# Check ELPA modules
echo -e "\nELPA Modules:"
if [ -d "$ELPA_HOME/include" ]; then
    find $ELPA_HOME/include -name "*.mod" -type f 2>/dev/null | head -n 10
fi

# Test ELPA with a simple program (if tests are available)
if [ -f "$ELPA_HOME/bin/elpa_1stage_real_test" ]; then
    echo -e "\n✓ ELPA test executables found"
else
    echo -e "\n⚠ ELPA test executables not found (may not be installed)"
fi
```

### 6. Install LibXC (Required for ABACUS)

```bash
wget https://libxc.gitlab.io/download/libxc-6.2.2.tar.bz2
tar -xjvf libxc-6.2.2.tar.bz2
cd libxc-6.2.2/
cmake -H. -Bobjdir -DCMAKE_C_COMPILER=mpiicx -DCMAKE_INSTALL_PREFIX=$HOME/software/libxc-6.2.2
cd objdir && make -j $(nproc)
make install
```

**Verification:**

```bash
echo "=== LibXC Installation Check ==="

LIBXC_HOME=$HOME/software/libxc-6.2.2
if [ -d "$LIBXC_HOME" ]; then
    echo "LibXC installed at: $LIBXC_HOME"
else
    echo "LibXC NOT FOUND at $LIBXC_HOME"
fi

# Check CMake config files (crucial for ABACUS)
echo -e "\nLibXC CMake Config:"
if [ -f "$LIBXC_HOME/share/cmake/Libxc/LibxcConfig.cmake" ]; then
    echo "✓ LibxcConfig.cmake found at $LIBXC_HOME/share/cmake/Libxc/"
    ls -la $LIBXC_HOME/share/cmake/Libxc/ | head -n 10
else
    echo "✗ LibxcConfig.cmake NOT FOUND - ABACUS will fail to find LibXC!"
fi

# Check pkg-config
echo -e "\nLibXC pkg-config:"
if command -v pkg-config >/dev/null 2>&1; then
    pkg-config --modversion libxc 2>/dev/null || echo "libxc not in pkg-config path"
else
    echo "pkg-config not available"
fi

# Check libraries
echo -e "\nLibXC Libraries:"
if [ -d "$LIBXC_HOME/lib" ]; then
    find $LIBXC_HOME/lib -name "libxc*" -type f 2>/dev/null
fi

# Check headers
echo -e "\nLibXC Headers:"
if [ -d "$LIBXC_HOME/include" ]; then
    ls -1 $LIBXC_HOME/include/xc*.h 2>/dev/null | head -n 10
fi
```
