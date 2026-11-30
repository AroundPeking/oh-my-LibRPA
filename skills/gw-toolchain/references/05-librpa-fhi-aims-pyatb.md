# gw-toolchain: LibRPA, FHI-aims, PYATB

Steps 7 to 9.

Moved from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it. On 2026-11-30 the LibRPA clone line was changed to the `master_ghj` branch of `AroundPeking/LibRPA` (user decision: ABACUS and LibRPA are both built from the latest `master_ghj`). The lines that follow it are as recorded: current `master_ghj` no longer carries `thirdparty/LibComm` and `thirdparty/LibRI` as submodules — it pins LibRI, LibComm and its other archives in `thirdparty/manifest.cmake`, which CMake downloads and patches — so take the configure step from `docs/user_guide/install.md` of that branch.

### 7. Install LibRPA

Written against LibRPA `master_ghj` at `1aee6b6e` (2026-11-28), from the repository's own
`docs/user_guide/install.md`, `docs/user_guide/compile_options.md`, and `thirdparty/README.md`.
Three things changed after the older record this section replaced:

- **No submodules.** `thirdparty/manifest.cmake` declares every dependency — LibRI `589f6f8c`,
  LibComm `12457e7e` plus one local patch, cereal, LibDDLA, greenX — with the archive SHA-256
  and a reference tree hash. A default configuration downloads, verifies, extracts and patches
  them into `thirdparty/src/<Name>-<hash12>/`.
- **No manual LibRI fix.** `thirdparty/patches/README.md`: "LibRI and cereal use unmodified
  upstream headers." The former `sed` on `RPA.hpp` is gone; do not apply it.
- **No `cmake.inc`.** "LibRPA no longer loads `cmake.inc`." Pass compilers with
  `-DCMAKE_CXX_COMPILER` / `-DCMAKE_Fortran_COMPILER`, or an initial-cache file through `-C`
  (`LIBRPA_USE_CMAKE_INC=ON` exists only for migration).

```bash
git clone -b master_ghj git@github.com:AroundPeking/LibRPA.git "$HOME/LibRPA"
cd "$HOME/LibRPA"
git rev-parse HEAD                      # the Gate 1 commit; record it

# Connected machine: configure downloads and prepares thirdparty/
cmake -B build \
  -DCMAKE_CXX_COMPILER=mpiicpx -DCMAKE_Fortran_COMPILER=ifx \
  -DCMAKE_INSTALL_PREFIX="$HOME/opt/librpa"
cmake --build build -j "$(nproc)"
cmake --install build
```

Offline machine (the usual case). On a connected machine, from the same LibRPA source version:

```bash
cmake -DLIBRPA_THIRDPARTY_ARCHIVE_DIR="$HOME/Downloads" \
  '-DCOMPONENTS=LibRI;LibComm;cereal;greenX' \
  -P cmake/LibRPADownloadThirdparty.cmake
```

This verifies the SHA-256 hashes; extraction and patching happen on the build machine. Upload the
archives keeping the `ARCHIVE` names listed in `thirdparty/manifest.cmake`. For archives under
`LibRPA/thirdparty/downloads/` configure with `cmake -B build -DLIBRPA_THIRDPARTY_DOWNLOAD=OFF`;
for any other directory add `-DLIBRPA_THIRDPARTY_ARCHIVE_DIR=<dir>`. Then build and install as
above. `cmake -P cmake/LibRPAPrepareThirdparty.cmake` extracts and patches before configuring.
ELPA is optional and off by default: `-DLIBRPA_USE_ELPA=ON` builds the managed release.

**Verification.** Record two things in the server profile (`oh-my-librpa` →
`references/server-profiles.md`): the commit from `git rev-parse HEAD`, and the line the
configuration prints as `Third-party sources: ...` (each component with its status and version).
A component whose status is neither `managed` nor `pinned` is an unpinned build and fails Gate 1.
Build products: `build/chi0_main.exe` (driver), `build/src/librpa.*` (library), installed under
`$HOME/opt/librpa/{bin,lib,include}`.

```bash
echo "=== LibRPA Installation Check ==="
git -C "$HOME/LibRPA" rev-parse HEAD
grep -h "Third-party sources:" "$HOME/LibRPA/build/CMakeCache.txt" 2>/dev/null
ls -l "$HOME/LibRPA/build/chi0_main.exe" "$HOME/LibRPA"/build/src/librpa.* 2>/dev/null
for d in LibRI LibComm cereal greenX; do
  ls -d "$HOME/LibRPA"/thirdparty/src/${d}-* 2>/dev/null || echo "  $d: no prepared tree"
done
```

### 8. Install FHI-aims

```bash
# Clone FHI-aims (requires access credentials)
git clone <your-fhi-aims-repo> $HOME/FHI-aims
cd $HOME/FHI-aims

# Create initial_cache.cmake
ONEAPI_VERSION=$(ls /opt/intel/oneapi/ | grep -E "^[0-9]" | sort -V | tail -n 1)
cat > initial_cache.cmake << EOF
set(USE_GREENX ON CACHE BOOL "" FORCE)
set(LIB_PATHS "/opt/intel/oneapi/mkl/$ONEAPI_VERSION/lib/intel64/" CACHE STRING "" FORCE)
set(CMAKE_CXX_COMPILER "icpx" CACHE STRING "" FORCE)
set(CMAKE_C_COMPILER "icx" CACHE STRING "" FORCE)
set(CMAKE_Fortran_COMPILER "ifx" CACHE STRING "" FORCE)
EOF

# Build
cmake -B build_test -C initial_cache.cmake
cmake --build build_test -j $(nproc)
```

### 9. Install PYATB

Only for reproducing the head/wing-era registered profiles (`v2` to `v6`). The live GW
routes no longer use PyATB (`46440b8`, "retire use_pyatb and g0w0_headwing_velocity in the
live routes"), so a new server does not need this step.

```bash
# Install Eigen3
wget https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.bz2
tar xvf eigen-3.4.0.tar.bz2
mkdir eigen-build && cd eigen-3.4.0/build
cmake .. -DCMAKE_INSTALL_PREFIX=$HOME/eigen-3.4.0
make install

# Clone PYATB
git clone -b enable_head_wing git@github.com:AroundPeking/pyatb.git $HOME/pyatb
cd $HOME/pyatb

# Create siteconfig.py
ONEAPI_VERSION=$(ls /opt/intel/oneapi/ | grep -E "^[0-9]" | sort -V | tail -n 1)
cat > siteconfig.py << EOF
compiler = 'icpx'
mkl_include_dir = '/opt/intel/oneapi/mkl/$ONEAPI_VERSION/include'
mkl_library_dir = '/opt/intel/oneapi/mkl/$ONEAPI_VERSION/lib'
eigen_include_dir = '$HOME/eigen-3.4.0/include/eigen3'
EOF

# Fix setup.py (icpc -> icpx)
sed -i 's/icpc/icpx/g' setup.py

# Install
pip install ./
```

**Verification:**

```bash
echo "=== PYATB Installation Check ==="

# Check Eigen3
EIGEN_HOME=$HOME/eigen-3.4.0
if [ -d "$EIGEN_HOME/include/eigen3" ]; then
    echo "✓ Eigen3 installed at: $EIGEN_HOME"
    echo "  Eigen headers: $(ls -1 $EIGEN_HOME/include/eigen3/ | head -n 10)"
else
    echo "✗ Eigen3 NOT FOUND at $EIGEN_HOME"
fi

# Check PYATB installation
echo -e "\nPYATB Python Module:"
python -c "import pyatb; print(f'PYATB version: {pyatb.__version__}'); print(f'PYATB location: {pyatb.__file__}')" 2>/dev/null || echo "PYATB NOT INSTALLED"

# Check PYATB configuration
echo -e "\nPYATB Configuration:"
if [ -f "$HOME/pyatb/siteconfig.py" ]; then
    echo "✓ siteconfig.py found"
    cat $HOME/pyatb/siteconfig.py
else
    echo "⚠ siteconfig.py not found in $HOME/pyatb/"
fi
```
