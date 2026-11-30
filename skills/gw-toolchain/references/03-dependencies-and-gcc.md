# gw-toolchain: basic dependencies and GCC

Steps 3 and 4.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

### 3. Install Basic Dependencies

```bash
sudo apt update
sudo apt install -y cmake python3-dev python3-pip python3-venv git

# Create Python virtual environment (Ubuntu 23.04+ requires this)
python3 -m venv ~/venv
source ~/venv/bin/activate
pip install numpy pytest pybind11 mpi4py scipy matplotlib
```

**Verification:**

```bash
echo "=== Basic Dependencies Check ==="

# Check CMake
echo -n "CMake: "
if command -v cmake >/dev/null 2>&1; then
    cmake --version | head -n 1
else
    echo "NOT FOUND"
fi

# Check Python
echo -n "Python3: "
if command -v python3 >/dev/null 2>&1; then
    python3 --version
else
    echo "NOT FOUND"
fi

# Check Virtual Environment
echo -n "Python Venv: "
if [ -f "$HOME/venv/bin/activate" ]; then
    echo "INSTALLED at ~/venv"
else
    echo "NOT FOUND"
fi

# Check Python packages in venv
source ~/venv/bin/activate
echo -e "\nPython Packages:"
for pkg in numpy pytest pybind11 mpi4py scipy matplotlib; do
    echo -n "  $pkg: "
    python -c "import $pkg; print($pkg.__version__)" 2>/dev/null && echo "OK" || echo "NOT INSTALLED"
done

# Test numpy
echo -e "\n=== Testing NumPy ==="
python -c "import numpy as np; print(f'NumPy version: {np.__version__}'); print(f'Test array: {np.array([1,2,3])}')"

# Test MPI with Python
echo -e "\n=== Testing mpi4py ==="
python -c "from mpi4py import MPI; print(f'MPI version: {MPI.Get_version()}')"
```

### 4. Install GCC (Required for ABACUS)

**IMPORTANT**: Install GCC BEFORE loading OneAPI environment variables.

```bash
# Clear any existing compiler variables
export CC= export CXX= export FC= export LIBS= export CFLAGS=

# Download and compile GCC (version 14.1.0 recommended)
wget https://mirror.linux-ia64.org/gnu/gcc/releases/gcc-14.1.0/gcc-14.1.0.tar.xz
tar -xvf gcc-14.1.0.tar.xz
cd gcc-14.1.0
./contrib/download_prerequisites
cd ..
mkdir gcc-14.1.0-build && cd gcc-14.1.0-build
../gcc-14.1.0/configure --prefix=$HOME/software/gcc-14.1.0 --disable-multilib
make -j $(nproc)
make install

# Add to ~/.bashrc
export GCC_HOME=$HOME/software/gcc-14.1.0
echo "export GCC_HOME=$GCC_HOME" >> ~/.bashrc
echo "export PATH=\$GCC_HOME/bin:\$PATH" >> ~/.bashrc
echo "export LD_LIBRARY_PATH=\$GCC_HOME/lib:\$GCC_HOME/lib64:\$LD_LIBRARY_PATH" >> ~/.bashrc
```

**Verification:**

```bash
echo "=== GCC Installation Check ==="

# Check GCC in custom location
export GCC_HOME=$HOME/software/gcc-14.1.0
export PATH=$GCC_HOME/bin:$PATH

echo -n "GCC (custom): "
if $GCC_HOME/bin/gcc --version >/dev/null 2>&1; then
    $GCC_HOME/bin/gcc --version | head -n 1
else
    echo "NOT FOUND at $GCC_HOME"
fi

echo -n "G++ (custom): "
if $GCC_HOME/bin/g++ --version >/dev/null 2>&1; then
    $GCC_HOME/bin/g++ --version | head -n 1
else
    echo "NOT FOUND at $GCC_HOME"
fi

echo -n "GFortran (custom): "
if $GCC_HOME/bin/gfortran --version >/dev/null 2>&1; then
    $GCC_HOME/bin/gfortran --version | head -n 1
else
    echo "NOT FOUND at $GCC_HOME"
fi

# Check libraries
echo -e "\nGCC Libraries:"
for dir in lib lib64; do
    if [ -d "$GCC_HOME/$dir" ]; then
        echo "  $dir: $(ls -1 $GCC_HOME/$dir | wc -l) files found"
        echo "    Examples: $(ls -1 $GCC_HOME/$dir | head -n 5)"
    else
        echo "  $dir: NOT FOUND"
    fi
done

# Test compilation
echo -e "\n=== Testing GCC ==="
cd /tmp
cat > test_gcc.c << 'EOF'
#include <stdio.h>
int main() {
    printf("GCC works!\n");
    return 0;
}
EOF

if $GCC_HOME/bin/gcc test_gcc.c -o test_gcc 2>/dev/null; then
    ./test_gcc
    rm -f test_gcc test_gcc.c
    echo "✓ GCC C compiler: PASS"
else
    echo "✗ GCC C compiler: FAIL"
fi

# Test C++ compilation
cat > test_gcc.cpp << 'EOF'
#include <iostream>
int main() {
    std::cout << "G++ works!" << std::endl;
    return 0;
}
EOF

if $GCC_HOME/bin/g++ test_gcc.cpp -o test_gccxx 2>/dev/null; then
    ./test_gccxx
    rm -f test_gccxx test_gcc.cpp
    echo "✓ GCC C++ compiler: PASS"
else
    echo "✗ GCC C++ compiler: FAIL"
fi

# Test Fortran compilation
cat > test_gcc.f90 << 'EOF'
program test
    print *, "GFortran works!"
end program test
EOF

if $GCC_HOME/bin/gfortran test_gcc.f90 -o test_gfortran 2>/dev/null; then
    ./test_gfortran
    rm -f test_gfortran test_gcc.f90
    echo "✓ GCC Fortran compiler: PASS"
else
    echo "✗ GCC Fortran compiler: FAIL"
fi
```
