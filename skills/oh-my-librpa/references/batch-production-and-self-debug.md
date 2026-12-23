# Batch Production and Autonomous Self-Debug Playbook

Loaded on demand from `oh-my-librpa` or `abacus-librpa-debug` when running
high-throughput/multi-structure campaigns (Slurm arrays, parameter sweeps,
dataset generation) or automatically triaging and recovering failed jobs.

## 1. Batch Data Production Hygiene

Verified across the 122-structure 2L $\mathrm{MoS}_2$ dataset campaign, 42-atom
twisted blind tests, and multi-material QSGW sweeps on `df_dcu` and `m9`.

1. **Never overwrite shared binaries in place while jobs run.**
   - Rebuilding/installing `abacus` or `chi0_main.exe` over a live path causes
     active jobs to die with `Bus error` and queued array tasks to exit with
     `Permission denied`.
   - Always install new builds to a versioned snapshot path (e.g.
     `chi0_main_snapshot_<tag>.exe` or `soft/install_<feature>/`).
2. **Make batch scripts stage-idempotent.**
   - Before Step 1 (ABACUS), skip if `OUT.librpa/` already contains the required
     files (`band_out`, `vxc_out`, `v1_Cs_data_*`, `v1_coulomb_*`, plus
     `thermal_occupation_v1.dat` for finite-T).
   - Before Step 2 (LibRPA), skip if `librpa.log` already contains
     `libRPA finished successfully` and expected output files are non-empty.
   - This lets retries recover Step 2 (e.g. after a GPU OOM or bad node) without
     recomputing ABACUS.
3. **Never rely on Slurm default memory or bare `srun -n 1`.**
   - Bare `srun -n 1` without `--cpus-per-task` and `--mem` on `df_dcu` hits a
     ~450 MB cgroup OOM during LRI export. Always pass explicit
     `--cpus-per-task` and `--mem`, or launch via `mpirun`.
4. **Prevent ABACUS `k888` / diffuse-basis `cal_exx_elec()` hangs.**
   - On dense 3D meshes (`k888`) with diffuse orbitals (`10 au`),
     `out_librpa_3d_coulomb_method ewald` can hang >1.7 h. Use
     `out_librpa_3d_coulomb_method direct_reciprocal`,
     `out_librpa_3d_direct_ecut 110`, and keep `exx_ewald_dimension 3`.
   - Add **`exx_dm_threshold 1e10`** in `INPUT` to skip the unused scalar EXX
     contraction in `RPA_LRI::cal_postSCF_exx()` (saves >1.5 h without affecting
     `v1_Cs_data_*` or Coulomb exports).
   - Ensure `OUT.ABACUS/vxc_out.dat -> vxc_out` symlink exists before LibRPA.
5. **One-shot G0W0 + QSGW and mandatory dense band paths.**
   - Never run a separate standalone G0W0 job when running QSGW on the same
     starting point: set `qsgw_output_qp = true` (+ `output_energy_qp = true`)
     so Iter 1 yields `G0W0@starting_point`.
   - Never set `fn_band_kpath_info = NONE_DISABLE_BAND_PATH` or interpolate
     coarse SCF grids as final/database band structures.
6. **Verify startup 30–60 s after `R` state.**
   - Confirm `stderr` is empty, `librpa.log` echoes expected parameters and
     enters the compute loop, and for large arrays test 1–2 canary tasks before
     releasing all remaining indices.

## 2. Autonomous Self-Debug Triage Matrix

When a job fails, times out, or stalls, match the exact signature first, apply
the **minimal targeted fix**, and resubmit only the affected stage.

| Exact Signature / Symptom | Root Cause | Minimal Fix & Verification |
| --- | --- | --- |
| `ExitCode 11:0` (SIGSEGV) at `q=(0,0,0)` in `compute_Wc_freq_q` | `use_gpu_replace_scalapack = t` with `linear_algorithm = ddla` invokes `ddla::pheevd_two_stage<GPU>` on HIP/DCU builds without ELPA | Set `use_gpu_replace_scalapack = f` (keep `use_gpu = t` for `LibRI_GPU`) or pin `eigensolver_method = scalapack`; verify `Wc` passes `iq=0`. |
| `Periodic chi0 GPU intermediates exceed device budget` or `ddla error 5: out of memory` | Supercell (e.g. 42-atom MoS2) exceeds 16 GB DCU HBM | Fall back to `parallel_routing = libri`, `use_gpu = f`, `linear_algorithm = scalapack` on multi-node host RAM (e.g. 4 nodes × 100 GB); skip ABACUS and resume Step 2. |
| `load hsa library error` or sudden TCP disconnect on one node | Faulty cluster node (e.g. `k14r2n13`, `f13r1n04` on `df_dcu`) | Resubmit unchanged job with `#SBATCH --exclude=<bad_node>`. |
| `Bus error` (active) or `Permission denied` (queued) on binary | Shared `abacus` / `chi0_main.exe` was rebuilt/overwritten in place | Switch to an immutable snapshot binary; resubmit only unfinished array indices. |
| `cgroup OUT_OF_MEMORY` (~450 MB) during ABACUS LRI export | Bare `srun -n 1` inherited tiny default per-CPU RAM | Pass explicit `--cpus-per-task` and `--mem` (e.g. 100G) or use `mpirun`. |
| ABACUS hangs >1.5 h after SCF converges on `k888` | 3D Ewald real-space sum or unused `cal_exx_elec()` contraction | Switch to `out_librpa_3d_coulomb_method direct_reciprocal` + `out_librpa_3d_direct_ecut 110` + `exx_ewald_dimension 3` + `exx_dm_threshold 1e10`. |
| `Unrecognized exchange-correlation functional 'HSE'` | ABACUS built without LibXC | Switch to LibXC-linked ABACUS (`abacus_libxc` on `df_dcu`) with `ks_solver scalapack_gvx`. |
| `Fermi-Dirac and mean-field chemical potentials differ` on QSGW restart | Binary lacks `fermi_dirac_reference.chemical_potential_ha` sync on checkpoint restore (or `--target chi0_main.exe` skipped rebuild) | Rebuild with `cmake --build ... --target rpa_exe` on patched `task.cpp`, copy to snapshot binary, and confirm Iter N+1 starts past ~17 min. |
| `MPI_Comm_rank` segfault (`0x440000e8`) on M9 | Unified oneAPI `2024.1/include/mpi.h` shadowed OpenMPI `mpi.h` | Rebuild with standalone `mkl/2024.1` root and pass the `ldd` gate (see `server-profiles.md`). |
| `hsa_init` symbol conflict on `df_dcu` (`hpcx/2.13.1` + `dtk-25.04.3`) | `libuct_rocm.so.0` conflicts with `libgalaxyhip.so.5` | Export `OMPI_MCA_pml=^ucx OMPI_MCA_osc=^ucx OMPI_MCA_btl=self,vader,tcp OMPI_MCA_coll_hcoll_enable=0 OMPI_MCA_coll_ucc_enable=0`. |
| `TIMEOUT` on QSGW or hybrid SCF | Walltime too short for measured per-iter rate | For QSGW, resume from `qsgw_checkpoint.bin` in a fresh `output_dir`; for hybrid SCF (`PBE0`/`HSE06`), scale to 4 nodes × 1 MPI × 28 OMP and 24 h. |
| `2x4` (8 ranks) aborts at finite-T `Wc` | Non-square BLACS grid | Use square rank count (`4`, `9`, `16`, `25`). |
| `LIBRPA_DIAG_STOP_AFTER_TAU0=0` stops early | `std::getenv` treats `"0"` as truthy | Always `unset LIBRPA_DIAG_STOP_AFTER_TAU0` in production scripts. |
