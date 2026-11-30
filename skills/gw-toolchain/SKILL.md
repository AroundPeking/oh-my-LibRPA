---
name: gw-toolchain
description: Sub-route of `oh-my-librpa` (load that entry first). Use when the GW toolchain must be installed or deployed on a remote server — OneAPI, GCC, ELPA, LibXC, LibRI, LibComm, LibRPA, FHI-aims, PYATB, ABACUS, for example the latest master_ghj on a new host.
---
# GW Toolchain - Remote Server Installation

> **Entry point:** this is a sub-route of `oh-my-librpa`. Load
> `oh-my-librpa` first — it fixes the version profile, PP/NAO/ABFS identity,
> k-mesh and spin/symmetry contract that this file assumes. If you arrived
> here without loading it, go back and load it before acting.

Automated installation workflow for compiling FHI-aims, LibRPA, PYATB, and ABACUS on remote Linux servers. Automatically detects server environment (CPU architecture, existing installations, OneAPI versions) and adapts the installation process accordingly.

## How It Works

The skill follows this workflow:

1. **Server Connection** - Connect to remote server via SSH (uses saved aliases or host/username)
2. **Environment Detection** - Detect CPU architecture, existing installations, OneAPI version, MKL paths
3. **Dependency Installation** - Install OneAPI, cmake, Python, GCC (if needed)
4. **Component Installation** - Install LibRPA, FHI-aims, PYATB, ABACUS in order
5. **Environment Configuration** - Update .bashrc with necessary environment variables

## When to Use

Use `/gw-toolchain` when:
- Setting up a new DFT computing server
- Migrating to a new server
- Reinstalling the full software stack
- Need automated, reproducible installation

## Environment Detection

The skill automatically detects:

| Property | Detection Method | Purpose |
|----------|-----------------|---------|
| CPU Architecture | `lscpu \| grep "Model name"` | Set optimization flags (AVX512, AVX2, etc.) |
| OneAPI Version | `ls /opt/intel/oneapi/` | Set correct compiler names (icpx vs icpc) and MKL paths |
| Existing GCC | `which gcc && gcc --version` | Decide if GCC installation is needed |
| MPI Type | `which mpicc && mpicc --version` | Determine MPI compiler commands |
| Python Version | `python3 --version` | Verify Python environment |

<!-- Size limit: keep the body under 7,800 characters; DSH prunes tool results over 8,192 at compaction. -->

## Installation Steps

Each reference file holds the commands and the verification block for its steps. Read the one for the step you are on.

| Step | What it covers | Reference |
|---|---|---|
| 0–1 | Pre-installation check, then connect to the server | `references/01-preflight-and-connection.md` |
| 2 | Install OneAPI (Base & HPCKit) | `references/02-oneapi.md` |
| 3–4 | Basic dependencies, then GCC | `references/03-dependencies-and-gcc.md` |
| 5–6 | ELPA, then LibXC | `references/04-elpa-and-libxc.md` |
| 7–9 | LibRPA, FHI-aims, PYATB | `references/05-librpa-fhi-aims-pyatb.md` |
| 10 | ABACUS | `references/06-abacus.md` |
| — | Final comprehensive verification, server-specific adjustments, environment variables | `references/07-final-verification-and-environment.md` |

ABACUS and LibRPA are built from the latest `master_ghj` of `AroundPeking/abacus-develop` and `AroundPeking/LibRPA`, fetched first, with both commits and both executable SHA-256s recorded (gate 1 of `oh-my-librpa`). The recipes between the clone lines are as recorded and were not re-verified against current `master_ghj`; where one names another branch, repository, or version, gate 1 decides.

## Important Notes

- **Installation Order**: Follow the order above (OneAPI → GCC → ELPA → LibXC → LibRPA → FHI-aims → PYATB → ABACUS)
- **GCC Before OneAPI**: Always install GCC before loading OneAPI environment variables
- **SSH Keys**: Configure SSH keys for GitHub access before cloning repositories
- **Disk Space**: Full installation requires ~50GB of disk space
- **Compilation Time**: Full compilation can take several hours depending on CPU
- **FHI-aims Access**: FHI-aims requires license; contact FHI-aims team for access
- **Version Compatibility**: Use compatible versions (ELPA 2025.01, LibXC 6.2.2, GCC 14.1.0)
- **CPU Optimization**: Optimization flags are auto-detected based on CPU architecture
- **OneAPI Versions**: Script auto-detects OneAPI version and uses correct compiler names

## Quick Start Example

A sample exchange is in `references/08-quick-start-example.md`.
