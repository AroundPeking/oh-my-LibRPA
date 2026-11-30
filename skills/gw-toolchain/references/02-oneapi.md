# gw-toolchain: OneAPI

Step 2.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

### 2. Install OneAPI (Base & HPCKit)

```bash
# Detect OneAPI version automatically
ONEAPI_VERSION=$(ls /opt/intel/oneapi/ 2>/dev/null | grep -E "^[0-9]" | sort -V | tail -n 1)

# If not installed, add Intel repository and install
wget -qO- https://apt.repos.intel.com/intel-gpg-keys/GPG-PUB-KEY-INTEL-SW-PRODUCTS.PUB | sudo gpg --dearmor --output /usr/share/keyrings/oneapi-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/oneapi-archive-keyring.gpg] https://apt.repos.intel.com/oneapi all main" | sudo tee /etc/apt/sources.list.d/oneAPI.list
sudo apt update
sudo apt install intel-basekit intel-hpckit

# Add to ~/.bashrc
echo 'source /opt/intel/oneapi/setvars.sh > /dev/null' >> ~/.bashrc
source ~/.bashrc
```

**Verification:**

```bash
# Verify OneAPI installation
echo "=== OneAPI Installation Check ==="
source /opt/intel/oneapi/setvars.sh > /dev/null

# Check compilers
echo -n "Intel C++ Compiler (icpx): "
if command -v icpx >/dev/null 2>&1; then
    icpx --version | head -n 1
else
    echo "NOT FOUND"
fi

echo -n "Intel Fortran Compiler (ifx): "
if command -v ifx >/dev/null 2>&1; then
    ifx --version | head -n 1
else
    echo "NOT FOUND"
fi

echo -n "Intel MPI C Compiler (mpiicpx): "
if command -v mpiicpx >/dev/null 2>&1; then
    mpiicpx --version | head -n 1
else
    echo "NOT FOUND"
fi

echo -n "Intel MPI Fortran Compiler (mpiifx): "
if command -v mpiifx >/dev/null 2>&1; then
    mpiifx --version | head -n 1
else
    echo "NOT FOUND"
fi

# Check MKL
echo -n "Intel MKL: "
if [ -d "/opt/intel/oneapi/mkl/latest" ]; then
    echo "INSTALLED at /opt/intel/oneapi/mkl/latest"
    echo "  MKL include: $(ls /opt/intel/oneapi/mkl/latest/include/ | head -n 5)"
else
    echo "NOT FOUND"
fi

# Test simple compilation
echo -e "\n=== Testing Intel Compilers ==="
cd /tmp
cat > test_intel.cpp << 'EOF'
#include <iostream>
int main() {
    std::cout << "Intel C++ compiler works!" << std::endl;
    return 0;
}
EOF

if icpx test_intel.cpp -o test_intel 2>/dev/null; then
    ./test_intel
    rm -f test_intel test_intel.cpp
    echo "✓ Intel C++ compiler: PASS"
else
    echo "✗ Intel C++ compiler: FAIL"
fi
```
