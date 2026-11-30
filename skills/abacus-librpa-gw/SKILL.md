---
name: abacus-librpa-gw
description: Sub-route of `oh-my-librpa` (load that entry first). Use when planning, preparing, or validating a GW run for a bulk solid or molecule — SCF/DF/NSCF chaining, librpa.in consistency, static input checks, and safe run-directory setup. A 2D material takes abacus-librpa-strict2d-ewald-headwing instead.
---
# ABACUS + LibRPA GW

> **Entry point:** this is a sub-route of `oh-my-librpa`; load the entry first — it fixes the version profile, PP/NAO/ABFS identity, k-mesh and spin/symmetry contract that this file assumes.

<!-- Size limit: keep the body under 7,800 characters; DSH prunes tool results over 8,192 at compaction. -->

## Order of work

Before choosing or generating PP/NAO/ABFS inputs, query the LibRPA materials database through its MCP server (`list_basis_sets` for the element, `search_materials` for a related or the same material, `get_material` for the exact `set_id`). It is the single source of element assets: reuse hash-matched element bundles, re-query by element before declaring a gap, and archive an accepted result with `librpa-database-intake`.

Before any GW compute, restart, audit, debug, or result interpretation, apply `skills/abacus-librpa-version-guard/`. Real physics compute must run on a server by default, on the latest `master_ghj` of both ABACUS and LibRPA (and, when PyATB is used, its `enable_head_wing` branch) unless a recorded reproduction exception applies.

Before preparing or submitting the LibRPA stage, apply `$librpa-openmp-mkl-threading`. Do not reuse the ABACUS producer's thread environment as the LibRPA environment without revalidating the rank layout.

Before each new DF job, apply the `research-hpc-orchestrator` skill's `references/df-live-partition-selection.md`: select among live feasible CPU partitions without inheriting the producer's partition and bind the selected full-node thread/memory shape into scripts and manifests before submission; do not mutate an existing immutable job.

Execution order depends on system type:

- `molecule`: default to the short route `SCF -> LibRPA` unless the user explicitly needs extra band preparation; skip `pyatb`
- `solid`: `SCF -> DF (pyatb_librpa_df) -> NSCF -> preprocess_abacus_for_librpa_band.py -> LibRPA`

If the case uses a locally merged ABACUS checkout or locally patched helper scripts, also apply `references/abacus-merge-compat.md`.

## Required Checks

Full list: `references/required-checks.md`. The ones that decide whether a run may go ahead:

- Full-AO baseline: `nbands` is the basis-function count (`.orb` degeneracies `s=1`, `p=3`, `d=5`, `f=7` times radial multiplicity, summed over atoms, times `2` with SOC) in both `INPUT_scf` and `INPUT_nscf`, and equals ABACUS `NBASE`. An empty-state control needs an explicit request and the rectangular state-by-AO handoff validated end to end.
- Spin/SOC aligned across `INPUT`, `get_diel.py`, `preprocess_abacus_for_librpa_band.py`, `librpa.in`: collinear without SOC `nspin = 2`, `lspinorb = 0`, `use_soc = 0`; noncollinear with SOC `nspin = 4`, `lspinorb = 1`, `use_soc = 1`.
- Template inputs with explicit lattice vectors set `latname = user_defined_lattice`; old `exx_use_ewald` is replaced by `exx_singularity_correction = massidda`; `librpa.in` comes from the same ABACUS workflow chain.
- A fresh run directory; when it is copied from an older case keep only source inputs and workflow scripts and remove `OUT.ABACUS`, `band_out`, `coulomb_*`, `LibRPA*.out`, `librpa.d`, `time.json`, and old `GW_band_spin_*`.
- Materialize a GW case with `oh-my-librpa/scripts/materialize_gw_template.sh`; `.oh-my-librpa-route.env` is the authoritative route record.
- For server runs, record the ABACUS, LibRPA, and when used PyATB source SHAs and executable hashes before submission, and confirm both trees are at the fetched `master_ghj` tips. Stop on an unknown, unrecorded, or different build unless the user explicitly confirms a reproduction exception.
- Server Slurm submissions: probe the server and partition for node shape first; with `1 MPI rank/node`, `--cpus-per-task`, `OMP_NUM_THREADS`, and `MKL_NUM_THREADS` use the full per-node core count and `--mem` the full per-node `RealMemory` unless the user asks for less, with `MKL_DYNAMIC=FALSE` and `OMP_MAX_ACTIVE_LEVELS=1`.
- PyATB or a path NSCF on a login node only with user authorization and only for work expected to finish within 30 minutes; inspect the cgroup memory limit first and serialize launches with a shared `flock` lock when a single ABACUS process has a material fraction of that limit.

## Inputs

Materialize from the route template. The preset and reader-v1 selectors are in `references/librpa-in-preset.md`; the entries most often got wrong: `task = g0w0`, `nfreq = 16`, `option_dielect_func = 3`, `replace_w_head = t` (`f` for the tested molecular short route), `use_fullcoul_exx = t` (`f` only for an explicitly requested cut-Coulomb EXX definition), `vq_threshold = 0`, `sqrt_coulomb_threshold = 0`, `output_gw_sigc_mat_rf = f` (`t` only when the user explicitly asks to open NSCF band continuation), and the LibRI thresholds.

## Branches

Details and worked examples: `references/branches.md`.

- **Molecule** — short route `SCF -> LibRPA`, with no `pyatb`, `NSCF`, or `preprocess_abacus_for_librpa_band.py`: `KPT` `1 1 1`, `replace_w_head = f`, `use_symmetry_exx = f`, `use_symmetry_gw = f`, `use_shrink_abfs = f`, `exx_pca_threshold 1e-6`, `exx_cs_inv_thr 1e-5`; copy `OUT.ABACUS/vxc_out.dat` to `vxc_out` and stop before LibRPA unless `v1_coulomb_full_iq_*`, `v1_coulomb_cut_iq_*`, `v1_Cs_data_*`, and `KS_eigenvector_*.dat` exist.
- **Solid** — `SCF -> DF (pyatb_librpa_df) -> NSCF -> preprocess_abacus_for_librpa_band.py -> LibRPA`; `KPT_nscf` must be provided by the user; materialize `env.sh` from a host profile before batch submission.
- **Periodic symmetry + head/wing safeguard** — with `replace_w_head = t`, `pyatb_librpa_df` stays on the full regular k-grid; `stru_out`, `band_out`, `k_path_info`, `velocity_matrix`, `KS_eigenvector_*.dat`, the Coulomb/LRI/shrink files, and PyATB all come from one producer; before accepting symmetry for a new material or PP/NAO/ABFS chain, compare one matched symmetry calculation against a full-q control with identical raw/compressed auxiliary dimensions, band source, LibRPA binary, frequency grid, continuation, and all non-symmetry settings.

## Default Shrink Strategy

Use shrink by default for the generic periodic GW lane: `use_shrink_abfs = t`, `rpa 1`, `exx_pca_threshold 10`, `shrink_abfs_pca_thr 1e-4`, `shrink_lu_inv_thr 1e-3`, `exx_cs_inv_thr 1e-5`. When shrink is enabled, `ABFS_ORBITAL` in `STRU` must be specified by the user; if asked how to obtain or generate those files, load `skills/abacus-librpa-abfs-orbital/`. Do not force shrink onto the tested short molecular GW smoke route.

## Stage Success Criteria

Use these generic checks for a full ABACUS + LibRPA GW chain.

Only `LibRPA` needs an explicit status judgment in the normal workflow. `pyatb` and `preprocess` are usually short and only need completion checks.

The per-stage file and marker criteria are in `references/stage-success-and-plotting.md`. For LibRPA, a rank-0 output (`librpa_para_nprocs_*_myid_0.out` or `LibRPA*.out`) must contain `Timer stop:  total.` or `libRPA finished successfully`; periodic GW also needs at least one `GW_band_spin_*.dat`, the molecular route needs `band_out`, `vxc_out`, `v1_Cs_data_*`, `v1_coulomb_full_iq_*`, and `v1_coulomb_cut_iq_*`. Output that stopped growing without the marker is a failure.

## Output Requirement

For each recommendation, provide:

- why this change is needed
- what risk it addresses
- how to validate it with minimal cost
- call the installed `report_stage.sh` helper to update both task Markdown logs and send the user a short stage summary

## References

`required-checks.md` · `librpa-in-preset.md` · `branches.md` · `stage-success-and-plotting.md` · `basis-source-and-order.md` · `abacus-merge-compat.md`
