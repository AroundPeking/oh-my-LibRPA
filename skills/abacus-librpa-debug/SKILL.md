---
name: abacus-librpa-debug
description: Tool, not a route. Sub-route of `oh-my-librpa` (load that entry first). Use when an ABACUS + LibRPA RPA/GW/QSGW run failed, stalled, OOMed, SIGSEGVeD, or produced inconsistent outputs to diagnose and self-recover from logs and inputs.
---

# ABACUS + LibRPA Debug

> **Entry point:** Load `oh-my-librpa` first. For full error-signature triage
> and batch-recovery recipes, load
> `../oh-my-librpa/references/batch-production-and-self-debug.md` and
> `../oh-my-librpa/references/debug-route.md`.

Before blaming physics/inputs, check binary provenance
(`skills/abacus-librpa-version-guard/`) and threading/MKL layout
(`$librpa-openmp-mkl-threading`).

## Self-Debug Loop (Locate -> Fix -> Verify)

1. **Locate failing stage**: `Bootstrap / Slurm` -> `SCF` -> `LRI / DF / NSCF`
   -> `LibRPA (chi0 / Wc / Sigma / QSGW restart)`.
2. **Classify infrastructure vs. input vs. code**:
   - **Cluster / node fault** (`load hsa library error`, `NODE_FAIL`, TCP drop,
     `Bus error` from overwritten binary): isolate with `--exclude=<node>` or
     immutable snapshot binary; never mutate physics inputs.
   - **Memory / GPU HBM / SIGSEGV**:
     - Bare `srun -n 1` ~450 MB OOM -> set explicit `--cpus-per-task` & `--mem`.
     - `ExitCode 11:0` in `ddla::pheevd_two_stage` -> set
       `use_gpu_replace_scalapack = f` (keep `use_gpu = t`) or
       `eigensolver_method = scalapack`.
     - `ddla error 5: out of memory` / `exceed device budget` -> fall back to
       `parallel_routing = libri`, `use_gpu = f`, `linear_algorithm = scalapack`
       on multi-node host RAM and resume Step 2.
   - **Hang / Timeout**:
     - ABACUS `k888` post-SCF hang -> `out_librpa_3d_coulomb_method
       direct_reciprocal`, `exx_ewald_dimension 3`, `exx_dm_threshold 1e10`.
     - QSGW walltime -> resume from `qsgw_checkpoint.bin` (for finite-T, verify
       binary built with `--target rpa_exe` has the $\mu$-sync restart fix).
   - **Input / parser / stale file**: check `stod`, `nbands`, shrink sync,
     missing `vxc_out` / `thermal_occupation_v1.dat`, `abacus_libxc` for HSE,
     and `unset LIBRPA_DIAG_STOP_AFTER_TAU0`.
3. **Minimal targeted fix + cheap verification**: change one thing, skip
   already-completed upstream stages, and inspect logs 30–60 s after `R`.

## Output Format

Report: `symptom`, `most_likely_root_cause`, `minimal_fix_action`,
`validation_action` (and update stage logs via `report_stage.sh` when used).
