# Debug Route

Use this reference after `oh-my-librpa` has already classified the task as debugging.

Locate the failing stage first. Avoid broad blind modifications.

## Diagnosis order

1. Identify the failing stage: `SCF`, `DF/pyatb`, `NSCF`, or `LibRPA`
2. Check whether inputs were mixed from different workflow chains
3. Check stale-output contamination from previous runs
4. Check deprecated or renamed ABACUS input keywords copied from older cases
5. Check missing or conflicting threshold parameters
6. Check spin/SOC mismatches and `nbands` / basis-size mismatches

## Fast routing hints

- parse/read errors such as `stod` -> check formatting and stale files first
- `ModuleNotFoundError: No module named 'output_librpa'` -> cloned periodic GW case is missing part of the helper quartet; restore `output_librpa.py` together with `perform.sh` / `get_diel.py`
- `THE PARAMETER NAME ... IS INCORRECT!` -> run the compatibility audit first; suspect stale keys such as `exx_use_ewald`, `cs_inv_thr`, `exx_spencer_type`, or `out_bandgap`
- abnormal result jumps -> check `nbands` against basis-size conventions first
- absurd GW shifts or huge negative gaps -> check shrink synchronization first; this is a workflow invariant on every host, and a shrink-generated ABACUS bundle must not be reused with `librpa.in: use_shrink_abfs = f`
- missing generated files -> check whether the route expects that stage at all before calling it a failure
- server-only failures -> verify runtime profile, launcher, `python3`, and PATH assumptions
- empty or nearly empty Slurm logs on `df` -> suspect batch bootstrap failure (`.bashrc`, conda hooks, `setvars.sh`) before suspecting ABACUS
- symmetry-on `coulomb_*` q-count mismatch -> for `ABACUS` with `rpa=1` and `symmetry=1`, `coulomb_mat_*` and `coulomb_cut_*` may be written on IBZ q points only; use `OUT.ABACUS/KPT.info` to map IBZ representatives to full-q indices before comparing to `symmetry=-1`
- `ExitCode 11:0` (SIGSEGV) in `compute_Wc_freq_q` at `q=(0,0,0)` on `df_dcu` -> `use_gpu_replace_scalapack = t` with `linear_algorithm = ddla` hit `ddla::pheevd_two_stage<GPU>`; set `use_gpu_replace_scalapack = f` (keep `use_gpu = t`) or pin `eigensolver_method = scalapack`
- `Periodic chi0 GPU intermediates exceed device budget` or `ddla error 5: out of memory` -> supercell exceeds 16 GB DCU HBM; fall back to `parallel_routing = libri`, `use_gpu = f`, `linear_algorithm = scalapack` on multi-node host RAM and resume Step 2
- `load hsa library error` or single-node TCP disconnect -> faulty cluster node; resubmit with `--exclude=<bad_node>`
- `Bus error` / `Permission denied` on `abacus` or `chi0_main.exe` -> binary was rebuilt/overwritten in place while jobs ran; use immutable snapshot binary paths
- `Unrecognized exchange-correlation functional 'HSE'` -> ABACUS built without LibXC; switch to `abacus_libxc` with `ks_solver scalapack_gvx`
- `Fermi-Dirac and mean-field chemical potentials differ` on QSGW restart -> binary lacks `fermi_dirac_reference.chemical_potential_ha` restore sync (or `--target chi0_main.exe` skipped rebuild; rebuild with `--target rpa_exe`)
- ABACUS hangs >1.5 h after SCF on `k888` -> switch to `out_librpa_3d_coulomb_method direct_reciprocal` + `out_librpa_3d_direct_ecut 110` + `exx_ewald_dimension 3` + `exx_dm_threshold 1e10` to skip unused `cal_exx_elec()`
- ~450 MB cgroup OOM on `df_dcu` -> bare `srun -n 1` without `--cpus-per-task`/`--mem`; pass explicit resources or use `mpirun`
- Full batch-production & self-debug triage table: `references/batch-production-and-self-debug.md`

## Output format

Report each diagnosis in this structure:

- `symptom`
- `most_likely_root_cause`
- `minimal_fix_action`
- `validation_action`
- `next_step`

Keep the proposed fix as small as possible. Prefer one targeted repair followed by one cheap validation.
