# gw-toolchain: pre-installation check and server connection

Steps 0 and 1 of the installation.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it.

### 0. Pre-Installation Check

Before starting, verify server basic status:

```bash
# Check system info
echo "=== System Information ==="
echo "OS: $(cat /etc/os-release | grep PRETTY_NAME)"
echo "Kernel: $(uname -r)"
echo "Architecture: $(uname -m)"
echo "CPU: $(lscpu | grep 'Model name' | cut -d: -f2 | xargs)"
echo "Cores: $(nproc)"
echo "Memory: $(free -h | grep Mem | awk '{print $2}')"
echo "Disk: $(df -h /home | tail -n 1 | awk '{print $4}') available"

# Check existing installations
echo -e "\n=== Existing Software ==="
command -v ifx >/dev/null 2>&1 && echo "OneAPI: $(ifx --version | head -n 1)" || echo "OneAPI: NOT INSTALLED"
command -v gcc >/dev/null 2>&1 && echo "GCC: $(gcc --version | head -n 1)" || echo "GCC: NOT INSTALLED"
command -v cmake >/dev/null 2>&1 && echo "CMake: $(cmake --version | head -n 1)" || echo "CMake: NOT INSTALLED"
command -v python3 >/dev/null 2>&1 && echo "Python: $(python3 --version)" || echo "Python: NOT INSTALLED"
```

### 1. Server Connection

First, connect to the server using SSH:

```bash
# Option 1: Use saved alias (recommended)
mcp__ssh__connect alias="your-server-alias"

# Option 2: Direct connection
mcp__ssh__connect host="server.example.com" username="user" password="your-password"
```
