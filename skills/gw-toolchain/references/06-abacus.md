# gw-toolchain: ABACUS

Step 10.

Moved from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it. On 2026-11-30 the ABACUS clone line was changed to the `master_ghj` branch of `AroundPeking/abacus-develop` (user decision: ABACUS and LibRPA are both built from the latest `master_ghj`). The rest of the step is as recorded: current `master_ghj` finds LibRI and LibComm with `find_package`, so build it against the LibRI and LibComm that the LibRPA `master_ghj` checkout has prepared under `thirdparty/src/`.

### 10. Install ABACUS

Written against ABACUS `master_ghj` at `35b289cab` (2026-11-25). With `ENABLE_LCAO` and
`ENABLE_MPI` on, `CMakeLists.txt` locates the dependencies with `find_package(ELPA REQUIRED)`,
`find_package(LibRI REQUIRED)`, `find_package(LibComm REQUIRED)`, and
`find_package(Libxc CONFIG REQUIRED)`. `ELPA_DIR` still works but prints "deprecated and will be
removed in the future release"; pass install prefixes through `CMAKE_PREFIX_PATH` instead. The
older record appended `set(LIBRI_DIR ... "$HOME/LibRPA/thirdparty/LibRI")` and
`set(LIBCOMM_DIR ...)` to `CMakeLists.txt`; those submodule paths no longer exist on LibRPA
`master_ghj` (step 7).

```bash
git clone -b master_ghj git@github.com:AroundPeking/abacus-develop.git "$HOME/abacus-develop"
cd "$HOME/abacus-develop"
git rev-parse HEAD                      # the Gate 1 commit; record it

cmake -B build \
  -DCMAKE_CXX_COMPILER=mpiicpx -DCMAKE_Fortran_COMPILER=ifx \
  -DCMAKE_PREFIX_PATH="<LibRI>;<LibComm>;<ELPA>;<Libxc>;<cereal>"
cmake --build build -j "$(nproc)"
cmake --install build
```

The five prefixes are host-specific and belong in the server profile (`oh-my-librpa` →
`references/server-profiles.md`). LibRI and LibComm must be the two commits named in LibRPA's
`thirdparty/manifest.cmake` (step 7); any other revision is a Gate 1 mismatch between the
ABACUS producer and the LibRPA consumer.

**Verification.**

```bash
echo "=== ABACUS Installation Check ==="
git -C "$HOME/abacus-develop" rev-parse HEAD
find "$HOME/abacus-develop/build" -maxdepth 2 -name abacus -type f -perm -u+x 2>/dev/null
"$HOME/abacus-develop/build/abacus" --version 2>/dev/null || echo "  (version banner is printed at startup)"
command -v abacus >/dev/null 2>&1 && { echo "installed in PATH:"; command -v abacus; } || echo "abacus not in PATH"
```
