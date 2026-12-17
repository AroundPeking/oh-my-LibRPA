# FE Delta-ST RPA / GW Production Pitfalls & Resource Budget

Hard-won operational rules from periodic-solid `k888` FE-RPA ($\Delta$-ST $\chi_0$) and FE-GW ($W_c + G$) campaigns on Songshanhu, M9, and fisherd. Apply every item below before submitting a batch.

## 1. Multi-q Concurrency on One Node: Never Use `mpirun -n 1 ... &` Under `#SBATCH -n 1`

- **Trap**: Setting `#SBATCH -n 1 --cpus-per-task=56` with `OMP_NUM_THREADS=28` and launching two background `mpirun -n 1 abacus_std_para &` processes causes Intel MPI's Hydra/Slurm bootstrapper to **serialize** the second `mpirun` until the first exits, leaving 50% of the node idle (2× throughput loss).
- **Fix**: Invoke the single-rank binary directly pinned to disjoint CPU halves via `taskset`:
  ```bash
  export OMP_NUM_THREADS=28 MKL_NUM_THREADS=28 OMP_STACKSIZE=512M
  taskset -c 0-27  "$ABACUS_BIN" > run.log 2>&1 &   # q1
  taskset -c 28-55 "$ABACUS_BIN" > run.log 2>&1 &   # q2
  wait
  ```
- **30-second verification**: After job start, check `ls -ld --time-style=full-iso q_${q1}/OUT.ABACUS q_${q2}/OUT.ABACUS` and confirm **both** directories appear simultaneously (not hours apart).

## 2. Explicit Memory Request & Silent `ExitCode 0:0` Guards

- **Trap (Songshanhu default 5 GB cgroup)**: Omitting `#SBATCH --mem=160G` triggers Sternheimer's 75% memory guard (e.g., `5.28 GB > 3.93 GB`) and exits **cleanly with `ExitCode 0:0`** before FE-GW/FE-RPA starts.
- **Fix**: Always specify `#SBATCH --mem=160G` (and `#SBATCH --exclude=node212` on Songshanhu). Never trust Slurm `COMPLETED / 0:0` alone — always check `STERNHEIMER_CHI0_FAILURE_rank0.dat` is absent and the expected output files exist and are non-empty.

## 3. Output Path, Checkpoint-Skip, and Disk Hygiene

- **Trap**: ABACUS writes `v1_sternheimer_chi0_iq_${q}_ifreq_*_rank0.dat` inside **`OUT.librpa/`**, NOT the working directory `.`. A bare `cp v1_sternheimer_chi0_*` fails under `set -e` right after finishing a multi-hour $q$-point.
- **Fix**:
  1. Check `chi0_ibz/` at the start of `run_one_q`; skip if all `nfreq` (e.g., 16) files already exist.
  2. Copy from `OUT.librpa/v1_sternheimer_chi0_iq_${q}_ifreq_*_rank0.dat` (plus `STERNHEIMER_ABFS_CHANNELS.dat` once).
  3. Verify `16/16` files landed in `chi0_ibz/` and `FINISH Time` is in `run.log` **before** running `rm -rf OUT.ABACUS OUT.librpa`.

## 4. Input & Physics Traps (Never Repeat)

- **2-column `frequency_grid.dat`**: ABACUS Sternheimer requires 2-column `(omega_Ha, weight_Ha)` or 3-column format. A 1-column file causes a silent exit (`out/` empty) with `STERNHEIMER_CHI0_FAILURE_rank0.dat`.
- **Clean Ewald 3D `v1_coulomb_full`**: In non-centrosymmetric/polar solids (e.g., ZB-ZnO, CuX), old ABACUS builds without Ewald-fix commits (`724d282b8` + `cf45e3997`) produce huge negative eigenvalues in `v1_coulomb_full` (e.g., `-2407` at $L$), inflating gaps by `+0.13 eV` or blowing up `V_full^{-1}`. Always generate clean `V_full` with the Ewald-fixed binary, verify `min_eig(V_full) > 0`, and de-weight `M_FE` with LibRPA's `1e-4` threshold.
- **FE-GW `ks_det_decoupled_Q` default**: Keep `ABACUS_STERNHEIMER_FE_GW_USE_RITZ_DET=0` (default). Using coarse FE Ritz eigenvalues for occupied/virtual classification flips hard $3d/4d/2p$ valence states across $\mu$ and collapses VBM by `2–8 eV`.
- **Native C++ `W_q` + `V_grid^{-1}`**: Inject raw `W_q_<iq>_itau_<itau>.bin` (including $\Gamma$ Head+Wing) into C++ FE-GW so `V_grid^{-1}` cancels cleanly; never post-add `SOS_HW - SOS_noHW` on high bands (imports LRI spikes).
- **k-mesh $\Gamma$ head overscreening & true dense NSCF bands**: Narrow direct-gap solids on `k444` suffer severe $1/\Delta_{cv,\Gamma}^3$ overscreening (ZnO $\varepsilon_{\rm head}(0): 25.19 \to 7.15$ on `k888`). Use `k888` for production and always run a true dense `nscf` (`out_band = 1`, ~2 s) band path rather than Fourier-interpolating coarse total energies.

## 5. Measured Reference Cost: ZB-ZnO (`k888`, SG15 DZP, Songshanhu 56-Core Nodes)

| Stage | Resources | Walltime (Measured) | Node-Hours / Core-Hours | Share |
| --- | --- | --- | --- | :---: |
| 1. Clean `V_full` (SCF + Ewald) | 1 node (56c, 160G) | 5.2 min (`315 s`) | 0.09 nh / 5 ch | 0.2% |
| 2. FE-RPA $\Delta$-ST $\chi_0$ (28 IBZ $q$, `e3/p4/Q5`) | 2 $q$/node (`OMP=28`, `taskset`) | 2.1–4.2 h/pair (~11 h on 5 nodes) | **53.5 nh / 2,998 ch** | **~91%** |
| 3a. $W_c^{\Delta\text{-ST}}$ unfold (`512×16`) | 1 node | 3.3 min (`198 s`) | 0.06 nh / 3 ch | 0.1% |
| 3b. FE-GW $G$ + contract (`e3/Ns16`, 29 IBZ $k$) | 1 node (56c, 160G) | **1.77 h** (`solve 23m` + `contract 76m`) | **1.77 nh / 99 ch** | **~3.0%** |
| 3b'. FE-GW convergence (`e4/Ns32`, 3 / 29 $k$) | 1 node (56c, 160G) | 3.59 h (3 $k$) / ~5.2 h (29 $k$) | 3.6–5.2 nh / 201–291 ch | ~6–9% |
| 3c. True dense NSCF band (`116` $k$) | 1 node (56c) | **2 s** | <0.001 nh | ~0% |

**Takeaway**: $\Delta$-ST $\chi_0$ ($W_c$) accounts for ~90% of total cost; the FE-GW Green's function $G$ (`solve_s = 23 min` at `e3/Ns16`, `2.73 h` at `e4/Ns32`) is ~10–25× cheaper because it runs once over 512 $p$-points with no $N_{\rm aux}$ channel loop.

## 6. Periodic 2D/3D FE-RPA (`fe_15x15x16` Supercells): Performance, Memory & Symmetry Gates

Hard-won lessons from `3×3` hBN+H$_2$O FE $\Delta$-ST RPA (`230,400` DOFs, `nch = 1098–1189`) on M9 `amd_m9_768` (256 cores, 768 GB):

- **Mandatory Pair-1 `FE-PROF` Audit (Catch 25× MKL Lock Contention Immediately)**:
  - Healthy profile (`thr=128, lb=4`, `MKL_NUM_THREADS=1`): `proj` ~55–60% (`580–917k s`), `res` ~22–25%, `ham` ~10–12% (`128–162k s`), `fdm` ~10–11%, `wall ~3.5 h/pair` (slab) / `~5.2 h/pair` (ads).
  - **Red flag**: if `ham` exceeds `proj` or >25% of total thread-sum (e.g., `ham = 3.41M s`, `wall = 8–9.7 h/pair`), MKL `cblas_dgemm` is contending on locks inside OpenMP regions. Ensure `ABACUS_STERNHEIMER_FE_HAM_MKL_GEMM` is unset/0, `MKL_NUM_THREADS=1`, and the binary contains the `sternheimer_fe_hamiltonian.cpp` batched inline loop fix.
- **Explicit Full-Node Memory & Threading (Never Rely on Per-CPU Default RAM)**:
  - Requesting `-c 128` without `--mem` on M9 `amd_m9_768` allocates only half-node RAM (`337.5G`), causing `OUT_OF_MEMORY` (`ExitCode 0:125`) at `353 GB` on `3×3` slab.
  - Oversubscribing OpenMP threads (`thr=160, lb=3`) inflated `MaxRSS` to `612 GB` (triggering `Signal 7 Bus error`) while running **slower** than `thr=128, lb=4`.
  - **Verified M9 `3×3` recipe**: `#SBATCH -N 1 --ntasks=1 -c 256 --mem=675G` with `OMP_NUM_THREADS=128 MKL_NUM_THREADS=1 ABACUS_STERNHEIMER_FE_LOCAL_BATCH=4` (`MaxRSS ~374 GB` slab / `~417 GB` ads, `max_res <= 1e-5`, `nneg = 0`).
- **Symmetry & TRS Check**:
  - Verify `sternheimer_abacus_st_smoke.cpp` checks `nrotk >= 1` (not `> 1`) so pure Time-Reversal Symmetry (`mult=2` pairs) activates even for $C_1$ adsorption geometries.
  - On hexagonal tensor-product FE meshes, `op_preserves_fe_mesh` only accepts signed permutation matrices in fractional coordinates; align any $C_s$ adsorbate mirror plane to the $\mathbf{a}_1 \leftrightarrow \mathbf{a}_2$ bisector (`[0 1; 1 0]`) rather than perpendicular to $\mathbf{a}_1$ (`[-1 1; 0 1]`).

## 7. Unified RPA & Sternheimer RPA $\Gamma$ Head/Wing (`option_dielect_func = 53`)

- **Rule (User Decision 2026-12-17, LibRPA `feat/rpa-option53-unify` @ `4b8a58f8`)**:
  - `rpa_headwing_body_start` is **unphysical and removed** from LibRPA (C/C++/Fortran API, driver, core, docs, tests).
  - Both `task = rpa` and `task = sternheimer_rpa` unify on **`option_dielect_func = 53`** ($s$-subspace head direction $\hat{u}_s$ from `compute_gamma_s_head_vector` projected orthogonal to filtered Coulomb modes $X_{\mathrm{filtered}}$ — identical head replacement direction as GW option 53, with zero channel-index slicing) while keeping **RPA's trace-log average function** ($\mathrm{Tr}(\Pi) + \ln\det(I - \Pi)$ via Schur complement, for both 3D and strict-2D).
  - Both `task = rpa` and `task = sternheimer_rpa` must use the **same PBE-derived minimax frequency grid** (`driver/tasks/sternheimer_rpa.cpp` now checks the Sternheimer response grid against `get_imaginary_frequency_grids` and warns if they diverge).
- **Historical Context (`3×3` hBN+H$_2$O)**:
  - Before the option-53 unification, mixing old `task = sternheimer_rpa` (`body_start = -1`, external fixed grid `max = 33.95 Ha`) and `task = rpa` (`body_start = 0`, per-system internal grid `max ≈ 13.5–15.8 Ha`) at strict-2D $\Gamma$ introduced `~5.7 meV` mismatch (or `>40 meV` on unregularized `v1_coulomb_full_iq_1`).
  - Even with identical $\Gamma$ conventions, `1×1×1` ($\Gamma$-only) FE BSIE vs `3×3×1` FE BSIE retains `~5.1 meV` of genuine BZ dispersion. For 1–2 meV physisorption accuracy, use full 5-$q$ `3×3×1` (or $C_3$ 3-$q$ `q1 + 3×q2 + q5`, `0.44 meV` non-$\Gamma$ error).
