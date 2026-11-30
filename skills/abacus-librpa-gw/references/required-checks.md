# ABACUS+LibRPA GW: required checks

The complete check list before any run.

Moved verbatim from `SKILL.md` on 2026-11-28, when that file was shortened so that DSH's compaction pruning (tool results over 8,192 characters lose their middle) can no longer cut the protocol out of it. On 2026-11-30 the three version lines were updated to the user's rule: new work runs on the latest `master_ghj` of both ABACUS and LibRPA.

## Required Checks

- For a full-AO baseline, set `nbands` in `INPUT_scf` and `INPUT_nscf` equal to the basis-function count. This is a baseline convention, not a mathematical requirement. For an explicitly requested empty-state control, permit occupied states < `nbands` <= `nbasis`, retain every AO coefficient, and validate the rectangular state-by-AO handoff end to end.
- Verify `INPUT_scf` and `INPUT_nscf` use the same `nbands`.
- In reduced-state controls, align `band_out`, occupations, Vxc, path metadata, SCF/path eigenvectors, full-grid PyATB and both state axes of velocity matrices. Never crop the AO or auxiliary dimensions, overwrite the full-state reference, or treat a plotted/output band window as an internal screening cutoff. Check the actual source: a chi0-only band option need not limit Sigma or head/wing. Honor runtime guards that disable optimizations requiring complete AO band space, and compare the control on matched algorithm/software and frequency definitions. Stability after truncation is not empty-state convergence.
- Compute basis-function count from `.orb` files using angular-momentum degeneracy (`s=1`, `p=3`, `d=5`, `f=7`, ...), multiply by radial multiplicity, sum over all atoms in the primitive cell, and multiply by `2` when SOC is enabled.
- Cross-check the physical AO count against `NBASE`/`NLOCAL` and the state count against `NBANDS` in ABACUS output separately. Require equality only for a full-AO baseline.
- Verify spin/SOC settings are aligned across files:
  - collinear spin without SOC -> `nspin = 2`, `lspinorb = 0`
  - noncollinear with SOC -> `nspin = 4`, `lspinorb = 1`
- Verify template-generated inputs using explicit lattice vectors set `latname = user_defined_lattice`.
- Verify old `exx_use_ewald` has been replaced by `exx_singularity_correction = massidda`.
- Verify `get_diel.py` uses matching `nspin` and the updated Fermi-energy parser.
- Verify `preprocess_abacus_for_librpa_band.py` matches the current wavefunction filename conventions and uses matching `use_soc` when applicable.
- Verify `librpa.in` uses matching `use_soc = 0/1`.
- Verify `librpa.in` is generated from the same ABACUS workflow chain.
- Verify the run is in a fresh directory to avoid stale-output contamination.
- If the run directory is created by copying an older case, keep only source inputs and workflow scripts; remove generated outputs such as `OUT.ABACUS`, `band_out`, `coulomb_*`, `LibRPA*.out`, `librpa.d`, `time.json`, and old `GW_band_spin_*` before submission.
- Prefer a user-curated server-side reference bundle when available.
- When generating a GW case from templates, materialize the route first with `oh-my-librpa/scripts/materialize_gw_template.sh` and treat `.oh-my-librpa-route.env` as the authoritative route record.
- Recognize the canonical file bundle from server examples:
  - `INPUT`, `INPUT_scf`, `INPUT_nscf`
  - `KPT`, `KPT_scf`, `KPT_nscf`
  - `STRU`, `geometry.in`, `librpa.in`
  - `get_diel.py`, `perform.sh`, `preprocess_abacus_for_librpa_band.py`, `run_abacus.sh`, `output_librpa.py`, `plot_gw_band_paper.py`
  - `.orb`, `.abfs`, `.upf`
- For server runs, prefer a materialized host profile (`env.sh`) with explicit `python3_exec`, executable paths, launcher paths, and any required `.bashrc` / conda activation steps instead of relying on implicit login-shell luck.
- When the user authorizes PyATB or a path NSCF on a login node (only for work expected to finish within 30 minutes; anything longer or uncertain must go through Slurm per `ghj-remote-ssh`), inspect the account cgroup memory limit before launch.  A login cgroup can be far smaller than node memory.  If a single ABACUS process has a material fraction of that limit, serialize all PyATB/path-NSCF launches with a shared `flock` lock; do not run independent materials concurrently.  Preserve an OOM-killed work directory and its exit receipt, then retry only the incomplete stage after the placement cause is established.
- For server runs, record ABACUS, LibRPA, and when used PyATB source SHAs and executable hashes, and confirm both trees are at the fetched `master_ghj` tips. Stop on an unknown, unrecorded, or different build unless the user explicitly confirms a reproduction exception.
- For server Slurm submissions, probe the target server and partition for node shape before submission, then verify the batch script against those live facts. For `1 MPI rank/node`, `--cpus-per-task`, `OMP_NUM_THREADS`, and `MKL_NUM_THREADS` must use the full discovered per-node core count, with `MKL_DYNAMIC=FALSE`; `--mem` should use the full discovered per-node `RealMemory` in MB unless the user explicitly requests a smaller allocation. Keep `OMP_MAX_ACTIVE_LEVELS=1` unless a source-backed test requires nested teams.
- Build ABACUS and LibRPA against the same LibRI and LibComm: the versions pinned by LibRPA `master_ghj` in `thirdparty/manifest.cmake` (it no longer tracks them as submodules; CMake downloads and patches the pinned archives), unless the user explicitly asks for an older dependency snapshot.
- For the current `master_ghj` builds of ABACUS and LibRPA, default to reader-v1 handoff:
  - ABACUS SCF producer: `out_librpa_reader_version 1`
  - LibRPA reader: `prefix_coul_full = v1_coulomb_full_iq_`, `prefix_coul_cut = v1_coulomb_cut_iq_`, `prefix_eigvecs_scf = KS_eigenvector`, `prefix_lri_coeff = v1_Cs_data_`, `prefix_lri_coeff_shrink = v1_Cs_shrinked_data_`, `prefix_shrink_sinvS = v1_shrink_sinvS_`, `fn_basis_wfc = basis_wfc_out`, `fn_basis_aux = basis_aux_out`, `fn_basis_aux_shrink = basis_aux_shrink_out` when `use_shrink_abfs = t`, `fn_eigocc_scf = band_out`, `fn_vxc_scf = vxc_out`, `version_coul_reader = 1`, and `version_lri_reader = 1`
  - LibRPA GW defaults: `use_cholesky_gw_wc = t`, `use_elpa_sqrt_coulomb = t`, `use_kpara_scf_eigvec = t`, and `libri_chi0_collect_max_bytes = 2147483648`
