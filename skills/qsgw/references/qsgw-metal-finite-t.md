# Finite-Temperature Metallic and 2D QSGW (`fd_matsubara`)

Loaded on demand from `skills/qsgw/SKILL.md`. Verified on `feat/qsgw-finite-t` /
`master_ghj` (`1f487af3`, `63ac8950`) across 2D altermagnets (`V2S2O`,
`V2Se2O`, `Fe2Se2O`) and monolayer `1T-TiSe2` (SOC).

## How finite-T QSGW works

- `task = qsgw` supports `tfgrids_type = fd_matsubara` with
  `fn_thermal_tau_grid` and `fn_thermal_gw_grid`, automatically routing
  contractions through `parallel_routing = libri`.
- After every QSGW diagonalization, LibRPA recomputes the chemical potential
  $\mu$ by overflow-safe bisection at the fixed temperature $k_B T$ from
  `thermal_occupation_v1.dat` (charge conservation $< 10^{-12}$, requiring
  `abs(beta * kBT - 1) <= 1e-10`), updates all Fermi-Dirac occupations, and
  synchronizes `live_meanfield.efermi`,
  `fermi_dirac_reference.chemical_potential_ha`, and `mf_band`.
- If a PBE metal/semimetal opens a gap $\gg k_B T$, FD occupations smoothly
  approach the 0/1 insulator limit; if it remains metallic, occupations track the
  updated quasiparticle Fermi surface.

## Mandatory physics & runtime guardrails

1. **Hartree feedback is mandatory for semimetal-to-semiconductor transitions.**
   - On monolayer `1T-TiSe2` (SOC), `qsgw_update_hartree = false` froze the
     semimetallic PBE density and lacked electrostatic restoring force as charge
     transferred from Ti 3d to Se 4p, causing the gap to diverge non-physically
     (`-0.526 -> +2.006 eV` across 6 iterations without saturating).
   - Always enable `qsgw_update_hartree = true` (with 2D $G=0$ monopole
     stripping in 2D) when a metallic/semimetallic PBE starting point may open
     a gap under QSGW.
2. **Enable `LibRI_GPU` on `df_dcu`, but disable GPU ScaLAPACK eigensolver.**
   - Pure-CPU finite-T QSGW takes ~2000 s/tau/spin in `Thermal Sigma` (~108 h
     for Iter 1 on 97 tau points). Always use a build with `63ac8950`+ so
     `G0W0::build_thermal_spacetime` runs `LibRI_GPU` on DCUs.
   - **Critical SIGSEGV fix**: Do **not** set `use_gpu_replace_scalapack = t`
     with `linear_algorithm = ddla` without pinning `eigensolver_method =
     scalapack` on `df_dcu` HIP builds. Otherwise `ddla::pheevd_two_stage`
     crashes at `q=(0,0,0)` in `compute_Wc_freq_q` with `ExitCode 11:0`.
   - Verified safe `df_dcu` GPU QSGW block:
     ```ini
     task = qsgw
     parallel_routing = libri
     tfgrids_type = fd_matsubara
     use_gpu = t
     use_gpu_replace_scalapack = f
     linear_algorithm = ddla
     qsgw_output_qp = true
     ```
3. **Square MPI/BLACS process grid.**
   - Finite-T metallic GW/QSGW requires a square rank count (`4`, `9`, `16`,
     `25`, e.g. `4 nodes x 4 DCU = 16 ranks`). Never use `8` (`2x4`).
4. **Verify `thermal_occupation_v1.dat` and grid files before `sbatch`.**
   - Confirm `OUT.librpa/thermal_occupation_v1.dat`, `fn_thermal_tau_grid`, and
     `fn_thermal_gw_grid` exist, are non-empty, and satisfy
     `abs(beta * kBT - 1) <= 1e-10`.
5. **Checkpoint restart $\mu$-sync & CMake target gotcha.**
   - Restarting finite-T QSGW from `qsgw_checkpoint.bin` requires the
     `src/core/qsgw/task.cpp` fix that syncs
     `fermi_dirac_reference.chemical_potential_ha` upon restore; otherwise the
     restarted job aborts at ~17 min with
     `Fermi-Dirac and mean-field chemical potentials differ`.
   - When rebuilding LibRPA after a patch, pass **`--target rpa_exe`** (NOT
     `--target chi0_main.exe`, which silently skips rebuilding the executable!).
     Always copy the rebuilt binary to a versioned snapshot name so running jobs
     are never overwritten.
